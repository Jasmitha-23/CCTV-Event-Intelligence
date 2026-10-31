import React, { useEffect, useState } from 'react';
import { Cpu, CheckCircle2, ShieldCheck, Database, Layers, Sparkles } from 'lucide-react';
import { api } from '../api/client';
import { HealthResponse } from '../types';

export const EnginePage: React.FC = () => {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);

  useEffect(() => {
    api.getHealth()
      .then(setHealth)
      .catch((err) => console.error(err))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white tracking-tight flex items-center gap-2">
          <Cpu className="w-5 h-5 text-aqua" />
          AI Engine Telemetry & Pipeline Status
        </h2>
        <p className="text-xs text-slate-400">
          Hardware acceleration, neural network models, and vector database indices
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* Module 1: YOLO11 */}
        <div className="glass-panel p-5 rounded-2xl border border-border space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <div className="p-2 rounded-lg bg-primary/20 text-primary">
                <ShieldCheck className="w-5 h-5" />
              </div>
              <div>
                <h3 className="text-sm font-bold text-white">YOLO11 Object Detector</h3>
                <p className="text-xs text-slate-400">Weights: yolo11n.pt (Nano)</p>
              </div>
            </div>
            <span
              className={`text-[10px] font-mono px-2 py-0.5 rounded font-bold ${
                health?.yolo_available
                  ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                  : 'bg-rose-500/20 text-rose-400'
              }`}
            >
              {health?.yolo_available ? 'ONLINE' : 'UNAVAILABLE'}
            </span>
          </div>
          <div className="text-xs text-slate-300 font-mono space-y-1 bg-slate-950 p-3 rounded-xl border border-border/50">
            <div>Target Classes: Person, Car, Motorcycle, Bus, Truck</div>
            <div>Foot-Point Ground Contact: Active</div>
            <div>Inference Device: CPU Torch / SIMD</div>
          </div>
        </div>

        {/* Module 2: CLIP ViT-B-32 */}
        <div className="glass-panel p-5 rounded-2xl border border-border space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <div className="p-2 rounded-lg bg-aqua/20 text-aqua">
                <Sparkles className="w-5 h-5" />
              </div>
              <div>
                <h3 className="text-sm font-bold text-white">CLIP ViT-B-32 Vision Embedder</h3>
                <p className="text-xs text-slate-400">sentence-transformers</p>
              </div>
            </div>
            <span
              className={`text-[10px] font-mono px-2 py-0.5 rounded font-bold ${
                health?.clip_available
                  ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                  : 'bg-rose-500/20 text-rose-400'
              }`}
            >
              {health?.clip_available ? 'ONLINE' : 'UNAVAILABLE'}
            </span>
          </div>
          <div className="text-xs text-slate-300 font-mono space-y-1 bg-slate-950 p-3 rounded-xl border border-border/50">
            <div>Vector Dimension: 512-D L2 Unit Norm</div>
            <div>Batch Size: 16 Frames / Pass</div>
            <div>Cosine Threshold: 0.22 (Calibrated Cutoff)</div>
          </div>
        </div>

        {/* Module 3: FAISS */}
        <div className="glass-panel p-5 rounded-2xl border border-border space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <div className="p-2 rounded-lg bg-amber/20 text-amber">
                <Database className="w-5 h-5" />
              </div>
              <div>
                <h3 className="text-sm font-bold text-white">FAISS Vector Index (IndexFlatIP)</h3>
                <p className="text-xs text-slate-400">Inner Product Cosine Similarity</p>
              </div>
            </div>
            <span
              className={`text-[10px] font-mono px-2 py-0.5 rounded font-bold ${
                health?.faiss_available
                  ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                  : 'bg-amber/20 text-amber'
              }`}
            >
              {health?.faiss_available ? 'ONLINE' : 'NUMPY FALLBACK'}
            </span>
          </div>
          <div className="text-xs text-slate-300 font-mono space-y-1 bg-slate-950 p-3 rounded-xl border border-border/50">
            <div>Index Type: IndexFlatIP (No quantization loss)</div>
            <div>Temporal Deduplication Window: 2.0s</div>
            <div>Search Mode: Hybrid Metadata + Vector</div>
          </div>
        </div>

        {/* Module 4: Directories & Storage */}
        <div className="glass-panel p-5 rounded-2xl border border-border space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <div className="p-2 rounded-lg bg-primary/20 text-primary">
                <Layers className="w-5 h-5" />
              </div>
              <div>
                <h3 className="text-sm font-bold text-white">System Storage & Directories</h3>
                <p className="text-xs text-slate-400">Local Disk Storage</p>
              </div>
            </div>
            <span className="text-[10px] font-mono px-2 py-0.5 rounded font-bold bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
              MOUNTED
            </span>
          </div>
          <div className="text-xs text-slate-300 font-mono space-y-1 bg-slate-950 p-3 rounded-xl border border-border/50 break-all">
            <div>Data Dir: {health?.data_dir || 'data/'}</div>
            <div>Output Dir: {health?.output_dir || 'outputs/'}</div>
            <div>Job Persistence: sentinel_jobs.json</div>
          </div>
        </div>
      </div>
    </div>
  );
};

