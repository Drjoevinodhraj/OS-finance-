import { PieChart, TrendingUp, RefreshCw, Target, Shield } from 'lucide-react';
import { useEffect, useState, useCallback } from 'react';

interface FrontierPoint {
  expected_return: number;
  volatility: number;
  sharpe_ratio: number;
}

interface OptimalPortfolio {
  tickers: string[];
  weights: number[];
  allocations: Record<string, number>;
  expected_return: number;
  volatility: number;
  sharpe_ratio: number;
}

const POPULAR_TICKERS = ["AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA", "TSLA", "JPM", "V", "JNJ"];

export default function OptimizationPage() {
  const [frontier, setFrontier] = useState<FrontierPoint[]>([]);
  const [optimalPortfolio, setOptimalPortfolio] = useState<OptimalPortfolio | null>(null);
  const [riskParity, setRiskParity] = useState<any>(null);
  const [selectedTickers, setSelectedTickers] = useState<string[]>(["AAPL", "MSFT", "GOOGL", "AMZN", "META"]);
  const [activeTab, setActiveTab] = useState<'frontier' | 'markowitz' | 'risk-parity'>('frontier');
  const [loading, setLoading] = useState(false);

  const toggleTicker = useCallback((ticker: string) => {
    setSelectedTickers(prev =>
      prev.includes(ticker) ? prev.filter(t => t !== ticker) : [...prev, ticker]
    );
  }, []);

  const fetchData = async () => {
    if (selectedTickers.length < 2) return;
    setLoading(true);

    try {
      const tickerParam = selectedTickers.join(',');

      if (activeTab === 'frontier' || activeTab === 'markowitz') {
        const [frontierRes, portfolioRes] = await Promise.all([
          fetch(`/api/optimize/frontier?tickers=${tickerParam}`),
          fetch(`/api/optimize/portfolio?tickers=${tickerParam}`),
        ]);
        if (frontierRes.ok) {
          const data = await frontierRes.json();
          setFrontier(data.frontier || []);
        }
        if (portfolioRes.ok) {
          const data = await portfolioRes.json();
          setOptimalPortfolio(data);
        }
      }

      if (activeTab === 'risk-parity') {
        const res = await fetch(`/api/optimize/risk-parity?tickers=${tickerParam}`);
        if (res.ok) {
          setRiskParity(await res.json());
        }
      }
    } catch (err) {
      console.error('Failed to fetch optimization data:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [activeTab, selectedTickers]);

  const formatPct = (v: number) => `${(v * 100).toFixed(1)}%`;

  const renderAllocationChart = (allocations: Record<string, number>) => {
    const colors = [
      'bg-blue-500', 'bg-green-500', 'bg-purple-500', 'bg-orange-500',
      'bg-pink-500', 'bg-cyan-500', 'bg-yellow-500', 'bg-red-500',
      'bg-indigo-500', 'bg-teal-500',
    ];
    const entries = Object.entries(allocations).sort(([, a], [, b]) => b - a);
    return (
      <div className="space-y-2">
        {entries.map(([ticker, alloc], i) => (
          <div key={ticker} className="flex items-center gap-3">
            <span className="text-xs font-medium w-14">{ticker}</span>
            <div className="flex-1 h-5 rounded-full bg-muted overflow-hidden">
              <div className={`h-full ${colors[i % colors.length]} transition-all duration-500`}
                style={{ width: `${alloc}%` }} />
            </div>
            <span className="text-xs font-mono w-14 text-right">{alloc.toFixed(1)}%</span>
          </div>
        ))}
      </div>
    );
  };

  return (
    <div className="h-full overflow-auto p-6 space-y-6">
      <div className="flex items-center gap-3">
        <PieChart className="w-6 h-6 text-green-500" />
        <h1 className="text-2xl font-bold">Portfolio Optimization</h1>
      </div>

      <div className="rounded-lg border bg-card p-5 space-y-4">
        <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider">Universe</h2>
        <div className="flex flex-wrap gap-2">
          {POPULAR_TICKERS.map(t => (
            <button key={t} onClick={() => toggleTicker(t)}
              className={`px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${
                selectedTickers.includes(t)
                  ? 'bg-green-600 text-white'
                  : 'bg-muted text-muted-foreground hover:bg-muted/80'
              }`}>
              {t}
            </button>
          ))}
        </div>
      </div>

      <div className="flex gap-2 border-b">
        {([
          { id: 'frontier', label: 'Efficient Frontier', icon: TrendingUp },
          { id: 'markowitz', label: 'Optimal Portfolio', icon: Target },
          { id: 'risk-parity', label: 'Risk Parity', icon: Shield },
        ] as const).map(tab => (
          <button key={tab.id} onClick={() => setActiveTab(tab.id)}
            className={`flex items-center gap-2 px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
              activeTab === tab.id
                ? 'border-green-500 text-green-600'
                : 'border-transparent text-muted-foreground hover:text-foreground'
            }`}>
            <tab.icon className="w-4 h-4" />
            {tab.label}
          </button>
        ))}
        <div className="flex-1" />
        <button onClick={fetchData} disabled={loading}
          className="mb-2 rounded-lg bg-green-600 hover:bg-green-700 disabled:opacity-50 px-3 py-1.5 text-white text-xs flex items-center gap-1.5 transition-colors">
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          Refresh
        </button>
      </div>

      {activeTab === 'frontier' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="rounded-lg border bg-card p-5">
            <h3 className="font-semibold text-sm mb-4">Efficient Frontier</h3>
            {frontier.length > 0 ? (
              <div className="space-y-1">
                <div className="flex justify-between text-xs text-muted-foreground border-b pb-2 mb-2">
                  <span>Point</span>
                  <span>Expected Return</span>
                  <span>Volatility (Risk)</span>
                  <span>Sharpe Ratio</span>
                </div>
                {frontier.map((pt, i) => (
                  <div key={i} className={`flex justify-between text-xs py-1 ${i === frontier.length - 1 ? 'text-green-500 font-medium' : ''}`}>
                    <span className="text-muted-foreground">{i + 1}</span>
                    <span className="font-mono">{formatPct(pt.expected_return)}</span>
                    <span className="font-mono">{formatPct(pt.volatility)}</span>
                    <span className="font-mono">{pt.sharpe_ratio.toFixed(2)}</span>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-sm text-muted-foreground">Select tickers above and run optimization</p>
            )}
          </div>

          <div className="rounded-lg border bg-card p-5">
            <h3 className="font-semibold text-sm mb-4">Risk-Return Visualization</h3>
            {frontier.length > 0 && optimalPortfolio && (
              <div className="space-y-3">
                <div className="grid grid-cols-3 gap-3">
                  <div className="rounded-lg bg-green-500/10 p-3 text-center">
                    <p className="text-xs text-muted-foreground">Max Sharpe</p>
                    <p className="text-lg font-bold text-green-600">{optimalPortfolio.sharpe_ratio.toFixed(2)}</p>
                  </div>
                  <div className="rounded-lg bg-blue-500/10 p-3 text-center">
                    <p className="text-xs text-muted-foreground">Expected Return</p>
                    <p className="text-lg font-bold text-blue-600">{formatPct(optimalPortfolio.expected_return)}</p>
                  </div>
                  <div className="rounded-lg bg-orange-500/10 p-3 text-center">
                    <p className="text-xs text-muted-foreground">Volatility</p>
                    <p className="text-lg font-bold text-orange-600">{formatPct(optimalPortfolio.volatility)}</p>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {activeTab === 'markowitz' && optimalPortfolio && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="rounded-lg border bg-card p-5">
            <h3 className="font-semibold text-sm mb-4">Portfolio Allocation</h3>
            {renderAllocationChart(optimalPortfolio.allocations)}
          </div>
          <div className="rounded-lg border bg-card p-5">
            <h3 className="font-semibold text-sm mb-4">Portfolio Metrics</h3>
            <div className="space-y-3">
              <div className="flex justify-between text-sm py-2 border-b">
                <span className="text-muted-foreground">Expected Return</span>
                <span className="font-mono font-medium text-green-600">{formatPct(optimalPortfolio.expected_return)}</span>
              </div>
              <div className="flex justify-between text-sm py-2 border-b">
                <span className="text-muted-foreground">Volatility (Risk)</span>
                <span className="font-mono font-medium">{formatPct(optimalPortfolio.volatility)}</span>
              </div>
              <div className="flex justify-between text-sm py-2 border-b">
                <span className="text-muted-foreground">Sharpe Ratio</span>
                <span className="font-mono font-medium text-green-600">{optimalPortfolio.sharpe_ratio.toFixed(4)}</span>
              </div>
            </div>
          </div>
        </div>
      )}

      {activeTab === 'risk-parity' && riskParity && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="rounded-lg border bg-card p-5">
            <h3 className="font-semibold text-sm mb-4">Risk Parity Allocation</h3>
            {renderAllocationChart(riskParity.allocations)}
          </div>
          <div className="rounded-lg border bg-card p-5">
            <h3 className="font-semibold text-sm mb-4">Risk Contributions</h3>
            {riskParity.risk_contributions && (
              <div className="space-y-2">
                {riskParity.tickers.map((t: string, i: number) => (
                  <div key={t} className="flex justify-between text-sm py-1">
                    <span>{t}</span>
                    <span className="font-mono">{(riskParity.risk_contributions[i] * 100).toFixed(1)}%</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {loading && (
        <div className="flex items-center justify-center py-12">
          <RefreshCw className="w-6 h-6 animate-spin text-muted-foreground" />
        </div>
      )}
    </div>
  );
}
