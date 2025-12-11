import numpy as np
import h5py
from pyproj import Proj, Transformer
from scipy.ndimage import center_of_mass
import cv2
from scipy.spatial.distance import cdist
import warnings
import sys
from pathlib import Path

# Add project root to path for imports
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from config.settings import CNN_MODEL_PATH, IRBT_THRESHOLD, MIN_AREA_KM2, PIXEL_RES_KM, RADIUS_THRESHOLD_KM

# Import TensorFlow only when needed
try:
    from tensorflow.keras import models
    TENSORFLOW_AVAILABLE = True
except ImportError:
    TENSORFLOW_AVAILABLE = False
    print("⚠️ TensorFlow not available. ML detection disabled.")

warnings.filterwarnings('ignore')


def load_bt_from_file(filename):
    """Load brightness temperature from INSAT-3D HDF5 file
    
    Supports two file formats:
    1. Standard format with IMG_TIR1 (raw values) + IMG_TIR1_TEMP (lookup table)
    2. B3 format with TIR1_BT (direct brightness temperature values)
    """
    with h5py.File(filename, 'r') as f:
        # Check which format we have
        if "TIR1_BT" in f.keys():
            # B3 format - brightness temperature directly available
            bt = f["TIR1_BT"][0]  # Shape: (1616, 1618), already in Kelvin
            # Handle any fill values (typically very low or masked values)
            fill_val = f["TIR1_BT"].attrs.get("_FillValue", None)
            if fill_val is not None:
                fill_val = fill_val[0] if hasattr(fill_val, '__len__') else fill_val
                bt = np.where(bt == fill_val, np.nan, bt)
            return bt
        elif "IMG_TIR1" in f.keys():
            # Standard format - need to use lookup table
            raw = f["IMG_TIR1"][0]  # Shape: (1616, 1618)
            lookup = f["IMG_TIR1_TEMP"][:]  # Shape: (1024,)
           
            # Handle fill values
            fill_val = f["IMG_TIR1"].attrs.get("_FillValue", [1023])[0] if "_FillValue" in f["IMG_TIR1"].attrs else 1023
            raw = np.where(raw == fill_val, 0, raw)
           
            # Map raw values to brightness temperature using lookup
            bt = lookup[raw]
           
            # Mask fill pixels as NaN
            bt = np.where(raw == fill_val, np.nan, bt)
           
            return bt
        else:
            raise KeyError(f"Unsupported file format. Expected 'TIR1_BT' or 'IMG_TIR1' in {filename}. Found keys: {list(f.keys())}")


def preprocess_bt_for_ml(bt, normalize=True):
    """Preprocess brightness temperature data for ML/CNN input"""
    bt_processed = np.nan_to_num(bt, nan=300.0)
    if normalize:
        bt_processed = (bt_processed - 180) / (340 - 180)
        bt_processed = np.clip(bt_processed, 0, 1)
    return bt_processed


def predict_full_image(cnn_model, bt_data, patch_size=256, overlap=64):
    """Predict TCC mask using CNN model with sliding window approach"""
    if cnn_model is None:
        return None
   
    try:
        bt_processed = preprocess_bt_for_ml(bt_data)
        h, w = bt_processed.shape
        prediction = np.zeros((h, w), dtype=np.float32)
        count_map = np.zeros((h, w), dtype=np.float32)
       
        stride = patch_size - overlap
       
        for y in range(0, h - patch_size + 1, stride):
            for x in range(0, w - patch_size + 1, stride):
                patch = bt_processed[y:y+patch_size, x:x+patch_size]
                patch_input = np.expand_dims(np.expand_dims(patch, axis=-1), axis=0)
               
                # CNN prediction for this patch
                patch_pred = cnn_model.predict(patch_input, verbose=0)[0, :, :, 0]
               
                prediction[y:y+patch_size, x:x+patch_size] += patch_pred
                count_map[y:y+patch_size, x:x+patch_size] += 1
       
        # Average overlapping predictions
        prediction = np.divide(prediction, count_map, out=np.zeros_like(prediction), where=count_map!=0)
       
        return prediction
       
    except Exception as e:
        print(f"Error in CNN prediction: {e}")
        return None


