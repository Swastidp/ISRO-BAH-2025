import { NextRequest, NextResponse } from 'next/server';
import fs from 'fs';
import path from 'path';

// Check if running on Vercel (production) or locally
const IS_VERCEL = process.env.VERCEL === '1';

// Detection output directories
// In production (Vercel): Use demo data in public folder
// In development: Use actual detection output from parent folder
const DEMO_DETECTION_DIR = path.join(process.cwd(), 'public', 'demo_detections');
const DETECTION_OUTPUT_DIR = path.join(process.cwd(), '..', 'detection_output');
const TEST_OUTPUT_DIR = path.join(process.cwd(), '..', 'test_output');

// For standalone mode, also check .next/standalone/public
const STANDALONE_DEMO_DIR = path.join(process.cwd(), '.next', 'standalone', 'public', 'demo_detections');

interface DetectionInfo {
  filename: string;
  date: string;
  time: string;
  datetime: string;
  tccCount: number;
  folder: string;
  outputFolder: string;
  files: {
    mapImage?: string;
    simpleImage?: string;
    rawImage?: string;
    json?: string;
    csv?: string;
  };
}

function parseFilename(filename: string): { date: string; time: string } | null {
  // Pattern: 3DIMG_12AUG2018_0100_L1C_ASIA_MER_V01R00
  const match = filename.match(/3DIMG_(\d{2})([A-Z]{3})(\d{4})_(\d{4})/);
  if (match) {
    const [, day, month, year, time] = match;
    return {
      date: `${day}${month}${year}`,
      time: time,
    };
  }
  return null;
}

function getOutputDir(): string {
  // On Vercel, always use demo data from public folder
  if (IS_VERCEL) {
    // Try multiple possible paths for Vercel/standalone deployment
    const possiblePaths = [
      DEMO_DETECTION_DIR,
      STANDALONE_DEMO_DIR,
      path.join(process.cwd(), 'demo_detections'),
    ];
    
    for (const p of possiblePaths) {
      if (fs.existsSync(p)) {
        console.log(`[Vercel] Found demo detections at: ${p}`);
        return p;
      }
    }
    console.log(`[Vercel] No demo detections found. Tried: ${possiblePaths.join(', ')}`);
    console.log(`[Vercel] Current working directory: ${process.cwd()}`);
    return DEMO_DETECTION_DIR;
  }
  
  // In development, check for actual detection output first
  if (fs.existsSync(DETECTION_OUTPUT_DIR)) {
    const contents = fs.readdirSync(DETECTION_OUTPUT_DIR).filter(f => !f.startsWith('.'));
    if (contents.length > 0) {
      return DETECTION_OUTPUT_DIR;
    }
  }
  
  // Fall back to test_output
  if (fs.existsSync(TEST_OUTPUT_DIR)) {
    return TEST_OUTPUT_DIR;
  }
  
  // Last resort: demo detections
  if (fs.existsSync(DEMO_DETECTION_DIR)) {
    return DEMO_DETECTION_DIR;
  }
  
  return DETECTION_OUTPUT_DIR;
}

