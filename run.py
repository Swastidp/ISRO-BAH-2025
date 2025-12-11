#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CloudNatics TCC Detection System - Main Entry Point

This is the unified entry point for running the TCC detection pipeline.
It provides access to both the satellite monitor and detection processor.

Usage:
    python run.py monitor              # Run satellite file monitor
    python run.py processor            # Run detection processor
    python run.py monitor --once       # Single monitor scan
    python run.py processor --once     # Single processor scan
    python run.py config               # Show configuration
    python run.py test <file>          # Test detection on a file
    python run.py --help               # Show help
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))


def print_banner():
    """Print the CloudNatics banner"""
    print("""
╔═══════════════════════════════════════════════════════════════╗
║           CloudNatics TCC Detection System                    ║
║     Tropical Cloud Cluster Detection using INSAT-3D Data      ║
╚═══════════════════════════════════════════════════════════════╝
    """)


def print_help():
    """Print help information"""
    print_banner()
    print("""
USAGE:
    python run.py <command> [options]

COMMANDS:
    monitor             Run satellite file monitor (continuous)
    monitor --once      Run single monitor scan
    monitor --status    Show monitor status
    
    processor           Run detection processor (continuous)
    processor --once    Run single processor scan
    processor --status  Show processor status
    processor --no-ml   Run without ML model
    
    config              Show current configuration
    
    test <file>         Test detection on a single file
    
    --help, -h          Show this help message

WORKFLOW:
    1. Place satellite .h5 files in satellite_input/
    2. Run: python run.py monitor
       (This organizes files into satellite_archive/ by date)
    3. Run: python run.py processor
       (This processes files and outputs to detection_output/)

CONFIGURATION:
    Edit config/settings.py to modify paths and parameters

EXAMPLES:
    python run.py monitor                    # Start monitoring for new files
    python run.py processor                  # Start processing archived files
    python run.py processor --once           # Process once and exit
    python run.py test satellite_archive/15JUN2024/file.h5
    """)


def run_monitor(args):
    """Run the satellite file monitor"""
    from pipeline.monitor import main as monitor_main
    sys.argv = ['monitor'] + args
    monitor_main()


def run_processor(args):
    """Run the detection processor"""
    from pipeline.processor import main as processor_main
    sys.argv = ['processor'] + args
    processor_main()


def show_config():
    """Show current configuration"""
    from config.settings import print_config
    print_banner()
    print_config()


def run_test(file_path):
    """Run test detection on a file"""
    from tests.test_detection import test_single_file
    print_banner()
    test_single_file(file_path)


def main():
    if len(sys.argv) < 2:
        print_help()
        return
    
    command = sys.argv[1].lower()
    remaining_args = sys.argv[2:]
    
    if command in ['--help', '-h', 'help']:
        print_help()
    elif command == 'monitor':
        run_monitor(remaining_args)
    elif command == 'processor':
        run_processor(remaining_args)
    elif command == 'config':
        show_config()
    elif command == 'test':
        if remaining_args:
            run_test(remaining_args[0])
        else:
            print("Error: Please provide a file path for testing")
            print("Usage: python run.py test <file_path>")
    else:
        print(f"Unknown command: {command}")
        print("Use 'python run.py --help' to see available commands")


if __name__ == "__main__":
    main()
