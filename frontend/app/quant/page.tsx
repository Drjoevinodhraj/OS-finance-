'use client';

import { useQuery } from '@tanstack/react-query';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import Link from 'next/link';
import { Activity, TrendingUp, BarChart3, DollarSign, Sigma, ArrowLeft } from 'lucide-react';

const BASE = '/api';

export default function QuantPage() {
  const { data, isLoading } = useQuery({
    queryKey: ['quant'],
    queryFn: () => fetch(`${BASE}/quant`).then(r => r.json()),
  });

  return (
    <div className="min-h-screen">
      <header className="border-b border-surface-700 bg-surface-800/50 backdrop-blur-sm sticky top-0 z-40">
        <div className="max-w-7xl mx-auto px-6 h-14 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Sigma className="w-6 h-6 text-primary-400" />
            <h1 className="text-lg font-bold text-white">Quantitative Analysis <span className="text-primary-400">Engine</span></h1>
          </div>
          <div className="flex items-center gap-3">
            <Link href="/" className="text-sm text-gray-400 hover:text-primary-400 transition-colors flex items-center gap-1.5">
              <ArrowLeft className="w-4 h-4" /> Dashboard
            </Link>
            {data && <Badge variant="primary">stochastic-rs v{data.version}</Badge>}
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6 py-8">
        {isLoading ? (
          <div className="text-gray-400">Loading quant engine info...</div>
        ) : (
          <>
            {/* Overview */}
            <section className="mb-8">
              <Card>
                <div className="flex items-center gap-2 mb-3">
                  <Activity className="w-5 h-5 text-primary-400" />
                  <h2 className="text-white font-semibold">Powered by stochastic-rs</h2>
                </div>
                <p className="text-gray-400 text-sm mb-2">
                  A Rust library with Python bindings providing 120+ stochastic processes, option pricing models,
                  risk metrics, and MLE calibration — all SIMD-optimized for maximum performance.
                </p>
                <p className="text-gray-500 text-xs">
                  Language: <span className="text-gray-300">Rust (PyO3)</span> &middot;
                  Capabilities: <span className="text-gray-300">{data?.capabilities ?? 'N/A'}</span>
                </p>
              </Card>
            </section>

            {/* Workflows */}
            <section className="mb-8">
              <h2 className="text-lg font-semibold text-white mb-4">Quant Workflows</h2>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {data?.workflows?.map((wf: any) => (
                  <Card key={wf.name}>
                    <div className="flex items-center gap-2 mb-2">
                      <TrendingUp className="w-4 h-4 text-green-400" />
                      <h3 className="text-white font-medium">{wf.name}</h3>
                    </div>
                    <p className="text-gray-400 text-sm mb-3">{wf.description}</p>
                    <Link
                      href={`/result/test`}
                      className="text-xs text-primary-400 hover:text-primary-300 font-medium"
                    >
                      Run via API &rarr;
                    </Link>
                  </Card>
                ))}
              </div>
            </section>

            {/* Models */}
            <section className="mb-8">
              <h2 className="text-lg font-semibold text-white mb-4">Stochastic Models</h2>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {data?.models?.map((m: any) => (
                  <Card key={m.name}>
                    <div className="flex items-center gap-2 mb-2">
                      <BarChart3 className="w-4 h-4 text-blue-400" />
                      <h3 className="text-white text-sm font-medium">{m.name}</h3>
                    </div>
                    <div className="text-xs text-gray-500 mb-1">Parameters: <span className="text-gray-400">{m.params.join(', ')}</span></div>
                    <Badge variant="secondary" className="text-[10px]">{m.workflow}</Badge>
                  </Card>
                ))}
              </div>
            </section>

            {/* Option Pricing */}
            <section className="mb-8">
              <h2 className="text-lg font-semibold text-white mb-4">Option Pricing Models</h2>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                {data?.option_pricing?.map((m: any) => (
                  <Card key={m.name}>
                    <div className="flex items-center gap-2 mb-2">
                      <DollarSign className="w-4 h-4 text-yellow-400" />
                      <h3 className="text-white text-sm font-medium">{m.name}</h3>
                    </div>
                    <div className="text-xs text-gray-500">
                      Greeks: <span className="text-gray-400">{m.greek.join(', ')}</span>
                    </div>
                  </Card>
                ))}
              </div>
            </section>

            {/* Quick Start */}
            <section>
              <Card>
                <h2 className="text-white font-semibold mb-3">Quick Start</h2>
                <pre className="bg-surface-900 text-gray-300 text-xs p-4 rounded-lg overflow-x-auto">
                  {`# Monte Carlo with GBM
curl -X POST http://localhost:8000/api/workflows/monte-carlo/run \\
  -H 'Content-Type: application/json' \\
  -d '{"extra_data": {"model_type": "gbm", "spot": 100, "mu": 0.05, "sigma": 0.2, "n_paths": 1000}}'

# Option pricing
curl -X POST http://localhost:8000/api/workflows/option-pricing/run \\
  -H 'Content-Type: application/json' \\
  -d '{"extra_data": {"model": "heston", "spot": 100, "strike": 100, "rate": 0.05, "time": 1}}'`}
                </pre>
              </Card>
            </section>
          </>
        )}
      </main>
    </div>
  );
}
