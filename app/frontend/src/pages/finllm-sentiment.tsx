import { Brain, MessageSquare, Send, Search, BarChart3 } from 'lucide-react';
import { useCallback, useState } from 'react';

export default function FinLLMSentimentPage() {
  const [text, setText] = useState('');
  const [ticker, setTicker] = useState('');
  const [result, setResult] = useState<{ sentiment: string; score: number; reasoning: string } | null>(null);
  const [tickerScore, setTickerScore] = useState<{ score: number; articles_analyzed: number } | null>(null);
  const [loading, setLoading] = useState(false);
  const [tickerLoading, setTickerLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const analyzeText = useCallback(async () => {
    if (!text.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const res = await fetch('/api/sentiment/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text, model_provider: 'anthropic' }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Analysis failed');
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Request failed');
    }
    setLoading(false);
  }, [text]);

  const analyzeTicker = useCallback(async () => {
    if (!ticker.trim()) return;
    setTickerLoading(true);
    setError(null);
    try {
      const res = await fetch(`/api/sentiment/score/${ticker.toUpperCase()}`);
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Failed');
      setTickerScore(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Request failed');
    }
    setTickerLoading(false);
  }, [ticker]);

  const sentimentColor = (s: string) =>
    s === 'bullish' ? '#34d399' : s === 'bearish' ? '#f87171' : '#fbbf24';

  return (
    <div className="h-full overflow-auto" style={{ background: 'hsl(var(--background))' }}>
      <div className="max-w-5xl mx-auto p-6 space-y-6">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-pink-500/20 via-purple-500/20 to-indigo-500/20 border border-pink-500/20">
            <Brain size={24} className="text-pink-400" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-foreground">FinLLM Sentiment</h1>
            <p className="text-sm text-muted-foreground">AI-powered financial sentiment analysis</p>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-6">
          <div className="space-y-3">
            <h2 className="text-sm font-semibold text-foreground/80 flex items-center gap-2"><MessageSquare size={14} /> Analyze Text</h2>
            <textarea value={text} onChange={e => setText(e.target.value)}
              className="w-full h-32 px-4 py-3 rounded-lg text-sm border bg-card text-foreground resize-none"
              style={{ borderColor: 'hsl(var(--border))' }}
              placeholder="Paste financial news, earnings call transcript, or any text to analyze sentiment..." />
            <button onClick={analyzeText} disabled={loading || !text.trim()}
              className="px-6 py-2 rounded-lg text-sm font-semibold text-white transition-all disabled:opacity-40 w-full"
              style={{ background: loading ? '#6b7280' : 'linear-gradient(135deg, #ec4899, #8b5cf6)' }}>
              {loading ? <span className="flex items-center justify-center gap-2"><span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" /> Analyzing...</span>
                : <span className="flex items-center justify-center gap-2"><Send size={16} /> Analyze Sentiment</span>}
            </button>
            {result && (
              <div className="p-4 rounded-xl border" style={{ background: 'hsl(var(--card))', borderColor: `hsl(var(--border))` }}>
                <div className="flex items-center gap-3 mb-3">
                  <div className="p-2 rounded-lg" style={{ background: `${sentimentColor(result.sentiment)}15` }}>
                    <Brain size={20} style={{ color: sentimentColor(result.sentiment) }} />
                  </div>
                  <div>
                    <div className="flex items-center gap-2">
                      <span className={`text-sm font-semibold capitalize ${
                        result.sentiment === 'bullish' ? 'text-emerald-400' : result.sentiment === 'bearish' ? 'text-red-400' : 'text-amber-400'
                      }`}>{result.sentiment}</span>
                      <span className="text-xs font-mono text-muted-foreground/50">{(result.score * 100).toFixed(0)}% confidence</span>
                    </div>
                  </div>
                </div>
                <p className="text-xs text-muted-foreground/70 leading-relaxed">{result.reasoning}</p>
              </div>
            )}
          </div>

          <div className="space-y-3">
            <h2 className="text-sm font-semibold text-foreground/80 flex items-center gap-2"><BarChart3 size={14} /> Ticker Sentiment Score</h2>
            <div className="flex gap-2">
              <input value={ticker} onChange={e => setTicker(e.target.value.toUpperCase())}
                className="flex-1 px-4 py-2 rounded-lg text-sm border bg-card text-foreground font-mono" style={{ borderColor: 'hsl(var(--border))' }}
                placeholder="AAPL" onKeyDown={e => e.key === 'Enter' && analyzeTicker()} />
              <button onClick={analyzeTicker} disabled={tickerLoading || !ticker.trim()}
                className="px-4 py-2 rounded-lg text-sm font-semibold text-white transition-all disabled:opacity-40"
                style={{ background: tickerLoading ? '#6b7280' : 'linear-gradient(135deg, #8b5cf6, #6366f1)' }}>
                <Search size={16} />
              </button>
            </div>
            {tickerScore && (
              <div className="p-4 rounded-xl border" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
                <div className="flex items-center justify-between mb-3">
                  <span className="text-sm font-semibold text-foreground/80">{ticker.toUpperCase()} Sentiment</span>
                  <span className="text-xs text-muted-foreground/50">{tickerScore.articles_analyzed} articles</span>
                </div>
                <div className="flex items-center gap-3">
                  <div className="flex-1 h-2 rounded-full bg-white/5 overflow-hidden">
                    <div className="h-full rounded-full transition-all" style={{
                      width: `${tickerScore.score}%`,
                      background: tickerScore.score > 60 ? '#10b981' : tickerScore.score > 40 ? '#f59e0b' : '#ef4444',
                    }} />
                  </div>
                  <span className="text-lg font-bold font-mono"
                    style={{ color: tickerScore.score > 60 ? '#34d399' : tickerScore.score > 40 ? '#fbbf24' : '#f87171' }}>
                    {tickerScore.score.toFixed(0)}
                  </span>
                </div>
              </div>
            )}
          </div>
        </div>

        {error && <div className="p-4 rounded-xl border border-red-500/20 bg-red-500/5 text-sm text-red-400">{error}</div>}
      </div>
    </div>
  );
}
