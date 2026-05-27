import { Shield, TrendingDown, AlertTriangle, DollarSign } from 'lucide-react';
import { useCallback, useState } from 'react';

interface RiskResult {
  portfolio_value: number;
  total_return: number;
  volatility: Record<string, number>;
  drawdown: { current: number; in_drawdown: boolean; max_drawdown: number; scale_factor: number };
  tail_risk: { var_95: number; cvar_95: number; var_99: number; cvar_99: number; skewness: number; kurtosis: number };
  stress_test: { scenarios: Record<string, { impact: number; new_value: number }> };
  vol_sizing: Record<string, number>;
}

const TRACKED = ['AAPL,MSFT,NVDA', 'AAPL,GOOG,AMZN,META', 'JPM,V,GS,MS'];

export default function RiskManagerPage() {
  const [tickers, setTickers] = useState('AAPL,MSFT,NVDA');
  const [result, setResult] = useState<RiskResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const analyze = useCallback(async () => {
    setLoading(true);
    setError(null);
    setResult(null);
    const list = tickers.split(',').map(t => t.trim().toUpperCase()).filter(Boolean);
    try {
      const res = await fetch('/api/risk/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ tickers: list }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Risk analysis failed');
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Request failed');
    }
    setLoading(false);
  }, [tickers]);

  return (
    <div className="h-full overflow-auto" style={{ background: 'hsl(var(--background))' }}>
      <div className="max-w-6xl mx-auto p-6 space-y-6">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-red-500/20 via-orange-500/20 to-amber-500/20 border border-red-500/20">
            <Shield size={24} className="text-red-400" />
          </div>
          <div><h1 className="text-xl font-bold text-foreground">Risk Manager</h1><p className="text-sm text-muted-foreground">VaR, CVaR, stress tests, drawdown — AI risk commentary</p></div>
        </div>

        <div className="flex flex-wrap gap-2">
          {TRACKED.map(t => (
            <button key={t} onClick={() => setTickers(t)} disabled={loading}
              className={`px-4 py-2 rounded-lg text-sm font-mono font-semibold transition-all border ${
                tickers === t ? 'bg-primary/10 text-primary border-primary/30' : 'bg-card text-foreground/70 border-border hover:border-primary/30'
              } disabled:opacity-40`}>{t}</button>
          ))}
        </div>

        <div className="flex gap-2">
          <input value={tickers} onChange={e => setTickers(e.target.value.toUpperCase())}
            className="flex-1 px-4 py-2 rounded-lg text-sm border bg-card text-foreground font-mono" style={{ borderColor: 'hsl(var(--border))' }}
            placeholder="AAPL,MSFT,NVDA" onKeyDown={e => e.key === 'Enter' && analyze()} />
          <button onClick={analyze} disabled={loading || !tickers}
            className="px-6 py-2 rounded-lg text-sm font-semibold text-white transition-all disabled:opacity-40"
            style={{ background: loading ? '#6b7280' : 'linear-gradient(135deg, #ef4444, #f97316)' }}>
            {loading ? <span className="flex items-center gap-2"><span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" /> Analyzing...</span>
              : <span className="flex items-center gap-2"><Shield size={16} /> Analyze Risk</span>}
          </button>
        </div>

        {error && <div className="p-4 rounded-xl border border-red-500/20 bg-red-500/5 text-sm text-red-400">{error}</div>}

        {result && (
          <>
            <div className="grid grid-cols-4 gap-3">
              {[
                { label: 'Portfolio Value', value: `$${(result.portfolio_value / 1e3).toFixed(1)}K`, color: '#34d399', icon: DollarSign },
                { label: 'Total Return', value: `${(result.total_return * 100).toFixed(1)}%`, color: result.total_return >= 0 ? '#34d399' : '#f87171', icon: TrendingDown },
                { label: 'Current Drawdown', value: `${(result.drawdown.current * 100).toFixed(1)}%`, color: result.drawdown.in_drawdown ? '#f87171' : '#34d399', icon: AlertTriangle },
                { label: 'Max Drawdown', value: `${(result.drawdown.max_drawdown * 100).toFixed(1)}%`, color: '#f59e0b', icon: TrendingDown },
              ].map(stat => {
                const Icon = stat.icon;
                return <div key={stat.label} className="p-4 rounded-xl border" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
                  <div className="flex items-center gap-2 mb-2"><Icon size={14} style={{ color: stat.color }} /><span className="text-[11px] text-muted-foreground/60">{stat.label}</span></div>
                  <span className="text-xl font-bold font-mono" style={{ color: stat.color }}>{stat.value}</span>
                </div>;
              })}
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div className="p-4 rounded-xl border" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
                <h3 className="text-xs font-semibold text-muted-foreground/60 mb-3">Tail Risk Metrics</h3>
                <div className="space-y-2">
                  {[
                    { label: 'VaR (95%)', value: `${(result.tail_risk.var_95 * 100).toFixed(2)}%`, color: '#f87171' },
                    { label: 'CVaR (95%)', value: `${(result.tail_risk.cvar_95 * 100).toFixed(2)}%`, color: '#ef4444' },
                    { label: 'VaR (99%)', value: `${(result.tail_risk.var_99 * 100).toFixed(2)}%`, color: '#dc2626' },
                    { label: 'CVaR (99%)', value: `${(result.tail_risk.cvar_99 * 100).toFixed(2)}%`, color: '#b91c1c' },
                    { label: 'Skewness', value: result.tail_risk.skewness.toFixed(3), color: '#f59e0b' },
                    { label: 'Kurtosis', value: result.tail_risk.kurtosis.toFixed(2), color: '#f59e0b' },
                  ].map(m => (
                    <div key={m.label} className="flex items-center justify-between">
                      <span className="text-xs text-muted-foreground/70">{m.label}</span>
                      <span className="text-xs font-mono font-semibold" style={{ color: m.color }}>{m.value}</span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="p-4 rounded-xl border" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
                <h3 className="text-xs font-semibold text-muted-foreground/60 mb-3">Stress Test Scenarios</h3>
                <div className="space-y-2">
                  {Object.entries(result.stress_test.scenarios).map(([scenario, data]) => (
                    <div key={scenario} className="p-2 rounded-lg" style={{ background: 'hsl(var(--muted))' }}>
                      <div className="flex items-center justify-between">
                        <span className="text-xs text-muted-foreground/80 capitalize">{scenario.replace(/_/g, ' ')}</span>
                        <span className={`text-xs font-mono font-semibold ${data.impact < 0 ? 'text-red-400' : 'text-emerald-400'}`}>
                          {data.impact > 0 ? '+' : ''}{(data.impact * 100).toFixed(1)}%
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            {result.volatility && (
              <div className="rounded-xl border overflow-hidden" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
                <div className="p-3 border-b text-xs font-semibold text-muted-foreground/60" style={{ borderColor: 'hsl(var(--border))' }}>Asset Volatility & Sizing</div>
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead><tr className="border-b text-[11px] uppercase tracking-wider text-muted-foreground/50" style={{ borderColor: 'hsl(var(--border))' }}>
                      <th className="text-left p-3 font-medium">Ticker</th><th className="text-right p-3 font-medium">Ann. Volatility</th><th className="text-right p-3 font-medium">Target Weight</th>
                    </tr></thead>
                    <tbody>{Object.entries(result.volatility).map(([t, vol]) => (
                      <tr key={t} className="border-b transition-colors hover:bg-white/[0.02]" style={{ borderColor: 'hsl(var(--border))' }}>
                        <td className="p-3 font-mono font-bold text-foreground/80">{t}</td>
                        <td className="p-3 text-right font-mono text-xs text-foreground/80">{(vol * 100).toFixed(1)}%</td>
                        <td className="p-3 text-right font-mono text-xs text-emerald-400">
                          {result.vol_sizing[t] ? `${(result.vol_sizing[t] * 100).toFixed(1)}%` : '-'}
                        </td>
                      </tr>
                    ))}</tbody>
                  </table>
                </div>
              </div>
            )}
          </>
        )}

        {!result && !loading && !error && (
          <div className="rounded-xl border p-8 text-center" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
            <Shield size={32} className="mx-auto text-muted-foreground/20 mb-3" />
            <p className="text-sm text-muted-foreground/60">Enter tickers for comprehensive risk analysis</p>
          </div>
        )}
      </div>
    </div>
  );
}
