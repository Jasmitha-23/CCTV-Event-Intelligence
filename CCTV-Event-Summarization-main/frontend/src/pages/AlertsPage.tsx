import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AlertOctagon, AlertTriangle, ShieldAlert, CheckCircle2, Play, Clock } from 'lucide-react';
import { api } from '../api/client';
import { DashboardOverview } from '../types';

export const AlertsPage: React.FC = () => {
  const navigate = useNavigate();
  const [data, setData] = useState<DashboardOverview | null>(null);
  const [loading, setLoading] = useState<boolean>(true);

  useEffect(() => {
    api.getDashboardOverview()
      .then(setData)
      .catch((err) => console.error(err))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white tracking-tight flex items-center gap-2">
          <AlertOctagon className="w-5 h-5 text-rose-500" />
          Security Incidents & Breaches
        </h2>
        <p className="text-xs text-slate-400">
          Real-time and chronological security alerts, restricted zone violations, and loitering warnings
        </p>
      </div>

      {loading ? (
        <div className="py-20 text-center font-mono text-xs text-slate-400">Loading alerts...</div>
      ) : data?.active_alerts && data.active_alerts.length > 0 ? (
        <div className="space-y-3">
          {data.active_alerts.map((alert) => (
            <div
              key={alert.id}
              className={`p-4 rounded-xl border flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 ${
                alert.severity === 'CRITICAL'
                  ? 'bg-rose-950/20 border-rose-500/40 text-rose-300'
                  : 'bg-amber-950/20 border-amber-500/40 text-amber'
              }`}
            >
              <div className="flex items-center gap-3">
                <div
                  className={`p-2 rounded-lg ${
                    alert.severity === 'CRITICAL'
                      ? 'bg-rose-500/20 text-rose-400'
                      : 'bg-amber-500/20 text-amber'
                  }`}
                >
                  <AlertTriangle className="w-5 h-5" />
                </div>
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-bold text-white">{alert.title}</span>
                    <span
                      className={`text-[9px] font-mono px-2 py-0.5 rounded font-bold ${
                        alert.severity === 'CRITICAL'
                          ? 'bg-rose-500/30 text-rose-300 border border-rose-500/40'
                          : 'bg-amber-500/30 text-amber border border-amber-500/40'
                      }`}
                    >
                      {alert.severity}
                    </span>
                  </div>
                  <div className="text-xs text-slate-400 mt-1">
                    Zone: <strong className="text-slate-200">{alert.zone}</strong>
                    {alert.object_id && (
                      <span className="ml-2">· Target ID: #{alert.object_id}</span>
                    )}
                    {alert.confidence && (
                      <span className="ml-2">· Conf: {(alert.confidence * 100).toFixed(0)}%</span>
                    )}
                  </div>
                </div>
              </div>

              <div className="flex items-center gap-3 font-mono text-xs">
                <span className="text-aqua font-bold flex items-center gap-1">
                  <Clock className="w-3.5 h-3.5" />
                  {alert.time}
                </span>
                <button
                  onClick={() => navigate('/')}
                  className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-white text-xs font-sans transition"
                >
                  Locate Feed
                </button>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="p-12 text-center rounded-2xl border border-dashed border-border space-y-2">
          <CheckCircle2 className="w-8 h-8 text-emerald-400 mx-auto" />
          <h3 className="text-sm font-semibold text-white">No Analysis Alerts Available</h3>
          <p className="text-xs text-slate-400">Upload and analyze a video to generate event alerts for this temporary session.</p>
        </div>
      )}
    </div>
  );
};

