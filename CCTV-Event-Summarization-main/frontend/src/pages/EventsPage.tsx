import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  ListFilter,
  Search,
  Clock,
  AlertTriangle,
  Play,
  ArrowUpDown,
  Users,
  ShieldCheck,
} from 'lucide-react';
import { api } from '../api/client';
import { EventRecord } from '../types';

interface EventsPageProps {
  onSelectAnalysis: (id: string) => void;
}

export const EventsPage: React.FC<EventsPageProps> = ({ onSelectAnalysis }) => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [activeId, setActiveId] = useState<string>(id || '');
  const [events, setEvents] = useState<EventRecord[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [selectedType, setSelectedType] = useState<string>('all');
  const [selectedRoi, setSelectedRoi] = useState<string>('all');
  const [searchTerm, setSearchTerm] = useState<string>('');

  useEffect(() => {
    if (id) {
      setActiveId(id);
      onSelectAnalysis(id);
      loadEvents(id);
    } else {
      api.listAnalyses().then((list) => {
        const completed = list.find((a) => a.status === 'completed');
        if (completed) {
          setActiveId(completed.analysis_id);
          navigate(`/events/${completed.analysis_id}`, { replace: true });
        } else {
          setLoading(false);
        }
      });
    }
  }, [id]);

  const loadEvents = async (analysisId: string) => {
    try {
      setLoading(true);
      const data = await api.getEvents(analysisId);
      setEvents(data);
    } catch (err) {
      console.error('Failed to load events:', err);
    } finally {
      setLoading(false);
    }
  };

  const filteredEvents = events.filter((evt) => {
    const matchesType = selectedType === 'all' || evt.event_type === selectedType;
    const matchesRoi = selectedRoi === 'all' || evt.roi === selectedRoi;
    const matchesSearch =
      searchTerm === '' ||
      evt.event_id.toLowerCase().includes(searchTerm.toLowerCase()) ||
      evt.roi.toLowerCase().includes(searchTerm.toLowerCase()) ||
      evt.object_class.toLowerCase().includes(searchTerm.toLowerCase());
    return matchesType && matchesRoi && matchesSearch;
  });

  const eventTypes = [
    { value: 'all', label: 'All Event Types' },
    { value: 'entry', label: 'Entries' },
    { value: 'exit', label: 'Exits' },
    { value: 'restricted_entry', label: 'Restricted Breaches' },
    { value: 'loitering', label: 'Loitering' },
    { value: 'crowding', label: 'Crowd Gatherings' },
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-white tracking-tight flex items-center gap-2">
            <ListFilter className="w-5 h-5 text-primary" />
            Chronological Event Ledger
          </h2>
          <p className="text-xs text-slate-400">
            Temporal state machine records extracted from continuous surveillance tracking
          </p>
        </div>

        {activeId && (
          <span className="text-xs font-mono text-slate-400">
            Session: <strong className="text-white">{activeId}</strong> ({filteredEvents.length}{' '}
            Events)
          </span>
        )}
      </div>

      {/* Filter and Search Controls */}
      <div className="glass-panel p-4 rounded-2xl border border-border flex flex-wrap gap-3 items-center justify-between">
        <div className="flex flex-wrap items-center gap-2">
          {/* Event type dropdown */}
          <select
            value={selectedType}
            onChange={(e) => setSelectedType(e.target.value)}
            className="px-3 py-2 rounded-xl bg-slate-900 border border-border text-xs text-white focus:outline-none focus:border-primary"
          >
            {eventTypes.map((t) => (
              <option key={t.value} value={t.value}>
                {t.label}
              </option>
            ))}
          </select>

          {/* ROI filter */}
          <select
            value={selectedRoi}
            onChange={(e) => setSelectedRoi(e.target.value)}
            className="px-3 py-2 rounded-xl bg-slate-900 border border-border text-xs text-white focus:outline-none focus:border-primary"
          >
            <option value="all">All Zones & ROIs</option>
            <option value="Entrance_Area">Entrance Area</option>
            <option value="Main_Area">Main Area</option>
            <option value="Restricted_Area">Restricted Area</option>
          </select>
        </div>

        {/* Text Search */}
        <div className="relative w-full sm:w-64">
          <Search className="w-3.5 h-3.5 absolute left-3 top-3 text-slate-400" />
          <input
            type="text"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder="Search event ID, zone, class..."
            className="w-full pl-9 pr-3 py-2 rounded-xl bg-slate-900 border border-border text-xs text-white placeholder-slate-500 focus:outline-none focus:border-primary"
          />
        </div>
      </div>

      {/* Events List Table / Cards */}
      <div className="space-y-2.5">
        {loading ? (
          <div className="py-16 text-center text-xs font-mono text-slate-400">
            Loading event records...
          </div>
        ) : filteredEvents.length > 0 ? (
          filteredEvents.map((evt) => {
            const isRestricted = evt.event_type === 'restricted_entry';
            const isLoiter = evt.event_type === 'loitering';
            const isCrowd = evt.event_type === 'crowding';

            return (
              <div
                key={evt.event_id}
                className={`p-4 rounded-xl border transition flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 ${
                  isRestricted
                    ? 'bg-rose-950/20 border-rose-500/40 hover:border-rose-400'
                    : isLoiter
                    ? 'bg-amber-950/20 border-amber-500/40 hover:border-amber-400'
                    : 'glass-panel border-border hover:border-primary/40'
                }`}
              >
                {/* Event Left Info */}
                <div className="flex items-center gap-4">
                  <div
                    className={`p-2.5 rounded-xl ${
                      isRestricted
                        ? 'bg-rose-500/20 text-rose-400'
                        : isLoiter
                        ? 'bg-amber-500/20 text-amber'
                        : 'bg-primary/20 text-primary'
                    }`}
                  >
                    {isRestricted ? (
                      <AlertTriangle className="w-5 h-5" />
                    ) : isCrowd ? (
                      <Users className="w-5 h-5" />
                    ) : (
                      <Clock className="w-5 h-5" />
                    )}
                  </div>

                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs font-bold text-white">
                        {evt.event_id}
                      </span>
                      <span
                        className={`text-[10px] font-mono px-2 py-0.5 rounded font-bold uppercase ${
                          isRestricted
                            ? 'bg-rose-500/20 text-rose-300 border border-rose-500/40'
                            : isLoiter
                            ? 'bg-amber/20 text-amber border border-amber/40'
                            : 'bg-slate-800 text-slate-300'
                        }`}
                      >
                        {evt.event_type.replace('_', ' ')}
                      </span>
                    </div>

                    <div className="text-xs text-slate-400 mt-1 flex flex-wrap gap-2">
                      <span>Zone: <strong className="text-slate-200">{evt.roi.replace('_', ' ')}</strong></span>
                      {evt.object_id !== null && (
                        <span>· Object ID: <strong className="text-aqua">#{evt.object_id}</strong></span>
                      )}
                      {evt.duration_seconds > 0 && (
                        <span>· Duration: <strong>{evt.duration_seconds}s</strong></span>
                      )}
                      {evt.maximum_people && (
                        <span>· Peak Crowd: <strong className="text-amber">{evt.maximum_people} people</strong></span>
                      )}
                    </div>
                  </div>
                </div>

                {/* Event Right: Timestamps & Jump Button */}
                <div className="flex items-center gap-3 w-full sm:w-auto justify-between sm:justify-end border-t sm:border-t-0 pt-2 sm:pt-0 border-border/50">
                  <div className="font-mono text-right text-xs">
                    <div className="text-aqua font-bold">{evt.start_time}</div>
                    <div className="text-[10px] text-slate-500">to {evt.end_time}</div>
                  </div>

                  <button
                    onClick={() => navigate(`/viewer/${activeId}`)}
                    className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-primary text-white text-xs font-medium flex items-center gap-1.5 transition"
                  >
                    <Play className="w-3.5 h-3.5 fill-white" />
                    <span>Watch</span>
                  </button>
                </div>
              </div>
            );
          })
        ) : (
          <div className="py-16 text-center text-xs text-slate-500">
            No events match the selected filters.
          </div>
        )}
      </div>
    </div>
  );
};

