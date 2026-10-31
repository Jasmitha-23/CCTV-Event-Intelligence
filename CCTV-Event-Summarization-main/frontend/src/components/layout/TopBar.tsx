import React, { useEffect, useState } from 'react';
import { Shield, Bell, Moon, User, CheckCircle2, AlertTriangle } from 'lucide-react';
import { HealthResponse } from '../../types';
import { api } from '../../api/client';

interface TopBarProps {
  criticalAlertCount?: number;
}

export const TopBar: React.FC<TopBarProps> = ({ criticalAlertCount = 0 }) => {
  const [time, setTime] = useState<string>('');
  const [date, setDate] = useState<string>('');
  const [health, setHealth] = useState<HealthResponse | null>(null);

  useEffect(() => {
    const updateClock = () => {
      const now = new Date();
      setTime(now.toTimeString().split(' ')[0]);
      setDate(
        now.toLocaleDateString('en-GB', {
          day: '2-digit',
          month: 'short',
          year: 'numeric',
        })
      );
    };
    updateClock();
    const interval = setInterval(updateClock, 1000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    api.getHealth()
      .then(setHealth)
      .catch(() => setHealth(null));
  }, []);

  return (
    <header className="h-16 border-b border-border bg-panel/80 backdrop-blur-md px-6 flex items-center justify-between sticky top-0 z-40">
      {/* Title & Subtitle with Official Shield */}
      <div className="flex items-center gap-3">
        <img
          src="/assets/sentinel-shield-transparent.png"
          alt="SENTINEL"
          className="w-8 h-8 object-contain"
        />
        <div>
          <h1 className="text-base font-bold tracking-tight text-white flex items-center gap-2">
            SENTINEL Security Command Center
            <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-primary/20 text-primary border border-primary/30">
              PRO v2.0
            </span>
          </h1>
          <p className="text-[11px] text-slate-400">AI-Powered Intelligent Surveillance & Temporal Intelligence Platform</p>
        </div>
      </div>

      {/* Right Controls */}
      <div className="flex items-center gap-5">
        {/* System Status Pill */}
        <div className="hidden md:flex items-center gap-2 px-3 py-1.5 rounded-full bg-slate-900/80 border border-slate-700/60 text-xs">
          <span className="w-2 h-2 rounded-full bg-emerald-400 shadow-[0_0_8px_#10b981]" />
          <span className="text-slate-400 font-mono">SYSTEM STATUS</span>
          <span className="text-emerald-400 font-medium">
            {health?.status === 'ok' ? 'All systems operational' : 'Online'}
          </span>
        </div>

        {/* Critical Alerts Badge */}
        {criticalAlertCount > 0 ? (
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-rose-500/15 border border-rose-500/40 text-xs font-semibold text-rose-400">
            <span className="flex h-2 w-2 relative">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-rose-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-2 w-2 bg-rose-500"></span>
            </span>
            <span className="w-4 h-4 rounded-full bg-rose-500 text-white flex items-center justify-center text-[10px]">
              {criticalAlertCount}
            </span>
            <span>CRITICAL ALERTS</span>
          </div>
        ) : (
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-emerald-500/10 border border-emerald-500/30 text-xs text-emerald-400">
            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
            <span>NO ACTIVE BREACHES</span>
          </div>
        )}

        {/* Live Clock */}
        <div className="hidden lg:flex flex-col items-end font-mono text-xs text-slate-300">
          <span className="font-semibold text-white tracking-wider">{time}</span>
          <span className="text-[10px] text-slate-400">{date}</span>
        </div>

        {/* Language selector & Theme icon */}
        <div className="flex items-center gap-2 border-l border-border pl-4">
          <button className="text-xs font-mono text-slate-300 px-2 py-1 rounded bg-slate-800 hover:bg-slate-700 transition">
            EN
          </button>
          <button className="text-slate-400 hover:text-white p-1.5 rounded hover:bg-slate-800 transition">
            <Moon className="w-4 h-4" />
          </button>
        </div>

        {/* User profile */}
        <div className="flex items-center gap-3 border-l border-border pl-4">
          <div className="w-8 h-8 rounded-full bg-slate-800 border border-slate-600 flex items-center justify-center text-primary">
            <User className="w-4 h-4" />
          </div>
          <div className="hidden sm:block text-left text-xs">
            <div className="font-medium text-white">Administrator</div>
            <div className="text-[10px] text-slate-400">Security Manager</div>
          </div>
        </div>
      </div>
    </header>
  );
};

