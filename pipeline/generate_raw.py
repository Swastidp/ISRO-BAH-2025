"""
Raw Satellite Image Generator

Generates raw satellite images (brightness temperature) from HDF5 files.
Can be run standalone or integrated into the detection pipeline.
"""

import re
import h5py
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path


def load_bt_from_file(filename):
    """Load brightness temperature from INSAT-3D HDF5 file"""
    with h5py.File(filename, 'r') as f:
        if "TIR1_BT" in f.keys():
            bt = f["TIR1_BT"][0]
            fill_val = f["TIR1_BT"].attrs.get("_FillValue", None)
            if fill_val is not None:
                fill_val = fill_val[0] if hasattr(fill_val, '__len__') else fill_val
                bt = np.where(bt == fill_val, np.nan, bt)
            return bt
        elif "IMG_TIR1" in f.keys():
            raw = f["IMG_TIR1"][0]
            lookup = f["IMG_TIR1_TEMP"][:]
            fill_val = f["IMG_TIR1"].attrs.get("_FillValue", [1023])[0] if "_FillValue" in f["IMG_TIR1"].attrs else 1023
            raw = np.where(raw == fill_val, 0, raw)
            bt = lookup[raw]
            bt = np.where(raw == fill_val, np.nan, bt)
            return bt
        else:
            raise KeyError(f"Unsupported file format in {filename}")


def parse_datetime_from_filename(filename):
    """Parse datetime info from satellite filename"""
    pattern = re.compile(r'3DIMG_(\d{2})([A-Z]{3})(\d{4})_(\d{4})_.*\.h5$')
    match = pattern.search(str(filename))
    if match:
        day, month, year, time = match.groups()
        date_folder = f"{day}{month}{year}"  # e.g., "15JUN2024"
        output_name = f"{day}{month}_{time}"  # e.g., "15JUN_0000"
        return date_folder, output_name
    return None, None


def generate_raw_image(h5_path, output_path):
    """
    Generate raw satellite image from HDF5 file.
    
    Args:
        h5_path: Path to the HDF5 satellite file
        output_path: Path where to save the PNG image
        
    Returns:
        True if successful, False otherwise
    """
    try:
        bt = load_bt_from_file(str(h5_path))
        
        height, width = bt.shape
        dpi = 100
        fig = plt.figure(figsize=(width / dpi, height / dpi), dpi=dpi)
        ax = fig.add_axes([0, 0, 1, 1])
        
        ax.imshow(bt, cmap="gray", origin='upper')
        ax.axis("off")
        ax.set_xlim(0, width)
        ax.set_ylim(height, 0)
        
        plt.savefig(output_path, dpi=dpi, bbox_inches='tight', pad_inches=0)
        plt.close(fig)
        
        return True
    except Exception as e:
        print(f"  ❌ Error generating raw image: {e}")
        return False


def generate_raw_for_detection(input_file_path, output_dir_path, formatted_name):
    """
    Generate raw image as part of detection pipeline.
    
    Args:
        input_file_path: Path to the input HDF5 file
        output_dir_path: Directory where to save the raw image
        formatted_name: Formatted name for the output file (e.g., "15JUN_0000")
        
    Returns:
        Path to the generated raw image, or None if failed
    """
    try:
        output_path = Path(output_dir_path) / f"{formatted_name}_raw.png"
        
        if generate_raw_image(input_file_path, str(output_path)):
            return output_path
        return None
    except Exception as e:
        print(f"❌ Failed to generate raw image: {e}")
        return None


def generate_all_raw_images(archive_dir, output_dir):
    """
    Generate raw images for all satellite files in archive.
    
    Args:
        archive_dir: Path to satellite archive directory
        output_dir: Path to detection output directory
        
    Returns:
        Tuple of (generated_count, skipped_count, failed_count)
    """
    archive_dir = Path(archive_dir)
    output_dir = Path(output_dir)
    
    if not archive_dir.exists():
        print(f"❌ Satellite archive not found: {archive_dir}")
        return 0, 0, 0
    
    print("🛰️  Generating raw satellite images...")
    print(f"   Archive: {archive_dir}")
    print(f"   Output: {output_dir}")
    print()
    
    generated = 0
    skipped = 0
    failed = 0
    
    # Scan all date folders in archive
    for date_folder in sorted(archive_dir.iterdir()):
        if not date_folder.is_dir():
            continue
            
        print(f"📁 Processing {date_folder.name}...")
        
        # Find all H5 files in this date folder
        h5_files = sorted(date_folder.glob("*.h5"))
        
        for h5_file in h5_files:
            date_str, output_name = parse_datetime_from_filename(h5_file.name)
            
            if not date_str or not output_name:
                print(f"  ⚠️  Could not parse: {h5_file.name}")
                continue
            
            # Determine output folder path
            detection_folder_name = h5_file.stem  # Remove .h5 extension
            detection_folder = output_dir / date_str / detection_folder_name
            
            # Check if detection folder exists
            if not detection_folder.exists():
                print(f"  ⏭️  No detection folder: {detection_folder_name}")
                skipped += 1
                continue
            
            # Output raw image path
            raw_image_path = detection_folder / f"{output_name}_raw.png"
            
            # Skip if already exists
            if raw_image_path.exists():
                print(f"  ✓ Already exists: {raw_image_path.name}")
                skipped += 1
                continue
            
            # Generate raw image
            print(f"  🖼️  Generating: {raw_image_path.name}")
            if generate_raw_image(str(h5_file), str(raw_image_path)):
                generated += 1
            else:
                failed += 1
    
    print()
    print("=" * 50)
    print(f"✅ Generated: {generated}")
    print(f"⏭️  Skipped: {skipped}")
    print(f"❌ Failed: {failed}")
    
    return generated, skipped, failed


if __name__ == "__main__":
    import sys
    from pathlib import Path
    
    # Add project root to path
    project_root = Path(__file__).parent.parent
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
    
    from config.settings import SATELLITE_ARCHIVE_DIR, DETECTION_OUTPUT_DIR
    
    generate_all_raw_images(SATELLITE_ARCHIVE_DIR, DETECTION_OUTPUT_DIR)
