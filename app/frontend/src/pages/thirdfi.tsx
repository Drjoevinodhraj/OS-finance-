import { useEffect, useState } from 'react';
import { BarChart3, TrendingUp, Shield, Activity, DollarSign, Globe, ExternalLink, RefreshCw, Layers } from 'lucide-react';

interface FundAsset {
  symbol: string;
  name: string;
  address: string;
  target_percentage: number;
  current_percentage: number;
  balance: number;
  price: number;
}

interface Fund {
  id: string;
  name: string;
  ticker: string;
  description: string;
  network: string;
  risk_level: string;
  category: string;
  nav: number;
  nav_per_token: number;
  total_supply: number;
  apr: number;
  apy: number;
  holders: number;
  management_fee: number;
  min_investment: number;
  assets: FundAsset[];
  vault_address: string;
  explorer_url: string;
  integrations: string[];
  status: string;
  historical_nav: { date: string; nav: number }[];
}

const RISK_COLORS: Record<string, string> = {
  Low: 'text-green-500 bg-green-500/10',
  Medium: 'text-yellow-500 bg-yellow-500/10',
  High: 'text-red-500 bg-red-500/10',
};

function StatCard({ icon: Icon, label, value, color }: { icon: any; label: string; value: string | number; color: string }) {
  return (
    <div className="rounded-lg border bg-card p-4">
      <div className="flex items-center gap-2 text-xs text-muted-foreground mb-1">
        <Icon className={`w-3.5 h-3.5 text-${color}-500`} /> {label}
      </div>
      <p className="text-lg font-bold">{value}</p>
    </div>
  );
}

