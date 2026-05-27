import { CalendarDays, TrendingUp, TrendingDown, Brain, DollarSign, BarChart3, RefreshCw } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';

interface EarningsRecord {
  ticker: string;
  report_period: string;
  fiscal_period: string | null;
  filing_date: string;
  currency: string | null;
  revenue: number | null;
  estimated_revenue: number | null;
  revenue_surprise: string | null;
  eps: number | null;
  estimated_eps: number | null;
  eps_surprise: string | null;
  eps_surprise_pct: number | null;
  finsent_score: number | null;
  ai_prediction: string | null;
  ai_confidence: number | null;
}

const SIGNAL_COLORS = {
  BEAT: { bg: 'rgba(16,185,129,0.12)', text: '#34d399', border: 'rgba(16,185,129,0.3)' },
  MISS: { bg: 'rgba(239,68,68,0.12)', text: '#f87171', border: 'rgba(239,68,68,0.3)' },
  MEET: { bg: 'rgba(251,191,36,0.12)', text: '#fbbf24', border: 'rgba(251,191,36,0.3)' },
};

export default function EarningsCalendarPage() {
  const [records, setRecords] = useState<EarningsRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch('/api/earnings/calendar');
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Failed to fetch earnings');
      setRecords(data.results || []);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Request failed');
    }
    setLoading(false);
  }, []);

  useEffect(() => { fetchData(); }, [fetchData]);

  const sorted = [...records].sort((a, b) => (a.finsent_score ?? 0) - (b.finsent_score ?? 0));

  return (
    <div className="h-full overflow-auto" style={{ background: 'hsl(var(--background))' }}>
      <div className="max-w-6xl mx-auto p-6 space-y-6">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-gradient-to-br from-emerald-500/20 via-teal-500/20 to-cyan-500/20 border border-emerald-500/20">
              <CalendarDays size={24} className="text-emerald-400" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-foreground">Earnings Calendar</h1>
              <p className="text-sm text-muted-foreground">Latest earnings data with AI surprise predictions & FinSent scores</p>
            </div>
          </div>
          <button onClick={fetchData} disabled={loading}
            className="p-2 rounded-lg border border-border hover:border-primary/30 text-muted-foreground transition-all">
            <RefreshCw size={16} className={loading ? 'animate-spin' : ''} />
          </button>
        </div>

        {error && (
          <div className="p-4 rounded-xl border border-red-500/20 bg-red-500/5 text-sm text-red-400">{error}</div>
        )}

        {loading && (
          <div className="flex items-center justify-center py-20">
            <div className="flex flex-col items-center gap-3">
              <span className="w-6 h-6 border-2 border-emerald-400/30 border-t-emerald-400 rounded-full animate-spin" />
              <span className="text-xs text-muted-foreground/60">Loading earnings data...</span>
            </div>
          </div>
        )}

        {!loading && sorted.length === 0 && !error && (
          <div className="rounded-xl border p-8 text-center" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
            <CalendarDays size={32} className="mx-auto text-muted-foreground/20 mb-3" />
            <p className="text-sm text-muted-foreground/60">No earnings data available</p>
          </div>
        )}

        {/* Summary cards */}
        {sorted.length > 0 && (
          <>
            <div className="grid grid-cols-4 gap-3">
              {[
                { label: 'Total Earnings', value: sorted.length, color: '#6366f1', icon: BarChart3 },
                { label: 'Avg FinSent', value: `${(sorted.reduce((s, r) => s + (r.finsent_score ?? 50), 0) / sorted.length).toFixed(0)}`, color: '#10b981', icon: TrendingUp },
                { label: 'Beat Rate', value: `${(sorted.filter(r => r.eps_surprise === 'BEAT').length / sorted.length * 100).toFixed(0)}%`, color: '#34d399', icon: DollarSign },
                { label: 'Miss Rate', value: `${(sorted.filter(r => r.eps_surprise === 'MISS').length / sorted.length * 100).toFixed(0)}%`, color: '#f87171', icon: TrendingDown },
              ].map(stat => {
                const Icon = stat.icon;
                return (
                  <div key={stat.label} className="p-4 rounded-xl border" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
                    <div className="flex items-center gap-2 mb-2">
                      <Icon size={14} style={{ color: stat.color }} />
                      <span className="text-[11px] text-muted-foreground/60">{stat.label}</span>
                    </div>
                    <span className="text-xl font-bold font-mono" style={{ color: stat.color }}>{stat.value}</span>
                  </div>
                );
              })}
            </div>

            {/* Table */}
            <div className="rounded-xl border overflow-hidden" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b text-[11px] uppercase tracking-wider text-muted-foreground/50"
                      style={{ borderColor: 'hsl(var(--border))' }}>
                      <th className="text-left p-3 font-medium">Ticker</th>
                      <th className="text-left p-3 font-medium">Period</th>
                      <th className="text-right p-3 font-medium">EPS</th>
                      <th className="text-right p-3 font-medium">Est. EPS</th>
                      <th className="text-center p-3 font-medium">Surprise</th>
                      <th className="text-right p-3 font-medium">Δ%</th>
                      <th className="text-right p-3 font-medium">Revenue</th>
                      <th className="text-center p-3 font-medium">FinSent</th>
                      <th className="text-center p-3 font-medium">AI Prediction</th>
                    </tr>
                  </thead>
                  <tbody>
                    {sorted.map((r) => {
                      const sc = SIGNAL_COLORS[r.eps_surprise as keyof typeof SIGNAL_COLORS] ||
                        { bg: 'transparent', text: 'inherit', border: 'transparent' };
                      const finsent = r.finsent_score ?? 50;
                      return (
                        <tr key={r.ticker} className="border-b transition-colors hover:bg-white/[0.02]"
                          style={{ borderColor: 'hsl(var(--border))' }}>
                          <td className="p-3">
                            <span className="font-mono font-bold text-foreground/80">{r.ticker}</span>
                          </td>
                          <td className="p-3 text-muted-foreground/70 text-xs font-mono">{r.fiscal_period || r.report_period}</td>
                          <td className="p-3 text-right font-mono text-xs text-foreground/80">
                            {r.eps != null ? r.eps.toFixed(2) : '-'}
                          </td>
                          <td className="p-3 text-right font-mono text-xs text-foreground/60">
                            {r.estimated_eps != null ? r.estimated_eps.toFixed(2) : '-'}
                          </td>
                          <td className="p-3 text-center">
                            {r.eps_surprise && (
                              <span className="text-[10px] px-2 py-0.5 rounded-full font-semibold"
                                style={{ background: sc.bg, color: sc.text, border: `1px solid ${sc.border}` }}>
                                {r.eps_surprise}
                              </span>
                            )}
                          </td>
                          <td className="p-3 text-right font-mono text-xs"
                            style={{ color: r.eps_surprise_pct != null && r.eps_surprise_pct > 0 ? '#34d399' : r.eps_surprise_pct != null && r.eps_surprise_pct < 0 ? '#f87171' : 'inherit' }}>
                            {r.eps_surprise_pct != null ? `${r.eps_surprise_pct > 0 ? '+' : ''}${r.eps_surprise_pct.toFixed(1)}%` : '-'}
                          </td>
                          <td className="p-3 text-right font-mono text-xs text-foreground/60">
                            {r.revenue != null ? `$${(r.revenue / 1e9).toFixed(1)}B` : '-'}
                          </td>
                          <td className="p-3 text-center">
                            <div className="inline-flex items-center gap-1.5">
                              <div className="w-16 h-1.5 rounded-full bg-white/5 overflow-hidden">
                                <div className="h-full rounded-full transition-all"
                                  style={{
                                    width: `${finsent}%`,
                                    background: finsent > 60 ? '#10b981' : finsent > 40 ? '#f59e0b' : '#ef4444',
                                  }} />
                              </div>
                              <span className="text-[10px] font-mono text-muted-foreground/60">{finsent.toFixed(0)}</span>
                            </div>
                          </td>
                          <td className="p-3 text-center">
                            {r.ai_prediction ? (
                              <div className="inline-flex items-center gap-1.5">
                                <span className={`text-[10px] px-1.5 py-0.5 rounded-full font-semibold ${
                                  r.ai_prediction === 'BEAT' ? 'bg-emerald-500/10 text-emerald-400' :
                                  r.ai_prediction === 'MISS' ? 'bg-red-500/10 text-red-400' :
                                  'bg-amber-500/10 text-amber-400'
                                }`}>{r.ai_prediction}</span>
                                {r.ai_confidence != null && (
                                  <span className="text-[10px] font-mono text-muted-foreground/40">
                                    {(r.ai_confidence * 100).toFixed(0)}%
                                  </span>
                                )}
                              </div>
                            ) : (
                              <Brain size={14} className="text-muted-foreground/20 mx-auto" />
                            )}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
