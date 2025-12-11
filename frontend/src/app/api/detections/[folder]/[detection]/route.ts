import { NextRequest, NextResponse } from 'next/server';
import fs from 'fs';
import path from 'path';

// Get TCC details from a specific detection
const OUTPUT_DIRS = [
  path.join(process.cwd(), '..', 'detection_output'),
  path.join(process.cwd(), '..', 'test_output'),
];

export async function GET(
  request: NextRequest,
  { params }: { params: Promise<{ folder: string; detection: string }> }
) {
  try {
    const { folder, detection } = await params;

    for (const outputDir of OUTPUT_DIRS) {
      const detectionPath = path.join(outputDir, folder, detection);
      
      if (!fs.existsSync(detectionPath)) continue;

      // Find JSON file
      const files = fs.readdirSync(detectionPath);
      const jsonFile = files.find(f => f.endsWith('_json.json'));
      
      if (!jsonFile) continue;

      const jsonPath = path.join(detectionPath, jsonFile);
      const jsonData = JSON.parse(fs.readFileSync(jsonPath, 'utf-8'));

      // Find CSV file for additional data
      const csvFile = files.find(f => f.endsWith('.csv'));
      let csvData: Record<string, string>[] = [];
      
      if (csvFile) {
        const csvPath = path.join(detectionPath, csvFile);
        const csvContent = fs.readFileSync(csvPath, 'utf-8');
        const lines = csvContent.trim().split('\n');
        
        if (lines.length > 1) {
          const headers = lines[0].split(',');
          csvData = lines.slice(1).map(line => {
            const values = line.split(',');
            const row: Record<string, string> = {};
            headers.forEach((header, i) => {
              row[header.trim()] = values[i]?.trim() || '';
            });
            return row;
          });
        }
      }

      return NextResponse.json({
        success: true,
        data: {
          ...jsonData,
          csvData,
          files: {
            mapImage: files.find(f => f.endsWith('_img.png')),
            simpleImage: files.find(f => f.endsWith('_simple.png')),
            json: jsonFile,
            csv: csvFile,
          },
        },
      });
    }

    return NextResponse.json(
      { success: false, error: 'Detection not found' },
      { status: 404 }
    );
  } catch (error) {
    console.error('Error getting detection details:', error);
    return NextResponse.json(
      { success: false, error: 'Failed to get detection details' },
      { status: 500 }
    );
  }
}
