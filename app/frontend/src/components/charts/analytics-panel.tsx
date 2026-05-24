import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { cn } from '@/lib/utils';
import { TrendingUp, TrendingDown, BarChart3, PieChart, LineChart, Activity } from 'lucide-react';
import { useMemo } from 'react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart as RechartsPieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

interface AnalyticsPanelProps {
  className?: string;
  backtestResults?: any[];
  performanceMetrics?: {
    sharpe_ratio?: number;
    sortino_ratio?: number;
    max_drawdown?: number;
    win_rate?: number;
    total_return?: number;
  };
  analystSignals?: Record<string, any>;
}

const COLORS = {
  profit: '#22c55e',
  loss: '#ef4444',
  drawdown: '#f97316',
  neutral: '#6b7280',
};

const PIE_COLORS = ['#22c55e', '#ef4444', '#3b82f6', '#f97316', '#a855f7', '#06b6d4', '#eab308', '#ec4899'];

function formatCurrency(value: number) {
  return `$${value.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

function formatPercent(value: number) {
  return `${value >= 0 ? '+' : ''}${value.toFixed(2)}%`;
}

function PortfolioPerformanceChart({ data }: { data: { date: string; value: number }[] }) {
  if (!data.length) return null;

  const isPositive = data[data.length - 1].value >= data[0].value;
  const color = isPositive ? COLORS.profit : COLORS.loss;

  return (
    <Card className="bg-transparent">
      <CardHeader className="pb-2">
        <CardTitle className="text-sm flex items-center gap-2">
          <LineChart size={16} className="text-blue-400" />
          Portfolio Performance
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div className="h-48">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={data}>
              <defs>
                <linearGradient id="portfolioGradient" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor={color} stopOpacity={0.3} />
                  <stop offset="95%" stopColor={color} stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="date" tick={{ fontSize: 10 }} stroke="#6b7280" />
              <YAxis tick={{ fontSize: 10 }} stroke="#6b7280" tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`} />
              <Tooltip
                contentStyle={{ background: '#1f2937', border: '1px solid #374151', borderRadius: '6px', fontSize: '12px' }}
                formatter={((value: number) => formatCurrency(value)) as any}
              />
              <Area type="monotone" dataKey="value" stroke={color} fill="url(#portfolioGradient)" strokeWidth={2} />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </CardContent>
    </Card>
  );
}

function DrawdownChart({ data }: { data: { date: string; drawdown: number }[] }) {
  if (!data.length) return null;

  return (
    <Card className="bg-transparent">
      <CardHeader className="pb-2">
        <CardTitle className="text-sm flex items-center gap-2">
          <TrendingDown size={16} className="text-orange-400" />
          Drawdown
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div className="h-48">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={data}>
              <defs>
                <linearGradient id="drawdownGradient" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor={COLORS.drawdown} stopOpacity={0.3} />
                  <stop offset="95%" stopColor={COLORS.drawdown} stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="date" tick={{ fontSize: 10 }} stroke="#6b7280" />
              <YAxis tick={{ fontSize: 10 }} stroke="#6b7280" tickFormatter={(v) => `${v.toFixed(1)}%`} domain={['dataMin', 0]} />
              <Tooltip
                contentStyle={{ background: '#1f2937', border: '1px solid #374151', borderRadius: '6px', fontSize: '12px' }}
                formatter={((_value: number) => `${_value.toFixed(2)}%`) as any}
              />
              <Area type="monotone" dataKey="drawdown" stroke={COLORS.drawdown} fill="url(#drawdownGradient)" strokeWidth={2} />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </CardContent>
    </Card>
  );
}

