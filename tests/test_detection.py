#!/usr/bin/env python3
"""
Test script for TCC detection pipeline.

This script tests the detection functionality on a single satellite file.
"""

import os
import sys
from pathlib import Path

# Add project root to path for imports
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from core.detection import run_detection


def test_single_file(file_path, output_dir='./test_output', use_ml=True, ml_threshold=0.5):
    """
    Test detection on a single satellite file.
    
    Args:
        file_path: Path to the HDF5 satellite file
        output_dir: Directory for output files
        use_ml: Whether to use ML-based detection
        ml_threshold: ML confidence threshold
    """
    print(f"🧪 Testing TCC detection pipeline")
    print(f"   Input file: {file_path}")
    print(f"   Output dir: {output_dir}")
    print(f"   Use ML: {use_ml}")
    print(f"   ML threshold: {ml_threshold}")
    print("-" * 50)
    
    if not os.path.exists(file_path):
        print(f"❌ Error: File not found: {file_path}")
        return None
    
    result = run_detection(file_path, output_dir, use_ml=use_ml, ml_threshold=ml_threshold)
    
    print("-" * 50)
    print("📊 Result:", result)
    
    if result and result.get('success'):
        print(f"\n✅ Test PASSED - {result.get('tcc_count', 0)} TCCs detected")
        print(f"📁 Files created in: {result.get('output_directory')}")
        
        # List created files
        output_path = Path(result.get('output_directory', ''))
        if output_path.exists():
            print("   Created files:")
            for f in output_path.iterdir():
                print(f"      - {f.name}")
    else:
        print(f"\n❌ Test FAILED - {result.get('error', 'Unknown error')}")
    
    return result


if __name__ == "__main__":
    # =================================================================
    # CONFIGURE YOUR TEST FILE HERE
    # =================================================================
    
    # Option 1: Test with a file in the processing folder
    TEST_FILE = r'processing\3DIMG_12AUG2018_0100_L1C_ASIA_MER_V01R00.h5'
    
    # Option 2: Specify absolute path
    # TEST_FILE = r'C:\path\to\your\satellite_file.h5'
    
    OUTPUT_DIR = './test_output'
    USE_ML = True
    ML_THRESHOLD = 0.5
    
    # =================================================================
    
    test_single_file(TEST_FILE, OUTPUT_DIR, USE_ML, ML_THRESHOLD)
