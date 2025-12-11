import numpy as np
import cv2


def compute_radius_metrics(component_mask, centroid_xy):
    """
    Compute radius metrics from centroid to boundary points.
    
    Args:
        component_mask: Binary mask of the TCC region
        centroid_xy: (y, x) coordinates of the centroid
        
    Returns:
        Dictionary with max, min, and mean radius in km
    """
    PIXEL_RES_KM = 4  # INSAT-3D IRB3 resolution in km

    # Convert mask to uint8 for contour detection
    mask_uint8 = (component_mask.astype(np.uint8)) * 255
    contours, _ = cv2.findContours(mask_uint8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    if not contours:
        return {
            "max_radius": 0.0,
            "min_radius": 0.0,
            "mean_radius": 0.0,
        }

    boundary_points = np.vstack(contours).squeeze()

    if boundary_points.ndim == 1:
        boundary_points = np.expand_dims(boundary_points, axis=0)

    # Compute Euclidean distance from centroid (in image coords) to each boundary point
    distances_px = np.sqrt(
        (boundary_points[:, 0] - centroid_xy[1])**2 +  # x
        (boundary_points[:, 1] - centroid_xy[0])**2    # y
    )
    distances_km = distances_px * PIXEL_RES_KM

    return {
        "max_radius": float(np.max(distances_km)),
        "min_radius": float(np.min(distances_km)),
        "mean_radius": float(np.mean(distances_km)),
    }


def extract_features(results):
    """
    Extracts statistical and geometric features for each TCC.

    Parameters:
        results (dict): Output from detect_tcc(), containing:
            - "tir1_bt": 2D array of brightness temperatures
            - "mask": list of binary masks for merged TCCs
            - "geo_centroids": list of (y, x) centroids
            - "geo_latlon": list of (lat, lon) tuples
            - "final_tccs": list of groups of merged original TCC indices

    Returns:
        List[Dict]: One dictionary per TCC with extracted features.
    """
    features_list = []
    tir1_bt = results["tir1_bt"]
    masks = results["mask"]
    xy_centroids = results["geo_centroids"]  # (y, x)
    latlon_centroids = results["geo_latlon"]  # (lat, lon)

    for i, (mask, xy_centroid, latlon_centroid) in enumerate(zip(masks, xy_centroids, latlon_centroids)):
        if np.sum(mask) == 0:
            continue  # skip empty masks

        tb_values = tir1_bt[mask]

        # Estimate cloud-top height: lapse rate ~6.5 K/km ⇒ 1 K ≈ 0.154 km
        cloud_heights = (296.15 - tb_values) / 6.5  # in km

        radius_metrics = compute_radius_metrics(mask, xy_centroid)

        features = {
            "id": i,
            "pixel_centroid_xy": (float(xy_centroid[0]), float(xy_centroid[1])),
            "latlon_centroid": (float(latlon_centroid[0]), float(latlon_centroid[1])),
            "pixel_count": int(np.sum(mask)),
            "mean_tb": float(np.mean(tb_values)),
            "min_tb": float(np.min(tb_values)),
            "median_tb": float(np.median(tb_values)),
            "stddev_tb": float(np.std(tb_values)),
            **radius_metrics,
            "max_cloud_top_height": float(np.max(cloud_heights)),
            "mean_cloud_top_height": float(np.mean(cloud_heights)),
        }

        features_list.append(features)

    return features_list
