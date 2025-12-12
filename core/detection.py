import os
import re
import sys
from datetime import datetime
from pathlib import Path
import json
import pandas as pd
from PIL import Image
import numpy as np

# Add project root to path for imports
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# Import detection modules from new locations
from core.detect import detect_tcc
from core.features import extract_features
from visualization.display import displaywithcirclenomap
from visualization.display_map import display_on_map
from pipeline.generate_raw import generate_raw_for_detection


def parse_datetime_from_filename(filename):
    """Parse datetime from satellite filename"""
    pattern = re.compile(r'3DIMG_(\d{2}[A-Z]{3}\d{4})_(\d{4})_.*\.h5$')
    match = pattern.search(filename)
    
    if match:
        date_part = match.group(1)  # 02JUN2024
        time_part = match.group(2)  # 0030
        
        datetime_str = f"{date_part}_{time_part}"
        try:
            dt = datetime.strptime(datetime_str, "%d%b%Y_%H%M")
            # Format for output file names (uppercase, no year)
            output_format = dt.strftime("%d%b_%H%M").upper()
            return dt, output_format
        except ValueError as e:
            raise Exception(f"Failed to parse datetime from {filename}: {e}")
    
    raise Exception(f"Filename pattern not recognized: {filename}")


def run_detection(input_file_path, output_dir_path, use_ml=True, ml_threshold=0.5):
    """
    Run the complete TCC detection pipeline on a satellite file.
    
    Args:
        input_file_path: Path to the input HDF5 satellite file
        output_dir_path: Base directory for output files
        use_ml: Whether to use ML-based detection
        ml_threshold: Confidence threshold for ML predictions
        
    Returns:
        Dictionary with detection results and output file paths
    """
    try:
        input_path = Path(input_file_path)
        filename = input_path.name
        
        dt, formatted_name = parse_datetime_from_filename(filename)
        
        # Create proper nested directory structure
        base_output_dir = Path(output_dir_path)
        date_folder = dt.strftime("%d%b%Y").upper()  # e.g., "02JUN2024"
        file_base = filename.replace('.h5', '')      # Remove .h5 extension
        
        # Create nested directory: detection_output/02JUN2024/3DIMG_02JUN2024_0030_L1C_ASIA_MER_V01R00_B3/
        specific_output_dir = base_output_dir / date_folder / file_base
        specific_output_dir.mkdir(parents=True, exist_ok=True)
        
        print(f"Processing {filename} - Output format: {formatted_name}")
        print(f"📁 Creating specific output directory: {specific_output_dir}")
        
        # Step 1: Run TCC detection
        print(f"🤖 Running TCC detection with ML={'enabled' if use_ml else 'disabled'}")
        results = detect_tcc(str(input_path), use_ml=use_ml, ml_threshold=ml_threshold)
        
        if not results:
            raise Exception("TCC detection returned no results")
        
        # Step 2: Extract features
        feature_dicts = extract_features(results)
        conv_centroids = results["conv_centroids"]
        final_tccs = results["final_tccs"]
        geo_centroids = results["geo_centroids"]
        geo_latlon = results["geo_latlon"]
        
        # Step 3: Generate outputs in the specific directory
        map_output_path = specific_output_dir / f"{formatted_name}_img.png"
        print(f"🗺️ Generating map visualization: {map_output_path}")
        display_on_map(results, str(input_path), save_path=str(map_output_path))
        
        simple_output_path = specific_output_dir / f"{formatted_name}_simple.png"
        print(f"🖼️ Generating simple visualization: {simple_output_path}")
        displaywithcirclenomap(results, save_path=str(simple_output_path))
        
        # Step 3b: Generate raw satellite image
        raw_output_path = generate_raw_for_detection(str(input_path), str(specific_output_dir), formatted_name)
        if raw_output_path:
            print(f"🛰️ Generated raw image: {raw_output_path}")
        else:
            print(f"⚠️ Failed to generate raw image")
        
        # Step 4: Get scaling factors for coordinate conversion
        tir1_bt = results["tir1_bt"]
        native_height, native_width = tir1_bt.shape
        
        with Image.open(map_output_path) as img:
            actual_width, actual_height = img.size
        
        scale_x = actual_width / native_width
        scale_y = actual_height / native_height
        
        print(f"Image scaling: {scale_x:.3f}x, {scale_y:.3f}y")
        
        # Step 5: Build output data with proper coordinate conversion
        output_data = []
        
        for i, (group, feature) in enumerate(zip(final_tccs, feature_dicts)):
            # Handle group as a list, get the first index
            if isinstance(group, list):
                main_idx = group[0]
            else:
                main_idx = group
            
            # Safe unpacking and scalar conversion of convective centroid
            centroid_point = conv_centroids[main_idx]
            if isinstance(centroid_point, (tuple, list, np.ndarray)) and len(centroid_point) >= 2:
                cy_raw, cx_raw = centroid_point[0], centroid_point[1]
            else:
                print(f"Unexpected centroid format at {main_idx}: {centroid_point}")
                cy_raw, cx_raw = 0, 0
            
            # Ensure scalars: Convert to float first, then int
            if isinstance(cx_raw, (np.ndarray, list, tuple)):
                cx = float(cx_raw.flat[0] if hasattr(cx_raw, 'flat') else cx_raw[0])
            else:
                cx = float(cx_raw)
                
            if isinstance(cy_raw, (np.ndarray, list, tuple)):
                cy = float(cy_raw.flat[0] if hasattr(cy_raw, 'flat') else cy_raw[0])
            else:
                cy = float(cy_raw)
            
            # Safe unpacking of geometric centroid
            geo_point = geo_centroids[i]
            if isinstance(geo_point, (tuple, list, np.ndarray)) and len(geo_point) >= 2:
                geo_cy_raw, geo_cx_raw = geo_point[0], geo_point[1]
            else:
                geo_cy_raw, geo_cx_raw = 0, 0
            
            # Convert geo centroids to scalars
            if isinstance(geo_cx_raw, (np.ndarray, list, tuple)):
                geo_cx = float(geo_cx_raw.flat[0] if hasattr(geo_cx_raw, 'flat') else geo_cx_raw[0])
            else:
                geo_cx = float(geo_cx_raw)
                
            if isinstance(geo_cy_raw, (np.ndarray, list, tuple)):
                geo_cy = float(geo_cy_raw.flat[0] if hasattr(geo_cy_raw, 'flat') else geo_cy_raw[0])
            else:
                geo_cy = float(geo_cy_raw)
            
            # Safe unpacking of lat/lon
            latlon_point = geo_latlon[i]
            if isinstance(latlon_point, (tuple, list, np.ndarray)) and len(latlon_point) >= 2:
                geo_lat_raw, geo_lon_raw = latlon_point[0], latlon_point[1]
            else:
                geo_lat_raw, geo_lon_raw = 0.0, 0.0
            
            # Convert lat/lon to scalars
            if isinstance(geo_lat_raw, (np.ndarray, list, tuple)):
                geo_lat = float(geo_lat_raw.flat[0] if hasattr(geo_lat_raw, 'flat') else geo_lat_raw[0])
            else:
                geo_lat = float(geo_lat_raw)
                
            if isinstance(geo_lon_raw, (np.ndarray, list, tuple)):
                geo_lon = float(geo_lon_raw.flat[0] if hasattr(geo_lon_raw, 'flat') else geo_lon_raw[0])
            else:
                geo_lon = float(geo_lon_raw)
            
            # Scale coordinates (all are guaranteed scalars)
            scaled_cx = int(cx * scale_x)
            scaled_cy = int(cy * scale_y)
            
            # Build data entry with proper column names
            data_entry = {
                "id": i,
                "x": scaled_cx,
                "y": scaled_cy,
                "geo_px_x": int(geo_cx),
                "geo_px_y": int(geo_cy),
                "geo_lat": geo_lat,
                "geo_lon": geo_lon,
                "pixel_count": int(feature["pixel_count"]),
                "mean_tb": float(feature["mean_tb"]),
                "min_tb": float(feature["min_tb"]),
                "median_tb": float(feature["median_tb"]),
                "stddev_tb": float(feature["stddev_tb"]),
                "max_radius_km": float(feature["max_radius"]),
                "min_radius_km": float(feature["min_radius"]),
                "mean_radius_km": float(feature["mean_radius"]),
                "max_cth_km": float(feature["max_cloud_top_height"]),
                "mean_cth_km": float(feature["mean_cloud_top_height"])
            }
            
            output_data.append(data_entry)
        
        # Step 6: Save JSON file in specific directory
        json_output_path = specific_output_dir / f"{formatted_name}_json.json"
        print(f"💾 Saving JSON: {json_output_path}")
        with open(json_output_path, 'w') as f:
            json.dump(output_data, f, indent=2)
        
        # Step 7: Save CSV file
        csv_output_path = specific_output_dir / f"{formatted_name}.csv"
        print(f"📊 Saving CSV: {csv_output_path}")
        
        try:
            df = pd.DataFrame(output_data)
            
            # Ensure proper column order
            column_order = [
                'id', 'x', 'y', 'geo_px_x', 'geo_px_y', 'geo_lat', 'geo_lon',
                'pixel_count', 'mean_tb', 'min_tb', 'median_tb', 'stddev_tb',
                'max_radius_km', 'min_radius_km', 'mean_radius_km', 
                'max_cth_km', 'mean_cth_km'
            ]
            
            # Reorder columns if they exist
            existing_columns = [col for col in column_order if col in df.columns]
            df = df[existing_columns]
            
            df.to_csv(csv_output_path, index=False)
            print(f"✅ CSV saved successfully: {csv_output_path}")
            print(f"   Columns: {list(df.columns)}")
            
        except Exception as csv_error:
            print(f"⚠️ Error saving CSV: {csv_error}")
            # Still continue execution, CSV is not critical
        
        # Step 8: Verify all files were created in the specific directory
        created_files = {}
        files_to_check = [
            ('map_image', map_output_path),
            ('simple_image', simple_output_path), 
            ('raw_image', raw_output_path if raw_output_path else specific_output_dir / f"{formatted_name}_raw.png"),
            ('json', json_output_path),
            ('csv', csv_output_path)
        ]
        
        for file_type, file_path in files_to_check:
            if file_path and Path(file_path).exists():
                created_files[file_type] = Path(file_path).name
                print(f"✅ {file_type}: {file_path}")
            else:
                print(f"❌ Missing {file_type}: {file_path}")
        
        # Step 9: Return comprehensive result with specific directory path
        result = {
            'success': True,
            'tcc_count': len(final_tccs),
            'output_files': created_files,
            'output_directory': str(specific_output_dir),
            'datetime_parsed': dt.isoformat(),
            'filename_format': formatted_name,
            'ml_used': use_ml,
            'ml_threshold': ml_threshold if use_ml else None
        }
        
        print(f"✅ SUCCESS: {len(final_tccs)} TCCs detected")
        print(f"📁 All outputs saved to: {specific_output_dir}")
        
        return result
        
    except Exception as e:
        print(f"❌ Detection failed: {str(e)}")
        import traceback
        print(f"Full traceback: {traceback.format_exc()}")
        
        return {
            'success': False,
            'error': str(e),
            'tcc_count': 0,
            'output_files': {},
            'output_directory': str(output_dir_path) if 'output_dir_path' in locals() else None
        }


if __name__ == "__main__":
    # Test function
    test_file = "3DIMG_02JUN2024_0030_L1C_ASIA_MER_V01R00_B3.h5"
    base_output_dir = "./detection_output"
    
    if os.path.exists(test_file):
        print(f"🧪 Testing detection pipeline")
        result = run_detection(test_file, base_output_dir, use_ml=True, ml_threshold=0.5)
        print("Test result:", result)
        
        # Show the actual directory structure created
        if result['success']:
            actual_output_dir = Path(result['output_directory'])
            print(f"\n📁 Directory structure created:")
            print(f"   Base: {base_output_dir}")
            print(f"   Full: {actual_output_dir}")
            print(f"   Files in directory:")
            if actual_output_dir.exists():
                for file in actual_output_dir.iterdir():
                    print(f"      - {file.name}")
    else:
        print(f"Test file {test_file} not found")
