import { TrendingUp, BarChart3, Activity, Gauge, Search, Brain, ChevronDown, ChevronRight } from 'lucide-react';
import { useCallback, useState } from 'react';

interface SignalResult {
  signal: string;
  value: number;
  metadata: Record<string, unknown>;
}

const SIGNAL_META: Record<string, { icon: typeof Activity; color: string; label: string }> = {
  momentum: { icon: TrendingUp, color: '#06b6d4', label: 'Momentum' },
  mean_reversion: { icon: Activity, color: '#f59e0b', label: 'Mean Reversion' },
  trend_strength: { icon: Gauge, color: '#8b5cf6', label: 'Trend Strength' },
  value: { icon: BarChart3, color: '#10b981', label: 'Value' },
  quality: { icon: Brain, color: '#ec4899', label: 'Quality' },
};

const TRACKED = ['AAPL', 'MSFT', 'GOOG', 'AMZN', 'NVDA', 'META', 'TSLA', 'JPM', 'V', 'WMT'];

export default function SignalLabPage() {
  const [ticker, setTicker] = useState('AAPL');
  const [signals, setSignals] = useState<Record<string, SignalResult> | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [expanded, setExpanded] = useState<string | null>(null);

  const compute = useCallback(async (t: string) => {
    setTicker(t);
    setLoading(true);
    setError(null);
    setSignals(null);
    try {
      const res = await fetch('/api/signals/compute', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ticker: t }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Signal computation failed');
      setSignals(data.signals);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Request failed');
    }
    setLoading(false);
  }, []);

  const signalColor = (s: string) => s === 'bullish' ? '#34d399' : s === 'bearish' ? '#f87171' : '#fbbf24';

  return (
    <div className="h-full overflow-auto" style={{ background: 'hsl(var(--background))' }}>
      <div className="max-w-5xl mx-auto p-6 space-y-6">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-cyan-500/20 via-blue-500/20 to-indigo-500/20 border border-cyan-500/20">
            <Gauge size={24} className="text-cyan-400" />
          </div>
          <div><h1 className="text-xl font-bold text-foreground">Signal Lab</h1><p className="text-sm text-muted-foreground">Momentum, Value, Quality signals with AI explanations</p></div>
        </div>

        <div className="flex flex-wrap gap-2">
          {TRACKED.map(t => (
            <button key={t} onClick={() => compute(t)} disabled={loading}
              className={`px-4 py-2 rounded-lg text-sm font-mono font-semibold transition-all border ${
                ticker === t && signals ? 'bg-primary/10 text-primary border-primary/30' : 'bg-card text-foreground/70 border-border hover:border-primary/30'
              } disabled:opacity-40`}>{t}</button>
          ))}
        </div>

        <div className="flex gap-2">
          <input value={ticker} onChange={e => setTicker(e.target.value.toUpperCase())}
            className="flex-1 px-4 py-2 rounded-lg text-sm border bg-card text-foreground font-mono" style={{ borderColor: 'hsl(var(--border))' }}
            placeholder="Enter ticker..." onKeyDown={e => e.key === 'Enter' && compute(ticker)} />
          <button onClick={() => compute(ticker)} disabled={loading || !ticker}
            className="px-6 py-2 rounded-lg text-sm font-semibold text-white transition-all disabled:opacity-40"
            style={{ background: loading ? '#6b7280' : 'linear-gradient(135deg, #06b6d4, #6366f1)' }}>
            {loading ? <span className="flex items-center gap-2"><span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" /> Computing...</span>
              : <span className="flex items-center gap-2"><Search size={16} /> Compute</span>}
          </button>
        </div>

        {error && <div className="p-4 rounded-xl border border-red-500/20 bg-red-500/5 text-sm text-red-400">{error}</div>}

        {signals && (
          <div className="grid gap-2">
            {Object.entries(signals).map(([key, sig]) => {
              const meta = SIGNAL_META[key] || { icon: Activity, color: '#6b7280', label: key };
              const Icon = meta.icon;
              const isExpanded = expanded === key;
              return (
                <div key={key} className="rounded-xl border overflow-hidden transition-all"
                  style={{ background: 'hsl(var(--card))', borderColor: sig.signal === 'bullish' ? 'rgba(16,185,129,0.25)' : sig.signal === 'bearish' ? 'rgba(239,68,68,0.25)' : 'hsl(var(--border))' }}>
                  <button onClick={() => setExpanded(isExpanded ? null : key)} className="w-full flex items-start gap-3 p-4 text-left">
                    <div className="p-2 rounded-lg shrink-0" style={{ background: `${meta.color}15` }}>
                      <Icon size={18} style={{ color: meta.color }} />
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className="text-sm font-semibold text-foreground/80">{meta.label}</span>
                        <span className={`text-[10px] px-1.5 py-0.5 rounded-full font-medium capitalize ${
                          sig.signal === 'bullish' ? 'bg-emerald-500/10 text-emerald-400' :
                          sig.signal === 'bearish' ? 'bg-red-500/10 text-red-400' : 'bg-amber-500/10 text-amber-400'
                        }`}>{sig.signal}</span>
                        <span className="text-[10px] font-mono text-muted-foreground/50">val: {sig.value.toFixed(3)}</span>
                      </div>
                      <div className="mt-2 w-full h-1.5 rounded-full bg-white/5 overflow-hidden">
                        <div className="h-full rounded-full transition-all" style={{
                          width: `${((sig.value + 1) / 2) * 100}%`,
                          background: signalColor(sig.signal),
                        }} />
                      </div>
                    </div>
                    {isExpanded ? <ChevronDown size={14} className="text-muted-foreground/30 mt-2 shrink-0" /> : <ChevronRight size={14} className="text-muted-foreground/30 mt-2 shrink-0" />}
                  </button>
                  {isExpanded && sig.metadata && Object.keys(sig.metadata).length > 0 && (
                    <div className="px-4 pb-4 pt-0">
                      <div className="p-3 rounded-lg text-[11px] font-mono leading-relaxed whitespace-pre-wrap max-h-36 overflow-auto"
                        style={{ background: 'hsl(var(--muted))', color: 'hsl(var(--muted-foreground))' }}>
                        {JSON.stringify(sig.metadata, null, 2)}
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}

        {!signals && !loading && !error && (
          <div className="rounded-xl border p-8 text-center" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
            <Gauge size={32} className="mx-auto text-muted-foreground/20 mb-3" />
            <p className="text-sm text-muted-foreground/60">Select a ticker to compute signals</p>
          </div>
        )}
      </div>
    </div>
  );
}
