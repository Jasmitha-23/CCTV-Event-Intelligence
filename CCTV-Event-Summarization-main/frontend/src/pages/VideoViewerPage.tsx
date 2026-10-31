import React, { useEffect, useRef, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Play,
  Pause,
  RotateCcw,
  Maximize2,
  Volume2,
  VolumeX,
  Clock,
  ShieldAlert,
  ArrowLeft,
  ListFilter,
  Download,
} from 'lucide-react';
import { api } from '../api/client';
import { AnalysisResult, EventRecord } from '../types';

interface VideoViewerPageProps {
  onSelectAnalysis: (id: string) => void;
}

export const VideoViewerPage: React.FC<VideoViewerPageProps> = ({ onSelectAnalysis }) => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const videoRef = useRef<HTMLVideoElement>(null);
  const [analysis, setAnalysis] = useState<AnalysisResult | null>(null);
  const [events, setEvents] = useState<EventRecord[]>([]);
  const [isPlaying, setIsPlaying] = useState<boolean>(false);
  const [currentTime, setCurrentTime] = useState<number>(0);
  const [duration, setDuration] = useState<number>(0);
  const [playbackRate, setPlaybackRate] = useState<number>(1);
  const [isMuted, setIsMuted] = useState<boolean>(false);
  const [loading, setLoading] = useState<boolean>(true);
  const [mediaView, setMediaView] = useState<'annotated' | 'original'>('annotated');
  const [removingSession, setRemovingSession] = useState(false);
  const [removeError, setRemoveError] = useState('');

  useEffect(() => {
    if (id) {
      onSelectAnalysis(id);
      loadAnalysisData(id);
    } else {
      // Pick first completed session if no id provided
      api.listAnalyses().then((list) => {
        const completed = list.find((a) => a.status === 'completed');
        if (completed) {
          navigate(`/viewer/${completed.analysis_id}`, { replace: true });
        } else {
          setLoading(false);
        }
      });
    }
  }, [id]);

  const loadAnalysisData = async (analysisId: string) => {
    try {
      setLoading(true);
      const [resData, evts] = await Promise.all([
        api.getAnalysis(analysisId),
        api.getEvents(analysisId),
      ]);
      setAnalysis(resData);
      setEvents(evts);
    } catch (err) {
      console.error('Failed to load video evidence:', err);
    } finally {
      setLoading(false);
    }
  };

  const togglePlay = () => {
    if (videoRef.current) {
      if (isPlaying) {
        videoRef.current.pause();
      } else {
        videoRef.current.play();
      }
      setIsPlaying(!isPlaying);
    }
  };

  const jumpToSeconds = (seconds: number) => {
    if (videoRef.current) {
      videoRef.current.currentTime = seconds;
      videoRef.current.play();
      setIsPlaying(true);
    }
  };

  const formatTime = (secs: number) => {
    const s = Math.max(0, Math.floor(secs));
    const h = Math.floor(s / 3600);
    const m = Math.floor((s % 3600) / 60);
    const sec = s % 60;
    return `${h.toString().padStart(2, '0')}:${m.toString().padStart(2, '0')}:${sec.toString().padStart(2, '0')}`;
  };

  const parseTimestampString = (str: string): number => {
    try {
      const parts = str.split(':');
      if (parts.length === 3) {
        return parseInt(parts[0], 10) * 3600 + parseInt(parts[1], 10) * 60 + parseFloat(parts[2]);
      }
    } catch {
      return 0;
    }
    return 0;
  };

  const removeVideoAndAddAnother = async () => {
    if (!id || removingSession) return;
    setRemovingSession(true);
    setRemoveError('');
    try {
      const result = await api.deleteSession(id);
      if (!result.deleted) {
        setRemoveError(result.message || 'Backend cleanup is still pending. This video has not been confirmed as deleted.');
        return;
      }
      videoRef.current?.pause();
      onSelectAnalysis('');
      navigate('/upload');
    } catch (err: any) {
      setRemoveError(err?.response?.data?.detail || 'Backend could not confirm deletion.');
    } finally {
      setRemovingSession(false);
    }
  };

  if (loading) {
    return (
      <div className="py-20 text-center text-slate-400 font-mono text-sm">
        Loading evidence stream and synchronized event markers...
      </div>
    );
  }

  if (!id || !analysis) {
    return (
      <div className="py-16 text-center space-y-4">
        <h3 className="text-base font-semibold text-white">No Active Video Analysis Selected</h3>
        <p className="text-xs text-slate-400">
          Upload and process a surveillance clip to launch interactive video playback.
        </p>
        <button
          onClick={() => navigate('/upload')}
          className="px-4 py-2 rounded-xl bg-primary text-white text-xs font-medium"
        >
          Go to Video Ingestion
        </button>
      </div>
    );
  }

  const videoUrl = mediaView === 'annotated' ? api.getVideoUrl(id) : api.getOriginalVideoUrl(id);

  return (
    <div className="space-y-6">
      {/* Header Bar */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <button
            onClick={() => navigate('/')}
            className="p-1.5 rounded-lg bg-slate-800 text-slate-400 hover:text-white transition"
          >
            <ArrowLeft className="w-4 h-4" />
          </button>
          <div>
            <h2 className="text-lg font-bold text-white tracking-tight flex items-center gap-2">
              {mediaView === 'annotated' ? 'Annotated Surveillance Stream' : 'Original Temporary Video'}
              <span className="text-xs font-mono text-primary font-normal">
                (ID: {id})
              </span>
            </h2>
            <p className="text-xs text-slate-400">
              Interactive timeline playback with synchronized ByteTrack boxes and foot-point ROIs
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button onClick={() => { setMediaView(mediaView === 'annotated' ? 'original' : 'annotated'); setCurrentTime(0); setDuration(0); setIsPlaying(false); }}
            className="px-3 py-1.5 rounded-lg bg-slate-800 text-slate-300 border border-border text-xs font-mono hover:text-white">
            View {mediaView === 'annotated' ? 'Original' : 'Annotated'}
          </button>
          <button
            onClick={() => navigate(`/search/${id}`)}
            className="px-3 py-1.5 rounded-lg bg-primary/20 text-primary border border-primary/30 text-xs font-mono hover:bg-primary/30 transition"
          >
            Semantic Search
          </button>
          <a
            href={videoUrl}
            download={`annotated_${id}.mp4`}
            className="px-3 py-1.5 rounded-lg bg-slate-800 text-slate-300 hover:text-white text-xs font-mono flex items-center gap-1.5 border border-border"
          >
            <Download className="w-3.5 h-3.5" />
            <span>Download MP4</span>
          </a>
        </div>
      </div>

      {analysis.status === 'completed' && (
        <div className="glass-panel flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-border p-4">
          <div>
            <h3 className="text-sm font-semibold text-white">Finished reviewing this video?</h3>
            <p className="text-xs text-slate-400">Remove this temporary session and configure another video.</p>
            {removeError && <p role="alert" className="mt-2 text-xs text-rose-300">{removeError}</p>}
          </div>
          <button
            onClick={removeVideoAndAddAnother}
            disabled={removingSession}
            className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-xs font-semibold text-rose-200 transition hover:bg-rose-500/20 disabled:opacity-50"
          >
            {removingSession ? 'Removing temporary session…' : 'Remove video & add another'}
          </button>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Column (8 cols): Video Player */}
        <div className="lg:col-span-8 space-y-3">
          <div className="glass-panel p-2 rounded-2xl border border-border bg-black relative group">
            <video
              key={mediaView}
              ref={videoRef}
              src={videoUrl}
              className="w-full rounded-xl aspect-video bg-black object-contain"
              controls
              onTimeUpdate={() => {
                if (videoRef.current) setCurrentTime(videoRef.current.currentTime);
              }}
              onLoadedMetadata={() => {
                if (videoRef.current) setDuration(videoRef.current.duration);
              }}
              onEnded={() => setIsPlaying(false)}
            />

            {/* Custom Control Overlay */}
            <div className="p-3 bg-slate-900/90 rounded-xl mt-2 border border-border/80 flex flex-col gap-2">
              {/* Scrubbing bar */}
              <input
                type="range"
                min="0"
                max={duration || 100}
                value={currentTime}
                onChange={(e) => {
                  const val = parseFloat(e.target.value);
                  setCurrentTime(val);
                  if (videoRef.current) videoRef.current.currentTime = val;
                }}
                className="w-full accent-primary h-1.5 bg-slate-800 rounded-lg cursor-pointer"
              />

              <div className="flex items-center justify-between text-xs">
                {/* Play, Pause, Reset */}
                <div className="flex items-center gap-3">
                  <button
                    onClick={togglePlay}
                    className="p-2 rounded-lg bg-primary hover:bg-primary-hover text-white transition"
                  >
                    {isPlaying ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4 fill-white" />}
                  </button>

                  <button
                    onClick={() => jumpToSeconds(0)}
                    className="p-2 rounded-lg bg-slate-800 text-slate-400 hover:text-white transition"
                  >
                    <RotateCcw className="w-4 h-4" />
                  </button>

                  <div className="font-mono text-slate-300 text-xs">
                    <span className="text-white font-bold">{formatTime(currentTime)}</span>
                    <span className="text-slate-500"> / {formatTime(duration)}</span>
                  </div>
                </div>

                {/* Right controls: Speed, Mute, Fullscreen */}
                <div className="flex items-center gap-3">
                  {/* Playback speed buttons */}
                  <div className="flex items-center bg-slate-800 rounded-lg p-0.5 text-[11px] font-mono">
                    {[0.5, 1, 1.5, 2].map((rate) => (
                      <button
                        key={rate}
                        onClick={() => {
                          setPlaybackRate(rate);
                          if (videoRef.current) videoRef.current.playbackRate = rate;
                        }}
                        className={`px-2 py-0.5 rounded ${
                          playbackRate === rate ? 'bg-primary text-white' : 'text-slate-400 hover:text-white'
                        }`}
                      >
                        {rate}x
                      </button>
                    ))}
                  </div>

                  <button
                    onClick={() => {
                      if (videoRef.current) {
                        videoRef.current.muted = !isMuted;
                        setIsMuted(!isMuted);
                      }
                    }}
                    className="p-1.5 text-slate-400 hover:text-white"
                  >
                    {isMuted ? <VolumeX className="w-4 h-4" /> : <Volume2 className="w-4 h-4" />}
                  </button>

                  <button
                    onClick={() => {
                      if (videoRef.current?.requestFullscreen) {
                        videoRef.current.requestFullscreen();
                      }
                    }}
                    className="p-1.5 text-slate-400 hover:text-white"
                  >
                    <Maximize2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Right Column (4 cols): Synchronized Event Timeline Jump List */}
        <div className="lg:col-span-4 space-y-4">
          <div className="glass-panel p-4 rounded-2xl border border-border">
            <div className="flex items-center justify-between mb-3 border-b border-border/60 pb-2">
              <span className="text-xs font-mono uppercase tracking-wider text-white font-semibold flex items-center gap-1.5">
                <ListFilter className="w-3.5 h-3.5 text-primary" />
                EVENT MARKERS ({events.length})
              </span>
              <span className="text-[10px] font-mono text-slate-400">Click to Jump</span>
            </div>

            <div className="space-y-2 max-h-[460px] overflow-y-auto pr-1">
              {events.length > 0 ? (
                events.map((evt) => {
                  const evtSec = parseTimestampString(evt.start_time);
                  const isCurrent = Math.abs(currentTime - evtSec) <= 2;
                  const isRestricted = evt.event_type === 'restricted_entry';

                  return (
                    <div
                      key={evt.event_id}
                      onClick={() => jumpToSeconds(evtSec)}
                      className={`p-2.5 rounded-xl border text-xs cursor-pointer transition ${
                        isCurrent
                          ? 'bg-primary/20 border-primary text-white shadow-lg shadow-primary/10'
                          : isRestricted
                          ? 'bg-rose-950/40 border-rose-500/30 text-rose-300 hover:border-rose-400'
                          : 'bg-slate-900/60 border-border text-slate-300 hover:border-slate-600'
                      }`}
                    >
                      <div className="flex items-center justify-between font-mono mb-1">
                        <span className="text-aqua font-bold flex items-center gap-1">
                          <Clock className="w-3 h-3" />
                          {evt.start_time}
                        </span>
                        <span
                          className={`text-[9px] px-1.5 py-0.5 rounded uppercase font-bold ${
                            isRestricted
                              ? 'bg-rose-500/30 text-rose-300 border border-rose-500/40'
                              : 'bg-slate-800 text-slate-400'
                          }`}
                        >
                          {evt.event_type.replace('_', ' ')}
                        </span>
                      </div>

                      <div className="flex items-center justify-between text-[11px] text-slate-400">
                        <span>Zone: {evt.roi.replace('_', ' ')}</span>
                        {evt.object_id !== null && <span>ID #{evt.object_id}</span>}
                      </div>
                    </div>
                  );
                })
              ) : (
                <div className="py-10 text-center text-xs text-slate-500">
                  No events detected in this video session.
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

