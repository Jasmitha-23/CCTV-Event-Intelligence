import React from 'react';
import { Settings, Shield, Sliders, Check } from 'lucide-react';

export const SettingsPage: React.FC = () => {
  const rois = [
    {
      name: 'Entrance_Area',
      color: '#51e0c3',
      polygon: '[(0, 240), (380, 240), (380, 720), (0, 720)]',
      description: 'Monitors incoming/outgoing pedestrian trajectories through the entryway boundary.',
    },
    {
      name: 'Main_Area',
      color: '#6d7cff',
      polygon: '[(380, 120), (1050, 120), (1050, 720), (380, 720)]',
      description: 'Central floor region for crowd density and lingering/loitering detection.',
    },
    {
      name: 'Restricted_Area',
      color: '#ff5e7e',
      polygon: '[(1050, 180), (1280, 180), (1280, 720), (1050, 720)]',
      description: 'High-security zone. Any ground-contact foot point fires an immediate critical intrusion alert.',
    },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white tracking-tight flex items-center gap-2">
          <Settings className="w-5 h-5 text-slate-300" />
          Camera Configuration & Spatial ROIs
        </h2>
        <p className="text-xs text-slate-400">
          Configured regions of interest scale dynamically from the 1280 × 720 reference layout to
          any source footage resolution.
        </p>
      </div>

      <div className="glass-panel p-5 rounded-2xl border border-border space-y-4">
        <h3 className="text-sm font-semibold text-white">Spatial Regions of Interest (config.py)</h3>

        <div className="space-y-3">
          {rois.map((roi) => (
            <div
              key={roi.name}
              className="p-4 rounded-xl border border-border bg-slate-900/60 space-y-2"
            >
              <div className="flex items-center justify-between">
                <span
                  className="font-mono text-xs font-bold px-2 py-0.5 rounded"
                  style={{
                    backgroundColor: `${roi.color}20`,
                    color: roi.color,
                    border: `1px solid ${roi.color}40`,
                  }}
                >
                  📍 {roi.name.replace('_', ' ')}
                </span>
                <span className="text-[10px] font-mono text-slate-400">Reference: 1280 × 720</span>
              </div>
              <p className="text-xs text-slate-300">{roi.description}</p>
              <div className="p-2 rounded-lg bg-black text-slate-400 font-mono text-[11px]">
                {roi.polygon}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

