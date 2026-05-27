import { BarChart3, Activity } from 'lucide-react';
import { useCallback, useState } from 'react';

interface EventCAR {
  ticker: string;
  event_date: string;
  car_0_1: number | null;
  car_0_5: number | null;
  car_0_20: number | null;
  abnormal_returns: number[] | null;
}

interface AggregateResult {
  mean_car_0_1: number;
  mean_car_0_5: number;
  mean_car_0_20: number;
  t_stat_0_1: number;
  t_stat_0_5: number;
  t_stat_0_20: number;
  positive_ratio_0_1: number;
  positive_ratio_0_5: number;
  positive_ratio_0_20: number;
}

interface EventStudyResult {
  status: string;
  tickers: string[];
  aggregate: AggregateResult | null;
  events: EventCAR[];
}

const TRACKED = ['AAPL', 'MSFT', 'GOOG', 'AMZN', 'NVDA', 'META', 'TSLA', 'JPM', 'V', 'WMT'];

export default function EventStudyPage() {
  const [tickers, setTickers] = useState('AAPL,MSFT,NVDA');
  const [result, setResult] = useState<EventStudyResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const runStudy = useCallback(async () => {
    setLoading(true);
    setError(null);
    setResult(null);
    const list = tickers.split(',').map(t => t.trim().toUpperCase()).filter(Boolean);
    try {
      const res = await fetch('/api/event-study/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ tickers: list, earnings_limit: 8 }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Event study failed');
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
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-orange-500/20 via-red-500/20 to-pink-500/20 border border-orange-500/20">
            <BarChart3 size={24} className="text-orange-400" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-foreground">Event Study</h1>
            <p className="text-sm text-muted-foreground">CAR analysis around earnings events with statistical significance</p>
          </div>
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
            placeholder="AAPL,MSFT,NVDA" onKeyDown={e => e.key === 'Enter' && runStudy()} />
          <button onClick={runStudy} disabled={loading || !tickers}
            className="px-6 py-2 rounded-lg text-sm font-semibold text-white transition-all disabled:opacity-40"
            style={{ background: loading ? '#6b7280' : 'linear-gradient(135deg, #f97316, #ef4444)' }}>
            {loading ? <span className="flex items-center gap-2"><span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" /> Computing...</span>
              : <span className="flex items-center gap-2"><Activity size={16} /> Run Study</span>}
          </button>
        </div>

        {error && <div className="p-4 rounded-xl border border-red-500/20 bg-red-500/5 text-sm text-red-400">{error}</div>}

        {result?.aggregate && (
          <>
            <div className="grid grid-cols-3 gap-3">
              {[
                { label: 'CAR [0,+1]', value: `${(result.aggregate.mean_car_0_1 * 100).toFixed(2)}%`, stat: `t=${result.aggregate.t_stat_0_1.toFixed(2)}`, color: '#f97316' },
                { label: 'CAR [0,+5]', value: `${(result.aggregate.mean_car_0_5 * 100).toFixed(2)}%`, stat: `t=${result.aggregate.t_stat_0_5.toFixed(2)}`, color: '#ef4444' },
                { label: 'CAR [0,+20]', value: `${(result.aggregate.mean_car_0_20 * 100).toFixed(2)}%`, stat: `t=${result.aggregate.t_stat_0_20.toFixed(2)}`, color: '#ec4899' },
              ].map(c => (
                <div key={c.label} className="p-4 rounded-xl border" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
                  <div className="text-[11px] text-muted-foreground/60 mb-1">{c.label}</div>
                  <div className="text-2xl font-bold font-mono" style={{ color: c.color }}>{c.value}</div>
                  <div className="text-[10px] text-muted-foreground/40 mt-1 font-mono">{c.stat}</div>
                </div>
              ))}
            </div>

            <div className="grid grid-cols-3 gap-3">
              {[
                { label: 'Positive Ratio [0,+1]', value: `${(result.aggregate.positive_ratio_0_1 * 100).toFixed(0)}%`, color: '#34d399' },
                { label: 'Positive Ratio [0,+5]', value: `${(result.aggregate.positive_ratio_0_5 * 100).toFixed(0)}%`, color: '#06b6d4' },
                { label: 'Positive Ratio [0,+20]', value: `${(result.aggregate.positive_ratio_0_20 * 100).toFixed(0)}%`, color: '#8b5cf6' },
              ].map(c => (
                <div key={c.label} className="p-4 rounded-xl border" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
                  <div className="text-[11px] text-muted-foreground/60 mb-1">{c.label}</div>
                  <div className="text-xl font-bold font-mono" style={{ color: c.color }}>{c.value}</div>
                </div>
              ))}
            </div>

            {result.events.length > 0 && (
              <div className="rounded-xl border overflow-hidden" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
                <div className="p-3 border-b text-xs font-semibold text-muted-foreground/60" style={{ borderColor: 'hsl(var(--border))' }}>Events</div>
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead><tr className="border-b text-[11px] uppercase tracking-wider text-muted-foreground/50" style={{ borderColor: 'hsl(var(--border))' }}>
                      <th className="text-left p-3 font-medium">Ticker</th><th className="text-left p-3 font-medium">Date</th>
                      <th className="text-right p-3 font-medium">CAR [0,+1]</th><th className="text-right p-3 font-medium">CAR [0,+5]</th><th className="text-right p-3 font-medium">CAR [0,+20]</th>
                    </tr></thead>
                    <tbody>{result.events.map((e, i) => (
                      <tr key={i} className="border-b transition-colors hover:bg-white/[0.02]" style={{ borderColor: 'hsl(var(--border))' }}>
                        <td className="p-3 font-mono font-bold text-foreground/80">{e.ticker}</td>
                        <td className="p-3 text-xs font-mono text-muted-foreground/70">{e.event_date}</td>
                        <td className={`p-3 text-right font-mono text-xs ${(e.car_0_1 ?? 0) > 0 ? 'text-emerald-400' : 'text-red-400'}`}>{e.car_0_1 != null ? `${(e.car_0_1 * 100).toFixed(2)}%` : '-'}</td>
                        <td className={`p-3 text-right font-mono text-xs ${(e.car_0_5 ?? 0) > 0 ? 'text-emerald-400' : 'text-red-400'}`}>{e.car_0_5 != null ? `${(e.car_0_5 * 100).toFixed(2)}%` : '-'}</td>
                        <td className={`p-3 text-right font-mono text-xs ${(e.car_0_20 ?? 0) > 0 ? 'text-emerald-400' : 'text-red-400'}`}>{e.car_0_20 != null ? `${(e.car_0_20 * 100).toFixed(2)}%` : '-'}</td>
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
            <BarChart3 size={32} className="mx-auto text-muted-foreground/20 mb-3" />
            <p className="text-sm text-muted-foreground/60">Enter tickers to compute cumulative abnormal returns around earnings</p>
          </div>
        )}
      </div>
    </div>
  );
}
