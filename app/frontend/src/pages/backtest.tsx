import { Play, TrendingUp } from 'lucide-react';
import { useState } from 'react';

export default function BacktestPage() {
  const [ticker, setTicker] = useState('AAPL');
  const [results, setResults] = useState<any>(null);

  const runBacktest = async () => {
    try {
      const res = await fetch('/api/backtest/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ticker, start_date: '2024-01-01', end_date: '2024-12-31' }),
      });
      const data = await res.json();
      setResults(data);
    } catch {
      setResults({ error: 'Backtest service not available' });
    }
  };

  return (
    <div className="p-6 space-y-6">
      <div className="flex items-center gap-3">
        <TrendingUp className="w-6 h-6 text-orange-500" />
        <h1 className="text-2xl font-bold">Backtest</h1>
      </div>
      <div className="flex gap-2">
        <input
          value={ticker}
          onChange={e => setTicker(e.target.value.toUpperCase())}
          placeholder="Ticker"
          className="rounded-lg border px-4 py-2 text-sm w-32"
        />
        <button onClick={runBacktest} className="rounded-lg bg-orange-600 px-4 py-2 text-white text-sm flex items-center gap-2">
          <Play className="w-4 h-4" /> Run
        </button>
      </div>
      {results && (
        <div className="rounded-lg border p-4 space-y-2">
          <p className="font-semibold">Results for {ticker}</p>
          <pre className="text-sm text-muted-foreground whitespace-pre-wrap">{JSON.stringify(results, null, 2)}</pre>
        </div>
      )}
    </div>
  );
}
