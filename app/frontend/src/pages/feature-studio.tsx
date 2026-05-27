import { BarChart3, Brain, LineChart } from 'lucide-react';
import { useCallback, useState } from 'react';

interface FeatureSummary {
  latest: number;
  mean: number;
  min: number;
  max: number;
}

interface FeatureResult {
  ticker: string;
  feature_count: number;
  latest: Record<string, number>;
  summary: Record<string, FeatureSummary>;
  total_rows: number;
}

const TRACKED = ['AAPL', 'MSFT', 'GOOG', 'AMZN', 'NVDA', 'META', 'TSLA', 'JPM', 'V', 'WMT'];

function getFeatureGroup(name: string): string {
  if (name.includes('sma')) return 'Moving Averages';
  if (name.includes('ema')) return 'Moving Averages';
  if (name.includes('macd')) return 'MACD';
  if (name.includes('rsi')) return 'RSI';
  if (name.includes('bollinger') || name.includes('bb_')) return 'Bollinger Bands';
  if (name.includes('atr')) return 'ATR';
  if (name.includes('stoch')) return 'Stochastic';
  if (name.includes('volume')) return 'Volume';
  return 'Other';
}

export default function FeatureStudioPage() {
  const [ticker, setTicker] = useState('AAPL');
  const [result, setResult] = useState<FeatureResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const compute = useCallback(async (t: string) => {
    setTicker(t);
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const res = await fetch('/api/features/compute', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ticker: t }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Feature computation failed');
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Request failed');
    }
    setLoading(false);
  }, []);

  const grouped = result?.summary
    ? Object.entries(result.summary).reduce((acc, [key, val]) => {
        const group = getFeatureGroup(key);
        if (!acc[group]) acc[group] = [];
        acc[group].push({ key, ...val });
        return acc;
      }, {} as Record<string, (FeatureSummary & { key: string })[]>)
    : {};

  return (
    <div className="h-full overflow-auto" style={{ background: 'hsl(var(--background))' }}>
      <div className="max-w-6xl mx-auto p-6 space-y-6">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-emerald-500/20 via-teal-500/20 to-cyan-500/20 border border-emerald-500/20">
            <LineChart size={24} className="text-emerald-400" />
          </div>
          <div><h1 className="text-xl font-bold text-foreground">Feature Studio</h1><p className="text-sm text-muted-foreground">12+ technical indicators & feature engineering</p></div>
        </div>

        <div className="flex flex-wrap gap-2">
          {TRACKED.map(t => (
            <button key={t} onClick={() => compute(t)} disabled={loading}
              className={`px-4 py-2 rounded-lg text-sm font-mono font-semibold transition-all border ${
                ticker === t && result ? 'bg-primary/10 text-primary border-primary/30' : 'bg-card text-foreground/70 border-border hover:border-primary/30'
              } disabled:opacity-40`}>{t}</button>
          ))}
        </div>

        <div className="flex gap-2">
          <input value={ticker} onChange={e => setTicker(e.target.value.toUpperCase())}
            className="flex-1 px-4 py-2 rounded-lg text-sm border bg-card text-foreground font-mono" style={{ borderColor: 'hsl(var(--border))' }}
            placeholder="Enter ticker..." onKeyDown={e => e.key === 'Enter' && compute(ticker)} />
          <button onClick={() => compute(ticker)} disabled={loading || !ticker}
            className="px-6 py-2 rounded-lg text-sm font-semibold text-white transition-all disabled:opacity-40"
            style={{ background: loading ? '#6b7280' : 'linear-gradient(135deg, #10b981, #06b6d4)' }}>
            {loading ? <span className="flex items-center gap-2"><span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" /> Computing...</span>
              : <span className="flex items-center gap-2"><BarChart3 size={16} /> Compute Features</span>}
          </button>
        </div>

        {error && <div className="p-4 rounded-xl border border-red-500/20 bg-red-500/5 text-sm text-red-400">{error}</div>}

        {result && (
          <>
            <div className="p-4 rounded-xl border flex items-center gap-3" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
              <Brain size={20} className="text-emerald-400 shrink-0" />
              <div className="text-xs text-muted-foreground/80">
                Computed <span className="font-semibold text-foreground/80">{result.feature_count}</span> features for <span className="font-semibold text-foreground/80">{result.ticker}</span> across <span className="font-semibold text-foreground/80">{result.total_rows}</span> data points
              </div>
            </div>

            {Object.entries(grouped).map(([group, features]) => (
              <div key={group} className="rounded-xl border overflow-hidden" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
                <div className="p-3 border-b text-xs font-semibold text-muted-foreground/60" style={{ borderColor: 'hsl(var(--border))' }}>{group}</div>
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead><tr className="border-b text-[11px] uppercase tracking-wider text-muted-foreground/50" style={{ borderColor: 'hsl(var(--border))' }}>
                      <th className="text-left p-3 font-medium">Feature</th><th className="text-right p-3 font-medium">Latest</th>
                      <th className="text-right p-3 font-medium">Mean</th><th className="text-right p-3 font-medium">Min</th><th className="text-right p-3 font-medium">Max</th>
                    </tr></thead>
                    <tbody>{features.map(f => (
                      <tr key={f.key} className="border-b transition-colors hover:bg-white/[0.02]" style={{ borderColor: 'hsl(var(--border))' }}>
                        <td className="p-3 font-mono text-xs text-foreground/80">{f.key}</td>
                        <td className="p-3 text-right font-mono text-xs text-foreground/80">{f.latest.toFixed(4)}</td>
                        <td className="p-3 text-right font-mono text-xs text-muted-foreground/60">{f.mean.toFixed(4)}</td>
                        <td className="p-3 text-right font-mono text-xs text-muted-foreground/60">{f.min.toFixed(4)}</td>
                        <td className="p-3 text-right font-mono text-xs text-muted-foreground/60">{f.max.toFixed(4)}</td>
                      </tr>
                    ))}</tbody>
                  </table>
                </div>
              </div>
            ))}
          </>
        )}

        {!result && !loading && !error && (
          <div className="rounded-xl border p-8 text-center" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
            <LineChart size={32} className="mx-auto text-muted-foreground/20 mb-3" />
            <p className="text-sm text-muted-foreground/60">Select a ticker to compute technical indicators</p>
          </div>
        )}
      </div>
    </div>
  );
}
