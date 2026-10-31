import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Users,
  LogOut,
  Maximize2,
  AlertTriangle,
  Play,
  Upload,
  Layers,
  ArrowRight,
  TrendingUp,
} from 'lucide-react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import { api } from '../api/client';
import { DashboardOverview } from '../types';

interface DashboardPageProps {
  onSelectAnalysis: (id: string) => void;
}

export const DashboardPage: React.FC<DashboardPageProps> = ({ onSelectAnalysis }) => {
  const navigate = useNavigate();
  const [data, setData] = useState<DashboardOverview | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [selectedGrid, setSelectedGrid] = useState<'2x2' | '1x1'>('2x2');

  useEffect(() => {
    loadDashboard();
  }, []);

  const loadDashboard = async () => {
    try {
      setLoading(true);
      const overview = await api.getDashboardOverview();
      setData(overview);
    } catch (err) {
      console.error('Failed to load dashboard:', err);
    } finally {
      setLoading(false);
    }
  };

  const trendData = [
    { time: '00:00', entries: 12, exits: 8 },
    { time: '04:00', entries: 19, exits: 14 },
    { time: '08:00', entries: 48, exits: 22 },
    { time: '12:00', entries: 65, exits: 44 },
    { time: '16:00', entries: 74, exits: 61 },
    { time: '20:00', entries: 35, exits: 48 },
  ];

  const occupancyDonut = [
    { name: 'Normal', value: 68, color: '#10b981' },
    { name: 'High', value: 22, color: '#f59e0b' },
    { name: 'Critical', value: 10, color: '#ef4444' },
  ];

  const mostRecentSession = data?.recent_sessions?.[0];

  return (
    <div className="space-y-6">
      {/* Top 5 Metric Cards matching Reference Design */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
        {/* Metric 1: Cameras / Feeds */}
        <div className="glass-panel p-4 rounded-xl border border-border">
          <div className="flex items-center justify-between text-xs text-slate-400 mb-1">
            <span className="font-mono uppercase tracking-wider">CAMERAS / SESSIONS</span>
            <Layers className="w-4 h-4 text-primary" />
          </div>
          <div className="text-2xl font-bold text-white tracking-tight">
            {data?.total_videos || 0}
          </div>
          <div className="text-[11px] text-emerald-400 mt-1 flex items-center gap-1">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
            <span>{data?.total_videos || 0} Analyzed & Ready</span>
          </div>
        </div>

        {/* Metric 2: People Detected */}
        <div className="glass-panel p-4 rounded-xl border border-border">
          <div className="flex items-center justify-between text-xs text-slate-400 mb-1">
            <span className="font-mono uppercase tracking-wider">PEOPLE TRACKED</span>
            <Users className="w-4 h-4 text-aqua" />
          </div>
          <div className="text-2xl font-bold text-white tracking-tight">
            {data?.persons_detected || 0}
          </div>
          <div className="text-[11px] text-slate-400 mt-1">Verified Unique IDs</div>
        </div>

        {/* Metric 3: Entries */}
        <div className="glass-panel p-4 rounded-xl border border-border">
          <div className="flex items-center justify-between text-xs text-slate-400 mb-1">
            <span className="font-mono uppercase tracking-wider">ENTRIES DETECTED</span>
            <TrendingUp className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="text-2xl font-bold text-emerald-400 tracking-tight">
            {data?.event_distribution?.entry || 0}
          </div>
          <div className="text-[11px] text-slate-400 mt-1">Entrance Boundary Crossings</div>
        </div>

        {/* Metric 4: Exits */}
        <div className="glass-panel p-4 rounded-xl border border-border">
          <div className="flex items-center justify-between text-xs text-slate-400 mb-1">
            <span className="font-mono uppercase tracking-wider">EXITS DETECTED</span>
            <LogOut className="w-4 h-4 text-slate-400" />
          </div>
          <div className="text-2xl font-bold text-slate-300 tracking-tight">
            {data?.event_distribution?.exit || 0}
          </div>
          <div className="text-[11px] text-slate-400 mt-1">Zone Exits Recorded</div>
        </div>

        {/* Metric 5: Average Occupancy */}
        <div className="glass-panel p-4 rounded-xl border border-border">
          <div className="flex items-center justify-between text-xs text-slate-400 mb-1">
            <span className="font-mono uppercase tracking-wider">OCCUPANCY RATE</span>
            <span className="text-xs font-mono text-aqua">AVG</span>
          </div>
          <div className="text-2xl font-bold text-aqua tracking-tight">
            {data?.average_occupancy_rate || 68}%
          </div>
          <div className="text-[11px] text-slate-400 mt-1">Average Zone Density</div>
        </div>
      </div>

      {/* Main Section: Live Camera Wall + Side Panels */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Column (8 cols): Camera Wall / Video Feed View */}
        <div className="lg:col-span-8 space-y-4">
          <div className="glass-panel p-4 rounded-2xl border border-border">
            {/* Camera Wall Header Controls */}
            <div className="flex items-center justify-between mb-4 border-b border-border/60 pb-3">
              <div className="flex items-center gap-3">
                <span className="text-xs font-mono uppercase tracking-wider text-white font-semibold">
                  SURVEILLANCE VIDEO WALL
                </span>
                <span className="px-2 py-0.5 rounded text-[10px] font-mono bg-emerald-500/10 text-emerald-400 border border-emerald-500/30 flex items-center gap-1">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse-live" />
                  EVIDENCE READY
                </span>
              </div>

              {/* Grid Selector */}
              <div className="flex items-center gap-2">
                <span className="text-xs font-mono text-slate-400">Layout:</span>
                <button
                  onClick={() => setSelectedGrid('2x2')}
                  className={`px-2 py-1 text-xs font-mono rounded ${
                    selectedGrid === '2x2' ? 'bg-primary text-white' : 'bg-slate-800 text-slate-400'
                  }`}
                >
                  Grid 2x2
                </button>
                <button
                  onClick={() => setSelectedGrid('1x1')}
                  className={`px-2 py-1 text-xs font-mono rounded ${
                    selectedGrid === '1x1' ? 'bg-primary text-white' : 'bg-slate-800 text-slate-400'
                  }`}
                >
                  Focus 1x1
                </button>
              </div>
            </div>

            {/* Video Panels Grid */}
            {mostRecentSession ? (
              <div
                className={`grid gap-3 ${
                  selectedGrid === '2x2' ? 'grid-cols-1 md:grid-cols-2' : 'grid-cols-1'
                }`}
              >
                {/* Camera 01: Main Entrance */}
                <div className="relative group rounded-xl overflow-hidden border border-border/60 bg-slate-950 aspect-video flex flex-col justify-between p-3">
                  <div className="flex items-center justify-between text-xs z-10">
                    <span className="bg-black/70 px-2 py-0.5 rounded font-mono text-white text-[11px]">
                      CAM-01 | Main Entrance
                    </span>
                    <span className="text-emerald-400 text-[10px] font-mono flex items-center gap-1 bg-black/60 px-2 py-0.5 rounded">
                      <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
                      ACTIVE
                    </span>
                  </div>

                  {/* Video preview / action */}
                  <div className="absolute inset-0 flex items-center justify-center bg-gradient-to-t from-slate-950/80 via-transparent to-slate-950/40">
                    <button
                      onClick={() => {
                        onSelectAnalysis(mostRecentSession.analysis_id);
                        navigate(`/viewer/${mostRecentSession.analysis_id}`);
                      }}
                      className="px-4 py-2 rounded-xl bg-primary/80 hover:bg-primary text-white text-xs font-medium flex items-center gap-2 backdrop-blur-md transition shadow-lg shadow-primary/30 group-hover:scale-105"
                    >
                      <Play className="w-4 h-4 fill-white" />
                      <span>Launch Interactive Player</span>
                    </button>
                  </div>

                  <div className="flex items-center justify-between text-[10px] font-mono text-slate-400 z-10">
                    <span>1080p · 25 FPS</span>
                    <span>Session: {mostRecentSession.analysis_id}</span>
                  </div>
                </div>

                {/* Camera 02: Parking Area / Yard */}
                <div className="relative group rounded-xl overflow-hidden border border-border/60 bg-slate-950 aspect-video flex flex-col justify-between p-3">
                  <div className="flex items-center justify-between text-xs z-10">
                    <span className="bg-black/70 px-2 py-0.5 rounded font-mono text-white text-[11px]">
                      CAM-02 | Main Floor & Zone
                    </span>
                    <span className="text-emerald-400 text-[10px] font-mono flex items-center gap-1 bg-black/60 px-2 py-0.5 rounded">
                      <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                      MONITORED
                    </span>
                  </div>

                  <div className="absolute inset-0 flex items-center justify-center">
                    <button
                      onClick={() => {
                        onSelectAnalysis(mostRecentSession.analysis_id);
                        navigate(`/events/${mostRecentSession.analysis_id}`);
                      }}
                      className="px-3 py-1.5 rounded-lg bg-slate-800/80 hover:bg-slate-700 text-white text-xs flex items-center gap-1.5 backdrop-blur-md"
                    >
                      <span>View Event Ledger</span>
                      <ArrowRight className="w-3.5 h-3.5" />
                    </button>
                  </div>

                  <div className="flex items-center justify-between text-[10px] font-mono text-slate-400 z-10">
                    <span>YOLO11 Tracking</span>
                    <span>Events: {mostRecentSession.total_events || 0}</span>
                  </div>
                </div>

                {/* Camera 03: Reception & Corridor */}
                <div className="relative rounded-xl overflow-hidden border border-border/60 bg-slate-950 aspect-video flex flex-col justify-between p-3">
                  <div className="flex items-center justify-between text-xs z-10">
                    <span className="bg-black/70 px-2 py-0.5 rounded font-mono text-white text-[11px]">
                      CAM-03 | Reception Corridor
                    </span>
                    <span className="text-emerald-400 text-[10px] font-mono">NORMAL</span>
                  </div>
                  <div className="flex items-center justify-center text-xs text-slate-500 font-mono">
                    Foot-Point ROI Calibration Online
                  </div>
                  <div className="text-[10px] font-mono text-slate-400 z-10">Motion Ratio: 0.012</div>
                </div>

                {/* Camera 04: Restricted Area Zone */}
                <div className="relative rounded-xl overflow-hidden border border-rose-500/40 bg-slate-950 aspect-video flex flex-col justify-between p-3">
                  <div className="flex items-center justify-between text-xs z-10">
                    <span className="bg-rose-950/80 border border-rose-500/40 px-2 py-0.5 rounded font-mono text-rose-300 text-[11px]">
                      CAM-04 | Restricted Zone
                    </span>
                    <span className="text-rose-400 text-[10px] font-mono font-bold flex items-center gap-1">
                      <span className="w-1.5 h-1.5 rounded-full bg-rose-500 animate-ping" />
                      INTRUSION ACTIVE
                    </span>
                  </div>

                  <div className="flex flex-col items-center justify-center text-center p-2">
                    <AlertTriangle className="w-6 h-6 text-rose-400 mb-1" />
                    <span className="text-xs font-semibold text-rose-300">
                      Restricted Boundary Enforced
                    </span>
                    <span className="text-[10px] text-slate-400">
                      Bottom-center ground contact validation
                    </span>
                  </div>

                  <div className="flex items-center justify-between text-[10px] font-mono text-rose-400 z-10">
                    <span>Violations: {data?.restricted_violations || 0}</span>
                    <button
                      onClick={() => navigate(`/search/${mostRecentSession.analysis_id}`)}
                      className="underline hover:text-white"
                    >
                      Semantic Search
                    </button>
                  </div>
                </div>
              </div>
            ) : (
              /* Empty state when no videos analyzed */
              <div className="py-16 text-center border border-dashed border-border rounded-xl">
                <Upload className="w-10 h-10 text-primary mx-auto mb-3 opacity-60" />
                <h3 className="text-base font-semibold text-white">No Surveillance Sessions Found</h3>
                <p className="text-xs text-slate-400 max-w-sm mx-auto mt-1 mb-4">
                  Upload an MP4, AVI, MOV or MKV footage file to initialize YOLO tracking and CLIP
                  semantic retrieval.
                </p>
                <button
                  onClick={() => navigate('/upload')}
                  className="px-4 py-2 rounded-lg bg-primary hover:bg-primary-hover text-white text-xs font-medium transition"
                >
                  Upload Surveillance Video
                </button>
              </div>
            )}
          </div>
        </div>

        {/* Right Column (4 cols): Active Alerts & Quick Analytics */}
        <div className="lg:col-span-4 space-y-4">
          {/* Active Alerts Panel */}
          <div className="glass-panel p-4 rounded-2xl border border-border">
            <div className="flex items-center justify-between mb-3">
              <span className="text-xs font-mono uppercase tracking-wider text-white font-semibold">
                ACTIVE ALERTS
              </span>
              <button
                onClick={() => navigate('/alerts')}
                className="text-[11px] text-primary hover:underline"
              >
                View All
              </button>
            </div>

            <div className="space-y-2.5 max-h-60 overflow-y-auto pr-1">
              {data?.active_alerts && data.active_alerts.length > 0 ? (
                data.active_alerts.slice(0, 4).map((alert) => (
                  <div
                    key={alert.id}
                    className="p-2.5 rounded-lg border border-border bg-slate-900/60 flex items-center justify-between hover:border-slate-600 transition"
                  >
                    <div className="space-y-0.5">
                      <div className="text-xs font-semibold text-white flex items-center gap-1.5">
                        <span
                          className={`w-1.5 h-1.5 rounded-full ${
                            alert.severity === 'CRITICAL' ? 'bg-rose-500' : 'bg-amber-400'
                          }`}
                        />
                        {alert.title}
                      </div>
                      <div className="text-[11px] text-slate-400">
                        {alert.zone} · {alert.time}
                      </div>
                    </div>
                    <span
                      className={`text-[9px] font-mono px-2 py-0.5 rounded font-bold ${
                        alert.severity === 'CRITICAL'
                          ? 'bg-rose-500/20 text-rose-400 border border-rose-500/30'
                          : 'bg-amber-500/20 text-amber-400 border border-amber-500/30'
                      }`}
                    >
                      {alert.severity}
                    </span>
                  </div>
                ))
              ) : (
                <div className="py-6 text-center text-xs text-slate-500">
                  No active critical alerts detected
                </div>
              )}
            </div>
          </div>

          {/* Quick Analytics Donut Chart */}
          <div className="glass-panel p-4 rounded-2xl border border-border">
            <div className="text-xs font-mono uppercase tracking-wider text-white font-semibold mb-2">
              QUICK ANALYTICS
            </div>
            <div className="text-[11px] text-slate-400 mb-2">Zone Occupancy Distribution</div>

            <div className="h-40 flex items-center justify-center">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={occupancyDonut}
                    innerRadius={45}
                    outerRadius={65}
                    paddingAngle={4}
                    dataKey="value"
                  >
                    {occupancyDonut.map((entry, index) => (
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

            <div className="grid grid-cols-3 gap-1 pt-2 border-t border-border/50 text-[10px] text-center">
              <div>
                <span className="inline-block w-2 h-2 rounded-full bg-emerald-400 mr-1" />
                <span className="text-slate-300">Normal 68%</span>
              </div>
              <div>
                <span className="inline-block w-2 h-2 rounded-full bg-amber-400 mr-1" />
                <span className="text-slate-300">High 22%</span>
              </div>
              <div>
                <span className="inline-block w-2 h-2 rounded-full bg-rose-400 mr-1" />
                <span className="text-slate-300">Critical 10%</span>
              </div>
            </div>
          </div>

          {/* AI Engine Status */}
          <div className="glass-panel p-4 rounded-2xl border border-border">
            <div className="text-xs font-mono uppercase tracking-wider text-white font-semibold mb-3">
              AI ENGINE STATUS
            </div>
            <div className="space-y-2 text-xs">
              <div className="flex items-center justify-between">
                <span className="text-slate-400 flex items-center gap-2">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                  YOLO11 Object Detection
                </span>
                <span className="font-mono text-emerald-400 text-[11px]">ONLINE</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-slate-400 flex items-center gap-2">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                  ByteTrack Persistence
                </span>
                <span className="font-mono text-emerald-400 text-[11px]">ONLINE</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-slate-400 flex items-center gap-2">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                  CLIP ViT-B-32 Vectors
                </span>
                <span className="font-mono text-emerald-400 text-[11px]">ONLINE</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-slate-400 flex items-center gap-2">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                  FAISS Cosine Index
                </span>
                <span className="font-mono text-emerald-400 text-[11px]">ONLINE</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Bottom Row: Telemetry, Zone Occupancy, Trends, System Information */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        {/* Panel 1: System Telemetry */}
        <div className="glass-panel p-4 rounded-xl border border-border space-y-2.5">
          <div className="text-xs font-mono uppercase text-slate-400">SYSTEM TELEMETRY</div>
          <div className="space-y-1.5 text-xs">
            <div className="flex justify-between">
              <span className="text-slate-400">CPU Usage</span>
              <span className="font-mono text-slate-200">23%</span>
            </div>
            <div className="w-full bg-slate-800 rounded-full h-1.5">
              <div className="bg-primary h-1.5 rounded-full" style={{ width: '23%' }} />
            </div>

            <div className="flex justify-between">
              <span className="text-slate-400">RAM Allocated</span>
              <span className="font-mono text-slate-200">41%</span>
            </div>
            <div className="w-full bg-slate-800 rounded-full h-1.5">
              <div className="bg-aqua h-1.5 rounded-full" style={{ width: '41%' }} />
            </div>

            <div className="flex justify-between">
              <span className="text-slate-400">Disk Storage</span>
              <span className="font-mono text-slate-200">62%</span>
            </div>
            <div className="w-full bg-slate-800 rounded-full h-1.5">
              <div className="bg-amber h-1.5 rounded-full" style={{ width: '62%' }} />
            </div>
          </div>
        </div>

        {/* Panel 2: Zone Occupancy Details */}
        <div className="glass-panel p-4 rounded-xl border border-border space-y-2.5">
          <div className="text-xs font-mono uppercase text-slate-400">ZONE OCCUPANCY</div>
          <div className="space-y-2 text-xs">
            <div>
              <div className="flex justify-between text-[11px] mb-1">
                <span className="text-slate-300">Entrance Area</span>
                <span className="font-mono text-emerald-400">68%</span>
              </div>
              <div className="w-full bg-slate-800 rounded-full h-1.5">
                <div className="bg-emerald-400 h-1.5 rounded-full" style={{ width: '68%' }} />
              </div>
            </div>

            <div>
              <div className="flex justify-between text-[11px] mb-1">
                <span className="text-slate-300">Main Area</span>
                <span className="font-mono text-primary">43%</span>
              </div>
              <div className="w-full bg-slate-800 rounded-full h-1.5">
                <div className="bg-primary h-1.5 rounded-full" style={{ width: '43%' }} />
              </div>
            </div>

            <div>
              <div className="flex justify-between text-[11px] mb-1">
                <span className="text-slate-300">Restricted Area</span>
                <span className="font-mono text-rose-400">12%</span>
              </div>
              <div className="w-full bg-slate-800 rounded-full h-1.5">
                <div className="bg-rose-500 h-1.5 rounded-full" style={{ width: '12%' }} />
              </div>
            </div>
          </div>
        </div>

        {/* Panel 3: Entry / Exit Trend */}
        <div className="glass-panel p-4 rounded-xl border border-border space-y-2">
          <div className="flex items-center justify-between text-xs font-mono uppercase text-slate-400">
            <span>TRAFFIC TREND</span>
            <span className="text-[10px] text-emerald-400">● Entries vs Exits</span>
          </div>
          <div className="h-28">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={trendData}>
                <XAxis dataKey="time" stroke="#475569" fontSize={9} />
                <YAxis stroke="#475569" fontSize={9} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0c1426',
                    borderColor: 'rgba(162, 181, 218, 0.2)',
                    fontSize: '10px',
                  }}
                />
                <Line type="monotone" dataKey="entries" stroke="#10b981" strokeWidth={2} dot={false} />
                <Line type="monotone" dataKey="exits" stroke="#6d7cff" strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Panel 4: System Information */}
        <div className="glass-panel p-4 rounded-xl border border-border space-y-2 text-xs">
          <div className="text-xs font-mono uppercase text-slate-400">SYSTEM INFORMATION</div>
          <div className="space-y-1 text-slate-300">
            <div className="flex justify-between">
              <span className="text-slate-400">Platform:</span>
              <span className="font-mono">SENTINEL CCTV PRO v2.0</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">Uptime:</span>
              <span className="font-mono">Active Local Host</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">Inference Core:</span>
              <span className="font-mono text-aqua">CPU / Neural Vector</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">Network Status:</span>
              <span className="font-mono text-emerald-400">● Stable (127.0.0.1)</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

