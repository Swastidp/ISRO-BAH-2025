import { NextResponse } from 'next/server';
import { spawn } from 'child_process';
import path from 'path';

// Run Python scripts to process satellite files
const PROJECT_ROOT = path.join(process.cwd(), '..');
const PYTHON_CMD = process.env.PYTHON_EXECUTABLE || 'python';

// Prevent overlapping runs when Next.js hot reloads or the user double-clicks "Process All"
let isProcessing = false;

export async function POST() {
  if (isProcessing) {
    return NextResponse.json(
      { success: false, error: 'Processing already in progress. Please wait a few moments.' },
      { status: 429 }
    );
  }

  isProcessing = true;

  try {
    // First run satellite_monitor.py to organize files
    const monitorResult = await runPythonScript('satellite_monitor.py', ['--once']);
    
    // Then run detection_processor.py to process files (this now also generates raw images)
    const processorResult = await runPythonScript('detection_processor.py', ['--once']);
    
    // Generate raw images for any existing detections that don't have raw images
    const rawResult = await runPythonModule('pipeline.generate_raw', []);

    return NextResponse.json({
      success: true,
      message: 'Processing completed',
      details: {
        monitor: monitorResult,
        processor: processorResult,
        rawImages: rawResult,
      },
    });
  } catch (error) {
    console.error('Processing error:', error);
    return NextResponse.json(
      { 
        success: false, 
        error: error instanceof Error ? error.message : 'Processing failed' 
      },
      { status: 500 }
    );
  } finally {
    isProcessing = false;
  }
}

function spawnPromise(cmd: string, args: string[], cwd: string): Promise<string> {
  return new Promise((resolve, reject) => {
    const child = spawn(cmd, args, { cwd, shell: true });

    let stdout = '';
    let stderr = '';

    child.stdout.on('data', (data) => {
      stdout += data.toString();
    });

    child.stderr.on('data', (data) => {
      stderr += data.toString();
    });

    child.on('close', (code) => {
      if (code === 0) {
        resolve(stdout.trim() || 'Completed successfully');
      } else {
        reject(new Error(stderr.trim() || stdout.trim() || `Exited with code ${code}`));
      }
    });

    child.on('error', (err) => {
      reject(err);
    });

    // Timeout after 5 minutes
    setTimeout(() => {
      child.kill();
      reject(new Error('Process timed out'));
    }, 300000);
  });
}

async function runPythonScript(scriptName: string, args: string[] = []): Promise<string> {
  const scriptPath = path.join(PROJECT_ROOT, scriptName);

  // Prefer uv (keeps deps in sync), but fall back to PYTHON_CMD if uv is unavailable
  const uvArgs = ['run', 'python', scriptPath, ...args];
  try {
    return await spawnPromise('uv', uvArgs, PROJECT_ROOT);
  } catch (err: any) {
    if (err?.message?.includes('ENOENT')) {
      // uv not found; fall back to configured python
      return spawnPromise(PYTHON_CMD, [scriptPath, ...args], PROJECT_ROOT);
    }
    throw err;
  }
}

async function runPythonModule(moduleName: string, args: string[] = []): Promise<string> {
  // Run Python module using -m flag
  const uvArgs = ['run', 'python', '-m', moduleName, ...args];
  try {
    return await spawnPromise('uv', uvArgs, PROJECT_ROOT);
  } catch (err: any) {
    if (err?.message?.includes('ENOENT')) {
      // uv not found; fall back to configured python
      return spawnPromise(PYTHON_CMD, ['-m', moduleName, ...args], PROJECT_ROOT);
    }
    throw err;
  }
}
