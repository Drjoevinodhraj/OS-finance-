import { Activity, BarChart3, TrendingUp, DollarSign, Play } from 'lucide-react';
import { useCallback, useState } from 'react';

interface ImpactResult {
  ticker: string;
  price: number;
  daily_volume: number;
  daily_volatility: number;
  trade_value: number;
  impact: { permanent_impact: number; temporary_impact: number; total_impact_bps: number };
}

interface ScheduleResult {
  ticker: string;
  price: number;
  daily_volume: number;
  daily_volatility: number;
  total_shares: number;
  schedule: { period: number; shares: number; fraction: number; price_impact: number }[];
  total_cost: number;
  avg_price_impact: number;
}

const TRACKED = ['AAPL', 'MSFT', 'GOOG', 'AMZN', 'NVDA', 'META', 'TSLA', 'JPM', 'V', 'WMT'];

export default function ExecutionSimulatorPage() {
  const [ticker, setTicker] = useState('AAPL');
  const [shares, setShares] = useState('10000');
  const [periods, setPeriods] = useState('10');
  const [impact, setImpact] = useState<ImpactResult | null>(null);
  const [schedule, setSchedule] = useState<ScheduleResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const runSimulation = useCallback(async () => {
    setLoading(true);
    setError(null);
    setImpact(null);
    setSchedule(null);
    try {
      const [impactRes, schedRes] = await Promise.all([
        fetch('/api/execution/impact', {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ ticker, shares: parseFloat(shares), n_periods: parseInt(periods) }),
        }),
        fetch('/api/execution/schedule', {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ ticker, shares: parseFloat(shares), n_periods: parseInt(periods) }),
        }),
      ]);
      const impactData = await impactRes.json();
      const schedData = await schedRes.json();
      if (!impactRes.ok) throw new Error(impactData.detail || 'Impact calc failed');
      if (!schedRes.ok) throw new Error(schedData.detail || 'Schedule failed');
      setImpact(impactData);
      setSchedule(schedData);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Request failed');
    }
    setLoading(false);
  }, [ticker, shares, periods]);

  return (
    <div className="h-full overflow-auto" style={{ background: 'hsl(var(--background))' }}>
      <div className="max-w-6xl mx-auto p-6 space-y-6">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-blue-500/20 via-cyan-500/20 to-teal-500/20 border border-blue-500/20">
            <Activity size={24} className="text-blue-400" />
          </div>
          <div><h1 className="text-xl font-bold text-foreground">Execution Simulator</h1><p className="text-sm text-muted-foreground">Almgren-Chriss market impact model & trade scheduling</p></div>
        </div>

        <div className="flex flex-wrap gap-2">
          {TRACKED.map(t => (
            <button key={t} onClick={() => setTicker(t)} disabled={loading}
              className={`px-4 py-2 rounded-lg text-sm font-mono font-semibold transition-all border ${
                ticker === t ? 'bg-primary/10 text-primary border-primary/30' : 'bg-card text-foreground/70 border-border hover:border-primary/30'
              } disabled:opacity-40`}>{t}</button>
          ))}
        </div>

        <div className="grid grid-cols-3 gap-3">
          <div>
            <label className="text-[10px] text-muted-foreground/60 font-semibold uppercase tracking-wider">Ticker</label>
            <input value={ticker} onChange={e => setTicker(e.target.value.toUpperCase())}
              className="w-full mt-1 px-4 py-2 rounded-lg text-sm border bg-card text-foreground font-mono" style={{ borderColor: 'hsl(var(--border))' }} />
          </div>
          <div>
            <label className="text-[10px] text-muted-foreground/60 font-semibold uppercase tracking-wider">Shares</label>
            <input type="number" value={shares} onChange={e => setShares(e.target.value)}
              className="w-full mt-1 px-4 py-2 rounded-lg text-sm border bg-card text-foreground font-mono" style={{ borderColor: 'hsl(var(--border))' }} />
          </div>
          <div>
            <label className="text-[10px] text-muted-foreground/60 font-semibold uppercase tracking-wider">Periods</label>
            <input type="number" value={periods} onChange={e => setPeriods(e.target.value)}
              className="w-full mt-1 px-4 py-2 rounded-lg text-sm border bg-card text-foreground font-mono" style={{ borderColor: 'hsl(var(--border))' }} />
          </div>
        </div>

        <button onClick={runSimulation} disabled={loading || !ticker || !shares}
          className="px-6 py-2 rounded-lg text-sm font-semibold text-white transition-all disabled:opacity-40"
          style={{ background: loading ? '#6b7280' : 'linear-gradient(135deg, #06b6d4, #3b82f6)' }}>
          {loading ? <span className="flex items-center gap-2"><span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" /> Simulating...</span>
            : <span className="flex items-center gap-2"><Play size={16} /> Run Simulation</span>}
        </button>

        {error && <div className="p-4 rounded-xl border border-red-500/20 bg-red-500/5 text-sm text-red-400">{error}</div>}

        {impact && (
          <>
            <div className="grid grid-cols-4 gap-3">
              {[
                { label: 'Trade Value', value: `$${(impact.trade_value / 1e6).toFixed(2)}M`, color: '#34d399', icon: DollarSign },
                { label: 'Price', value: `$${impact.price.toFixed(2)}`, color: '#06b6d4', icon: TrendingUp },
                { label: 'Daily Vol', value: `${impact.daily_volatility.toFixed(2)}%`, color: '#f59e0b', icon: Activity },
                { label: 'Total Impact', value: `${impact.impact.total_impact_bps.toFixed(1)} bps`, color: '#f87171', icon: BarChart3 },
              ].map(stat => {
                const Icon = stat.icon;
                return <div key={stat.label} className="p-4 rounded-xl border" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
                  <div className="flex items-center gap-2 mb-2"><Icon size={14} style={{ color: stat.color }} /><span className="text-[11px] text-muted-foreground/60">{stat.label}</span></div>
                  <span className="text-lg font-bold font-mono" style={{ color: stat.color }}>{stat.value}</span>
                </div>;
              })}
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div className="p-4 rounded-xl border" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
                <h3 className="text-xs font-semibold text-muted-foreground/60 mb-3">Market Impact Breakdown</h3>
                <div className="space-y-2">
                  {[
                    { label: 'Permanent Impact', value: `${(impact.impact.permanent_impact * 100).toFixed(4)}%`, color: '#f59e0b' },
                    { label: 'Temporary Impact', value: `${(impact.impact.temporary_impact * 100).toFixed(4)}%`, color: '#f97316' },
                    { label: 'Total (bps)', value: `${impact.impact.total_impact_bps.toFixed(1)} bps`, color: '#ef4444' },
                  ].map(m => (
                    <div key={m.label} className="flex items-center justify-between p-2 rounded-lg" style={{ background: 'hsl(var(--muted))' }}>
                      <span className="text-xs text-muted-foreground/70">{m.label}</span>
                      <span className="text-xs font-mono font-semibold" style={{ color: m.color }}>{m.value}</span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="p-4 rounded-xl border" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
                <h3 className="text-xs font-semibold text-muted-foreground/60 mb-3">Execution Summary</h3>
                <div className="space-y-2">
                  <div className="flex items-center justify-between p-2 rounded-lg" style={{ background: 'hsl(var(--muted))' }}>
                    <span className="text-xs text-muted-foreground/70">Total Cost</span>
                    <span className="text-xs font-mono font-semibold text-red-400">${(schedule?.total_cost || 0).toFixed(2)}</span>
                  </div>
                  <div className="flex items-center justify-between p-2 rounded-lg" style={{ background: 'hsl(var(--muted))' }}>
                    <span className="text-xs text-muted-foreground/70">Avg Price Impact</span>
                    <span className="text-xs font-mono font-semibold text-orange-400">{(schedule?.avg_price_impact || 0).toFixed(4)}%</span>
                  </div>
                  <div className="flex items-center justify-between p-2 rounded-lg" style={{ background: 'hsl(var(--muted))' }}>
                    <span className="text-xs text-muted-foreground/70">Daily Volume</span>
                    <span className="text-xs font-mono text-foreground/60">{impact.daily_volume.toLocaleString()}</span>
                  </div>
                </div>
              </div>
            </div>

            {schedule && schedule.schedule.length > 0 && (
              <div className="rounded-xl border overflow-hidden" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
                <div className="p-3 border-b text-xs font-semibold text-muted-foreground/60" style={{ borderColor: 'hsl(var(--border))' }}>Execution Schedule</div>
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead><tr className="border-b text-[11px] uppercase tracking-wider text-muted-foreground/50" style={{ borderColor: 'hsl(var(--border))' }}>
                      <th className="text-left p-3 font-medium">Period</th><th className="text-right p-3 font-medium">Shares</th>
                      <th className="text-right p-3 font-medium">Fraction</th><th className="text-right p-3 font-medium">Price Impact</th>
                    </tr></thead>
                    <tbody>{schedule.schedule.map((s, i) => (
                      <tr key={i} className="border-b transition-colors hover:bg-white/[0.02]" style={{ borderColor: 'hsl(var(--border))' }}>
                        <td className="p-3 font-mono text-xs text-foreground/80">{s.period}</td>
                        <td className="p-3 text-right font-mono text-xs text-foreground/80">{s.shares.toLocaleString()}</td>
                        <td className="p-3 text-right font-mono text-xs text-foreground/60">{(s.fraction * 100).toFixed(1)}%</td>
                        <td className="p-3 text-right font-mono text-xs" style={{ color: s.price_impact > 0 ? '#f87171' : '#34d399' }}>
                          {(s.price_impact * 100).toFixed(4)}%
                        </td>
                      </tr>
                    ))}</tbody>
                  </table>
                </div>
              </div>
            )}
          </>
        )}

        {!impact && !loading && !error && (
          <div className="rounded-xl border p-8 text-center" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
            <Activity size={32} className="mx-auto text-muted-foreground/20 mb-3" />
            <p className="text-sm text-muted-foreground/60">Set trade parameters and run the Almgren-Chriss simulation</p>
          </div>
        )}
      </div>
    </div>
  );
}
