#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CloudNatics TCC Detection System - Centralized Configuration

This module contains all configurable paths and settings for the detection pipeline.
Modify these settings according to your environment.
"""

import os
from pathlib import Path

# =============================================================================
# BASE PATHS
# =============================================================================

# Get the project root directory (parent of config/)
PROJECT_ROOT = Path(__file__).parent.parent.absolute()

# =============================================================================
# DATA DIRECTORIES
# =============================================================================

# Input directory - drop new satellite .h5 files here
SATELLITE_INPUT_DIR = PROJECT_ROOT / "satellite_input"

# Archive directory - files organized by date after processing
SATELLITE_ARCHIVE_DIR = PROJECT_ROOT / "satellite_archive"

# Processing directory - temporary location during detection
PROCESSING_DIR = PROJECT_ROOT / "processing"

# Output directory - detection results (images, JSON, CSV)
DETECTION_OUTPUT_DIR = PROJECT_ROOT / "detection_output"

# Logs directory
LOG_DIR = PROJECT_ROOT / "logs"

# =============================================================================
# MODEL CONFIGURATION
# =============================================================================

# CNN model path for ML-based detection
CNN_MODEL_PATH = PROJECT_ROOT / "models" / "tcc_detection_cnn_model.h5"

# =============================================================================
# DETECTION PARAMETERS
# =============================================================================

# Enable/disable ML-based detection (falls back to threshold if disabled or model not found)
USE_ML = True

# ML confidence threshold (0.0 to 1.0)
ML_THRESHOLD = 0.5

# Traditional detection parameters
IRBT_THRESHOLD = 220  # Infrared brightness temperature threshold (Kelvin)
MIN_AREA_KM2 = 34800  # Minimum TCC area in square kilometers
PIXEL_RES_KM = 4  # INSAT-3D pixel resolution in km
RADIUS_THRESHOLD_KM = 1200  # Maximum radius for TCC merging

# =============================================================================
# SATELLITE MONITOR CONFIGURATION
# =============================================================================

# Expected interval between satellite data files (in hours)
EXPECTED_DATA_INTERVAL_HOURS = 0.5

# How often to check for new files (in seconds)
MONITOR_CHECK_INTERVAL = 5

# =============================================================================
# DETECTION PROCESSOR CONFIGURATION
# =============================================================================

# How often to scan for unprocessed files (in seconds)
PROCESSOR_CHECK_INTERVAL = 60

# =============================================================================
# FILE PATTERNS
# =============================================================================

# Regex pattern for satellite file naming: 3DIMG_02JUN2024_0030_...
SATELLITE_FILENAME_PATTERN = r'3DIMG_(\d{2}[A-Z]{3}\d{4})_(\d{4})_.*\.h5$'
DATETIME_FORMAT = "%d%b%Y_%H%M"

# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def ensure_directories():
    """Create all required directories if they don't exist."""
    directories = [
        SATELLITE_INPUT_DIR,
        SATELLITE_ARCHIVE_DIR,
        PROCESSING_DIR,
        DETECTION_OUTPUT_DIR,
        LOG_DIR,
    ]
    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)

def get_model_path():
    """Get the CNN model path, checking if it exists."""
    if CNN_MODEL_PATH.exists():
        return str(CNN_MODEL_PATH)
    return None

# =============================================================================
# PRINT CONFIGURATION (for debugging)
# =============================================================================

def print_config():
    """Print current configuration settings."""
    print("=" * 60)
    print("CloudNatics TCC Detection - Configuration")
    print("=" * 60)
    print(f"Project Root:      {PROJECT_ROOT}")
    print(f"Input Directory:   {SATELLITE_INPUT_DIR}")
    print(f"Archive Directory: {SATELLITE_ARCHIVE_DIR}")
    print(f"Processing Dir:    {PROCESSING_DIR}")
    print(f"Output Directory:  {DETECTION_OUTPUT_DIR}")
    print(f"Log Directory:     {LOG_DIR}")
    print(f"CNN Model Path:    {CNN_MODEL_PATH}")
    print(f"Model Exists:      {CNN_MODEL_PATH.exists()}")
    print(f"Use ML:            {USE_ML}")
    print(f"ML Threshold:      {ML_THRESHOLD}")
    print("=" * 60)


if __name__ == "__main__":
    print_config()
