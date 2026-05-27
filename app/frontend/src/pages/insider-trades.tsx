import { UserCheck, TrendingUp, TrendingDown, Minus, Search, Users } from 'lucide-react';
import { useCallback, useState } from 'react';

interface InsiderTrade {
  ticker: string;
  insider_name: string;
  title: string;
  transaction_type: string;
  shares: number;
  price: number;
  value: number;
  filing_date: string;
  signal: string;
}

interface InsiderAnalysis {
  ticker: string;
  total_trades: number;
  buy_trades: number;
  sell_trades: number;
  net_sentiment: string;
  notable_trades: { insider_name: string; title: string; transaction_type: string; value: number }[];
  analysis: string;
}

const TRACKED_TICKERS = ['AAPL', 'MSFT', 'GOOG', 'AMZN', 'NVDA', 'META', 'TSLA', 'JPM', 'V', 'WMT'];

export default function InsiderTradesPage() {
  const [ticker, setTicker] = useState('AAPL');
  const [trades, setTrades] = useState<InsiderTrade[]>([]);
  const [analysis, setAnalysis] = useState<InsiderAnalysis | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchData = useCallback(async (t: string) => {
    setTicker(t);
    setLoading(true);
    setError(null);
    setTrades([]);
    setAnalysis(null);
    try {
      const [tradesRes, analysisRes] = await Promise.all([
        fetch(`/api/insider-trades/${t}`),
        fetch(`/api/insider-trades/${t}/analysis`),
      ]);
      const tradesData = await tradesRes.json();
      const analysisData = await analysisRes.json();
      if (!tradesRes.ok) throw new Error(tradesData.detail || 'Failed');
      setTrades(tradesData.trades || []);
      setAnalysis(analysisData);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Request failed');
    }
    setLoading(false);
  }, []);

  return (
    <div className="h-full overflow-auto" style={{ background: 'hsl(var(--background))' }}>
      <div className="max-w-6xl mx-auto p-6 space-y-6">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-gradient-to-br from-purple-500/20 via-indigo-500/20 to-blue-500/20 border border-purple-500/20">
              <UserCheck size={24} className="text-purple-400" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-foreground">Insider Trades</h1>
              <p className="text-sm text-muted-foreground">AI pattern detection on insider transactions & sentiment analysis</p>
            </div>
          </div>
        </div>

        <div className="flex flex-wrap gap-2">
          {TRACKED_TICKERS.map(t => (
            <button key={t} onClick={() => fetchData(t)} disabled={loading}
              className={`px-4 py-2 rounded-lg text-sm font-mono font-semibold transition-all border ${
                ticker === t && trades.length > 0 ? 'bg-primary/10 text-primary border-primary/30' : 'bg-card text-foreground/70 border-border hover:border-primary/30'
              } disabled:opacity-40`}>{t}</button>
          ))}
        </div>

        <div className="flex gap-2">
          <input value={ticker} onChange={e => setTicker(e.target.value.toUpperCase())}
            className="flex-1 px-4 py-2 rounded-lg text-sm border bg-card text-foreground font-mono" style={{ borderColor: 'hsl(var(--border))' }}
            placeholder="Enter ticker..." onKeyDown={e => e.key === 'Enter' && fetchData(ticker)} />
          <button onClick={() => fetchData(ticker)} disabled={loading || !ticker}
            className="px-6 py-2 rounded-lg text-sm font-semibold text-white transition-all disabled:opacity-40"
            style={{ background: loading ? '#6b7280' : 'linear-gradient(135deg, #8b5cf6, #6366f1)' }}>
            {loading ? <span className="flex items-center gap-2"><span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" /> Loading...</span>
              : <span className="flex items-center gap-2"><Search size={16} /> Analyze</span>}
          </button>
        </div>

        {error && <div className="p-4 rounded-xl border border-red-500/20 bg-red-500/5 text-sm text-red-400">{error}</div>}

        {analysis && (
          <>
            <div className="grid grid-cols-4 gap-3">
              {[
                { label: 'Total Trades', value: analysis.total_trades, color: '#8b5cf6', icon: Users },
                { label: 'Buy Trades', value: analysis.buy_trades, color: '#34d399', icon: TrendingUp },
                { label: 'Sell Trades', value: analysis.sell_trades, color: '#f87171', icon: TrendingDown },
                { label: 'Sentiment', value: analysis.net_sentiment.toUpperCase(), color: analysis.net_sentiment === 'bullish' ? '#34d399' : analysis.net_sentiment === 'bearish' ? '#f87171' : '#fbbf24', icon: Minus },
              ].map(stat => {
                const Icon = stat.icon;
                return <div key={stat.label} className="p-4 rounded-xl border" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
                  <div className="flex items-center gap-2 mb-2"><Icon size={14} style={{ color: stat.color }} /><span className="text-[11px] text-muted-foreground/60">{stat.label}</span></div>
                  <span className="text-xl font-bold font-mono" style={{ color: stat.color }}>{stat.value}</span>
                </div>;
              })}
            </div>

            <div className="p-4 rounded-xl border" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
              <div className="flex items-start gap-3">
                <div className="p-2 rounded-lg shrink-0" style={{ background: analysis.net_sentiment === 'bullish' ? 'rgba(16,185,129,0.15)' : analysis.net_sentiment === 'bearish' ? 'rgba(239,68,68,0.15)' : 'rgba(251,191,36,0.15)' }}>
                  {analysis.net_sentiment === 'bullish' ? <TrendingUp size={18} className="text-emerald-400" /> : analysis.net_sentiment === 'bearish' ? <TrendingDown size={18} className="text-red-400" /> : <Minus size={18} className="text-amber-400" />}
                </div>
                <p className="text-sm text-muted-foreground/80 leading-relaxed">{analysis.analysis}</p>
              </div>
            </div>

            {analysis.notable_trades.length > 0 && (
              <div className="rounded-xl border overflow-hidden" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
                <div className="p-3 border-b text-xs font-semibold text-muted-foreground/60" style={{ borderColor: 'hsl(var(--border))' }}>Notable Large Trades</div>
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead><tr className="border-b text-[11px] uppercase tracking-wider text-muted-foreground/50" style={{ borderColor: 'hsl(var(--border))' }}>
                      <th className="text-left p-3 font-medium">Insider</th><th className="text-left p-3 font-medium">Title</th><th className="text-center p-3 font-medium">Type</th><th className="text-right p-3 font-medium">Value</th>
                    </tr></thead>
                    <tbody>{analysis.notable_trades.map((t, i) => (
                      <tr key={i} className="border-b transition-colors hover:bg-white/[0.02]" style={{ borderColor: 'hsl(var(--border))' }}>
                        <td className="p-3 font-mono text-xs text-foreground/80">{t.insider_name}</td>
                        <td className="p-3 text-xs text-muted-foreground/70">{t.title}</td>
                        <td className="p-3 text-center"><span className={`text-[10px] px-2 py-0.5 rounded-full font-semibold ${
                          t.transaction_type === 'BUY' || t.transaction_type === 'PURCHASE' ? 'bg-emerald-500/10 text-emerald-400' : 'bg-red-500/10 text-red-400'
                        }`}>{t.transaction_type}</span></td>
                        <td className="p-3 text-right font-mono text-xs text-foreground/60">${(t.value / 1e6).toFixed(1)}M</td>
                      </tr>
                    ))}</tbody>
                  </table>
                </div>
              </div>
            )}

            {trades.length > 0 && (
              <div className="rounded-xl border overflow-hidden" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
                <div className="p-3 border-b text-xs font-semibold text-muted-foreground/60" style={{ borderColor: 'hsl(var(--border))' }}>Recent Trades</div>
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead><tr className="border-b text-[11px] uppercase tracking-wider text-muted-foreground/50" style={{ borderColor: 'hsl(var(--border))' }}>
                      <th className="text-left p-3 font-medium">Insider</th><th className="text-left p-3 font-medium">Title</th><th className="text-center p-3 font-medium">Type</th><th className="text-right p-3 font-medium">Shares</th><th className="text-right p-3 font-medium">Price</th><th className="text-right p-3 font-medium">Value</th><th className="text-center p-3 font-medium">Signal</th>
                    </tr></thead>
                    <tbody>{trades.map((t, i) => (
                      <tr key={i} className="border-b transition-colors hover:bg-white/[0.02]" style={{ borderColor: 'hsl(var(--border))' }}>
                        <td className="p-3 font-mono text-xs text-foreground/80">{t.insider_name}</td>
                        <td className="p-3 text-xs text-muted-foreground/70">{t.title}</td>
                        <td className="p-3 text-center"><span className={`text-[10px] px-2 py-0.5 rounded-full font-semibold ${
                          t.transaction_type === 'BUY' || t.transaction_type === 'PURCHASE' ? 'bg-emerald-500/10 text-emerald-400' : 'bg-red-500/10 text-red-400'
                        }`}>{t.transaction_type}</span></td>
                        <td className="p-3 text-right font-mono text-xs text-foreground/80">{t.shares.toLocaleString()}</td>
                        <td className="p-3 text-right font-mono text-xs text-foreground/60">${t.price.toFixed(2)}</td>
                        <td className="p-3 text-right font-mono text-xs text-foreground/60">${(t.value / 1e3).toFixed(0)}K</td>
                        <td className="p-3 text-center"><span className={`text-[10px] px-1.5 py-0.5 rounded-full font-medium ${
                          t.signal === 'bullish' ? 'bg-emerald-500/10 text-emerald-400' : t.signal === 'bearish' ? 'bg-red-500/10 text-red-400' : 'bg-amber-500/10 text-amber-400'
                        }`}>{t.signal}</span></td>
                      </tr>
                    ))}</tbody>
                  </table>
                </div>
              </div>
            )}
          </>
        )}

        {!analysis && !loading && !error && (
          <div className="rounded-xl border p-8 text-center" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
            <UserCheck size={32} className="mx-auto text-muted-foreground/20 mb-3" />
            <p className="text-sm text-muted-foreground/60">Select a ticker to analyze insider trading patterns</p>
          </div>
        )}
      </div>
    </div>
  );
}
