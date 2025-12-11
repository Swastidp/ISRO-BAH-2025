// Type definitions for TCC Detection data

export interface TCCData {
  id: number;
  x: number;
  y: number;
  geo_px_x: number;
  geo_px_y: number;
  geo_lat: number;
  geo_lon: number;
  pixel_count: number;
  mean_tb: number;
  min_tb: number;
  median_tb: number;
  stddev_tb: number;
  max_radius_km: number;
  min_radius_km: number;
  mean_radius_km: number;
  max_cth_km: number;
  mean_cth_km: number;
}

export interface DetectionResult {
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
    json?: string;
    csv?: string;
  };
  tccs?: TCCData[];
}

export interface DateGroup {
  date: string;
  displayDate: string;
  detections: DetectionResult[];
}

export interface ApiResponse<T> {
  success: boolean;
  data?: T;
  error?: string;
}