function scanDetections(): DetectionInfo[] {
  const outputDir = getOutputDir();
  const detections: DetectionInfo[] = [];

  if (!fs.existsSync(outputDir)) {
    return detections;
  }

  // Scan date folders (e.g., 12AUG2018)
  const dateFolders = fs.readdirSync(outputDir).filter(f => {
    const fullPath = path.join(outputDir, f);
    return fs.statSync(fullPath).isDirectory() && !f.startsWith('.');
  });

  for (const dateFolder of dateFolders) {
    const datePath = path.join(outputDir, dateFolder);
    
    // Scan detection folders within date folder
    const detectionFolders = fs.readdirSync(datePath).filter(f => {
      const fullPath = path.join(datePath, f);
      return fs.statSync(fullPath).isDirectory() && f.startsWith('3DIMG_');
    });

    for (const detectionFolder of detectionFolders) {
      const detectionPath = path.join(datePath, detectionFolder);
      const parsed = parseFilename(detectionFolder);
      
      if (!parsed) continue;

      // Find output files
      const files = fs.readdirSync(detectionPath);
      
      // Skip empty folders or folders without actual detection output
      if (files.length === 0) continue;
      
      const detection: DetectionInfo = {
        filename: detectionFolder,
        date: parsed.date,
        time: parsed.time,
        datetime: `${parsed.date}_${parsed.time}`,
        tccCount: 0,
        folder: dateFolder,
        outputFolder: path.basename(outputDir),
        files: {},
      };

      for (const file of files) {
        if (file.endsWith('_img.png')) {
          detection.files.mapImage = file;
        } else if (file.endsWith('_simple.png')) {
          detection.files.simpleImage = file;
        } else if (file.endsWith('_raw.png')) {
          detection.files.rawImage = file;
        } else if (file.endsWith('_json.json')) {
          detection.files.json = file;
          // Read JSON to get TCC count - JSON is stored as array directly
          try {
            const jsonPath = path.join(detectionPath, file);
            const jsonData = JSON.parse(fs.readFileSync(jsonPath, 'utf-8'));
            // Handle both formats: array directly or {tccs: [...]}
            detection.tccCount = Array.isArray(jsonData) ? jsonData.length : (jsonData.tccs?.length || 0);
          } catch {
            // Ignore JSON parse errors
          }
        } else if (file.endsWith('.csv')) {
          detection.files.csv = file;
        }
      }

      // Only include detections that have at least a map image (actual processed output)
      if (detection.files.mapImage) {
        detections.push(detection);
      }
    }
  }

  // Sort by datetime descending (newest first)
  detections.sort((a, b) => b.datetime.localeCompare(a.datetime));

  return detections;
}

export async function GET(request: NextRequest) {
  try {
    const { searchParams } = new URL(request.url);
    const date = searchParams.get('date');
    const startTime = searchParams.get('startTime');
    const endTime = searchParams.get('endTime');

    let detections = scanDetections();

    // Filter by date if provided
    if (date) {
      detections = detections.filter(d => d.date === date);
    }

    // Filter by time range if provided
    if (startTime) {
      detections = detections.filter(d => d.time >= startTime);
    }
    if (endTime) {
      detections = detections.filter(d => d.time <= endTime);
    }

    // Group by date
    const grouped: Record<string, DetectionInfo[]> = {};
    for (const detection of detections) {
      if (!grouped[detection.date]) {
        grouped[detection.date] = [];
      }
      grouped[detection.date].push(detection);
    }

    // Format response
    const dateGroups = Object.entries(grouped).map(([date, dets]) => ({
      date,
      displayDate: formatDisplayDate(date),
      detections: dets.sort((a, b) => a.time.localeCompare(b.time)),
    }));

    // Sort date groups by date descending
    dateGroups.sort((a, b) => b.date.localeCompare(a.date));

    return NextResponse.json({
      success: true,
      data: {
        groups: dateGroups,
        totalDetections: detections.length,
        totalTCCs: detections.reduce((sum, d) => sum + d.tccCount, 0),
        availableDates: [...new Set(detections.map(d => d.date))].sort().reverse(),
        availableTimes: [...new Set(detections.map(d => d.time))].sort(),
      },
    });
  } catch (error) {
    console.error('Error scanning detections:', error);
    return NextResponse.json(
      { success: false, error: 'Failed to scan detections' },
      { status: 500 }
    );
  }
}

function formatDisplayDate(dateStr: string): string {
  // Convert 12AUG2018 to "12 August 2018"
  const months: Record<string, string> = {
    JAN: 'January', FEB: 'February', MAR: 'March', APR: 'April',
    MAY: 'May', JUN: 'June', JUL: 'July', AUG: 'August',
    SEP: 'September', OCT: 'October', NOV: 'November', DEC: 'December',
  };
  
  const match = dateStr.match(/(\d{2})([A-Z]{3})(\d{4})/);
  if (match) {
    const [, day, month, year] = match;
    return `${parseInt(day)} ${months[month] || month} ${year}`;
  }
  return dateStr;
}
