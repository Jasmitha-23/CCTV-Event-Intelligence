import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  FileText,
  Download,
  Video,
  FileSpreadsheet,
  FileCode,
  Copy,
  Check,
  CheckCircle2,
} from 'lucide-react';
import { api } from '../api/client';
import { AnalysisResult, EventRecord } from '../types';

interface ReportsPageProps {
  onSelectAnalysis: (id: string) => void;
}

export const ReportsPage: React.FC<ReportsPageProps> = ({ onSelectAnalysis }) => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [activeId, setActiveId] = useState<string>(id || '');
  const [analysis, setAnalysis] = useState<AnalysisResult | null>(null);
  const [events, setEvents] = useState<EventRecord[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [copied, setCopied] = useState<boolean>(false);

  useEffect(() => {
    if (id) {
      setActiveId(id);
      onSelectAnalysis(id);
      loadReport(id);
    } else {
      api.listAnalyses().then((list) => {
        const completed = list.find((a) => a.status === 'completed');
        if (completed) {
          setActiveId(completed.analysis_id);
          navigate(`/reports/${completed.analysis_id}`, { replace: true });
        } else {
          setLoading(false);
        }
      });
    }
  }, [id]);

  const loadReport = async (analysisId: string) => {
    try {
      setLoading(true);
      const [res, evts] = await Promise.all([
        api.getAnalysis(analysisId),
        api.getEvents(analysisId),
      ]);
      setAnalysis(res);
      setEvents(evts);
    } catch (err) {
      console.error('Failed to load report:', err);
    } finally {
      setLoading(false);
    }
  };

  const copyJson = () => {
    navigator.clipboard.writeText(JSON.stringify(events, null, 2));
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h2 className="text-xl font-bold text-white tracking-tight flex items-center gap-2">
          <FileText className="w-5 h-5 text-primary" />
          Evidence Package & Structured Exports
        </h2>
        <p className="text-xs text-slate-400">
          Download verifiable surveillance artifacts, annotated video streams, and raw event ledgers
        </p>
      </div>

      {loading ? (
        <div className="py-20 text-center font-mono text-xs text-slate-400">
          Loading evidence files...
        </div>
      ) : activeId ? (
        <div className="space-y-6">
          {/* Download Cards Row */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {/* Download 1: Video */}
            <div className="glass-panel p-5 rounded-2xl border border-border flex flex-col justify-between space-y-4">
              <div className="space-y-2">
                <div className="p-3 rounded-xl bg-primary/20 text-primary w-fit">
                  <Video className="w-6 h-6" />
                </div>
                <h3 className="text-sm font-bold text-white">Annotated MP4 Video</h3>
                <p className="text-xs text-slate-400">
                  Full surveillance stream with persistent bounding boxes, ROI boundaries, and ID labels.
                </p>
              </div>

              <a
                href={api.getVideoUrl(activeId)}
                download={`sentinel_${activeId}_annotated.mp4`}
                className="w-full py-2.5 rounded-xl bg-primary hover:bg-primary-hover text-white text-xs font-semibold flex items-center justify-center gap-2 transition"
              >
                <Download className="w-4 h-4" />
                <span>Download MP4 Stream</span>
              </a>
            </div>

            {/* Download 2: JSON */}
            <div className="glass-panel p-5 rounded-2xl border border-border flex flex-col justify-between space-y-4">
              <div className="space-y-2">
                <div className="p-3 rounded-xl bg-aqua/20 text-aqua w-fit">
                  <FileCode className="w-6 h-6" />
                </div>
                <h3 className="text-sm font-bold text-white">Event Records (JSON)</h3>
                <p className="text-xs text-slate-400">
                  Machine-readable event objects with exact timestamps, ROI polygons, and confidence scores.
                </p>
              </div>

              <a
                href={api.getExportJsonUrl(activeId)}
                download={`sentinel_${activeId}_events.json`}
                className="w-full py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-white text-xs font-semibold flex items-center justify-center gap-2 transition border border-border"
              >
                <Download className="w-4 h-4" />
                <span>Download JSON Data</span>
              </a>
            </div>

            {/* Download 3: CSV */}
            <div className="glass-panel p-5 rounded-2xl border border-border flex flex-col justify-between space-y-4">
              <div className="space-y-2">
                <div className="p-3 rounded-xl bg-emerald-500/20 text-emerald-400 w-fit">
                  <FileSpreadsheet className="w-6 h-6" />
                </div>
                <h3 className="text-sm font-bold text-white">Event Ledger (CSV)</h3>
                <p className="text-xs text-slate-400">
                  Tabular CSV spreadsheet export compatible with Excel, SIEMs, and audit databases.
                </p>
              </div>

              <a
                href={api.getExportCsvUrl(activeId)}
                download={`sentinel_${activeId}_events.csv`}
                className="w-full py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-white text-xs font-semibold flex items-center justify-center gap-2 transition border border-border"
              >
                <Download className="w-4 h-4" />
                <span>Download CSV Ledger</span>
              </a>
            </div>
          </div>

          {/* Raw JSON Preview Accordion */}
          <div className="glass-panel p-5 rounded-2xl border border-border space-y-3">
            <div className="flex items-center justify-between border-b border-border/60 pb-3">
              <span className="text-xs font-mono uppercase text-slate-300 font-semibold">
                RAW JSON DATA INSPECTION ({events.length} Records)
              </span>
              <button
                onClick={copyJson}
                className="px-2.5 py-1 rounded-lg bg-slate-800 text-slate-300 hover:text-white text-xs font-mono flex items-center gap-1.5 border border-border transition"
              >
                {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                <span>{copied ? 'Copied' : 'Copy JSON'}</span>
              </button>
            </div>

            <pre className="max-h-72 overflow-y-auto p-4 rounded-xl bg-slate-950 text-slate-300 font-mono text-[11px] leading-relaxed">
              {JSON.stringify(events, null, 2)}
            </pre>
          </div>
        </div>
      ) : (
        <div className="py-16 text-center text-xs text-slate-500">
          No analysis session selected.
        </div>
      )}
    </div>
  );
};

