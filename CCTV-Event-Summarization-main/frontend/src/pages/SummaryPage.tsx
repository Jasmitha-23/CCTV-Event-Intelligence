import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Sparkles, Copy, Check, FileText, ArrowLeft, Layers } from 'lucide-react';
import { api } from '../api/client';
import { SummaryResponse } from '../types';

interface SummaryPageProps {
  onSelectAnalysis: (id: string) => void;
}

export const SummaryPage: React.FC<SummaryPageProps> = ({ onSelectAnalysis }) => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [activeId, setActiveId] = useState<string>(id || '');
  const [summary, setSummary] = useState<SummaryResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [copied, setCopied] = useState<boolean>(false);

  useEffect(() => {
    if (id) {
      setActiveId(id);
      onSelectAnalysis(id);
      loadSummary(id);
    } else {
      api.listAnalyses().then((list) => {
        const completed = list.find((a) => a.status === 'completed');
        if (completed) {
          setActiveId(completed.analysis_id);
          navigate(`/summary/${completed.analysis_id}`, { replace: true });
        } else {
          setLoading(false);
        }
      });
    }
  }, [id]);

  const loadSummary = async (analysisId: string) => {
    try {
      setLoading(true);
      const res = await api.getSummary(analysisId);
      setSummary(res);
    } catch (err) {
      console.error('Failed to load summary:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleCopy = () => {
    if (summary?.summary_text) {
      navigator.clipboard.writeText(summary.summary_text);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-white tracking-tight flex items-center gap-2">
            <Sparkles className="w-5 h-5 text-aqua" />
            AI Activity Narrative Summary
          </h2>
          <p className="text-xs text-slate-400">
            Automated intelligence brief synthesized from structured temporal events
          </p>
        </div>

        {summary && (
          <button
            onClick={handleCopy}
            className="px-3.5 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-white text-xs font-mono flex items-center gap-1.5 transition border border-border"
          >
            {copied ? <Check className="w-4 h-4 text-emerald-400" /> : <Copy className="w-4 h-4" />}
            <span>{copied ? 'Copied Brief' : 'Copy Narrative'}</span>
          </button>
        )}
      </div>

      {loading ? (
        <div className="py-20 text-center font-mono text-xs text-slate-400">
          Synthesizing intelligence narrative...
        </div>
      ) : summary ? (
        <div className="space-y-6">
          {/* Breakdown stat pills */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div className="glass-panel p-3.5 rounded-xl border border-border text-center">
              <span className="text-[10px] font-mono text-slate-400 uppercase">TOTAL EVENTS</span>
              <div className="text-xl font-bold text-white mt-1">{summary.total_events}</div>
            </div>
            <div className="glass-panel p-3.5 rounded-xl border border-border text-center">
              <span className="text-[10px] font-mono text-emerald-400 uppercase">ENTRIES</span>
              <div className="text-xl font-bold text-emerald-400 mt-1">
                {summary.event_breakdown?.entry || 0}
              </div>
            </div>
            <div className="glass-panel p-3.5 rounded-xl border border-border text-center">
              <span className="text-[10px] font-mono text-rose-400 uppercase">RESTRICTED BREACHES</span>
              <div className="text-xl font-bold text-rose-400 mt-1">
                {summary.event_breakdown?.restricted_entry || 0}
              </div>
            </div>
            <div className="glass-panel p-3.5 rounded-xl border border-border text-center">
              <span className="text-[10px] font-mono text-amber uppercase">LOITERING</span>
              <div className="text-xl font-bold text-amber mt-1">
                {summary.event_breakdown?.loitering || 0}
              </div>
            </div>
          </div>

          {/* Narrative Document Box */}
          <div className="glass-panel p-6 rounded-2xl border border-border/80 space-y-4">
            <div className="flex items-center gap-2 text-xs font-mono text-aqua border-b border-border/60 pb-3">
              <FileText className="w-4 h-4" />
              <span>OFFICIAL SURVEILLANCE INTELLIGENCE BRIEF · SESSION {activeId}</span>
            </div>

            <div className="prose prose-invert max-w-none text-slate-200 text-sm leading-relaxed whitespace-pre-line font-sans">
              {summary.summary_text}
            </div>

            <div className="pt-4 border-t border-border/50 flex items-center justify-between text-xs text-slate-500 font-mono">
              <span>Rule-based verifiable synthesis (Zero Hallucination)</span>
              <button
                onClick={() => navigate(`/reports/${activeId}`)}
                className="text-primary hover:underline"
              >
                Go to Evidence Exports →
              </button>
            </div>
          </div>
        </div>
      ) : (
        <div className="py-16 text-center text-xs text-slate-500">
          No analysis session selected or available.
        </div>
      )}
    </div>
  );
};

