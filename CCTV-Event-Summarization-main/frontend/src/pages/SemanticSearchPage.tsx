import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Search,
  Sliders,
  Play,
  CheckCircle2,
  AlertCircle,
  Clock,
  Sparkles,
  Info,
  Layers,
} from 'lucide-react';
import { api } from '../api/client';
import { SearchResponse, KeyframeResult } from '../types';

interface SemanticSearchPageProps {
  onSelectAnalysis: (id: string) => void;
}

export const SemanticSearchPage: React.FC<SemanticSearchPageProps> = ({ onSelectAnalysis }) => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [activeId, setActiveId] = useState<string>(id || '');
  const [query, setQuery] = useState<string>('');
  const [threshold, setThreshold] = useState<number>(0.22);
  const [topK, setTopK] = useState<number>(6);
  const [searching, setSearching] = useState<boolean>(false);
  const [searchResult, setSearchResult] = useState<SearchResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const quickQueries = [
    { label: '🚶 Person Entering', value: 'person entering' },
    { label: '🛑 Restricted Area', value: 'person in restricted area' },
    { label: '⏳ Loitering Alert', value: 'person loitering' },
    { label: '👥 Crowd Gathering', value: 'crowd of people' },
    { label: '🚗 Vehicle / Car', value: 'car or vehicle' },
  ];

  useEffect(() => {
    if (id) {
      setActiveId(id);
      setSearchResult(null);
      setError(null);
      onSelectAnalysis(id);
    } else { setActiveId(''); setSearchResult(null); }
  }, [id]);

  const handleSearch = async (searchQuery: string = query) => {
    if (!activeId) {
      setError('Please select an analysis session first.');
      return;
    }
    if (!searchQuery.trim()) {
      setError('Please enter a natural language search query.');
      return;
    }

    try {
      setSearching(true);
      setError(null);
      const res = await api.searchKeyframes(activeId, searchQuery.trim(), threshold, topK);
      setSearchResult(res);
    } catch (err: any) {
      console.error('Search failed:', err);
      setError(err?.response?.data?.detail || 'Semantic keyframe retrieval failed.');
      setSearchResult(null);
    } finally {
      setSearching(false);
    }
  };

  const handleQuickChip = (val: string) => {
    setQuery(val);
    handleSearch(val);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h2 className="text-xl font-bold text-white tracking-tight flex items-center gap-2">
          <Sparkles className="w-5 h-5 text-aqua" />
          Semantic Video Search Engine
        </h2>
        <p className="text-xs text-slate-400">
          Search CCTV keyframes using natural English. Powered by dual CLIP ViT-B-32 + FAISS vector
          indexing and YOLO metadata pre-filtering.
        </p>
      </div>

      {error && (
        <div className="p-3 rounded-xl bg-rose-500/15 border border-rose-500/30 text-rose-300 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 text-rose-400 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Search Input Bar + Controls */}
      <div className="glass-panel p-5 rounded-2xl border border-border space-y-4">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            handleSearch();
          }}
          className="flex gap-2"
        >
          <div className="relative flex-1">
            <Search className="w-4 h-4 absolute left-3.5 top-3.5 text-slate-400" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="e.g. 'person entering restricted zone', 'car near gate', 'loitering near entrance'..."
              className="w-full pl-10 pr-4 py-2.5 rounded-xl bg-slate-900 border border-border text-sm text-white placeholder-slate-500 focus:outline-none focus:border-primary transition"
            />
          </div>

          <button
            type="submit"
            disabled={searching}
            className="px-6 py-2.5 rounded-xl bg-primary hover:bg-primary-hover text-white text-xs font-semibold tracking-wide transition flex items-center gap-2 shadow-lg shadow-primary/25 disabled:opacity-50"
          >
            {searching ? (
              <span className="flex items-center gap-2">
                <span className="w-3.5 h-3.5 border-2 border-white/20 border-t-white rounded-full animate-spin" />
                Retrieving...
              </span>
            ) : (
              <span>Search Footage</span>
            )}
          </button>
        </form>

        {/* Quick Suggestion Chips */}
        <div className="flex flex-wrap items-center gap-2 pt-1">
          <span className="text-xs font-mono text-slate-400">Quick Searches:</span>
          {quickQueries.map((chip) => (
            <button
              key={chip.value}
              type="button"
              onClick={() => handleQuickChip(chip.value)}
              className="px-3 py-1 rounded-full text-xs font-medium bg-slate-800/80 hover:bg-slate-700 text-slate-300 border border-border/80 transition"
            >
              {chip.label}
            </button>
          ))}
        </div>

        {/* Relevance Cutoff Controls */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-3 border-t border-border/60">
          <div className="space-y-1">
            <div className="flex justify-between text-xs">
              <span className="text-slate-300 flex items-center gap-1.5">
                <Sliders className="w-3.5 h-3.5 text-aqua" />
                CLIP Cosine Cutoff Threshold
              </span>
              <span className="font-mono text-aqua font-bold">{threshold.toFixed(2)}</span>
            </div>
            <input
              type="range"
              min="0.10"
              max="0.45"
              step="0.01"
              value={threshold}
              onChange={(e) => setThreshold(parseFloat(e.target.value))}
              className="w-full accent-aqua bg-slate-800"
            />
            <span className="text-[10px] text-slate-500">
              Strict threshold rejection eliminates false positives when queried items are absent.
            </span>
          </div>

          <div className="space-y-1">
            <div className="flex justify-between text-xs">
              <span className="text-slate-300 flex items-center gap-1.5">
                <Layers className="w-3.5 h-3.5 text-primary" />
                Maximum Keyframe Results
              </span>
              <span className="font-mono text-primary font-bold">{topK}</span>
            </div>
            <input
              type="range"
              min="2"
              max="12"
              step="1"
              value={topK}
              onChange={(e) => setTopK(parseInt(e.target.value, 10))}
              className="w-full accent-primary bg-slate-800"
            />
            <span className="text-[10px] text-slate-500">
              Deduplicates temporal clusters within 2.0s window.
            </span>
          </div>
        </div>
      </div>

      {/* Query Decomposition Header */}
      {searchResult && (
        <div className="space-y-4">
          {searchResult.query_analysis?.is_structured && (
            <div className="p-3 rounded-xl bg-slate-900 border border-border flex items-center justify-between text-xs">
              <div className="flex items-center gap-3">
                <Info className="w-4 h-4 text-aqua flex-shrink-0" />
                <div>
                  <span className="text-slate-400 font-mono">STRUCTURED DECOMPOSITION: </span>
                  {searchResult.query_analysis.object_classes?.length ? (
                    <span className="text-white font-medium mr-2">
                      Objects: {searchResult.query_analysis.object_classes.join(', ')}
                    </span>
                  ) : null}
                  {searchResult.query_analysis.rois?.length ? (
                    <span className="text-amber font-medium mr-2">
                      Zones: {searchResult.query_analysis.rois.join(', ')}
                    </span>
                  ) : null}
                  {searchResult.query_analysis.activities?.length ? (
                    <span className="text-emerald-400 font-medium">
                      Activity: {searchResult.query_analysis.activities.join(', ')}
                    </span>
                  ) : null}
                </div>
              </div>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-800 text-slate-400 border border-slate-700">
                Method: {searchResult.search_method}
              </span>
            </div>
          )}

          {/* Result Cards Grid */}
          {searchResult.status === 'match' && searchResult.results.length > 0 ? (
            <div className="space-y-3">
              <div className="text-xs font-mono text-emerald-400 flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4" />
                {searchResult.message}
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {searchResult.results.map((kf: KeyframeResult) => {
                  const scorePercent = (kf.score * 100).toFixed(1);
                  const isHigh = kf.score >= 0.28;

                  return (
                    <div
                      key={kf.keyframe_id}
                      className="glass-panel p-3 rounded-2xl border border-border hover:border-aqua/50 transition flex flex-col justify-between"
                    >
                      {/* Keyframe Image */}
                      <div className="relative rounded-xl overflow-hidden aspect-video bg-black mb-3">
                        <img
                          src={new URL(kf.image_url, new URL(import.meta.env.VITE_API_URL || '/api', window.location.origin)).toString()}
                          alt={`Keyframe at ${kf.start_time}`}
                          className="w-full h-full object-cover"
                          onError={(e) => {
                            // Fallback if keyframe image is missing
                            (e.target as HTMLElement).style.display = 'none';
                          }}
                        />
                        <div className="absolute top-2 left-2 px-2 py-0.5 rounded bg-black/80 font-mono text-[10px] text-white">
                          ⏱ {kf.start_time}
                        </div>
                        <div
                          className={`absolute top-2 right-2 px-2 py-0.5 rounded font-mono text-[10px] font-bold ${
                            isHigh
                              ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                              : 'bg-primary/20 text-primary border border-primary/30'
                          }`}
                        >
                          ● CLIP {kf.score}
                        </div>
                      </div>

                      {/* Labels and ROIs */}
                      <div className="space-y-2 mb-3">
                        <div className="flex flex-wrap gap-1">
                          {kf.labels.map((lbl) => (
                            <span
                              key={lbl}
                              className="px-2 py-0.5 rounded text-[10px] font-mono bg-slate-800 text-slate-300 border border-border"
                            >
                              🏷️ {lbl}
                            </span>
                          ))}
                          {kf.active_rois.map((roi) => (
                            <span
                              key={roi}
                              className="px-2 py-0.5 rounded text-[10px] font-mono bg-amber/15 text-amber border border-amber/30"
                            >
                              📍 {roi.replace('_', ' ')}
                            </span>
                          ))}
                        </div>
                        {kf.track_ids.length > 0 && <div className="text-[10px] text-slate-400">Track IDs in frame: {kf.track_ids.map((trackId) => `#${trackId}`).join(', ')}</div>}
                        {kf.related_event_ids.length > 0 && <div className="text-[10px] text-aqua">Nearby event: {kf.related_event_ids.join(', ')}</div>}
                      </div>

                      {/* Jump to video button */}
                      <button
                        onClick={() => navigate(`/viewer/${kf.analysis_id}?t=${encodeURIComponent(kf.timestamp)}&result=${encodeURIComponent(kf.keyframe_id)}`)}
                        className="w-full py-2 rounded-xl bg-slate-800 hover:bg-primary text-white text-xs font-medium transition flex items-center justify-center gap-1.5"
                      >
                        <Play className="w-3.5 h-3.5 fill-white" />
                        <span>▶ Jump to {kf.start_time} in Video</span>
                      </button>
                    </div>
                  );
                })}
              </div>
            </div>
          ) : (
            /* Explicit NO MATCH rejection card */
            <div className="p-8 rounded-2xl border border-amber/30 bg-amber/5 text-center space-y-3">
              <AlertCircle className="w-10 h-10 text-amber mx-auto" />
              <h3 className="text-base font-semibold text-white">NO MATCH DETECTED</h3>
              <p className="text-xs text-slate-300 max-w-md mx-auto">
                {searchResult.message ||
                  'No keyframes met the required visual and metadata similarity thresholds.'}
              </p>
              <div className="text-[11px] font-mono text-slate-500">
                Threshold rejection prevented false positives on absent objects.
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

