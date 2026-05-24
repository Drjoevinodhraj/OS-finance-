import { BarChart3, TrendingUp, Activity } from 'lucide-react';
import { useEffect, useState } from 'react';

export default function QuantPage() {
  const [results, setResults] = useState<any>(null);

  useEffect(() => {
    fetch('/api/quant/run')
      .then(r => r.json())
      .then(setResults)
      .catch(() => setResults({ error: 'Quant engine not available' }));
  }, []);

  return (
    <div className="p-6 space-y-6">
      <div className="flex items-center gap-3">
        <BarChart3 className="w-6 h-6 text-blue-500" />
        <h1 className="text-2xl font-bold">Quant Engine</h1>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="rounded-lg border p-4">
          <div className="flex items-center gap-2 text-sm text-muted-foreground">
            <TrendingUp className="w-4 h-4" />
            Sharpe Ratio
          </div>
          <p className="text-2xl font-bold mt-1">{results?.sharpe_ratio?.toFixed(4) ?? '—'}</p>
        </div>
        <div className="rounded-lg border p-4">
          <div className="flex items-center gap-2 text-sm text-muted-foreground">
            <Activity className="w-4 h-4" />
            Volatility
          </div>
          <p className="text-2xl font-bold mt-1">{results?.volatility?.toFixed(4) ?? '—'}</p>
        </div>
        <div className="rounded-lg border p-4">
          <div className="flex items-center gap-2 text-sm text-muted-foreground">
            <BarChart3 className="w-4 h-4" />
            Expected Return
          </div>
          <p className="text-2xl font-bold mt-1">{results?.expected_return?.toFixed(4) ?? '—'}</p>
        </div>
      </div>
      {results?.error && <p className="text-red-500 text-sm">{results.error}</p>}
    </div>
  );
}
