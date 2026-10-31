import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  Video,
  ListFilter,
  Sparkles,
  Search,
  FileText,
  AlertOctagon,
  Cpu,
  Settings,
  ShieldAlert,
  UploadCloud,
  BarChart3,
} from 'lucide-react';

interface SidebarProps {
  activeAnalysisId?: string | null;
}

export const Sidebar: React.FC<SidebarProps> = ({ activeAnalysisId }) => {
  const navSection = (title: string, items: Array<{ to: string; label: string; icon: any }>) => (
    <div className="mb-6">
      <div className="text-[10px] font-mono tracking-wider text-slate-500 uppercase px-4 mb-2">
        {title}
      </div>
      <div className="space-y-1">
        {items.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            className={({ isActive }) =>
              `flex items-center gap-3 px-4 py-2.5 rounded-lg text-sm transition-all duration-150 ${
                isActive
                  ? 'bg-primary/15 text-primary font-medium border border-primary/30 shadow-[0_0_12px_rgba(109,124,255,0.15)]'
                  : 'text-slate-400 hover:text-white hover:bg-slate-800/60'
              }`
            }
          >
            <item.icon className="w-4 h-4 flex-shrink-0" />
            <span>{item.label}</span>
          </NavLink>
        ))}
      </div>
    </div>
  );

  return (
    <aside className="w-64 border-r border-border bg-[#0a1020] flex flex-col justify-between h-screen sticky top-0 overflow-y-auto">
      <div>
        {/* Official Brand Header */}
        <div className="p-4 border-b border-border bg-[#090f1e]/90">
          <NavLink to="/" className="block group">
            <img
              src="/assets/sentinel-logo-dark.png"
              alt="SENTINEL Intelligence"
              className="w-full h-auto object-contain max-h-16 transition-transform group-hover:scale-[1.02]"
              onError={(e) => {
                // Fallback to original jpg if dark png fails
                (e.target as HTMLImageElement).src = '/assets/sentinel-logo.jpg';
              }}
            />
          </NavLink>
        </div>

        {/* Navigation Sections */}
        <div className="p-3">
          {navSection('MONITORING', [
            { to: '/', label: 'Dashboard', icon: LayoutDashboard },
            {
              to: activeAnalysisId ? `/viewer/${activeAnalysisId}` : '/viewer',
              label: 'Video Player',
              icon: Video,
            },
            {
              to: activeAnalysisId ? `/events/${activeAnalysisId}` : '/events',
              label: 'Event Ledger',
              icon: ListFilter,
            },
          ])}

          {navSection('AI INGESTION & SEARCH', [
            { to: '/upload', label: 'Upload & Ingest', icon: UploadCloud },
            {
              to: activeAnalysisId ? `/search/${activeAnalysisId}` : '/search',
              label: 'Semantic Search',
              icon: Search,
            },
            {
              to: activeAnalysisId ? `/summary/${activeAnalysisId}` : '/summary',
              label: 'AI Activity Summary',
              icon: Sparkles,
            },
            {
              to: activeAnalysisId ? `/analytics/${activeAnalysisId}` : '/analytics',
              label: 'Analytics & Trends',
              icon: BarChart3,
            },
          ])}

          {navSection('OPERATIONS', [
            {
              to: activeAnalysisId ? `/reports/${activeAnalysisId}` : '/reports',
              label: 'Exports & Evidence',
              icon: FileText,
            },
            { to: '/alerts', label: 'Incidents & Alerts', icon: AlertOctagon },
          ])}

          {navSection('SYSTEM', [
            { to: '/engine', label: 'AI Engine Status', icon: Cpu },
            { to: '/settings', label: 'Settings & ROIs', icon: Settings },
          ])}
        </div>
      </div>

      {/* Footer Info */}
      <div className="p-4 border-t border-border bg-[#080d1a] text-xs text-slate-500">
        <div className="flex items-center justify-between font-mono mb-1 text-[11px]">
          <span>CORE ENGINE</span>
          <span className="text-emerald-400">YOLO11 + CLIP</span>
        </div>
        <div className="text-[10px] text-slate-600">SENTINEL Surveillance v2.0</div>
      </div>
    </aside>
  );
};

