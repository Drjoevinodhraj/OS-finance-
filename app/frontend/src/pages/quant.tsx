import { BarChart3, TrendingUp, Activity, RefreshCw, Sigma, Gauge, Target, Layers, PieChart, AlertTriangle } from 'lucide-react';
import { useEffect, useState, useCallback, useMemo } from 'react';
import { PieChart as RePieChart, Pie, Cell, ResponsiveContainer, Tooltip, BarChart, Bar, XAxis, YAxis, CartesianGrid } from 'recharts';

interface QuantResult {
  sharpe_ratio: number;
  volatility: number;
  expected_return: number;
  tickers: string[];
  weights: number[];
  mean: number;
  std_dev: number;
  skewness: number;
  kurtosis: number;
}

const POPULAR_TICKERS = ["AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA", "TSLA", "JPM", "V", "JNJ"];

const COLORS = ['#f97316', '#3b82f6', '#22c55e', '#ef4444', '#a855f7', '#ec4899', '#14b8a6', '#eab308', '#6366f1', '#84cc16'];

function StatCard({ icon: Icon, label, value, color, subtitle, trend }: {
  icon: any; label: string; value: string | number; color: string; subtitle?: string; trend?: 'good' | 'bad' | 'neutral';
}) {
  const trendIcon = trend === 'good' ? '▲' : trend === 'bad' ? '▼' : '';
  const trendColor = trend === 'good' ? 'text-green-500' : trend === 'bad' ? 'text-red-500' : 'text-muted-foreground';
  return (
    <div className="rounded-lg border bg-card p-4 hover:bg-accent/50 transition-all relative overflow-hidden group">
      <div className={`absolute inset-0 bg-gradient-to-br from-${color}-500/5 to-transparent opacity-0 group-hover:opacity-100 transition-opacity`} />
      <div className="relative z-10">
        <div className="flex items-center gap-2 text-sm text-muted-foreground mb-1">
          <Icon className={`w-4 h-4 text-${color}-500`} /> {label}
        </div>
        <p className="text-2xl font-bold flex items-center gap-2">
          {value}
          {trend && <span className={`text-xs ${trendColor}`}>{trendIcon}</span>}
        </p>
        {subtitle && <p className="text-xs text-muted-foreground mt-1">{subtitle}</p>}
      </div>
    </div>
  );
}

