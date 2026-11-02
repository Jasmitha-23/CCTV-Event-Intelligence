export type AnalysisStatus = 'queued' | 'processing' | 'completed' | 'failed';

export interface AnalysisConfig {
  confidence: number;
  loiter_seconds: number;
  crowd_threshold: number;
  frame_sample: number;
  motion_threshold: number;
  motion_method: 'bg_sub' | 'frame_diff';
}

export interface VideoMetadata {
  video_id: string;
  filename: string;
  fps: number;
  frame_count: number;
  width: number;
  height: number;
  duration: number;
  file_size_bytes: number;
}

export interface EventRecord {
  event_id: string;
  event_type: 'entry' | 'exit' | 'restricted_entry' | 'loitering' | 'crowding' | string;
  start_time: string;
  end_time: string;
  object_id?: number | null;
  object_class: string;
  roi: string;
  duration_seconds: number;
  confidence: number;
  maximum_people?: number | null;
}

export interface MotionStats {
  evaluated: number;
  passed: number;
  bypassed: number;
  saved_ratio: number;
}

export interface AnalysisStatusResponse {
  analysis_id: string;
  status: AnalysisStatus;
  progress: number;
  stage: string;
  error?: string | null;
  created_at: string;
  completed_at?: string | null;
}

export interface AnalysisResult {
  analysis_id: string;
  status: AnalysisStatus;
  video_id: string;
  config: AnalysisConfig;
  created_at: string;
  completed_at?: string | null;
  processing_seconds?: number | null;
  metadata?: VideoMetadata | null;
  persons?: number | null;
  maximum_crowd?: number | null;
  total_events?: number | null;
  motion_stats?: MotionStats | null;
  vector_search_ready: boolean;
  error?: string | null;
}

export interface AnalysisListItem {
  analysis_id: string;
  status: AnalysisStatus;
  video_filename: string;
  created_at: string;
  completed_at?: string | null;
  total_events?: number | null;
  persons?: number | null;
  processing_seconds?: number | null;
  progress: number;
  stage: string;
}

export interface KeyframeResult {
  analysis_id: string;
  keyframe_id: number;
  frame_index: number;
  timestamp: number;
  start_time: string;
  image_url: string;
  score: number;
  labels: string[];
  active_rois: string[];
  track_ids: number[];
  related_event_ids: string[];
}

export interface SearchResponse {
  status: 'match' | 'no_match' | 'error';
  results: KeyframeResult[];
  message: string;
  query_analysis: {
    object_classes?: string[];
    rois?: string[];
    activities?: string[];
    is_structured?: boolean;
  };
  search_method: string;
  total_results: number;
}

export interface SummaryResponse {
  analysis_id: string;
  summary_text: string;
  total_events: number;
  event_breakdown: Record<string, number>;
}

export interface AnalyticsResponse {
  analysis_id: string;
  total_events: number;
  event_type_distribution: Record<string, number>;
  events_over_time: Array<{ time: string; count: number }>;
  roi_distribution: Record<string, number>;
  persons_tracked: number;
  maximum_crowd: number;
  motion_efficiency: number;
  processing_seconds: number;
}

export interface DashboardOverview {
  total_videos: number;
  total_events: number;
  persons_detected: number;
  restricted_violations: number;
  loitering_incidents: number;
  crowding_incidents: number;
  average_occupancy_rate: number;
  system_status: string;
  active_alerts: Array<{
    id: string;
    title: string;
    zone: string;
    time: string;
    severity: 'CRITICAL' | 'WARNING' | 'INFO';
    object_id?: number | null;
    confidence?: number;
    count?: number;
  }>;
  recent_sessions: AnalysisListItem[];
  event_distribution: Record<string, number>;
}

export interface HealthResponse {
  status: string;
  version: string;
  python_ok: boolean;
  yolo_available: boolean;
  clip_available: boolean;
  faiss_available: boolean;
  data_dir: string;
  output_dir: string;
}

