import { NextResponse } from 'next/server';
import fs from 'fs';
import path from 'path';

// Monitor satellite_input folder for new files
const SATELLITE_INPUT_DIR = path.join(process.cwd(), '..', 'satellite_input');
const SATELLITE_ARCHIVE_DIR = path.join(process.cwd(), '..', 'satellite_archive');
const PROCESSING_DIR = path.join(process.cwd(), '..', 'processing');

interface FileInfo {
  name: string;
  size: number;
  modified: string;
  status: 'pending' | 'processing' | 'archived';
}

function scanFolder(folderPath: string, status: FileInfo['status']): FileInfo[] {
  const files: FileInfo[] = [];
  
  if (!fs.existsSync(folderPath)) {
    return files;
  }

  const items = fs.readdirSync(folderPath);
  
  for (const item of items) {
    if (item.startsWith('.') || !item.endsWith('.h5')) continue;
    
    const fullPath = path.join(folderPath, item);
    const stat = fs.statSync(fullPath);
    
    if (stat.isFile()) {
      files.push({
        name: item,
        size: stat.size,
        modified: stat.mtime.toISOString(),
        status,
      });
    }
  }
  
  return files;
}

function countArchivedFiles(): number {
  let count = 0;
  
  if (!fs.existsSync(SATELLITE_ARCHIVE_DIR)) return 0;
  
  const dateFolders = fs.readdirSync(SATELLITE_ARCHIVE_DIR);
  for (const folder of dateFolders) {
    const folderPath = path.join(SATELLITE_ARCHIVE_DIR, folder);
    if (fs.statSync(folderPath).isDirectory()) {
      const files = fs.readdirSync(folderPath).filter(f => f.endsWith('.h5'));
      count += files.length;
    }
  }
  
  return count;
}

export async function GET() {
  try {
    const pendingFiles = scanFolder(SATELLITE_INPUT_DIR, 'pending');
    const processingFiles = scanFolder(PROCESSING_DIR, 'processing');
    const archivedCount = countArchivedFiles();

    return NextResponse.json({
      success: true,
      data: {
        pending: pendingFiles,
        processing: processingFiles,
        pendingCount: pendingFiles.length,
        processingCount: processingFiles.length,
        archivedCount,
        lastChecked: new Date().toISOString(),
      },
    });
  } catch (error) {
    console.error('Error scanning input folder:', error);
    return NextResponse.json(
      { success: false, error: 'Failed to scan input folder' },
      { status: 500 }
    );
  }
}
