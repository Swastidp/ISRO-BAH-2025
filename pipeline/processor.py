#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TCC Detection Processor - Automated Detection Pipeline

Processes archived satellite files through the TCC detection algorithm
and generates output visualizations and data files.

Usage:
    python -m pipeline.processor                    # Run continuously
    python -m pipeline.processor --once             # Run single scan
    python -m pipeline.processor --status           # Show status
    python -m pipeline.processor --no-ml            # Run without ML
    python -m pipeline.processor --ml-threshold 0.3 # Custom threshold
    python -m pipeline.processor --clean-failed     # Reset failed files
    
Stop with Ctrl+C
"""

import os
import time
import shutil
import signal
import sys
import io
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path

# Fix for Windows encoding issues
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# Add project root to path for imports
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from config.settings import (
    SATELLITE_ARCHIVE_DIR,
    PROCESSING_DIR,
    DETECTION_OUTPUT_DIR,
    LOG_DIR,
    USE_ML,
    ML_THRESHOLD,
    PROCESSOR_CHECK_INTERVAL
)
from core.detection import run_detection


class TCCDetectionProcessor:
    def __init__(self, archive_dir=None, processing_dir=None,
                 output_dir=None, log_dir=None, 
                 use_ml=None, ml_threshold=None):
        # Use config values as defaults
        self.archive_dir = Path(archive_dir) if archive_dir else SATELLITE_ARCHIVE_DIR
        self.processing_dir = Path(processing_dir) if processing_dir else PROCESSING_DIR
        self.output_dir = Path(output_dir) if output_dir else DETECTION_OUTPUT_DIR
        self.log_dir = Path(log_dir) if log_dir else LOG_DIR
        
        # ML configuration
        self.use_ml = use_ml if use_ml is not None else USE_ML
        self.ml_threshold = ml_threshold if ml_threshold is not None else ML_THRESHOLD
        
        # Create directories
        self.processing_dir.mkdir(exist_ok=True)
        self.output_dir.mkdir(exist_ok=True)
        self.log_dir.mkdir(exist_ok=True)
        
        # Status tracking
        self.status_file = self.log_dir / "detection_status.csv"
        self.log_file_path = self.log_dir / "detection_processor.log"
        self.running = True
        
        # Initialize status DataFrame
        self._initialize_status_tracking()
        
        # Setup signal handler for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        
        ml_status = f"ML {'enabled' if self.use_ml else 'disabled'}"
        if self.use_ml:
            ml_status += f" (threshold: {self.ml_threshold})"
        
        self.log(f"=== TCC Detection Processor Started ({ml_status}) ===")

    def _signal_handler(self, signum, frame):
        self.log("Stopping processor...", "INFO")
        self.running = False

    def log(self, message, level="INFO"):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_message = f"[{timestamp}] {level}: {message}"
        try:
            # Handle encoding issues on Windows
            print(log_message.encode('utf-8', errors='replace').decode('utf-8', errors='replace'))
        except:
            print(log_message.encode('ascii', errors='replace').decode('ascii', errors='replace'))
        try:
            with open(self.log_file_path, "a", encoding='utf-8') as f:
                f.write(log_message + "\n")
        except Exception as e:
            print(f"Failed to write to log file: {e}")

    def _initialize_status_tracking(self):
        """Initialize or load the status tracking CSV with updated columns"""
        self.status_columns = [
            'filename', 'file_path', 'date_folder', 'file_datetime',
            'detection_status', 'processing_start', 'processing_end',
            'processing_duration', 'tcc_count', 'output_directory', 
            'output_files', 'ml_used', 'ml_threshold', 'error_message'
        ]
        
        if self.status_file.exists():
            try:
                self.status_df = pd.read_csv(self.status_file)
                self.log(f"Loaded existing status file with {len(self.status_df)} records")
                
                # Add new columns if they don't exist
                for col in ['ml_used', 'ml_threshold', 'output_directory']:
                    if col not in self.status_df.columns:
                        self.status_df[col] = None
                        
                # Reset any files that were marked as 'processing' (they failed)
                processing_mask = self.status_df['detection_status'] == 'processing'
                if processing_mask.any():
                    self.status_df.loc[processing_mask, 'detection_status'] = 'failed'
                    self.status_df.loc[processing_mask, 'error_message'] = 'Interrupted by restart'
                    self._save_status()
                        
            except Exception as e:
                self.log(f"Error loading status file: {e}", "ERROR")
                self._create_new_status_file()
        else:
            self._create_new_status_file()

    def _create_new_status_file(self):
        """Create a new status tracking file"""
        self.status_df = pd.DataFrame(columns=self.status_columns)
        self._save_status()
        self.log("Created new status tracking file")

    def _save_status(self):
        """Save status DataFrame to CSV"""
        try:
            self.status_df.to_csv(self.status_file, index=False)
        except Exception as e:
            self.log(f"Error saving status file: {e}", "ERROR")

    def _update_file_status(self, filename, status, **kwargs):
        """Update the status of a file in the tracking DataFrame"""
        mask = self.status_df['filename'] == filename
        
        if mask.any():
            for key, value in kwargs.items():
                if key in self.status_columns:
                    self.status_df.loc[mask, key] = value
            self.status_df.loc[mask, 'detection_status'] = status
        else:
            new_record = {'filename': filename, 'detection_status': status}
            new_record.update(kwargs)
            
            for col in self.status_columns:
                if col not in new_record:
                    new_record[col] = None
            
            new_row = pd.DataFrame([new_record])
            self.status_df = pd.concat([self.status_df, new_row], ignore_index=True)
        
        self._save_status()

    def scan_archive_files(self):
        """Scan archive directory for all satellite files"""
        all_files = []
        
        if not self.archive_dir.exists():
            self.log(f"Archive directory does not exist: {self.archive_dir}", "ERROR")
            return all_files
        
        for date_folder in self.archive_dir.iterdir():
            if date_folder.is_dir():
                h5_files = list(date_folder.glob("*.h5"))
                for file_path in h5_files:
                    all_files.append({
                        'file_path': file_path,
                        'filename': file_path.name,
                        'date_folder': date_folder.name
                    })
        
        return all_files

    def get_files_to_process(self):
        """Get list of files that need processing"""
        all_files = self.scan_archive_files()
        files_to_process = []
        
        for file_info in all_files:
            filename = file_info['filename']
            mask = (self.status_df['filename'] == filename) & \
                   (self.status_df['detection_status'] == 'completed')
            
            if not mask.any():
                files_to_process.append(file_info)
        
        return files_to_process

    def copy_to_processing(self, source_path, filename):
        """Copy file to processing directory"""
        try:
            dest_path = self.processing_dir / filename
            if dest_path.exists():
                dest_path.unlink()
            
            shutil.copy2(source_path, dest_path)
            self.log(f"📋 Copied {filename} to processing folder")
            return dest_path
        except Exception as e:
            self.log(f"❌ Failed to copy {filename}: {e}", "ERROR")
            return None

    def cleanup_processing(self, filename):
        """Remove file from processing directory after completion"""
        try:
            file_path = self.processing_dir / filename
            if file_path.exists():
                file_path.unlink()
                self.log(f"🗑️ Cleaned up {filename} from processing folder")
        except Exception as e:
            self.log(f"Warning: Could not cleanup {filename}: {e}", "WARNING")

    def process_file(self, file_info):
        """Process a single file through TCC detection pipeline with ML support"""
        filename = file_info['filename']
        source_path = file_info['file_path']
        date_folder = file_info['date_folder']
        
        start_time = datetime.now()
        self.log(f"🔄 Starting processing: {filename}")
        
        self._update_file_status(
            filename,
            'processing',
            file_path=str(source_path),
            date_folder=date_folder,
            processing_start=start_time.isoformat(),
            ml_used=self.use_ml,
            ml_threshold=self.ml_threshold if self.use_ml else None
        )
        
        try:
            # Step 1: Copy to processing folder
            processing_path = self.copy_to_processing(source_path, filename)
            if not processing_path:
                raise Exception("Failed to copy file to processing folder")
            
            # Step 2: Call detection function with ML parameters
            ml_status = f"🤖 ML-enabled (threshold: {self.ml_threshold})" if self.use_ml else "📊 Traditional"
            self.log(f"🔍 Running TCC detection on {filename} - {ml_status}")
            
            result = run_detection(
                str(processing_path), 
                str(self.output_dir),
                use_ml=self.use_ml, 
                ml_threshold=self.ml_threshold
            )
            
            if not result or not result.get('success', False):
                error_msg = result.get('error', 'Detection function returned failure') if result else 'Detection function returned None'
                raise Exception(error_msg)
            
            # Step 3: Cleanup processing file
            self.cleanup_processing(filename)
            
            # Step 4: Update status to completed
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            # Get the actual output directory from the result
            actual_output_dir = result.get('output_directory', 'Unknown')
            
            # Format output files info from result
            output_files_info = result.get('output_files', {})
            if isinstance(output_files_info, dict):
                files_list = []
                for file_type, file_name in output_files_info.items():
                    files_list.append(f"{file_type}: {file_name}")
                output_files_str = "; ".join(files_list)
            else:
                output_files_str = str(output_files_info)
            
            self._update_file_status(
                filename,
                'completed',
                processing_end=end_time.isoformat(),
                processing_duration=f"{duration:.2f}s",
                tcc_count=result.get('tcc_count', 0),
                output_directory=actual_output_dir,
                output_files=output_files_str,
                error_message=None
            )
            
            detection_method = "ML" if self.use_ml else "Traditional"
            self.log(f"✅ Successfully processed {filename} using {detection_method} - Found {result.get('tcc_count', 0)} TCCs in {duration:.2f}s")
            self.log(f"📁 Output directory: {actual_output_dir}")
            
            return True
            
        except Exception as e:
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            self._update_file_status(
                filename,
                'failed',
                processing_end=end_time.isoformat(),
                processing_duration=f"{duration:.2f}s",
                error_message=str(e)
            )
            
            self.log(f"❌ Failed to process {filename}: {e}", "ERROR")
            self.cleanup_processing(filename)
            return False

    def scan_and_process(self):
        """Scan for unprocessed files and process them"""
        try:
            files_to_process = self.get_files_to_process()
            
            if not files_to_process:
                self.log("📭 No new files to process")
                return
            
            self.log(f"🔍 Found {len(files_to_process)} files to process")
            
            for file_info in files_to_process:
                if not self.running:
                    break
                
                self.process_file(file_info)
                
        except Exception as e:
            self.log(f"❌ Error during scan and process: {e}", "ERROR")

    def run_continuous(self, check_interval=None):
        """Run continuous processing"""
        check_interval = check_interval or PROCESSOR_CHECK_INTERVAL
        
        ml_status = f"ML {'enabled' if self.use_ml else 'disabled'}"
        if self.use_ml:
            ml_status += f" (threshold: {self.ml_threshold})"
            
        self.log(f"🚀 Starting continuous TCC detection processing ({ml_status})")
        self.log(f"📂 Archive directory: {self.archive_dir.absolute()}")
        self.log(f"📁 Processing directory: {self.processing_dir.absolute()}")
        self.log(f"📄 Output directory: {self.output_dir.absolute()}")
        self.log(f"📊 Status file: {self.status_file.absolute()}")
        self.log(f"⏱️ Check interval: {check_interval}s")
        self.log("Press Ctrl+C to stop processing")
        
        try:
            while self.running:
                self.scan_and_process()
                
                if self.running:
                    self.log(f"💤 Waiting {check_interval}s before next scan...")
                    time.sleep(check_interval)
                    
        except KeyboardInterrupt:
            pass
        finally:
            self.log("🛑 Detection processing stopped")

    def run_once(self):
        """Run single scan and process"""
        self.log("🔍 Running single detection scan...")
        self.scan_and_process()
        self.log("✅ Single detection scan completed")

    def show_status(self):
        """Show current processing status and statistics"""
        self.log("=== DETECTION PROCESSOR STATUS ===")
        self.log(f"Archive directory: {self.archive_dir.absolute()}")
        self.log(f"Output directory: {self.output_dir.absolute()}")
        self.log(f"ML enabled: {self.use_ml}")
        if self.use_ml:
            self.log(f"ML threshold: {self.ml_threshold}")
        
        if not self.status_df.empty:
            total_files = len(self.status_df)
            completed = len(self.status_df[self.status_df['detection_status'] == 'completed'])
            failed = len(self.status_df[self.status_df['detection_status'] == 'failed'])
            processing = len(self.status_df[self.status_df['detection_status'] == 'processing'])
            
            self.log(f"Total files tracked: {total_files}")
            self.log(f"Completed: {completed}")
            self.log(f"Failed: {failed}")
            self.log(f"Currently processing: {processing}")
            
            if completed > 0:
                completed_df = self.status_df[self.status_df['detection_status'] == 'completed']
                total_tccs = completed_df['tcc_count'].sum()
                self.log(f"Total TCCs detected: {total_tccs}")
                
                # Show ML vs traditional breakdown if available
                if 'ml_used' in completed_df.columns:
                    ml_files = len(completed_df[completed_df['ml_used'] == True])
                    traditional_files = len(completed_df[completed_df['ml_used'] == False])
                    if ml_files > 0:
                        self.log(f"Files processed with ML: {ml_files}")
                    if traditional_files > 0:
                        self.log(f"Files processed traditionally: {traditional_files}")
        else:
            self.log("No files processed yet")
        
        self.log("=====================================")

    def clean_failed_files(self):
        """Reset failed files to allow reprocessing"""
        if not self.status_df.empty:
            failed_mask = self.status_df['detection_status'] == 'failed'
            failed_count = failed_mask.sum()
            
            if failed_count > 0:
                self.status_df = self.status_df[~failed_mask]
                self._save_status()
                self.log(f"🧹 Cleaned {failed_count} failed file records - they will be reprocessed")
            else:
                self.log("No failed files to clean")


def print_usage():
    """Print usage information"""
    print("""
