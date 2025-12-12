import { NextRequest, NextResponse } from 'next/server';
import fs from 'fs';
import path from 'path';

// Check if running on Vercel (production) or locally
const IS_VERCEL = process.env.VERCEL === '1';

// Serve static files from detection output directories
const OUTPUT_DIRS = IS_VERCEL 
  ? [
      // On Vercel, serve from demo data in public folder - try multiple paths
      path.join(process.cwd(), 'public', 'demo_detections'),
      path.join(process.cwd(), '.next', 'standalone', 'public', 'demo_detections'),
      path.join(process.cwd(), 'demo_detections'),
    ]
  : [
      // In development, serve from actual detection output
      path.join(process.cwd(), '..', 'detection_output'),
      path.join(process.cwd(), '..', 'test_output'),
      path.join(process.cwd(), 'public', 'demo_detections'),
    ];

export async function GET(
  request: NextRequest,
  { params }: { params: Promise<{ path: string[] }> }
) {
  try {
    const { path: pathSegments } = await params;
    const filePath = pathSegments.join('/');

    // Try each output directory
    for (const outputDir of OUTPUT_DIRS) {
      const fullPath = path.join(outputDir, filePath);
      
      // Security: Ensure path doesn't escape the output directory
      const resolvedPath = path.resolve(fullPath);
      const resolvedOutputDir = path.resolve(outputDir);
      
      if (!resolvedPath.startsWith(resolvedOutputDir)) {
        continue;
      }

      if (fs.existsSync(resolvedPath)) {
        const stat = fs.statSync(resolvedPath);
        
        if (stat.isFile()) {
          const fileBuffer = fs.readFileSync(resolvedPath);
          const ext = path.extname(resolvedPath).toLowerCase();
          
          // Determine content type
          const contentTypes: Record<string, string> = {
            '.png': 'image/png',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.json': 'application/json',
            '.csv': 'text/csv',
          };
          
          const contentType = contentTypes[ext] || 'application/octet-stream';
          
          return new NextResponse(fileBuffer, {
            headers: {
              'Content-Type': contentType,
              'Cache-Control': 'public, max-age=3600',
            },
          });
        }
      }
    }

    return NextResponse.json(
      { success: false, error: 'File not found' },
      { status: 404 }
    );
  } catch (error) {
    console.error('Error serving file:', error);
    return NextResponse.json(
      { success: false, error: 'Failed to serve file' },
      { status: 500 }
    );
  }
}