function MiniSparkline({ data, color }: { data: { date: string; nav: number }[]; color: string }) {
  if (!data || data.length < 2) return null;
  const values = data.map(d => d.nav);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const range = max - min || 1;
  const h = 48;
  const w = 160;
  const pts = values.map((v, i) => `${(i / (values.length - 1)) * w},${h - ((v - min) / range) * h}`).join(' ');
  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="w-full h-12">
      <polyline points={pts} fill="none" stroke={color} strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export default function ThirdFiPage() {
  const [funds, setFunds] = useState<Fund[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [tab, setTab] = useState<'overview' | 'composition'>('overview');

  useEffect(() => {
    fetch('/api/thirdfi/funds')
      .then(r => r.json())
      .then(d => { setFunds(d.funds || []); if (d.funds?.length) setSelected(d.funds[0].id); })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const fund = funds.find(f => f.id === selected);
  const formatCurrency = (v: number) => `$${v.toLocaleString(undefined, { maximumFractionDigits: 2 })}`;

  return (
    <div className="h-full overflow-auto p-6 space-y-6">
      <div className="flex items-center gap-3">
        <Layers className="w-6 h-6 text-indigo-500" />
        <h1 className="text-2xl font-bold">ThirdFi DeFi Index Funds</h1>
      </div>

      {/* Fund selector cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        {funds.map(f => (
          <button key={f.id} onClick={() => { setSelected(f.id); setTab('overview'); }}
            className={`rounded-lg border p-4 text-left transition-all hover:shadow-md ${
              selected === f.id ? 'ring-2 ring-indigo-500 border-indigo-500 bg-indigo-500/5' : 'bg-card'
            }`}>
            <div className="flex items-center justify-between mb-2">
              <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${RISK_COLORS[f.risk_level]}`}>
                {f.risk_level}
              </span>
              <span className="text-xs text-muted-foreground">{f.network}</span>
            </div>
            <h3 className="font-semibold">{f.ticker}</h3>
            <p className="text-xs text-muted-foreground mt-0.5">{f.name}</p>
            <div className="mt-3 flex justify-between text-sm">
              <span className="text-muted-foreground">APR</span>
              <span className="font-mono font-medium text-green-600">{(f.apr * 100).toFixed(1)}%</span>
            </div>
            <div className="flex justify-between text-xs text-muted-foreground mt-1">
              <span>NAV</span>
              <span className="font-mono">{formatCurrency(f.nav_per_token)}</span>
            </div>
          </button>
        ))}
      </div>

      {loading && (
        <div className="flex justify-center py-12">
          <RefreshCw className="w-6 h-6 animate-spin text-muted-foreground" />
        </div>
      )}

      {fund && !loading && (
        <div className="space-y-6">
          {/* Fund header */}
          <div className="rounded-lg border bg-card p-5">
            <div className="flex items-start justify-between mb-4">
              <div>
                <div className="flex items-center gap-3">
                  <h2 className="text-xl font-bold">{fund.ticker} — {fund.name}</h2>
                  <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${RISK_COLORS[fund.risk_level]}`}>{fund.risk_level}</span>
                </div>
                <p className="text-sm text-muted-foreground mt-2 max-w-2xl">{fund.description}</p>
              </div>
              {fund.explorer_url && (
                <a href={fund.explorer_url} target="_blank" rel="noopener noreferrer"
                  className="text-xs text-indigo-500 hover:text-indigo-600 flex items-center gap-1">
                  <ExternalLink className="w-3 h-3" /> Explorer
                </a>
              )}
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3">
              <StatCard icon={DollarSign} label="NAV per Token" value={formatCurrency(fund.nav_per_token)} color="indigo" />
              <StatCard icon={TrendingUp} label="APR" value={`${(fund.apr * 100).toFixed(2)}%`} color="green" />
              <StatCard icon={Activity} label="APY" value={`${(fund.apy * 100).toFixed(2)}%`} color="emerald" />
              <StatCard icon={BarChart3} label="Total Supply" value={(fund.total_supply / 1e6).toFixed(1) + 'M'} color="blue" />
              <StatCard icon={Shield} label="Holders" value={fund.holders.toLocaleString()} color="purple" />
              <StatCard icon={Globe} label="Network" value={fund.network} color="cyan" />
              <StatCard icon={DollarSign} label="Min Investment" value={formatCurrency(fund.min_investment)} color="orange" />
            </div>
          </div>

          {/* Tabs */}
          <div className="flex gap-1 border-b">
            {(['overview', 'composition'] as const).map(t => (
              <button key={t} onClick={() => setTab(t)}
                className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors capitalize ${
                  tab === t ? 'border-indigo-500 text-indigo-600' : 'border-transparent text-muted-foreground hover:text-foreground'
                }`}>
                {t === 'overview' ? 'Performance & Stats' : 'Portfolio Composition'}
              </button>
            ))}
          </div>

          {tab === 'overview' && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="rounded-lg border bg-card p-5">
                <h3 className="font-semibold text-sm mb-4">NAV Performance (180 Days)</h3>
                {fund.historical_nav && fund.historical_nav.length > 0 && (
                  <div className="space-y-2">
                    <MiniSparkline data={fund.historical_nav} color="#6366f1" />
                    <div className="flex justify-between text-xs text-muted-foreground">
                      <span>{fund.historical_nav[0]?.date}</span>
                      <span>{fund.historical_nav[fund.historical_nav.length - 1]?.date}</span>
                    </div>
                    <div className="grid grid-cols-2 gap-4 mt-4 text-sm">
                      <div>
                        <span className="text-muted-foreground">Starting NAV</span>
                        <p className="font-mono font-medium">${fund.historical_nav[0]?.nav.toFixed(4)}</p>
                      </div>
                      <div>
                        <span className="text-muted-foreground">Current NAV</span>
                        <p className="font-mono font-medium">${fund.historical_nav[fund.historical_nav.length - 1]?.nav.toFixed(4)}</p>
                      </div>
                    </div>
                  </div>
                )}
              </div>

              <div className="rounded-lg border bg-card p-5">
                <h3 className="font-semibold text-sm mb-4">Fund Details</h3>
                <div className="space-y-3 text-sm">
                  <div className="flex justify-between py-2 border-b">
                    <span className="text-muted-foreground">Category</span>
                    <span className="font-medium">{fund.category}</span>
                  </div>
                  <div className="flex justify-between py-2 border-b">
                    <span className="text-muted-foreground">Management Fee</span>
                    <span className="font-mono">{(fund.management_fee * 100).toFixed(1)}%</span>
                  </div>
                  <div className="flex justify-between py-2 border-b">
                    <span className="text-muted-foreground">Performance Fee</span>
                    <span className="font-mono">{(fund.management_fee * 0).toFixed(1)}%</span>
                  </div>
                  <div className="flex justify-between py-2 border-b">
                    <span className="text-muted-foreground">Total Assets (TVL)</span>
                    <span className="font-mono font-medium">{formatCurrency(fund.nav)}</span>
                  </div>
                  <div className="flex justify-between py-2 border-b">
                    <span className="text-muted-foreground">Status</span>
                    <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${fund.status === 'active' ? 'bg-green-500/10 text-green-600' : 'bg-muted text-muted-foreground'}`}>
                      {fund.status}
                    </span>
                  </div>
                  <div className="pt-2">
                    <span className="text-muted-foreground text-xs">Integrations</span>
                    <div className="flex flex-wrap gap-1.5 mt-2">
                      {fund.integrations.map(i => (
                        <span key={i} className="text-xs bg-indigo-500/10 text-indigo-600 px-2 py-0.5 rounded-full">{i}</span>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {tab === 'composition' && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="rounded-lg border bg-card p-5">
                <h3 className="font-semibold text-sm mb-4">Asset Allocation</h3>
                <div className="space-y-3">
                  {fund.assets.map((a, i) => {
                    const colors = ['bg-indigo-500', 'bg-purple-500', 'bg-blue-500', 'bg-green-500', 'bg-orange-500', 'bg-pink-500'];
                    return (
                      <div key={a.symbol}>
                        <div className="flex justify-between text-sm mb-1">
                          <span className="font-medium">{a.symbol}</span>
                          <span className="text-muted-foreground text-xs">{a.current_percentage.toFixed(1)}%</span>
                        </div>
                        <div className="h-4 rounded-full bg-muted overflow-hidden">
                          <div className={`h-full ${colors[i % colors.length]} rounded-full transition-all duration-500`}
                            style={{ width: `${a.current_percentage}%` }} />
                        </div>
                        <div className="flex justify-between text-xs text-muted-foreground mt-0.5">
                          <span>{a.name}</span>
                          <span>Target: {a.target_percentage.toFixed(1)}%</span>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              <div className="rounded-lg border bg-card p-5">
                <h3 className="font-semibold text-sm mb-4">Target vs Current Allocation</h3>
                <div className="space-y-4">
                  {fund.assets.map((a, i) => {
                    const diff = a.current_percentage - a.target_percentage;
                    const colors = ['border-indigo-500', 'border-purple-500', 'border-blue-500', 'border-green-500', 'border-orange-500', 'border-pink-500'];
                    return (
                      <div key={a.symbol} className={`pl-3 border-l-2 ${colors[i % colors.length]}`}>
                        <div className="flex justify-between text-sm">
                          <span className="font-medium">{a.symbol}</span>
                          <span className={`text-xs font-mono ${diff > 0.5 ? 'text-green-600' : diff < -0.5 ? 'text-red-600' : 'text-muted-foreground'}`}>
                            {diff > 0 ? '+' : ''}{diff.toFixed(1)}% deviation
                          </span>
                        </div>
                        <div className="flex items-center gap-4 mt-1 text-xs text-muted-foreground">
                          <span>Target: {a.target_percentage.toFixed(1)}%</span>
                          <span>Current: {a.current_percentage.toFixed(1)}%</span>
                        </div>
                        <div className="flex items-center gap-4 mt-1 text-xs text-muted-foreground">
                          <span>Price: ${a.price?.toLocaleString()}</span>
                          <span>Balance: {a.balance?.toLocaleString()}</span>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
