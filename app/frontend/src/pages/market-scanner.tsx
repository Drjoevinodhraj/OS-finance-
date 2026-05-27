import { Search, TrendingUp, TrendingDown, Minus, BarChart3 } from 'lucide-react';
import { useCallback, useState } from 'react';

interface ScanResult {
  ticker: string;
  price: number;
  change_pct: number;
  signal: string;
  score: number;
  rsi: number;
  volatility: number;
  volume: number;
  ma_50: number;
  ma_200: number;
  reasons: string[];
}

export default function MarketScannerPage() {
  const [results, setResults] = useState<ScanResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [count, setCount] = useState(0);
  const [limit, setLimit] = useState(20);

  const scan = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`/api/scanner/screen?limit=${limit}`);
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Scan failed');
      setResults(data.results || []);
      setCount(data.count || 0);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Request failed');
    }
    setLoading(false);
  }, [limit]);

  return (
    <div className="h-full overflow-auto" style={{ background: 'hsl(var(--background))' }}>
      <div className="max-w-6xl mx-auto p-6 space-y-6">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-gradient-to-br from-emerald-500/20 via-teal-500/20 to-cyan-500/20 border border-emerald-500/20">
              <Search size={24} className="text-emerald-400" />
            </div>
            <div><h1 className="text-xl font-bold text-foreground">Market Scanner</h1><p className="text-sm text-muted-foreground">Screen stocks by signal strength & technical rank</p></div>
          </div>
        </div>

        <div className="flex gap-2 items-center">
          <div className="flex items-center gap-2">
            <label className="text-[10px] text-muted-foreground/60 font-semibold">Results</label>
            <select value={limit} onChange={e => setLimit(parseInt(e.target.value))}
              className="px-3 py-2 rounded-lg text-xs border bg-card text-foreground font-mono" style={{ borderColor: 'hsl(var(--border))' }}>
              <option value={10}>10</option><option value={20}>20</option><option value={50}>50</option>
            </select>
          </div>
          <button onClick={scan} disabled={loading}
            className="px-6 py-2 rounded-lg text-sm font-semibold text-white transition-all disabled:opacity-40"
            style={{ background: loading ? '#6b7280' : 'linear-gradient(135deg, #10b981, #059669)' }}>
            {loading ? <span className="flex items-center gap-2"><span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" /> Scanning...</span>
              : <span className="flex items-center gap-2"><Search size={16} /> Scan Market</span>}
          </button>
          {count > 0 && <span className="text-xs text-muted-foreground/50 font-mono">{count} results</span>}
        </div>

        {error && <div className="p-4 rounded-xl border border-red-500/20 bg-red-500/5 text-sm text-red-400">{error}</div>}

        {results.length > 0 && (
          <>
            <div className="grid grid-cols-4 gap-3">
              {[
                { label: 'Bullish', value: results.filter(r => r.signal === 'bullish').length, color: '#34d399', icon: TrendingUp },
                { label: 'Bearish', value: results.filter(r => r.signal === 'bearish').length, color: '#f87171', icon: TrendingDown },
                { label: 'Neutral', value: results.filter(r => r.signal === 'neutral').length, color: '#fbbf24', icon: Minus },
                { label: 'Avg Score', value: (results.reduce((s, r) => s + r.score, 0) / results.length).toFixed(0), color: '#6366f1', icon: BarChart3 },
              ].map(stat => {
                const Icon = stat.icon;
                return <div key={stat.label} className="p-4 rounded-xl border" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
                  <div className="flex items-center gap-2 mb-2"><Icon size={14} style={{ color: stat.color }} /><span className="text-[11px] text-muted-foreground/60">{stat.label}</span></div>
                  <span className="text-xl font-bold font-mono" style={{ color: stat.color }}>{stat.value}</span>
                </div>;
              })}
            </div>

            <div className="rounded-xl border overflow-hidden" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead><tr className="border-b text-[11px] uppercase tracking-wider text-muted-foreground/50" style={{ borderColor: 'hsl(var(--border))' }}>
                    <th className="text-left p-3 font-medium">#</th><th className="text-left p-3 font-medium">Ticker</th>
                    <th className="text-right p-3 font-medium">Price</th><th className="text-right p-3 font-medium">Chg%</th>
                    <th className="text-center p-3 font-medium">Signal</th><th className="text-right p-3 font-medium">Score</th>
                    <th className="text-right p-3 font-medium">RSI</th><th className="text-right p-3 font-medium">Volatility</th>
                    <th className="text-center p-3 font-medium">Factors</th>
                  </tr></thead>
                  <tbody>{results.map((r, i) => (
                    <tr key={r.ticker} className="border-b transition-colors hover:bg-white/[0.02]" style={{ borderColor: 'hsl(var(--border))' }}>
                      <td className="p-3 text-xs text-muted-foreground/50 font-mono">{i + 1}</td>
                      <td className="p-3"><span className="font-mono font-bold text-foreground/80">{r.ticker}</span></td>
                      <td className="p-3 text-right font-mono text-xs text-foreground/80">${r.price.toFixed(2)}</td>
                      <td className={`p-3 text-right font-mono text-xs ${r.change_pct >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                        {r.change_pct > 0 ? '+' : ''}{r.change_pct.toFixed(2)}%
                      </td>
                      <td className="p-3 text-center">
                        <span className={`text-[10px] px-2 py-0.5 rounded-full font-semibold ${
                          r.signal === 'bullish' ? 'bg-emerald-500/10 text-emerald-400' :
                          r.signal === 'bearish' ? 'bg-red-500/10 text-red-400' : 'bg-amber-500/10 text-amber-400'
                        }`}>{r.signal}</span>
                      </td>
                      <td className="p-3 text-right">
                        <div className="flex items-center gap-2 justify-end">
                          <div className="w-12 h-1.5 rounded-full bg-white/5 overflow-hidden">
                            <div className="h-full rounded-full" style={{ width: `${r.score}%`, background: r.score >= 65 ? '#10b981' : r.score <= 35 ? '#ef4444' : '#f59e0b' }} />
                          </div>
                          <span className="text-[10px] font-mono text-muted-foreground/60">{r.score}</span>
                        </div>
                      </td>
                      <td className="p-3 text-right font-mono text-xs" style={{ color: r.rsi > 70 ? '#f87171' : r.rsi < 30 ? '#34d399' : 'inherit' }}>
                        {r.rsi.toFixed(1)}
                      </td>
                      <td className="p-3 text-right font-mono text-xs text-muted-foreground/60">{r.volatility.toFixed(1)}%</td>
                      <td className="p-3 text-center">
                        <div className="flex gap-1 justify-center">
                          {r.reasons.slice(0, 3).map(reason => (
                            <span key={reason} className="text-[8px] px-1 py-0.5 rounded bg-white/5 text-muted-foreground/50 font-mono">{reason}</span>
                          ))}
                        </div>
                      </td>
                    </tr>
                  ))}</tbody>
                </table>
              </div>
            </div>
          </>
        )}

        {results.length === 0 && !loading && !error && (
          <div className="rounded-xl border p-8 text-center" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
            <Search size={32} className="mx-auto text-muted-foreground/20 mb-3" />
            <p className="text-sm text-muted-foreground/60">Click Scan Market to screen stocks</p>
          </div>
        )}
      </div>
    </div>
  );
}
