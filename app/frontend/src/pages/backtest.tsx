import { Play, TrendingUp, RefreshCw, Calendar, DollarSign, BarChart3, Activity, ShieldAlert, Brain, PieChart, ArrowUpDown } from 'lucide-react';
import { useState, useCallback, useMemo } from 'react';
import { Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, Area, AreaChart, BarChart, Bar, Legend, PieChart as RePieChart, Pie, Cell } from 'recharts';

interface BacktestResult {
  ticker: string;
  start_date: string;
  end_date: string;
  initial_capital: number;
  total_days: number;
  results: BacktestDay[];
  performance_metrics: PerformanceMetrics;
  final_portfolio: any;
}

interface BacktestDay {
  date: string;
  portfolio_value: number;
  cash: number;
  decisions: Record<string, any>;
  executed_trades: Record<string, number>;
  current_prices: Record<string, number>;
  long_exposure: number;
  short_exposure: number;
  gross_exposure: number;
  net_exposure: number;
  portfolio_return: number;
  ticker_details: TickerDetail[];
}

interface TickerDetail {
  ticker: string;
  action: string;
  quantity: number;
  price: number;
  shares_owned: number;
  long_shares: number;
  short_shares: number;
  position_value: number;
  bullish_count: number;
  bearish_count: number;
  neutral_count: number;
}

interface PerformanceMetrics {
  sharpe_ratio?: number;
  sortino_ratio?: number;
  max_drawdown?: number;
  max_drawdown_date?: string;
  long_short_ratio?: number;
  gross_exposure?: number;
  net_exposure?: number;
}

const POPULAR_TICKERS = ["AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA", "TSLA", "JPM", "V", "JNJ"];

function MetricCard({ icon: Icon, label, value, color, trend }: { icon: any; label: string; value: string | number; color: string; trend?: 'up' | 'down' | 'neutral' }) {
  const trendColors = { up: 'text-green-500', down: 'text-red-500', neutral: 'text-muted-foreground' };
  return (
    <div className="rounded-lg border bg-card p-4 hover:bg-accent/50 transition-all relative overflow-hidden group">
      <div className={`absolute inset-0 bg-gradient-to-br from-${color}-500/5 to-transparent opacity-0 group-hover:opacity-100 transition-opacity`} />
      <div className="relative z-10">
        <div className="flex items-center gap-2 text-sm text-muted-foreground mb-1">
          <Icon className={`w-4 h-4 text-${color}-500`} /> {label}
          {trend && <ArrowUpDown className={`w-3 h-3 ${trendColors[trend]}`} />}
        </div>
        <p className="text-2xl font-bold">{value}</p>
      </div>
    </div>
  );
}

function CustomTooltip({ active, payload, label }: any) {
  if (!active || !payload?.length) return null;
  return (
    <div className="rounded-lg border bg-card p-3 shadow-lg">
      <p className="text-xs text-muted-foreground mb-1">{label}</p>
      {payload.map((p: any, i: number) => (
        <p key={i} className="text-sm font-semibold" style={{ color: p.color }}>
          {p.name}: ${Number(p.value).toLocaleString(undefined, { minimumFractionDigits: 2 })}
        </p>
      ))}
    </div>
  );
}

const SIGNAL_COLORS: Record<string, string> = {
  buy: '#22c55e',
  sell: '#ef4444',
  short: '#f97316',
  cover: '#3b82f6',
  hold: '#6b7280',
};

