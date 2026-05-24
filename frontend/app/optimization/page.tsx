'use client';

import { useQuery } from '@tanstack/react-query';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import Link from 'next/link';
import { Activity, TrendingUp, BarChart3, DollarSign, Sigma, ArrowLeft, PieChart, Layers, Target, GitBranch } from 'lucide-react';

const BASE = '/api';

export default function OptimizationPage() {
  const { data, isLoading } = useQuery({
    queryKey: ['optimization'],
    queryFn: () => fetch(`${BASE}/optimization`).then(r => r.json()),
  });

  const methodIcons = [PieChart, Target, GitBranch, Layers, DollarSign];

  return (
    <div className="min-h-screen">
      <header className="border-b border-surface-700 bg-surface-800/50 backdrop-blur-sm sticky top-0 z-40">
        <div className="max-w-7xl mx-auto px-6 h-14 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <PieChart className="w-6 h-6 text-primary-400" />
            <h1 className="text-lg font-bold text-white">Portfolio Optimization <span className="text-primary-400">Engine</span></h1>
          </div>
          <div className="flex items-center gap-3">
            <Link href="/" className="text-sm text-gray-400 hover:text-primary-400 transition-colors flex items-center gap-1.5">
              <ArrowLeft className="w-4 h-4" /> Dashboard
            </Link>
            {data && <Badge variant="primary">{data.engine} v{data.version}</Badge>}
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6 py-8">
        {isLoading ? (
          <div className="text-gray-400">Loading optimization engine info...</div>
        ) : (
          <>
            {/* Overview */}
            <section className="mb-8">
              <Card>
                <div className="flex items-center gap-2 mb-3">
                  <Activity className="w-5 h-5 text-primary-400" />
                  <h2 className="text-white font-semibold">Powered by Rust quant-engine</h2>
                </div>
                <p className="text-gray-400 text-sm mb-2">
                  A Rust CLI binary that reads JSON on stdin and computes portfolio optimization results.
                  Implements analytical solutions (Markowitz, Black-Litterman) and iterative algorithms (Risk Parity)
                  with Gaussian elimination for matrix inversion — no external dependencies.
                </p>
                <p className="text-gray-500 text-xs">
                  Language: <span className="text-gray-300">Rust</span> &middot;
                  Binary: <span className="text-gray-300">{data?.binary ?? 'N/A'}</span> &middot;
                  Methods: <span className="text-gray-300">{data?.methods?.length ?? 0}</span>
                </p>
              </Card>
            </section>

            {/* Optimization Methods */}
            <section className="mb-8">
              <h2 className="text-lg font-semibold text-white mb-4">Optimization Methods</h2>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {data?.methods?.map((m: any, idx: number) => {
                  const Icon = methodIcons[idx % methodIcons.length];
                  const colors = ['text-blue-400', 'text-green-400', 'text-yellow-400', 'text-purple-400', 'text-red-400'];
                  return (
                    <Card key={m.name}>
                      <div className="flex items-center gap-2 mb-2">
                        <Icon className={`w-4 h-4 ${colors[idx]}`} />
                        <h3 className="text-white text-sm font-medium">{m.name}</h3>
                      </div>
                      <p className="text-gray-400 text-xs mb-3">{m.description}</p>
                      <div className="flex flex-wrap gap-1 mb-2">
                        {m.params.map((p: string) => (
                          <span key={p} className="text-[10px] bg-surface-700 text-gray-400 px-1.5 py-0.5 rounded">{p}</span>
                        ))}
                      </div>
                      <Badge variant="secondary" className="text-[10px]">{m.workflow}</Badge>
                    </Card>
                  );
                })}
              </div>
            </section>

            {/* Workflows */}
            <section className="mb-8">
              <h2 className="text-lg font-semibold text-white mb-4">Optimization Workflows</h2>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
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

            {/* Quick Start */}
            <section>
              <Card>
                <h2 className="text-white font-semibold mb-3">Quick Start</h2>
                <pre className="bg-surface-900 text-gray-300 text-xs p-4 rounded-lg overflow-x-auto">
                  {`# Max Sharpe portfolio
curl -X POST http://localhost:8000/api/workflows/portfolio-optimization/run \\
  -H 'Content-Type: application/json' \\
  -d '{"extra_data": {"method": "max_sharpe", "expected_returns": [0.10, 0.12, 0.08], "covariance": [[0.04,0.01,0.005],[0.01,0.09,0.02],[0.005,0.02,0.036]]}}'

# Full optimization suite (5 steps)
curl -X POST http://localhost:8000/api/workflows/full-optimization/run \\
  -H 'Content-Type: application/json' \\
  -d '{"extra_data": {"expected_returns": [0.10, 0.12, 0.08], "covariance": [[0.04,0.01,0.005],[0.01,0.09,0.02],[0.005,0.02,0.036]]}}'

# Black-Litterman with views
curl -X POST http://localhost:8000/api/workflows/portfolio-optimization/run \\
  -H 'Content-Type: application/json' \\
  -d '{"extra_data": {"method": "black_litterman", "market_caps": [500000,300000,200000], "covariance": [[0.04,0.01,0.005],[0.01,0.09,0.02],[0.005,0.02,0.036]], "views": [{"asset": 0, "view_type": "absolute", "expected_return": 0.15, "confidence": 0.01}]}}'`}
                </pre>
              </Card>
            </section>
          </>
        )}
      </main>
    </div>
  );
}
