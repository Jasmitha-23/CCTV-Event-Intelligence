import React, { useState, useEffect } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AppShell } from './components/layout/AppShell';
import { DashboardPage } from './pages/DashboardPage';
import { UploadPage } from './pages/UploadPage';
import { VideoViewerPage } from './pages/VideoViewerPage';
import { EventsPage } from './pages/EventsPage';
import { SemanticSearchPage } from './pages/SemanticSearchPage';
import { SummaryPage } from './pages/SummaryPage';
import { AnalyticsPage } from './pages/AnalyticsPage';
import { ReportsPage } from './pages/ReportsPage';
import { AlertsPage } from './pages/AlertsPage';
import { EnginePage } from './pages/EnginePage';
import { SettingsPage } from './pages/SettingsPage';
import { api } from './api/client';

export const App: React.FC = () => {
  const [activeAnalysisId, setActiveAnalysisId] = useState<string | null>(null);
  const [criticalAlertCount, setCriticalAlertCount] = useState<number>(0);

  useEffect(() => {
    // Poll dashboard overview for alert counts and initial active analysis ID
    const fetchOverview = async () => {
      try {
        const overview = await api.getDashboardOverview();
        const criticalCount = overview.active_alerts.filter((a) => a.severity === 'CRITICAL').length;
        setCriticalAlertCount(criticalCount);

        if (!activeAnalysisId && overview.recent_sessions.length > 0) {
          setActiveAnalysisId(overview.recent_sessions[0].analysis_id);
        }
      } catch (err) {
        console.error('Error fetching system overview:', err);
      }
    };

    fetchOverview();
    const interval = setInterval(fetchOverview, 10000);
    return () => clearInterval(interval);
  }, [activeAnalysisId]);

  return (
    <BrowserRouter>
      <Routes>
        <Route
          path="/"
          element={
            <AppShell
              activeAnalysisId={activeAnalysisId}
              criticalAlertCount={criticalAlertCount}
            />
          }
        >
          <Route index element={<DashboardPage onSelectAnalysis={setActiveAnalysisId} />} />
          <Route path="upload" element={<UploadPage onSelectAnalysis={setActiveAnalysisId} />} />

          {/* Video Viewer */}
          <Route path="viewer" element={<VideoViewerPage onSelectAnalysis={setActiveAnalysisId} />} />
          <Route path="viewer/:id" element={<VideoViewerPage onSelectAnalysis={setActiveAnalysisId} />} />

          {/* Events Ledger */}
          <Route path="events" element={<EventsPage onSelectAnalysis={setActiveAnalysisId} />} />
          <Route path="events/:id" element={<EventsPage onSelectAnalysis={setActiveAnalysisId} />} />

          {/* Semantic Search */}
          <Route path="search" element={<SemanticSearchPage onSelectAnalysis={setActiveAnalysisId} />} />
          <Route path="search/:id" element={<SemanticSearchPage onSelectAnalysis={setActiveAnalysisId} />} />

          {/* Summary */}
          <Route path="summary" element={<SummaryPage onSelectAnalysis={setActiveAnalysisId} />} />
          <Route path="summary/:id" element={<SummaryPage onSelectAnalysis={setActiveAnalysisId} />} />

          {/* Analytics */}
          <Route path="analytics" element={<AnalyticsPage onSelectAnalysis={setActiveAnalysisId} />} />
          <Route path="analytics/:id" element={<AnalyticsPage onSelectAnalysis={setActiveAnalysisId} />} />

          {/* Reports & Exports */}
          <Route path="reports" element={<ReportsPage onSelectAnalysis={setActiveAnalysisId} />} />
          <Route path="reports/:id" element={<ReportsPage onSelectAnalysis={setActiveAnalysisId} />} />

          {/* Operations & System */}
          <Route path="alerts" element={<AlertsPage />} />
          <Route path="engine" element={<EnginePage />} />
          <Route path="settings" element={<SettingsPage />} />

          {/* Catch-all redirect */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
};

export default App;
