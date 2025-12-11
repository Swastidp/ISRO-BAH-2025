#!/usr/bin/env python3
"""
Satellite File Monitor - Automated Pipeline

Monitors input folder for new satellite files, organizes them by date,
and detects missing data in the sequence.

Usage:
    python -m pipeline.monitor          # Run continuously
    python -m pipeline.monitor --once   # Run single scan
    
Stop with Ctrl+C
"""

import os
import time
import shutil
import re
import signal
import sys
from datetime import datetime, timedelta
from pathlib import Path

# Add project root to path for imports
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from config.settings import (
    SATELLITE_INPUT_DIR, 
    SATELLITE_ARCHIVE_DIR, 
    LOG_DIR,
    EXPECTED_DATA_INTERVAL_HOURS,
    MONITOR_CHECK_INTERVAL,
    SATELLITE_FILENAME_PATTERN,
    DATETIME_FORMAT
)


class SatelliteFileMonitor:
    def __init__(self, input_dir=None, archive_dir=None, 
                 log_dir=None, expected_interval_hours=None):
        # Use config values as defaults
        self.input_dir = Path(input_dir) if input_dir else SATELLITE_INPUT_DIR
        self.archive_dir = Path(archive_dir) if archive_dir else SATELLITE_ARCHIVE_DIR
        self.log_dir = Path(log_dir) if log_dir else LOG_DIR
        self.expected_interval_hours = expected_interval_hours or EXPECTED_DATA_INTERVAL_HOURS
        
        # Create directories
        self.input_dir.mkdir(exist_ok=True)
        self.archive_dir.mkdir(exist_ok=True)
        self.log_dir.mkdir(exist_ok=True)
        
        self.processed_files = set()
        self.log_file_path = self.log_dir / "file_monitor.log"
        self.last_processed_datetime = None
        self.running = True
        
        # Regex pattern for satellite file naming: 3DIMG_02JUN2024_0030_...
        self.filename_pattern = re.compile(SATELLITE_FILENAME_PATTERN)
        self.datetime_format = DATETIME_FORMAT
        
        # Setup signal handler for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        
        self.log("=== Satellite File Monitor Started ===")

    def _signal_handler(self, signum, frame):
        """Handle Ctrl+C gracefully"""
        self.log("Shutdown signal received. Stopping monitor...", "INFO")
        self.running = False

    def log(self, message, level="INFO"):
        """Log message to both console and file"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_message = f"[{timestamp}] {level}: {message}"
        
        print(log_message)
        
        try:
            with open(self.log_file_path, "a", encoding='utf-8') as f:
                f.write(log_message + "\n")
        except Exception as e:
            print(f"Failed to write to log file: {e}")

    def parse_datetime_from_filename(self, filename):
        """Extract datetime from satellite filename"""
        match = self.filename_pattern.search(filename)
        if match:
            date_part = match.group(1)  # 02JUN2024
            time_part = match.group(2)  # 0030
            
            datetime_str = f"{date_part}_{time_part}"
            try:
                return datetime.strptime(datetime_str, self.datetime_format)
            except ValueError as e:
                self.log(f"Failed to parse datetime from {filename}: {e}", "ERROR")
                return None
        
        self.log(f"Filename pattern not recognized: {filename}", "WARNING")
        return None

    def check_data_continuity(self, current_dt):
        """Check for missing data based on expected intervals"""
        if self.last_processed_datetime is None:
            self.last_processed_datetime = current_dt
            self.log(f"First file processed at: {current_dt}")
            return
        
        time_diff = current_dt - self.last_processed_datetime
        hours_diff = time_diff.total_seconds() / 3600
        
        # Allow 1-hour tolerance for timing variations
        if abs(hours_diff - self.expected_interval_hours) > 1:
            if hours_diff > self.expected_interval_hours + 1:
                expected_next = self.last_processed_datetime + timedelta(hours=self.expected_interval_hours)
                self.log(
                    f"⚠️ DATA GAP DETECTED: Expected data at {expected_next}, but got {current_dt}. "
                    f"Gap: {hours_diff:.1f} hours (expected: {self.expected_interval_hours}h)",
                    "ERROR"
                )
            elif hours_diff < self.expected_interval_hours - 1:
                self.log(
                    f"⚠️ EARLY DATA: Data received {hours_diff:.1f} hours after previous "
                    f"(expected: {self.expected_interval_hours}h)",
                    "WARNING"
                )
        else:
            self.log(f"✅ Data continuity OK: {hours_diff:.1f}h interval")
        
        self.last_processed_datetime = current_dt

    def move_to_archive(self, file_path, file_datetime):
        """Move file to date-organized archive folder"""
        try:
            # Create date folder (e.g., 02JUN2024)
            date_folder = file_datetime.strftime("%d%b%Y").upper()
            dest_dir = self.archive_dir / date_folder
            dest_dir.mkdir(exist_ok=True)
            
            # Move file
            dest_path = dest_dir / file_path.name
            if dest_path.exists():
                self.log(f"File already exists in archive: {dest_path.name}", "WARNING")
                return dest_path
            
            shutil.move(str(file_path), str(dest_path))
            
            self.log(f"📁 Moved: {file_path.name} → {date_folder}/")
            return dest_path
            
        except Exception as e:
            self.log(f"❌ Failed to move {file_path.name}: {e}", "ERROR")
            return None

    def scan_and_process(self):
        """Scan input directory and process new files"""
        try:
            if not self.input_dir.exists():
                self.log(f"Input directory does not exist: {self.input_dir}", "ERROR")
                return
            
            # Get all .h5 files in input directory
            files = [f for f in self.input_dir.glob("*.h5") if f.is_file()]
            
            if not files:
                return  # No files to process
            
            # Parse datetime and sort chronologically
            file_datetime_pairs = []
            for file_path in files:
                if str(file_path) in self.processed_files:
                    continue  # Already processed
                
                file_dt = self.parse_datetime_from_filename(file_path.name)
                if file_dt:
                    file_datetime_pairs.append((file_path, file_dt))
            
            if not file_datetime_pairs:
                return
            
            # Sort by datetime (chronological order)
            file_datetime_pairs.sort(key=lambda x: x[1])
            
            self.log(f"🔍 Found {len(file_datetime_pairs)} new files to process")
            
            # Process files serially
            for file_path, file_dt in file_datetime_pairs:
                if not self.running:
                    break
                    
                self.log(f"🔄 Processing: {file_path.name} (DateTime: {file_dt})")
                
                # Check for data continuity
                self.check_data_continuity(file_dt)
                
                # Move to archive
                if self.move_to_archive(file_path, file_dt):
                    self.processed_files.add(str(file_path))
                    self.log(f"✅ Successfully processed: {file_path.name}")
                
        except Exception as e:
            self.log(f"❌ Error during scan and process: {e}", "ERROR")

    def run_continuous(self, check_interval=None):
        """Run continuous monitoring (check every check_interval seconds)"""
        check_interval = check_interval or MONITOR_CHECK_INTERVAL
        
        self.log(f"🚀 Starting continuous monitoring (check every {check_interval}s)")
        self.log(f"📂 Input directory: {self.input_dir.absolute()}")
        self.log(f"📁 Archive directory: {self.archive_dir.absolute()}")
        self.log(f"📄 Log file: {self.log_file_path.absolute()}")
        self.log(f"⏱️ Expected interval: {self.expected_interval_hours} hours")
        self.log("Press Ctrl+C to stop monitoring")
        
        try:
            while self.running:
                self.scan_and_process()
                if self.running:  # Check again in case stopped during processing
                    time.sleep(check_interval)
        except KeyboardInterrupt:
            pass  # Handled by signal handler
        finally:
            self.log("🛑 Monitoring stopped")

    def run_once(self):
        """Run single scan and process"""
        self.log("🔍 Running single scan...")
        self.scan_and_process()
        self.log("✅ Single scan completed")

    def show_status(self):
        """Show current status and statistics"""
        self.log("=== MONITOR STATUS ===")
        self.log(f"Input directory: {self.input_dir.absolute()}")
        self.log(f"Archive directory: {self.archive_dir.absolute()}")
        self.log(f"Processed files: {len(self.processed_files)}")
        self.log(f"Last processed: {self.last_processed_datetime or 'None'}")
        
        # Show directory contents
        if self.input_dir.exists():
            input_files = list(self.input_dir.glob("*.h5"))
            self.log(f"Files in input: {len(input_files)}")
        
        if self.archive_dir.exists():
            archive_dirs = [d for d in self.archive_dir.iterdir() if d.is_dir()]
            self.log(f"Archive folders: {len(archive_dirs)}")
            for dir_path in sorted(archive_dirs):
                file_count = len(list(dir_path.glob("*.h5")))
                self.log(f"  {dir_path.name}: {file_count} files")
        
        self.log("=====================")


def print_usage():
    """Print usage information"""
    print("""
Satellite File Monitor - Automated Pipeline

USAGE:
    python -m pipeline.monitor                # Run continuously
    python -m pipeline.monitor --once         # Run single scan
    python -m pipeline.monitor --status       # Show status
    python -m pipeline.monitor --help         # Show help

CONFIGURATION:
    Edit config/settings.py to modify:
    - Input/output directories
    - Expected data interval
    - Check interval

STOP:
    Press Ctrl+C to stop the monitor gracefully

FILE FORMAT:
    Expects files named like: 3DIMG_02JUN2024_0030_L1C_ASIA_MER_V01R00_B3.h5
    """)


def main():
    # Parse command line arguments
    if len(sys.argv) > 1:
        arg = sys.argv[1].lower()
        if arg in ['--help', '-h']:
            print_usage()
            return
        elif arg == '--status':
            monitor = SatelliteFileMonitor()
            monitor.show_status()
            return
        elif arg == '--once':
            monitor = SatelliteFileMonitor()
            monitor.run_once()
            return
        else:
            print(f"Unknown argument: {arg}")
            print_usage()
            return
    
    # Run continuous monitoring (default)
    try:
        monitor = SatelliteFileMonitor()
        monitor.run_continuous()
    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
