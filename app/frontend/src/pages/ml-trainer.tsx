import { Brain, Cpu, TrendingUp, Activity, BarChart3, Play } from 'lucide-react';
import { useCallback, useState } from 'react';

export default function MLTrainerPage() {
  const [modelType, setModelType] = useState('linear');
  const [modelId, setModelId] = useState<string | null>(null);
  const [training, setTraining] = useState(false);
  const [predicting, setPredicting] = useState(false);
  const [predictions, setPredictions] = useState<number[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [models, setModels] = useState<{ model_id: string; model_type: string }[]>([]);

  const syntheticData = useCallback(() => {
    const X: number[][] = [];
    const y: number[] = [];
    for (let i = 0; i < 50; i++) {
      const x1 = Math.random() * 10;
      const x2 = Math.random() * 5;
      X.push([x1, x2]);
      y.push(3 * x1 + 2 * x2 + Math.random() * 2 - 1);
    }
    return { X, y };
  }, []);

  const train = useCallback(async () => {
    setTraining(true);
    setError(null);
    setModelId(null);
    setPredictions(null);
    const data = syntheticData();
    try {
      const res = await fetch('/api/ml/train', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ model_type: modelType, X: data.X, y: data.y }),
      });
      const result = await res.json();
      if (!res.ok) throw new Error(result.detail || 'Training failed');
      setModelId(result.model_id);
      const modelsRes = await fetch('/api/ml/models');
      const modelsData = await modelsRes.json();
      setModels(modelsData.models || []);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Request failed');
    }
    setTraining(false);
  }, [modelType, syntheticData]);

  const predict = useCallback(async () => {
    if (!modelId) return;
    setPredicting(true);
    setError(null);
    const testX = [[5, 3], [8, 4], [2, 1], [10, 5], [3, 3]].map(r => r.map(v => v + (Math.random() - 0.5) * 0.5));
    try {
      const res = await fetch(`/api/ml/predict/${modelId}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ X: testX }),
      });
      const result = await res.json();
      if (!res.ok) throw new Error(result.detail || 'Prediction failed');
      setPredictions(result.predictions);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Request failed');
    }
    setPredicting(false);
  }, [modelId]);

  return (
    <div className="h-full overflow-auto" style={{ background: 'hsl(var(--background))' }}>
      <div className="max-w-5xl mx-auto p-6 space-y-6">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-cyan-500/20 via-blue-500/20 to-indigo-500/20 border border-cyan-500/20">
            <Cpu size={24} className="text-cyan-400" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-foreground">ML Trainer</h1>
            <p className="text-sm text-muted-foreground">Train & predict with Linear Regression, ARIMA, Random Forest</p>
          </div>
        </div>

        <div className="grid grid-cols-3 gap-3">
          {[
            { id: 'linear', label: 'Linear Regression', desc: 'OLS regression model', color: '#06b6d4', icon: TrendingUp },
            { id: 'arima', label: 'ARIMA', desc: 'Time series forecasting', color: '#8b5cf6', icon: Activity },
            { id: 'rf', label: 'Random Forest', desc: 'Ensemble decision trees', color: '#10b981', icon: BarChart3 },
          ].map(m => {
            const Icon = m.icon;
            return (
              <button key={m.id} onClick={() => setModelType(m.id)}
                className={`p-4 rounded-xl border text-left transition-all ${
                  modelType === m.id ? 'border-primary/30 bg-primary/5' : 'border-border bg-card hover:border-primary/30'
                }`}>
                <div className="p-2 rounded-lg w-fit mb-2" style={{ background: `${m.color}15` }}>
                  <Icon size={18} style={{ color: m.color }} />
                </div>
                <div className="text-sm font-semibold text-foreground/80">{m.label}</div>
                <div className="text-[10px] text-muted-foreground/60 mt-0.5">{m.desc}</div>
              </button>
            );
          })}
        </div>

        <div className="flex gap-2">
          <button onClick={train} disabled={training}
            className="px-6 py-2 rounded-lg text-sm font-semibold text-white transition-all disabled:opacity-40"
            style={{ background: training ? '#6b7280' : 'linear-gradient(135deg, #06b6d4, #3b82f6)' }}>
            {training ? <span className="flex items-center gap-2"><span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" /> Training...</span>
              : <span className="flex items-center gap-2"><Brain size={16} /> Train Model</span>}
          </button>
          <button onClick={predict} disabled={predicting || !modelId}
            className="px-6 py-2 rounded-lg text-sm font-semibold text-white transition-all disabled:opacity-40"
            style={{ background: !modelId ? '#6b7280' : 'linear-gradient(135deg, #10b981, #059669)' }}>
            {predicting ? <span className="flex items-center gap-2"><span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" /> Predicting...</span>
              : <span className="flex items-center gap-2"><Play size={16} /> Predict</span>}
          </button>
        </div>

        {modelId && <div className="p-3 rounded-lg border border-emerald-500/20 bg-emerald-500/5 text-xs text-emerald-400">Model trained: <span className="font-mono">{modelId}</span> ({modelType})</div>}

        {error && <div className="p-4 rounded-xl border border-red-500/20 bg-red-500/5 text-sm text-red-400">{error}</div>}

        {predictions && (
          <div className="rounded-xl border overflow-hidden" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
            <div className="p-3 border-b text-xs font-semibold text-muted-foreground/60" style={{ borderColor: 'hsl(var(--border))' }}>Predictions</div>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead><tr className="border-b text-[11px] uppercase tracking-wider text-muted-foreground/50" style={{ borderColor: 'hsl(var(--border))' }}>
                  <th className="text-left p-3 font-medium">#</th><th className="text-right p-3 font-medium">Predicted Value</th>
                </tr></thead>
                <tbody>{predictions.map((p, i) => (
                  <tr key={i} className="border-b transition-colors hover:bg-white/[0.02]" style={{ borderColor: 'hsl(var(--border))' }}>
                    <td className="p-3 text-xs text-muted-foreground/70">{i + 1}</td>
                    <td className="p-3 text-right font-mono text-xs text-foreground/80">{p.toFixed(4)}</td>
                  </tr>
                ))}</tbody>
              </table>
            </div>
          </div>
        )}

        {models.length > 0 && (
          <div className="rounded-xl border overflow-hidden" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
            <div className="p-3 border-b text-xs font-semibold text-muted-foreground/60" style={{ borderColor: 'hsl(var(--border))' }}>Trained Models ({models.length})</div>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead><tr className="border-b text-[11px] uppercase tracking-wider text-muted-foreground/50" style={{ borderColor: 'hsl(var(--border))' }}>
                  <th className="text-left p-3 font-medium">Model ID</th><th className="text-left p-3 font-medium">Type</th>
                </tr></thead>
                <tbody>{models.map(m => (
                  <tr key={m.model_id} className="border-b transition-colors hover:bg-white/[0.02]" style={{ borderColor: 'hsl(var(--border))' }}>
                    <td className="p-3 font-mono text-xs text-foreground/80">{m.model_id}</td>
                    <td className="p-3 text-xs text-muted-foreground/70">{m.model_type}</td>
                  </tr>
                ))}</tbody>
              </table>
            </div>
          </div>
        )}

        {!modelId && !predictions && !error && (
          <div className="rounded-xl border p-8 text-center" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
            <Cpu size={32} className="mx-auto text-muted-foreground/20 mb-3" />
            <p className="text-sm text-muted-foreground/60">Select a model and click Train to start</p>
          </div>
        )}
      </div>
    </div>
  );
}