TCC Detection Processor - Automated Detection Pipeline with ML Support

USAGE:
    python -m pipeline.processor                    # Run continuously
    python -m pipeline.processor --once             # Run single scan
    python -m pipeline.processor --status           # Show processing status
    python -m pipeline.processor --no-ml            # Run without ML
    python -m pipeline.processor --ml-threshold 0.3 # Run with custom ML threshold
    python -m pipeline.processor --clean-failed     # Clean failed files for reprocessing
    python -m pipeline.processor --help             # Show help

CONFIGURATION:
    Edit config/settings.py to modify default settings

STOP:
    Press Ctrl+C to stop the processor gracefully

OUTPUT STRUCTURE:
    detection_output/
    ├── 02JUN2024/
    │   └── 3DIMG_02JUN2024_0030_L1C_ASIA_MER_V01R00_B3/
    │       ├── 02JUN_0030_img.png      # Map visualization
    │       ├── 02JUN_0030_simple.png   # Simple visualization
    │       ├── 02JUN_0030_json.json    # JSON data
    │       └── 02JUN_0030.csv          # CSV data
    """)


def main():
    # Default values from config
    use_ml = USE_ML
    ml_threshold = ML_THRESHOLD
    
    # Parse command line arguments
    if len(sys.argv) > 1:
        for i, arg in enumerate(sys.argv[1:], 1):
            if arg.lower() in ['--help', '-h']:
                print_usage()
                return
            elif arg.lower() == '--status':
                processor = TCCDetectionProcessor(use_ml=use_ml, ml_threshold=ml_threshold)
                processor.show_status()
                return
            elif arg.lower() == '--once':
                processor = TCCDetectionProcessor(use_ml=use_ml, ml_threshold=ml_threshold)
                processor.run_once()
                return
            elif arg.lower() == '--no-ml':
                use_ml = False
            elif arg.lower() == '--ml-threshold':
                try:
                    ml_threshold = float(sys.argv[i + 1])
                    if not (0.0 <= ml_threshold <= 1.0):
                        raise ValueError("ML threshold must be between 0.0 and 1.0")
                except (IndexError, ValueError) as e:
                    print(f"Error: {e}")
                    print("Usage: --ml-threshold <float between 0.0 and 1.0>")
                    return
            elif arg.lower() == '--clean-failed':
                processor = TCCDetectionProcessor(use_ml=use_ml, ml_threshold=ml_threshold)
                processor.clean_failed_files()
                return
            elif not arg.startswith('--') and not arg.replace('.', '').isdigit():
                print(f"Unknown argument: {arg}")
                print_usage()
                return
    
    # Run continuous processing (default)
    try:
        processor = TCCDetectionProcessor(use_ml=use_ml, ml_threshold=ml_threshold)
        processor.run_continuous()
    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
