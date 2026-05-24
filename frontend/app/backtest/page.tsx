'use client';

import { useQuery } from '@tanstack/react-query';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import Link from 'next/link';
import { Activity, TrendingUp, BarChart3, ArrowLeft, PieChart, Layers, GitBranch, RefreshCw } from 'lucide-react';

const BASE = '/api';

export default function BacktestPage() {
  const { data, isLoading } = useQuery({
    queryKey: ['backtest'],
    queryFn: () => fetch(`${BASE}/backtest`).then(r => r.json()),
  });

  const stratColors = ['text-blue-400', 'text-green-400', 'text-yellow-400', 'text-purple-400'];
  const stratIcons = [PieChart, TrendingUp, RefreshCw, GitBranch];

  return (
    <div className="min-h-screen">
      <header className="border-b border-surface-700 bg-surface-800/50 backdrop-blur-sm sticky top-0 z-40">
        <div className="max-w-7xl mx-auto px-6 h-14 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Activity className="w-6 h-6 text-primary-400" />
            <h1 className="text-lg font-bold text-white">Backtesting <span className="text-primary-400">Engine</span></h1>
          </div>
          <div className="flex items-center gap-3">
            <Link href="/" className="text-sm text-gray-400 hover:text-primary-400 transition-colors flex items-center gap-1.5">
              <ArrowLeft className="w-4 h-4" /> Dashboard
            </Link>
            <Badge variant="primary">reuses src/backtesting/</Badge>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6 py-8">
        {isLoading ? (
          <div className="text-gray-400">Loading backtesting info...</div>
        ) : (
          <>
            {/* Overview */}
            <section className="mb-8">
              <Card>
                <div className="flex items-center gap-2 mb-3">
                  <BarChart3 className="w-5 h-5 text-primary-400" />
                  <h2 className="text-white font-semibold">Strategy Backtester</h2>
                </div>
                <p className="text-gray-400 text-sm mb-2">
                  Vectorized backtesting engine that reuses the existing Portfolio, TradeExecutor,
                  and PerformanceMetricsCalculator from src/backtesting/. Supports multiple strategies
                  and can be combined with the optimization engine for optimize-then-backtest workflows.
                </p>
                <p className="text-gray-500 text-xs">
                  Engine: <span className="text-gray-300">{data?.engine ?? 'N/A'}</span>
                </p>
              </Card>
            </section>

            {/* Strategies */}
            <section className="mb-8">
              <h2 className="text-lg font-semibold text-white mb-4">Strategies</h2>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                {data?.strategies?.map((s: any, idx: number) => {
                  const Icon = stratIcons[idx];
                  return (
                    <Card key={s.name}>
                      <div className="flex items-center gap-2 mb-2">
                        <Icon className={`w-4 h-4 ${stratColors[idx]}`} />
                        <h3 className="text-white text-sm font-medium">{s.name}</h3>
                      </div>
                      <p className="text-gray-400 text-xs">{s.description}</p>
                    </Card>
                  );
                })}
              </div>
            </section>

            {/* Workflows */}
            <section className="mb-8">
              <h2 className="text-lg font-semibold text-white mb-4">Workflows</h2>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {data?.workflows?.map((wf: any) => (
                  <Card key={wf.name}>
                    <div className="flex items-center gap-2 mb-2">
                      <Layers className="w-4 h-4 text-green-400" />
                      <h3 className="text-white font-medium">{wf.name}</h3>
                    </div>
                    <p className="text-gray-400 text-xs mb-1">{wf.description}</p>
                    <span className="text-xs text-gray-500">{wf.steps} step{wf.steps > 1 ? 's' : ''}</span>
                  </Card>
                ))}
              </div>
            </section>

            {/* Metrics */}
            <section className="mb-8">
              <h2 className="text-lg font-semibold text-white mb-4">Metrics</h2>
              <Card>
                <div className="flex flex-wrap gap-2">
                  {data?.metrics?.map((m: string) => (
                    <span key={m} className="text-xs bg-surface-700 text-gray-300 px-2 py-1 rounded">{m}</span>
                  ))}
                </div>
              </Card>
            </section>

            {/* Quick Start */}
            <section>
              <Card>
                <h2 className="text-white font-semibold mb-3">Quick Start</h2>
                <pre className="bg-surface-900 text-gray-300 text-xs p-4 rounded-lg overflow-x-auto">
                  {`# Momentum backtest
curl -X POST http://localhost:8000/api/workflows/run-backtest/run \\
  -H 'Content-Type: application/json' \\
  -d '{"extra_data": {"prices": [...], "tickers": ["AAPL","MSFT","GOOGL"], "strategy": "momentum", "initial_capital": 1000000}}'

# Optimize then backtest
curl -X POST http://localhost:8000/api/workflows/optimize-and-backtest/run \\
  -H 'Content-Type: application/json' \\
  -d '{"extra_data": {"prices": [...], "tickers": ["AAPL","MSFT","GOOGL"], "expected_returns": [0.10,0.12,0.08], "covariance": [[0.04,0.01,0.005],[0.01,0.09,0.02],[0.005,0.02,0.036]]}}'`}
                </pre>
              </Card>
            </section>
          </>
        )}
      </main>
    </div>
  );
}
