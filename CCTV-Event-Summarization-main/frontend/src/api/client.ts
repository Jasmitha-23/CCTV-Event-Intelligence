import axios from 'axios';
import {
  AnalysisConfig,
  AnalysisListItem,
  AnalysisResult,
  AnalysisStatusResponse,
  AnalyticsResponse,
  DashboardOverview,
  EventRecord,
  HealthResponse,
  SearchResponse,
  SummaryResponse,
  VideoMetadata,
} from '../types';

const API_BASE = import.meta.env.VITE_API_URL || '/api';

export const apiClient = axios.create({
  baseURL: API_BASE,
  timeout: 120000,
});

export const api = {
  createSession: async () => (await apiClient.post('/sessions')).data as {session_id: string; expires_at: number; ttl_seconds: number},
  uploadSessionVideo: async (id: string, file: File, onProgress?: (p: number) => void) => {
    const form = new FormData(); form.append('file', file);
    return (await apiClient.post(`/sessions/${id}/upload`, form, {onUploadProgress: e => e.total && onProgress?.(Math.round(e.loaded * 100 / e.total))})).data;
  },
  saveRois: async (id: string, rois: unknown[]) => (await apiClient.put(`/sessions/${id}/roi`, {rois})).data,
  getReferenceFrameUrl: (id: string) => `${API_BASE}/sessions/${id}/reference-frame`,
  deleteSession: async (id: string) => (await apiClient.delete(`/sessions/${id}`)).data,
  // Health
  getHealth: async (): Promise<HealthResponse> => {
    const res = await apiClient.get<HealthResponse>('/health');
    return res.data;
  },

  // Dashboard Command Center
  getDashboardOverview: async (): Promise<DashboardOverview> => {
    const res = await apiClient.get<DashboardOverview>('/dashboard/overview');
    return res.data;
  },

  // Videos
  uploadVideo: async (
    file: File,
    onProgress?: (progress: number) => void
  ): Promise<{ video_id: string; filename: string; file_size_bytes: number; message: string }> => {
    const formData = new FormData();
    formData.append('file', file);
    const res = await apiClient.post('/videos/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (evt) => {
        if (evt.total && onProgress) {
          onProgress(Math.round((evt.loaded * 100) / evt.total));
        }
      },
    });
    return res.data;
  },

  listVideos: async (): Promise<Array<{ video_id: string; filename: string; file_size_bytes: number }>> => {
    const res = await apiClient.get('/videos');
    return res.data;
  },

  getVideoMetadata: async (videoId: string): Promise<VideoMetadata> => {
    const res = await apiClient.get<VideoMetadata>(`/videos/${videoId}/metadata`);
    return res.data;
  },

  // Analyses
  createAnalysis: async (
    videoId: string,
    config: Partial<AnalysisConfig> = {}
  ): Promise<AnalysisStatusResponse> => {
    const res = await apiClient.post<AnalysisStatusResponse>('/analyses', {
      video_id: videoId,
      config,
    });
    return res.data;
  },

  listAnalyses: async (): Promise<AnalysisListItem[]> => {
    const res = await apiClient.get<AnalysisListItem[]>('/analyses');
    return res.data;
  },

  getAnalysis: async (analysisId: string): Promise<AnalysisResult> => {
    const res = await apiClient.get<AnalysisResult>(`/analyses/${analysisId}`);
    return res.data;
  },

  getAnalysisStatus: async (analysisId: string): Promise<AnalysisStatusResponse> => {
    const res = await apiClient.get<AnalysisStatusResponse>(`/analyses/${analysisId}/status`);
    return res.data;
  },

  getEvents: async (
    analysisId: string,
    filters?: { event_type?: string; roi?: string }
  ): Promise<EventRecord[]> => {
    const params = new URLSearchParams();
    if (filters?.event_type) params.append('event_type', filters.event_type);
    if (filters?.roi) params.append('roi', filters.roi);
    const res = await apiClient.get<EventRecord[]>(`/analyses/${analysisId}/events`, { params });
    return res.data;
  },

  getSummary: async (analysisId: string): Promise<SummaryResponse> => {
    const res = await apiClient.get<SummaryResponse>(`/analyses/${analysisId}/summary`);
    return res.data;
  },

  getAnalytics: async (analysisId: string): Promise<AnalyticsResponse> => {
    const res = await apiClient.get<AnalyticsResponse>(`/analyses/${analysisId}/analytics`);
    return res.data;
  },

  // Semantic Search
  searchKeyframes: async (
    analysisId: string,
    query: string,
    similarityThreshold = 0.22,
    topK = 6
  ): Promise<SearchResponse> => {
    const res = await apiClient.post<SearchResponse>(`/analyses/${analysisId}/search`, {
      query,
      similarity_threshold: similarityThreshold,
      top_k: topK,
    });
    return res.data;
  },

  // Media & URLs
  getVideoUrl: (analysisId: string): string => {
    return `${API_BASE}/analyses/${analysisId}/video`;
  },
  getOriginalVideoUrl: (sessionId: string): string => `${API_BASE}/sessions/${sessionId}/video/original`,

  getKeyframeUrl: (analysisId: string, filename: string): string => {
    return `${API_BASE}/analyses/${analysisId}/keyframes/${filename}`;
  },

  getExportJsonUrl: (analysisId: string): string => {
    return `${API_BASE}/analyses/${analysisId}/export/json`;
  },

  getExportCsvUrl: (analysisId: string): string => {
    return `${API_BASE}/analyses/${analysisId}/export/csv`;
  },
};

