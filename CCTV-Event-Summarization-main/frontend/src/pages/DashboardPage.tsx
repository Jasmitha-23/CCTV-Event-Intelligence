import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AlertTriangle, ArrowRight, Layers, LogOut, Play, TrendingUp, Upload, Users } from 'lucide-react';
import { api } from '../api/client';
import { DashboardOverview } from '../types';

interface DashboardPageProps {
  onSelectAnalysis: (id: string) => void;
}

export const DashboardPage: React.FC<DashboardPageProps> = ({ onSelectAnalysis }) => {
  const navigate = useNavigate();
  const [data, setData] = useState<DashboardOverview | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let mounted = true;
    const load = async () => {
      try {
        const overview = await api.getDashboardOverview();
        if (mounted) setData(overview);
      } catch (error) {
        console.error('Failed to load dashboard:', error);
      } finally {
        if (mounted) setLoading(false);
      }
    };
    void load();
    const refresh = window.setInterval(load, 3000);
    return () => { mounted = false; window.clearInterval(refresh); };
  }, []);

  const sessions = data?.recent_sessions ?? [];
  const hasSessions = sessions.length > 0;
  const selectSession = (analysisId: string) => {
    onSelectAnalysis(analysisId);
    navigate(`/viewer/${analysisId}`);
  };

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-white tracking-tight">SENTINEL Command Center</h2>
          <p className="text-xs text-slate-400">Live temporary analysis sessions and results from this backend process.</p>
        </div>
        <button onClick={() => navigate('/upload')} className="rounded-xl bg-primary px-4 py-2 text-xs font-semibold text-white transition hover:bg-primary-hover">
          <Upload className="mr-2 inline h-4 w-4" />Upload video
        </button>
      </header>

      {loading ? (
        <div className="glass-panel rounded-2xl border border-border py-16 text-center text-xs font-mono text-slate-400">Loading active session data…</div>
      ) : !hasSessions ? (
        <div className="glass-panel rounded-2xl border border-dashed border-border py-16 text-center">
          <Upload className="mx-auto mb-3 h-10 w-10 text-primary opacity-70" />
          <h3 className="text-base font-semibold text-white">Welcome to SENTINEL</h3>
          <p className="mx-auto mt-2 mb-4 max-w-md text-xs text-slate-400">Upload a CCTV video to begin. No analysis, events, or video history are currently available in this temporary session.</p>
          <button onClick={() => navigate('/upload')} className="rounded-lg bg-primary px-4 py-2 text-xs font-medium text-white transition hover:bg-primary-hover">Upload surveillance video</button>
        </div>
      ) : (
        <>
          <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
            <Metric icon={<Layers className="h-4 w-4 text-primary" />} label="TEMPORARY SESSIONS" value={data?.total_videos ?? 0} />
            <Metric icon={<Users className="h-4 w-4 text-aqua" />} label="PEOPLE TRACKED" value={data?.persons_detected ?? 0} />
            <Metric icon={<TrendingUp className="h-4 w-4 text-emerald-400" />} label="ENTRIES" value={data?.event_distribution?.entry ?? 0} />
            <Metric icon={<LogOut className="h-4 w-4 text-slate-300" />} label="EXITS" value={data?.event_distribution?.exit ?? 0} />
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
            <section className="glass-panel space-y-3 rounded-2xl border border-border p-4 lg:col-span-8">
              <div className="flex items-center justify-between border-b border-border/60 pb-3">
                <div>
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-white">Temporary analysis sessions</h3>
                  <p className="mt-1 text-[11px] text-slate-400">Select a completed session to review its annotated footage.</p>
                </div>
                <span className="rounded border border-aqua/30 bg-aqua/10 px-2 py-1 text-[10px] font-mono text-aqua">{sessions.length} ACTIVE</span>
              </div>
              {sessions.map((session) => (
                <div key={session.analysis_id} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-border bg-slate-900/60 p-3">
                  <div className="min-w-0">
                    <div className="truncate text-sm font-medium text-white">{session.video_filename}</div>
                    <div className="mt-1 text-[10px] font-mono text-slate-400">{session.analysis_id} · {session.stage || session.status}</div>
                  </div>
                  {session.status === 'completed' ? (
                    <button onClick={() => selectSession(session.analysis_id)} className="rounded-lg bg-primary/20 px-3 py-2 text-xs text-primary transition hover:bg-primary hover:text-white">
                      <Play className="mr-1 inline h-3.5 w-3.5" />Review video
                    </button>
                  ) : (
                    <span className="text-xs text-slate-400">{session.status === 'processing' || session.status === 'queued' ? `Processing ${Math.round(session.progress * 100)}%` : session.status}</span>
                  )}
                </div>
              ))}
            </section>

            <section className="glass-panel rounded-2xl border border-border p-4 lg:col-span-4">
              <div className="mb-3 flex items-center justify-between">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-white">Detected incidents</h3>
                <button onClick={() => navigate('/alerts')} className="text-[11px] text-primary hover:underline">View all</button>
              </div>
              {data?.active_alerts?.length ? (
                <div className="max-h-80 space-y-2 overflow-y-auto">
                  {data.active_alerts.map((alert) => (
                    <div key={alert.id} className="rounded-lg border border-border bg-slate-900/60 p-2.5">
                      <div className="flex items-center gap-2 text-xs font-semibold text-white"><AlertTriangle className="h-3.5 w-3.5 text-amber-400" />{alert.title}</div>
                      <div className="mt-1 text-[11px] text-slate-400">{alert.zone} · {alert.time}{alert.object_id != null ? ` · Track #${alert.object_id}` : ''}</div>
                    </div>
                  ))}
                </div>
              ) : <div className="py-8 text-center text-xs text-slate-500">No events were detected in the active analyses.</div>}
            </section>
          </div>

          <div className="flex items-start gap-2 rounded-xl border border-border/70 bg-slate-900/40 p-3 text-[11px] text-slate-400">
            <ArrowRight className="mt-0.5 h-3.5 w-3.5 shrink-0 text-aqua" />Session files and results exist only for their configured backend lifetime; restarting the backend clears session metadata and invalidates media URLs.
          </div>
        </>
      )}
    </div>
  );
};

const Metric: React.FC<{ icon: React.ReactNode; label: string; value: number }> = ({ icon, label, value }) => (
  <div className="glass-panel rounded-xl border border-border p-4">
    <div className="mb-2 flex items-center justify-between text-[10px] font-mono tracking-wider text-slate-400"><span>{label}</span>{icon}</div>
    <div className="text-2xl font-bold tracking-tight text-white">{value}</div>
  </div>
);