def detect_tcc(file_path, use_ml=True, ml_threshold=0.5):
    """
    Detect Tropical Cloud Clusters in satellite imagery.
    
    Args:
        file_path: Path to the INSAT-3D HDF5 file
        use_ml: Whether to use ML-based detection
        ml_threshold: Confidence threshold for ML predictions
        
    Returns:
        Dictionary containing detection results
    """
    # Load CNN model using config path
    cnn_model = None
    if use_ml and TENSORFLOW_AVAILABLE:
        try:
            import os
            model_path = str(CNN_MODEL_PATH)
            if os.path.exists(model_path):
                cnn_model = models.load_model(model_path)
                print(f"✅ CNN model loaded from: {model_path}")
            else:
                print(f"⚠️ Model file not found at: {model_path}")
                print("Falling back to traditional threshold method")
        except Exception as e:
            print(f"❌ Error loading CNN model: {e}")
            print("Falling back to traditional threshold method")
    elif use_ml and not TENSORFLOW_AVAILABLE:
        print("⚠️ TensorFlow not available, falling back to traditional method")

    # Load IRBT and projection data
    with h5py.File(file_path, "r") as f:
        tir1_bt = load_bt_from_file(file_path)
        x = f["X"][:]
        y = f["Y"][:]
        proj_info = f["Projection_Information"].attrs

        lon_origin = proj_info["longitude_of_projection_origin"][0]
        semi_major = proj_info["semi_major_axis"][0]
        semi_minor = proj_info["semi_minor_axis"][0]

    # Setup coordinate transformer
    proj_merc = Proj(proj='merc', lat_ts=17.75, lon_0=lon_origin, a=semi_major, b=semi_minor)
    transformer = Transformer.from_proj(proj_merc, 'epsg:4326', always_xy=True)

    X, Y = np.meshgrid(x, y)
    Lon, Lat = transformer.transform(X, Y)

    # Use ML model for mask generation if available
    if cnn_model is not None:
        # Use CNN prediction
        cnn_prediction = predict_full_image(cnn_model, tir1_bt)
        if cnn_prediction is not None:
            mask = (cnn_prediction > ml_threshold).astype(np.uint8)
            print(f"🤖 Using CNN model for detection (threshold: {ml_threshold})")
        else:
            # Fallback to traditional threshold
            mask = (tir1_bt < IRBT_THRESHOLD).astype(np.uint8)
            print("⚠️ CNN failed, using traditional threshold")
    else:
        # Traditional temperature threshold
        mask = (tir1_bt < IRBT_THRESHOLD).astype(np.uint8)
        print("📊 Using traditional temperature threshold")

    # Connected component analysis
    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)

    tccs = []
    areas = []
    conv_centroids = []
    geo_centroids_individual = []  # Store geometric centroids before merging

    AREA_PER_PIXEL = PIXEL_RES_KM ** 2

    for i in range(1, num_labels):  # Skip background
        component_mask = (labels == i)
        area_km2 = np.sum(component_mask) * AREA_PER_PIXEL

        if area_km2 < 1:
            continue

        tccs.append(component_mask)
        areas.append(area_km2)

        # Convective centroid: min brightness temperature
        temp_masked = np.copy(tir1_bt)
        temp_masked[~component_mask] = np.nan
        min_idx = np.nanargmin(temp_masked)
        cy, cx = np.unravel_index(min_idx, tir1_bt.shape)
        conv_centroids.append((cy, cx))
       
        # Compute geometric centroid for individual TCC
        individual_geo_centroid = center_of_mass(component_mask.astype(np.uint8))
        geo_centroids_individual.append(individual_geo_centroid)

    # Classify and sort TCCs
    areas = np.array(areas)
    conv_centroids = np.array(conv_centroids)
    geo_centroids_individual = np.array(geo_centroids_individual)

    large_indices = np.where(areas >= MIN_AREA_KM2)[0].tolist()
    small_indices = np.where(areas < MIN_AREA_KM2)[0].tolist()

    large_indices.sort(key=lambda i: areas[i], reverse=True)
    small_indices.sort(key=lambda i: areas[i], reverse=True)

    # Merge nearby TCCs based on convective centroids (INDEPENDENCE CHECK)
    merged_flags = np.zeros(len(tccs), dtype=bool)
    final_tccs = []
    parent_indices = []  # Track parent indices

    for idx in large_indices:
        if merged_flags[idx]:
            continue

        group = [idx]
        merged_flags[idx] = True
        parent_indices.append(idx)  # This is the parent TCC
        base_centroid = np.array(conv_centroids[idx]).reshape(1, 2)

        for other_idx in large_indices + small_indices:
            if merged_flags[other_idx]:
                continue

            dist = cdist(base_centroid, [conv_centroids[other_idx]])[0][0]
            if dist * PIXEL_RES_KM <= RADIUS_THRESHOLD_KM:
                group.append(other_idx)
                merged_flags[other_idx] = True

        final_tccs.append(group)

    # Build final merged masks and use parent geometric centroids
    final_masks = []
    geo_centroids = []  # Use parent centroids only
    total_areas = []

    for group, parent_idx in zip(final_tccs, parent_indices):
        combined_mask = np.zeros_like(tir1_bt, dtype=bool)
        total_area = 0

        for idx in group:
            combined_mask |= tccs[idx]
            total_area += areas[idx]

        # Use geometric centroid of parent TCC only
        parent_geo_centroid = geo_centroids_individual[parent_idx]
       
        final_masks.append(combined_mask)
        geo_centroids.append(parent_geo_centroid)
        total_areas.append(total_area)

    # Convert centroids to lat/lon
    geo_latlon = [(Lat[int(cy), int(cx)], Lon[int(cy), int(cx)]) for cy, cx in geo_centroids]
    conv_latlon = [(Lat[int(cy), int(cx)], Lon[int(cy), int(cx)]) for cy, cx in conv_centroids]

    # Return results
    return {
        "tir1_bt": tir1_bt,
        "tccs": tccs,
        "areas": areas,
        "total_areas": total_areas,
        "mask": final_masks,
        "conv_centroids": conv_centroids,
        "geo_centroids": geo_centroids,
        "conv_latlon": conv_latlon,
        "geo_latlon": geo_latlon,
        "final_tccs": final_tccs,
        "large_indices": large_indices
    }
