# CloudNatics TCC Detection System

## ISRO BAH 2025 Grand Finale

**Team:** CloudNatics  
**Problem Statement:** PS-9 - Developing an AI/ML-based algorithm for identifying tropical cloud clusters using half-hourly satellite data from INSAT

[![Live Demo](https://img.shields.io/badge/🌐_Live_Demo-Visit_Website-blue?style=for-the-badge)](https://isro-bah-2025-cloudnatics.vercel.app/)
[![Deployed on Vercel](https://img.shields.io/badge/Deployed%20on-Vercel-black?style=for-the-badge&logo=vercel)](https://isro-bah-2025-cloudnatics.vercel.app/)

---

## ✨ Features

- **AI/ML-based TCC Detection** - CNN model for accurate tropical cloud cluster identification
- **Real-time Processing Pipeline** - Automated monitoring and processing of satellite files
- **Interactive Web Viewer** - Modern Next.js frontend with slideshow and filtering
- **Side-by-Side Visualization** - Raw satellite image alongside detection results
- **Geographic Mapping** - Coastlines and coordinates overlaid on detections
- **Multiple Output Formats** - PNG visualizations, JSON, and CSV data exports

---

## 📁 Project Structure

```
Detection_Website/
├── config/                     # Configuration
│   ├── __init__.py
│   └── settings.py             # Centralized settings (paths, thresholds, etc.)
│
├── core/                       # Core detection logic
│   ├── __init__.py
│   ├── detect.py               # TCC detection algorithm (CNN + threshold)
│   ├── features.py             # Feature extraction (temperature, radius, height)
│   └── detection.py            # Main detection orchestrator
│
├── visualization/              # Output generation
│   ├── __init__.py
│   ├── display.py              # Simple satellite image visualization
│   └── display_map.py          # Map visualization with coastlines
│
├── pipeline/                   # Processing pipeline
│   ├── __init__.py
│   ├── monitor.py              # Satellite file monitor (input watcher)
│   ├── processor.py            # Detection batch processor
│   └── generate_raw.py         # Raw satellite image generator
│
├── tests/                      # Test files
│   ├── __init__.py
│   └── test_detection.py       # Single file detection test
│
├── models/                     # ML models
│   └── tcc_detection_cnn_model.h5
│
├── satellite_input/            # Drop new .h5 files here
├── satellite_archive/          # Files organized by date
├── processing/                 # Temporary processing directory
├── detection_output/           # Detection results
├── logs/                       # Log files
│
├── frontend/                   # Next.js web frontend
│   ├── src/
│   │   ├── app/                # Next.js app router
│   │   │   ├── api/            # API routes
│   │   │   │   ├── detections/ # Detection data API
│   │   │   │   ├── files/      # File serving API
│   │   │   │   ├── process/    # Processing trigger API
│   │   │   │   └── status/     # Status monitoring API
│   │   │   └── page.tsx        # Main page
│   │   └── components/
│   │       └── TCCViewer.tsx   # Main viewer component
│   └── public/
│       └── demo_detections/    # Demo data for Vercel deployment
│
├── run.py                      # Main entry point
├── pyproject.toml              # Project configuration (uv)
└── README.md                   # This file
```

---

## 🚀 Quick Start

### 1. Installation

```bash
# Install uv if not already installed
pip install uv

# Sync dependencies from pyproject.toml
uv sync
```

### 2. Start the Frontend (Development)

```bash
cd frontend
npm install
npm run dev
```
Visit http://localhost:3000

### 3. Basic Backend Usage

```bash
# Show help
uv run python run.py --help

# Show current configuration
uv run python run.py config

# Run satellite file monitor (watches satellite_input/ folder)
uv run python run.py monitor

# Run detection processor (processes files in satellite_archive/)
uv run python run.py processor

# Test detection on a single file
uv run python run.py test path/to/satellite_file.h5

# Generate raw images for existing detections
uv run python -m pipeline.generate_raw
```

---

## 🖥️ Web Interface

The web interface provides:

### Main Viewer
- **Side-by-Side Display** - Raw satellite thermal image (left) + TCC detection overlay (right)
- **Slideshow Controls** - Play/pause, speed control, navigation buttons
- **Timeline Progress** - Visual progress bar showing position in detection sequence

### Features
- **Date & Time Filtering** - Filter detections by date and time range
- **TCC Count Display** - Shows number of TCCs detected in each image
- **Fullscreen Zoom** - Click any image to view in fullscreen
- **Multiple Views** - Raw Satellite, Detection Map, and Simple Detection views

### Show Details Panel
- **Raw Satellite** - Pure thermal infrared image
- **Detection Map** - TCC overlays with coastlines
- **Simple Detection** - TCC overlays without coastlines
- **Download Options** - JSON, CSV, and all image formats

---

## 📋 Workflow

### Step 1: Monitor Incoming Files
```bash
uv run python run.py monitor
```
- Place satellite `.h5` files in `satellite_input/`
- Monitor automatically moves them to `satellite_archive/` organized by date
- Checks for data continuity and gaps

### Step 2: Process Files
```bash
uv run python run.py processor
```
- Scans `satellite_archive/` for unprocessed files
- Runs TCC detection using CNN model (or traditional threshold)
- Generates outputs in `detection_output/`

### Step 3: View Results
- Results are saved in `detection_output/<DATE>/<FILENAME>/`
- Each detection generates:
  - `*_raw.png` - Raw satellite thermal image
  - `*_img.png` - Map visualization with coastlines and TCC overlays
  - `*_simple.png` - Simple visualization with TCC overlays (no coastlines)
  - `*_json.json` - Detection data in JSON format
  - `*.csv` - Detection data in CSV format

---

## 🌐 Deployment

### Local Development
- Full functionality with Python backend
- Real-time processing of new satellite files
- "Process All" button triggers detection pipeline

### Vercel (Production)
- Frontend-only deployment with demo data
- 45 pre-processed detections from June 15, 2024
- Demo data stored in `frontend/public/demo_detections/`
- ML model excluded to stay under 250MB serverless limit

### Vercel Configuration
```json
// vercel.json
{
  "buildCommand": "next build",
  "outputDirectory": ".next",
  "framework": "nextjs",
  "regions": ["bom1"],
  "env": {
    "VERCEL": "1"
  }
}
```

---

## ⚙️ Configuration

Edit `config/settings.py` to modify:

```python
# Data directories
SATELLITE_INPUT_DIR = "./satellite_input"
SATELLITE_ARCHIVE_DIR = "./satellite_archive"
DETECTION_OUTPUT_DIR = "./detection_output"

# ML configuration
USE_ML = True
ML_THRESHOLD = 0.5

# Detection parameters
IRBT_THRESHOLD = 220  # Kelvin
MIN_AREA_KM2 = 34800
```

---

## 🧪 Testing

```bash
# Run test on a single file
uv run python run.py test processing/3DIMG_12AUG2018_0100_L1C_ASIA_MER_V01R00.h5

# Or use the test script directly
uv run python -m tests.test_detection
```

---

## 📊 Output Format

### CSV Columns
| Column | Description |
|--------|-------------|
| id | TCC identifier |
| x, y | Scaled pixel coordinates |
| geo_px_x, geo_px_y | Geographic pixel coordinates |
| geo_lat, geo_lon | Latitude/Longitude |
| pixel_count | Number of pixels in TCC |
| mean_tb, min_tb, median_tb, stddev_tb | Temperature statistics (K) |
| max_radius_km, min_radius_km, mean_radius_km | Radius metrics (km) |
| max_cth_km, mean_cth_km | Cloud top height (km) |

---

## 🔧 Command Reference

### Monitor Commands
```bash
uv run python run.py monitor              # Run continuously
uv run python run.py monitor --once       # Single scan
uv run python run.py monitor --status     # Show status
```

### Processor Commands
```bash
uv run python run.py processor              # Run continuously
uv run python run.py processor --once       # Single scan
uv run python run.py processor --status     # Show status
uv run python run.py processor --no-ml      # Use traditional threshold
uv run python run.py processor --ml-threshold 0.3  # Custom threshold
uv run python run.py processor --clean-failed      # Reset failed files
```

---

## 📝 File Naming Convention

Expected satellite file format:
```
3DIMG_<DATE>_<TIME>_L1C_ASIA_MER_V01R00_B3.h5
```
Example: `3DIMG_15JUN2024_0030_L1C_ASIA_MER_V01R00_B3.h5`

Output file naming:
```
<DATE>_<TIME>_raw.png      # Raw thermal image
<DATE>_<TIME>_img.png      # Detection with coastlines
<DATE>_<TIME>_simple.png   # Detection without coastlines
<DATE>_<TIME>_json.json    # Detection data (JSON)
<DATE>_<TIME>.csv          # Detection data (CSV)
```
Example: `15JUN_0030_raw.png`, `15JUN_0030_img.png`

---

## 🛠️ Dependencies

### Python Backend
- numpy, scipy, pandas - Scientific computing
- opencv-python - Image processing
- h5py - HDF5 file handling
- cartopy, pyproj - Geospatial mapping
- matplotlib, Pillow - Visualization
- tensorflow - CNN model (optional, falls back to threshold)

### Frontend
- Next.js 16 - React framework
- Tailwind CSS - Styling
- Lucide React - Icons
- TypeScript - Type safety

---

## 🔍 Detection Algorithm

1. **Brightness Temperature Thresholding** - Identify cold cloud tops (< 220K)
2. **CNN Classification** - ML model validates TCC candidates
3. **Connected Component Analysis** - Group pixels into clusters
4. **Size Filtering** - Remove clusters smaller than 34,800 km²
5. **Independence Check** - Merge nearby clusters within 1200km
6. **Feature Extraction** - Calculate temperature, radius, cloud top height

---

## 📄 License

ISRO BAH 2025 Competition Project - Team CloudNatics