export default function QuantPage() {
  const [results, setResults] = useState<QuantResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedTickers, setSelectedTickers] = useState<string[]>(["AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA"]);

  const toggleTicker = useCallback((ticker: string) => {
    setSelectedTickers(prev =>
      prev.includes(ticker) ? prev.filter(t => t !== ticker) : [...prev, ticker]
    );
  }, []);

  const fetchData = async () => {
    setLoading(true);
    setError(null);
    try {
      const tickerParam = selectedTickers.join(',');
      const res = await fetch(`/api/quant/run?tickers=${tickerParam}`);
      if (!res.ok) throw new Error('Quant engine not available');
      const data = await res.json();
      setResults(data);
    } catch (err: any) {
      setError(err.message || 'Quant engine not available');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const formatPct = (v: number) => `${(v * 100).toFixed(2)}%`;
  const formatNum = (v: number) => v.toFixed(4);

  const portfolioWeights = useMemo(() => {
    if (!results?.weights?.length) return [];
    return results.tickers.map((ticker, i) => ({
      name: ticker,
      value: results.weights[i] || 0,
      pct: ((results.weights[i] || 0) * 100).toFixed(1),
    }));
  }, [results]);

  const skewInterpretation = useMemo(() => {
    if (!results) return 'neutral';
    if (results.skewness > 0.5) return 'good';
    if (results.skewness < -0.5) return 'bad';
    return 'neutral';
  }, [results]);

  const kurtInterpretation = useMemo(() => {
    if (!results) return 'neutral';
    if (results.kurtosis > 1) return 'bad';
    if (results.kurtosis < -0.5) return 'good';
    return 'neutral';
  }, [results]);

  const distData = useMemo(() => {
    if (!results) return [];
    return [
      { name: 'Mean', value: results.mean, fill: '#3b82f6' },
      { name: 'Std Dev', value: results.std_dev, fill: '#f97316' },
      { name: 'Skewness', value: Math.abs(results.skewness) / 3, fill: '#a855f7' },
      { name: 'Kurtosis', value: Math.abs(results.kurtosis) / 5, fill: '#ec4899' },
    ];
  }, [results]);

  return (
    <div className="h-full overflow-auto p-6 space-y-6">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <BarChart3 className="w-6 h-6 text-blue-500" />
          <h1 className="text-2xl font-bold">Quant Engine</h1>
        </div>
        <button onClick={fetchData} disabled={loading}
          className="rounded-lg bg-blue-600 hover:bg-blue-700 disabled:opacity-50 px-4 py-2 text-white text-sm flex items-center gap-2 transition-colors">
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          Refresh
        </button>
      </div>

      <div className="rounded-lg border bg-card p-5 space-y-3">
        <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider">Analysis Universe</h2>
        <div className="flex flex-wrap gap-2">
          {POPULAR_TICKERS.map(t => (
            <button key={t} onClick={() => toggleTicker(t)}
              className={`px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${
                selectedTickers.includes(t)
                  ? 'bg-blue-600 text-white'
                  : 'bg-muted text-muted-foreground hover:bg-muted/80'
              }`}>
              {t}
            </button>
          ))}
        </div>
        <button onClick={fetchData} disabled={loading || selectedTickers.length === 0}
          className="rounded-lg bg-blue-600 hover:bg-blue-700 disabled:opacity-50 px-3 py-1.5 text-white text-xs transition-colors">
          Analyze Selected
        </button>
      </div>

      {loading && (
        <div className="flex items-center justify-center py-16">
          <RefreshCw className="w-8 h-8 animate-spin text-muted-foreground" />
        </div>
      )}

      {error && (
        <div className="rounded-lg border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-600 flex items-center gap-2">
          <Activity className="w-4 h-4" /> {error}
        </div>
      )}

      {results && !loading && (
        <>
          {/* Core Risk-Return Metrics */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <StatCard icon={TrendingUp} label="Expected Return" value={formatPct(results.expected_return)} color="green"
              subtitle="Annualized expected portfolio return" trend={results.expected_return > 0 ? 'good' : 'bad'} />
            <StatCard icon={Activity} label="Volatility" value={formatPct(results.volatility)} color="orange"
              subtitle="Annualized portfolio standard deviation" trend={results.volatility < 0.25 ? 'good' : results.volatility < 0.4 ? 'neutral' : 'bad'} />
            <StatCard icon={Gauge} label="Sharpe Ratio" value={formatNum(results.sharpe_ratio)} color="blue"
              subtitle="Risk-adjusted return (rf=4.34%)" trend={results.sharpe_ratio > 1 ? 'good' : results.sharpe_ratio > 0 ? 'neutral' : 'bad'} />
            <StatCard icon={Target} label="Std Deviation" value={formatPct(results.std_dev)} color="purple"
              subtitle="Daily return standard deviation" />
          </div>

          {/* Distribution Statistics */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <StatCard icon={Sigma} label="Mean Return (Daily)" value={formatPct(results.mean)} color="cyan" />
            <StatCard icon={Layers} label="Skewness" value={formatNum(results.skewness)} color="indigo"
              subtitle={results.skewness > 0 ? 'Positive skew (right tail)' : results.skewness < 0 ? 'Negative skew (left tail)' : 'Symmetric'}
              trend={skewInterpretation} />
            <StatCard icon={BarChart3} label="Excess Kurtosis" value={formatNum(results.kurtosis)} color="pink"
              subtitle={results.kurtosis > 0 ? 'Heavy tails (fat tail risk)' : results.kurtosis < 0 ? 'Light tails' : 'Normal tails'}
              trend={kurtInterpretation} />
          </div>

          {/* Portfolio Weights: Pie Chart + Bar Breakdown */}
          {portfolioWeights.length > 0 && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              <div className="rounded-lg border bg-card p-5">
                <h3 className="font-semibold text-sm mb-4 flex items-center gap-2">
                  <PieChart className="w-4 h-4 text-blue-500" />
                  Portfolio Allocation
                </h3>
                <div className="flex items-center justify-center gap-6">
                  <div className="w-48 h-48 shrink-0">
                    <ResponsiveContainer width="100%" height="100%">
                      <RePieChart>
                        <Pie data={portfolioWeights} dataKey="value" nameKey="name"
                          cx="50%" cy="50%" innerRadius={45} outerRadius={75} paddingAngle={2}>
                          {portfolioWeights.map((_, i) => (
                            <Cell key={i} fill={COLORS[i % COLORS.length]} />
                          ))}
                        </Pie>
                        <Tooltip formatter={(v: any) => v != null ? `${(Number(v) * 100).toFixed(1)}%` : ''} />
                      </RePieChart>
                    </ResponsiveContainer>
                  </div>
                  <div className="space-y-1.5 flex-1">
                    {portfolioWeights.map((w, i) => (
                      <div key={w.name} className="flex items-center gap-2 text-sm">
                        <span className="w-2.5 h-2.5 rounded-full shrink-0" style={{ backgroundColor: COLORS[i % COLORS.length] }} />
                        <span className="font-medium w-16">{w.name}</span>
                        <div className="flex-1 h-2 rounded-full bg-muted overflow-hidden">
                          <div className="h-full rounded-full transition-all duration-500"
                            style={{ width: `${w.value * 100}%`, backgroundColor: COLORS[i % COLORS.length] }} />
                        </div>
                        <span className="font-mono text-xs w-12 text-right">{w.pct}%</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              <div className="rounded-lg border bg-card p-5">
                <h3 className="font-semibold text-sm mb-4 flex items-center gap-2">
                  <BarChart3 className="w-4 h-4 text-blue-500" />
                  Distribution Metrics
                </h3>
                <div className="h-56">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={distData} layout="vertical" barCategoryGap="25%">
                      <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" horizontal={false} />
                      <XAxis type="number" tick={{ fontSize: 10 }} tickLine={false} axisLine={false} />
                      <YAxis type="category" dataKey="name" tick={{ fontSize: 11 }} tickLine={false} axisLine={false} width={80} />
                      <Tooltip />
                      <Bar dataKey="value" radius={[0, 4, 4, 0]}>
                        {distData.map((_, i) => (
                          <Cell key={i} fill={COLORS[i % COLORS.length]} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
                <div className="grid grid-cols-4 gap-2 mt-3">
                  {distData.map(d => (
                    <div key={d.name} className="text-center">
                      <div className="text-[10px] text-muted-foreground">{d.name}</div>
                      <div className="text-xs font-mono font-medium mt-0.5">{d.value.toFixed(4)}</div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* Risk Assessment */}
          <div className="rounded-lg border bg-card p-5">
            <h3 className="font-semibold text-sm mb-4 flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-amber-500" />
              Risk Assessment
            </h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <div className="p-3 rounded-lg bg-muted/30">
                <span className="text-xs text-muted-foreground">Sharpe Assessment</span>
                <p className={`text-sm font-semibold mt-1 ${results.sharpe_ratio >= 1 ? 'text-green-500' : results.sharpe_ratio >= 0.5 ? 'text-amber-500' : 'text-red-500'}`}>
                  {results.sharpe_ratio >= 1 ? 'Good' : results.sharpe_ratio >= 0.5 ? 'Acceptable' : 'Poor'}
                </p>
              </div>
              <div className="p-3 rounded-lg bg-muted/30">
                <span className="text-xs text-muted-foreground">Volatility Level</span>
                <p className={`text-sm font-semibold mt-1 ${results.volatility <= 0.2 ? 'text-green-500' : results.volatility <= 0.35 ? 'text-amber-500' : 'text-red-500'}`}>
                  {results.volatility <= 0.2 ? 'Low' : results.volatility <= 0.35 ? 'Moderate' : 'High'}
                </p>
              </div>
              <div className="p-3 rounded-lg bg-muted/30">
                <span className="text-xs text-muted-foreground">Return Profile</span>
                <p className={`text-sm font-semibold mt-1 ${results.skewness > 0 ? 'text-green-500' : results.skewness === 0 ? 'text-muted-foreground' : 'text-red-500'}`}>
                  {results.skewness > 0 ? 'Positively Skewed' : results.skewness < 0 ? 'Negatively Skewed' : 'Symmetric'}
                </p>
              </div>
              <div className="p-3 rounded-lg bg-muted/30">
                <span className="text-xs text-muted-foreground">Tail Risk</span>
                <p className={`text-sm font-semibold mt-1 ${results.kurtosis <= 0.5 ? 'text-green-500' : results.kurtosis <= 1.5 ? 'text-amber-500' : 'text-red-500'}`}>
                  {results.kurtosis <= 0.5 ? 'Low' : results.kurtosis <= 1.5 ? 'Moderate' : 'High'}
                </p>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