function ReturnsDistributionChart({ data }: { data: { period: string; return: number }[] }) {
  if (!data.length) return null;

  return (
    <Card className="bg-transparent">
      <CardHeader className="pb-2">
        <CardTitle className="text-sm flex items-center gap-2">
          <BarChart3 size={16} className="text-purple-400" />
          Period Returns
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div className="h-48">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={data}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="period" tick={{ fontSize: 10 }} stroke="#6b7280" />
              <YAxis tick={{ fontSize: 10 }} stroke="#6b7280" tickFormatter={(v) => `${v.toFixed(1)}%`} />
              <Tooltip
                contentStyle={{ background: '#1f2937', border: '1px solid #374151', borderRadius: '6px', fontSize: '12px' }}
                formatter={((value: number) => `${value.toFixed(2)}%`) as any}
              />
              <Bar dataKey="return" radius={[2, 2, 0, 0]}>
                {data.map((entry, i) => (
                  <Cell key={i} fill={entry.return >= 0 ? COLORS.profit : COLORS.loss} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </CardContent>
    </Card>
  );
}

function SignalDistributionChart({ signals }: { signals: Record<string, number> }) {
  const data = useMemo(() => {
    const entries = Object.entries(signals).filter(([_, count]) => count > 0);
    const total = entries.reduce((sum, [_, count]) => sum + count, 0);
    return entries.map(([name, count], i) => ({
      name,
      value: count,
      pct: total > 0 ? ((count / total) * 100).toFixed(1) : '0',
      color: PIE_COLORS[i % PIE_COLORS.length],
    }));
  }, [signals]);

  if (!data.length) return null;

  return (
    <Card className="bg-transparent">
      <CardHeader className="pb-2">
        <CardTitle className="text-sm flex items-center gap-2">
          <PieChart size={16} className="text-pink-400" />
          Signal Distribution
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div className="flex items-center gap-4">
          <div className="h-44 w-44 shrink-0">
            <ResponsiveContainer width="100%" height="100%">
              <RechartsPieChart>
                <Pie
                  data={data}
                  cx="50%"
                  cy="50%"
                  innerRadius={45}
                  outerRadius={65}
                  paddingAngle={2}
                  dataKey="value"
                >
                  {data.map((entry, i) => (
                    <Cell key={i} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{ background: '#1f2937', border: '1px solid #374151', borderRadius: '6px', fontSize: '12px' }}
                  formatter={((value: number) => String(value)) as any}
                />
              </RechartsPieChart>
            </ResponsiveContainer>
          </div>
          <div className="space-y-1 text-xs">
            {data.map((entry) => (
              <div key={entry.name} className="flex items-center gap-2">
                <div className="w-2.5 h-2.5 rounded-full shrink-0" style={{ background: entry.color }} />
                <span className="text-muted-foreground">{entry.name}</span>
                <span className="font-medium">{entry.pct}%</span>
              </div>
            ))}
          </div>
        </div>
      </CardContent>
    </Card>
  );
}

function MetricCard({
  label,
  value,
  icon: Icon,
  color,
  trend,
}: {
  label: string;
  value: string;
  icon: any;
  color: string;
  trend?: 'up' | 'down' | 'neutral';
}) {
  return (
    <div className="p-3 rounded-lg border bg-card">
      <div className="flex items-center gap-2 text-xs text-muted-foreground mb-1">
        <Icon size={14} className={color} />
        <span>{label}</span>
      </div>
      <div className={cn("text-lg font-semibold", trend === 'up' && 'text-green-400', trend === 'down' && 'text-red-400')}>
        {value}
      </div>
    </div>
  );
}

export function AnalyticsPanel({ className, backtestResults, performanceMetrics, analystSignals }: AnalyticsPanelProps) {
  const chartData = useMemo(() => {
    if (!backtestResults?.length) return { portfolio: [], drawdown: [], returns: [] };

    let peak = backtestResults[0].portfolio_value;
    const portfolio: { date: string; value: number }[] = [];
    const drawdown: { date: string; drawdown: number }[] = [];
    const returns: { period: string; return: number }[] = [];

    backtestResults.forEach((r: any, i: number) => {
      const d = r.date?.substring(0, 10) || `Day ${i}`;
      const val = r.portfolio_value;
      portfolio.push({ date: d, value: val });

      if (val > peak) peak = val;
      const dd = ((val - peak) / peak) * 100;
      drawdown.push({ date: d, drawdown: dd });

      if (i > 0) {
        const prev = backtestResults[i - 1].portfolio_value;
        const ret = ((val - prev) / prev) * 100;
        returns.push({ period: d, return: ret });
      }
    });

    return { portfolio, drawdown, returns };
  }, [backtestResults]);

  const signalCounts = useMemo(() => {
    if (!analystSignals) return {};
    const counts: Record<string, number> = {};
    Object.values(analystSignals).forEach((signals: any) => {
      Object.values(signals).forEach((s: any) => {
        const action = (s.signal || 'neutral').toLowerCase();
        counts[action] = (counts[action] || 0) + 1;
      });
    });
    return counts;
  }, [analystSignals]);

  const hasData = backtestResults?.length || performanceMetrics || Object.keys(signalCounts).length > 0;

  if (!hasData) {
    return (
      <div className={cn("flex items-center justify-center h-full text-center", className)}>
        <div className="text-muted-foreground">
          <Activity size={32} className="mx-auto mb-2 text-muted-foreground/40" />
          <p className="text-sm">No analytics data yet</p>
          <p className="text-xs text-muted-foreground/60 mt-1">Run a backtest to see performance charts</p>
        </div>
      </div>
    );
  }

  const metrics = performanceMetrics || {};

  return (
    <div className={cn("h-full overflow-y-auto space-y-4", className)}>
      {/* KPI Cards */}
      <div className="grid grid-cols-4 gap-3">
        <MetricCard
          label="Total Return"
          value={metrics.total_return !== undefined ? formatPercent(metrics.total_return) : 'N/A'}
          icon={TrendingUp}
          color="text-green-400"
          trend={metrics.total_return && metrics.total_return >= 0 ? 'up' : 'down'}
        />
        <MetricCard
          label="Sharpe Ratio"
          value={metrics.sharpe_ratio !== undefined ? metrics.sharpe_ratio.toFixed(2) : 'N/A'}
          icon={BarChart3}
          color="text-blue-400"
          trend={metrics.sharpe_ratio && metrics.sharpe_ratio > 1 ? 'up' : metrics.sharpe_ratio && metrics.sharpe_ratio < 0 ? 'down' : 'neutral'}
        />
        <MetricCard
          label="Max Drawdown"
          value={metrics.max_drawdown !== undefined ? `${Math.abs(metrics.max_drawdown).toFixed(2)}%` : 'N/A'}
          icon={TrendingDown}
          color="text-orange-400"
          trend="down"
        />
        <MetricCard
          label="Win Rate"
          value={metrics.win_rate !== undefined ? `${metrics.win_rate.toFixed(1)}%` : 'N/A'}
          icon={PieChart}
          color="text-purple-400"
          trend={metrics.win_rate && metrics.win_rate > 50 ? 'up' : 'down'}
        />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-2 gap-4">
        <PortfolioPerformanceChart data={chartData.portfolio} />
        <DrawdownChart data={chartData.drawdown} />
      </div>

      <div className="grid grid-cols-2 gap-4">
        <ReturnsDistributionChart data={chartData.returns} />
        <SignalDistributionChart signals={signalCounts} />
      </div>
    </div>
  );
}
