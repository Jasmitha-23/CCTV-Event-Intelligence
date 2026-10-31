import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  BarChart3,
  TrendingUp,
  Cpu,
  Clock,
  PieChart as PieIcon,
  ShieldCheck,
  Zap,
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import { api } from '../api/client';
import { AnalyticsResponse } from '../types';

interface AnalyticsPageProps {
  onSelectAnalysis: (id: string) => void;
}

export const AnalyticsPage: React.FC<AnalyticsPageProps> = ({ onSelectAnalysis }) => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [activeId, setActiveId] = useState<string>(id || '');
  const [analytics, setAnalytics] = useState<AnalyticsResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);

  useEffect(() => {
    if (id) {
      setActiveId(id);
      onSelectAnalysis(id);
      loadAnalytics(id);
    } else {
      api.listAnalyses().then((list) => {
        const completed = list.find((a) => a.status === 'completed');
        if (completed) {
          setActiveId(completed.analysis_id);
          navigate(`/analytics/${completed.analysis_id}`, { replace: true });
        } else {
          setLoading(false);
        }
      });
    }
  }, [id]);

  const loadAnalytics = async (analysisId: string) => {
    try {
      setLoading(true);
      const data = await api.getAnalytics(analysisId);
      setAnalytics(data);
    } catch (err) {
      console.error('Failed to load analytics:', err);
    } finally {
      setLoading(false);
    }
  };

  const typeBarData = analytics
    ? Object.entries(analytics.event_type_distribution).map(([key, val]) => ({
        name: key.replace('_', ' ').toUpperCase(),
        count: val,
      }))
    : [];

  const COLORS = ['#6d7cff', '#51e0c3', '#fbb040', '#ff5e7e', '#a855f7'];

  const roiPieData = analytics
    ? Object.entries(analytics.roi_distribution).map(([key, val], idx) => ({
        name: key.replace('_', ' '),
        value: val,
        color: COLORS[idx % COLORS.length],
      }))
    : [];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h2 className="text-xl font-bold text-white tracking-tight flex items-center gap-2">
          <BarChart3 className="w-5 h-5 text-primary" />
          Analytics & Pipeline Intelligence
        </h2>
        <p className="text-xs text-slate-400">
          Telemetry metrics, event distribution, temporal density, and compute efficiency
        </p>
      </div>

      {loading ? (
        <div className="py-20 text-center font-mono text-xs text-slate-400">
          Computing analytics data...
        </div>
      ) : analytics ? (
        <div className="space-y-6">
          {/* Top Performance Metric Cards */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="glass-panel p-4 rounded-xl border border-border">
              <div className="flex items-center justify-between text-xs text-slate-400 mb-1">
                <span>TOTAL EVENTS</span>
                <TrendingUp className="w-4 h-4 text-primary" />
              </div>
              <div className="text-2xl font-bold text-white">{analytics.total_events}</div>
              <div className="text-[10px] text-slate-500 mt-1">Verified state transitions</div>
            </div>

            <div className="glass-panel p-4 rounded-xl border border-border">
              <div className="flex items-center justify-between text-xs text-slate-400 mb-1">
                <span>PERSONS TRACKED</span>
                <ShieldCheck className="w-4 h-4 text-aqua" />
              </div>
              <div className="text-2xl font-bold text-aqua">{analytics.persons_tracked}</div>
              <div className="text-[10px] text-slate-500 mt-1">ByteTrack persistent tracks</div>
            </div>

            <div className="glass-panel p-4 rounded-xl border border-border">
              <div className="flex items-center justify-between text-xs text-slate-400 mb-1">
                <span>COMPUTE SAVINGS</span>
                <Zap className="w-4 h-4 text-emerald-400" />
              </div>
              <div className="text-2xl font-bold text-emerald-400">
                {(analytics.motion_efficiency * 100).toFixed(1)}%
              </div>
              <div className="text-[10px] text-slate-500 mt-1">Static frames bypassed</div>
            </div>

            <div className="glass-panel p-4 rounded-xl border border-border">
              <div className="flex items-center justify-between text-xs text-slate-400 mb-1">
                <span>PROCESSING TIME</span>
                <Clock className="w-4 h-4 text-amber" />
              </div>
              <div className="text-2xl font-bold text-amber">
                {analytics.processing_seconds.toFixed(1)}s
              </div>
              <div className="text-[10px] text-slate-500 mt-1">End-to-end inference latency</div>
            </div>
          </div>

          {/* Charts Row */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Chart 1: Event Type Breakdown */}
            <div className="glass-panel p-5 rounded-2xl border border-border space-y-3">
              <div className="text-xs font-mono uppercase text-slate-400">
                EVENT TYPE DISTRIBUTION
              </div>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={typeBarData}>
                    <XAxis dataKey="name" stroke="#64748b" fontSize={10} />
                    <YAxis stroke="#64748b" fontSize={10} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#0c1426',
                        borderColor: 'rgba(162, 181, 218, 0.2)',
                        fontSize: '11px',
                      }}
                    />
                    <Bar dataKey="count" fill="#6d7cff" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Chart 2: Zone Distribution */}
            <div className="glass-panel p-5 rounded-2xl border border-border space-y-3">
              <div className="text-xs font-mono uppercase text-slate-400">
                REGION OF INTEREST (ROI) DISTRIBUTION
              </div>
              <div className="h-64 flex items-center justify-center">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={roiPieData}
                      dataKey="value"
                      nameKey="name"
                      cx="50%"
                      cy="50%"
                      outerRadius={80}
                      label={({ name, percent }) => `${name} (${((percent || 0) * 100).toFixed(0)}%)`}
                    >
                      {roiPieData.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={entry.color} />
                      ))}
                    </Pie>
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#0c1426',
                        borderColor: 'rgba(162, 181, 218, 0.2)',
                        fontSize: '11px',
                      }}
                    />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </div>
      ) : (
        <div className="py-16 text-center text-xs text-slate-500">
          No analytics data available for this session.
        </div>
      )}
    </div>
  );
};
