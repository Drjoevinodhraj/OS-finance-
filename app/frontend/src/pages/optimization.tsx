import { BarChart3, PieChart, TrendingUp } from 'lucide-react';
import { useEffect, useState } from 'react';

export default function OptimizationPage() {
  const [frontier, setFrontier] = useState<any[]>([]);

  useEffect(() => {
    fetch('/api/optimize/frontier')
      .then(r => r.json())
      .then(data => setFrontier(data?.frontier ?? []))
      .catch(() => {});
  }, []);

  return (
    <div className="p-6 space-y-6">
      <div className="flex items-center gap-3">
        <PieChart className="w-6 h-6 text-green-500" />
        <h1 className="text-2xl font-bold">Portfolio Optimization</h1>
      </div>
      <div className="rounded-lg border p-4">
        <h2 className="text-lg font-semibold mb-4">Efficient Frontier</h2>
        {frontier.length > 0 ? (
          <div className="space-y-1">
            {frontier.map((pt, i) => (
              <div key={i} className="flex justify-between text-sm">
                <span>Point {i + 1}</span>
                <span>μ={pt.expected_return?.toFixed(4)} σ={pt.volatility?.toFixed(4)}</span>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-sm text-muted-foreground">Run an optimization to see the efficient frontier</p>
        )}
      </div>
    </div>
  );
}
