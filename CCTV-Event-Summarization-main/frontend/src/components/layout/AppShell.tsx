import React from 'react';
import { Outlet } from 'react-router-dom';
import { Sidebar } from './Sidebar';
import { TopBar } from './TopBar';

interface AppShellProps {
  activeAnalysisId?: string | null;
  criticalAlertCount?: number;
}

export const AppShell: React.FC<AppShellProps> = ({
  activeAnalysisId,
  criticalAlertCount = 0,
}) => {
  return (
    <div className="flex min-h-screen bg-background text-slate-100">
      {/* Fixed Sidebar */}
      <Sidebar activeAnalysisId={activeAnalysisId} />

      {/* Main Area */}
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <TopBar criticalAlertCount={criticalAlertCount} />

        <main className="flex-1 overflow-y-auto p-6">
          <div className="max-w-7xl mx-auto space-y-6">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
};