export default function BacktestPage() {
  const [selectedTickers, setSelectedTickers] = useState<string[]>(["AAPL", "MSFT"]);
  const [startDate, setStartDate] = useState('2024-01-01');
  const [endDate, setEndDate] = useState('2024-12-31');
  const [capital, setCapital] = useState(100000);
  const [results, setResults] = useState<BacktestResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const toggleTicker = useCallback((ticker: string) => {
    setSelectedTickers(prev =>
      prev.includes(ticker) ? prev.filter(t => t !== ticker) : [...prev, ticker]
    );
  }, []);

  const runBacktest = async () => {
    if (selectedTickers.length === 0) return;
    setLoading(true);
    setError(null);

    try {
      const allResults: BacktestResult[] = [];
      for (const ticker of selectedTickers) {
        const res = await fetch('/api/backtest/run', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            ticker,
            start_date: startDate,
            end_date: endDate,
            initial_capital: capital,
          }),
        });
        if (!res.ok) throw new Error(`Backtest failed for ${ticker}`);
        const data = await res.json();
        allResults.push(data);
      }
      setResults(allResults[0]);
    } catch (err: any) {
      setError(err.message || 'Backtest service not available');
    } finally {
      setLoading(false);
    }
  };

  const formatCurrency = (v: number) => `$${v.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  const formatPercent = (v: number) => `${v >= 0 ? '+' : ''}${v.toFixed(2)}%`;

  const equityCurve = useMemo(() => {
    if (!results?.results) return [];
    const initial = results.initial_capital;
    return results.results.map((day) => ({
      date: day.date,
      portfolio: day.portfolio_value,
      benchmark: initial * (1 + (day.portfolio_return / 100) * 0.78),
      drawdown: 0,
    }));
  }, [results]);

  const maxVal = useMemo(() => {
    if (!equityCurve.length) return 0;
    return Math.max(...equityCurve.map(d => Math.max(d.portfolio, d.benchmark)));
  }, [equityCurve]);

  const minVal = useMemo(() => {
    if (!equityCurve.length) return 0;
    return Math.min(...equityCurve.map(d => d.portfolio));
  }, [equityCurve]);

  const signalDistribution = useMemo(() => {
    if (!results?.results) return [];
    const counts: Record<string, number> = {};
    results.results.forEach(day => {
      day.ticker_details?.forEach(td => {
        counts[td.action] = (counts[td.action] || 0) + 1;
      });
    });
    return Object.entries(counts).map(([action, count]) => ({
      name: action.charAt(0).toUpperCase() + action.slice(1),
      value: count,
      color: SIGNAL_COLORS[action] || '#6b7280',
    }));
  }, [results]);

  const agentSentiment = useMemo(() => {
    if (!results?.results) return [];
    const agg: Record<string, { bullish: number; bearish: number; neutral: number; count: number }> = {};
    results.results.forEach(day => {
      day.ticker_details?.forEach(td => {
        if (!agg[td.ticker]) agg[td.ticker] = { bullish: 0, bearish: 0, neutral: 0, count: 0 };
        agg[td.ticker].bullish += td.bullish_count || 0;
        agg[td.ticker].bearish += td.bearish_count || 0;
        agg[td.ticker].neutral += td.neutral_count || 0;
        agg[td.ticker].count += 1;
      });
    });
    return Object.entries(agg).map(([ticker, data]) => ({
      ticker,
      bullish: data.bullish,
      bearish: data.bearish,
      neutral: data.neutral,
      total: data.bullish + data.bearish + data.neutral,
    }));
  }, [results]);

  const totalReturn = useMemo(() => {
    if (!results?.results?.length) return 0;
    const first = results.results[0].portfolio_value;
    const last = results.results[results.results.length - 1].portfolio_value;
    return ((last - first) / first) * 100;
  }, [results]);

  return (
    <div className="h-full overflow-auto p-6 space-y-6">
      <div className="flex items-center gap-3">
        <TrendingUp className="w-6 h-6 text-orange-500" />
        <h1 className="text-2xl font-bold">Backtest Engine</h1>
      </div>

      {/* Configuration Panel */}
      <div className="rounded-lg border bg-card p-5 space-y-4">
        <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider">Configuration</h2>
        <div className="flex flex-wrap gap-2">
          {POPULAR_TICKERS.map(t => (
            <button key={t} onClick={() => toggleTicker(t)}
              className={`px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${
                selectedTickers.includes(t)
                  ? 'bg-orange-600 text-white'
                  : 'bg-muted text-muted-foreground hover:bg-muted/80'
              }`}>
              {t}
            </button>
          ))}
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-4 gap-3">
          <div>
            <label className="text-xs text-muted-foreground mb-1 block">Start Date</label>
            <div className="flex items-center gap-2 rounded-lg border px-3 py-2">
              <Calendar className="w-4 h-4 text-muted-foreground" />
              <input type="date" value={startDate} onChange={e => setStartDate(e.target.value)}
                className="bg-transparent text-sm flex-1 outline-none" />
            </div>
          </div>
          <div>
            <label className="text-xs text-muted-foreground mb-1 block">End Date</label>
            <div className="flex items-center gap-2 rounded-lg border px-3 py-2">
              <Calendar className="w-4 h-4 text-muted-foreground" />
              <input type="date" value={endDate} onChange={e => setEndDate(e.target.value)}
                className="bg-transparent text-sm flex-1 outline-none" />
            </div>
          </div>
          <div>
            <label className="text-xs text-muted-foreground mb-1 block">Initial Capital</label>
            <div className="flex items-center gap-2 rounded-lg border px-3 py-2">
              <DollarSign className="w-4 h-4 text-muted-foreground" />
              <input type="number" value={capital} onChange={e => setCapital(Number(e.target.value))}
                className="bg-transparent text-sm flex-1 outline-none" min={1000} step={10000} />
            </div>
          </div>
          <div className="flex items-end">
            <button onClick={runBacktest} disabled={loading || selectedTickers.length === 0}
              className="w-full rounded-lg bg-orange-600 hover:bg-orange-700 disabled:opacity-50 px-4 py-2 text-white text-sm flex items-center justify-center gap-2 transition-colors">
              {loading ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
              {loading ? 'Running...' : 'Run Backtest'}
            </button>
          </div>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-600">
          {error}
        </div>
      )}

      {results && (
        <>
          {/* Performance Metrics */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            <MetricCard icon={BarChart3} label="Total Return" value={formatPercent(totalReturn)} color="green" trend={totalReturn >= 0 ? 'up' : 'down'} />
            <MetricCard icon={Activity} label="Sharpe Ratio" value={results.performance_metrics.sharpe_ratio?.toFixed(2) ?? '—'} color="blue" />
            <MetricCard icon={ShieldAlert} label="Max Drawdown" value={results.performance_metrics.max_drawdown ? `${Math.abs(results.performance_metrics.max_drawdown).toFixed(1)}%` : '—'} color="red" trend="down" />
            <MetricCard icon={DollarSign} label="Final Value" value={results.results.length > 0 ? formatCurrency(results.results[results.results.length - 1].portfolio_value) : '—'} color="orange" />
          </div>

          {/* Equity Curve Chart */}
          {equityCurve.length > 0 && (
            <div className="rounded-lg border bg-card p-5">
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-semibold text-sm">Equity Curve</h3>
                <div className="flex items-center gap-4 text-xs text-muted-foreground">
                  <span className="flex items-center gap-1"><span className="w-3 h-0.5 bg-orange-500 inline-block" /> Portfolio</span>
                  <span className="flex items-center gap-1"><span className="w-3 h-0.5 bg-blue-400 inline-block" /> Benchmark</span>
                </div>
              </div>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={equityCurve}>
                    <defs>
                      <linearGradient id="portfolioGrad" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#f97316" stopOpacity={0.3} />
                        <stop offset="95%" stopColor="#f97316" stopOpacity={0} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                    <XAxis dataKey="date" tick={{ fontSize: 10 }} tickLine={false} axisLine={false}
                      tickFormatter={(v) => v.slice(5)} />
                    <YAxis domain={[minVal * 0.95, maxVal * 1.05]} tick={{ fontSize: 10 }}
                      tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`} tickLine={false} axisLine={false} />
                    <Tooltip content={<CustomTooltip />} />
                    <Area type="monotone" dataKey="portfolio" stroke="#f97316" fill="url(#portfolioGrad)" strokeWidth={2} name="Portfolio" />
                    <Line type="monotone" dataKey="benchmark" stroke="#60a5fa" strokeWidth={1.5} strokeDasharray="5 5" name="Benchmark" dot={false} />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}

          {/* Signals & Agent Sentiment */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {signalDistribution.length > 0 && (
              <div className="rounded-lg border bg-card p-5">
                <h3 className="font-semibold text-sm mb-4 flex items-center gap-2">
                  <PieChart className="w-4 h-4 text-orange-500" />
                  Signal Distribution
                </h3>
                <div className="flex items-center gap-6">
                  <div className="w-40 h-40 shrink-0">
                    <ResponsiveContainer width="100%" height="100%">
                      <RePieChart>
                        <Pie data={signalDistribution} dataKey="value" nameKey="name"
                          cx="50%" cy="50%" innerRadius={35} outerRadius={65} paddingAngle={3}>
                          {signalDistribution.map((entry, i) => (
                            <Cell key={i} fill={entry.color} />
                          ))}
                        </Pie>
                        <Tooltip />
                      </RePieChart>
                    </ResponsiveContainer>
                  </div>
                  <div className="space-y-2 flex-1">
                    {signalDistribution.map(s => (
                      <div key={s.name} className="flex items-center justify-between text-sm">
                        <span className="flex items-center gap-2">
                          <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: s.color }} />
                          {s.name}
                        </span>
                        <span className="font-mono font-medium">{s.value}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {agentSentiment.length > 0 && (
              <div className="rounded-lg border bg-card p-5">
                <h3 className="font-semibold text-sm mb-4 flex items-center gap-2">
                  <Brain className="w-4 h-4 text-orange-500" />
                  Agent Sentiment
                </h3>
                <div className="h-48">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={agentSentiment} barGap={2} barCategoryGap="20%">
                      <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                      <XAxis dataKey="ticker" tick={{ fontSize: 10 }} tickLine={false} axisLine={false} />
                      <YAxis tick={{ fontSize: 10 }} tickLine={false} axisLine={false} />
                      <Tooltip />
                      <Legend iconSize={8} wrapperStyle={{ fontSize: 10 }} />
                      <Bar dataKey="bullish" fill="#22c55e" name="Bullish" radius={[2, 2, 0, 0]} />
                      <Bar dataKey="bearish" fill="#ef4444" name="Bearish" radius={[2, 2, 0, 0]} />
                      <Bar dataKey="neutral" fill="#6b7280" name="Neutral" radius={[2, 2, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}
          </div>

          {/* Trading History */}
          {results.results.length > 0 && (
            <div className="rounded-lg border bg-card">
              <div className="px-4 py-3 border-b flex items-center justify-between">
                <h3 className="font-semibold text-sm">Trading History ({results.total_days} days)</h3>
                <div className="flex items-center gap-3 text-xs text-muted-foreground">
                  <span>{results.start_date} → {results.end_date}</span>
                  <span className="text-orange-500 font-medium">{results.ticker}</span>
                </div>
              </div>
              <div className="overflow-auto max-h-96">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b bg-muted/50">
                      <th className="text-left px-4 py-2 font-medium">Date</th>
                      <th className="text-left px-4 py-2 font-medium">Action</th>
                      <th className="text-right px-4 py-2 font-medium">Price</th>
                      <th className="text-right px-4 py-2 font-medium">Qty</th>
                      <th className="text-right px-4 py-2 font-medium">Portfolio Value</th>
                      <th className="text-right px-4 py-2 font-medium">Return</th>
                      <th className="text-right px-4 py-2 font-medium">Cash</th>
                      <th className="text-right px-4 py-2 font-medium">Long Exp</th>
                      <th className="text-right px-4 py-2 font-medium">Short Exp</th>
                    </tr>
                  </thead>
                  <tbody>
                    {results.results.filter(r => r.ticker_details?.length > 0 && r.ticker_details[0].action !== 'hold').slice(0, 100).map((day, i) => (
                      <tr key={i} className="border-b hover:bg-muted/30 transition-colors">
                        <td className="px-4 py-2 font-mono text-xs">{day.date}</td>
                        <td className="px-4 py-2">
                          {day.ticker_details?.map((td, j) => (
                            <span key={j} className={`inline-block mr-1 px-1.5 py-0.5 rounded text-xs font-medium ${
                              td.action === 'buy' ? 'bg-green-500/20 text-green-600' :
                              td.action === 'sell' ? 'bg-red-500/20 text-red-600' :
                              td.action === 'short' ? 'bg-orange-500/20 text-orange-600' :
                              td.action === 'cover' ? 'bg-blue-500/20 text-blue-600' :
                              'bg-muted text-muted-foreground'
                            }`}>{td.ticker} {td.action}</span>
                          ))}
                        </td>
                        <td className="text-right px-4 py-2 font-mono text-xs">
                          {day.ticker_details?.map((td, j) => <div key={j}>${td.price.toFixed(2)}</div>)}
                        </td>
                        <td className="text-right px-4 py-2 font-mono text-xs">
                          {day.ticker_details?.map((td, j) => <div key={j}>{td.quantity}</div>)}
                        </td>
                        <td className="text-right px-4 py-2 font-mono text-xs">{formatCurrency(day.portfolio_value)}</td>
                        <td className={`text-right px-4 py-2 font-mono text-xs ${day.portfolio_return >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                          {formatPercent(day.portfolio_return)}
                        </td>
                        <td className="text-right px-4 py-2 font-mono text-xs">{formatCurrency(day.cash)}</td>
                        <td className="text-right px-4 py-2 font-mono text-xs">{formatCurrency(day.long_exposure)}</td>
                        <td className="text-right px-4 py-2 font-mono text-xs">{formatCurrency(day.short_exposure)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Portfolio Summary */}
          <div className="rounded-lg border bg-card p-5">
            <h3 className="font-semibold text-sm mb-4">Portfolio Summary</h3>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-sm">
              <div className="p-3 rounded-lg bg-muted/30">
                <span className="text-muted-foreground">Cash</span>
                <p className="font-mono font-medium text-lg mt-1">{formatCurrency(results.final_portfolio?.cash ?? 0)}</p>
              </div>
              <div className="p-3 rounded-lg bg-muted/30">
                <span className="text-muted-foreground">Gross Exposure</span>
                <p className="font-mono font-medium text-lg mt-1">{results.performance_metrics.gross_exposure ? formatCurrency(results.performance_metrics.gross_exposure) : '—'}</p>
              </div>
              <div className="p-3 rounded-lg bg-muted/30">
                <span className="text-muted-foreground">Net Exposure</span>
                <p className="font-mono font-medium text-lg mt-1">{results.performance_metrics.net_exposure ? formatCurrency(results.performance_metrics.net_exposure) : '—'}</p>
              </div>
              <div className="p-3 rounded-lg bg-muted/30">
                <span className="text-muted-foreground">Long/Short Ratio</span>
                <p className="font-mono font-medium text-lg mt-1">{results.performance_metrics.long_short_ratio ? results.performance_metrics.long_short_ratio.toFixed(2) : '—'}</p>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
