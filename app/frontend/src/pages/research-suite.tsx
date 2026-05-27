import { Activity, BarChart3, Brain, ChevronDown, ChevronRight, LineChart, Newspaper, Search, TrendingUp } from 'lucide-react';
import { useCallback, useState } from 'react';

interface AnalystSignal {
  agent: string;
  signal: 'bullish' | 'bearish' | 'neutral';
  confidence: number;
  reasoning: string;
  details: string;
}

const ANALYST_META: Record<string, { icon: typeof Brain; color: string; label: string }> = {
  sentiment_analyst: { icon: Activity, color: '#ec4899', label: 'Sentiment Analyst' },
  fundamentals_analyst: { icon: BarChart3, color: '#10b981', label: 'Fundamentals Analyst' },
  technical_analyst: { icon: TrendingUp, color: '#06b6d4', label: 'Technical Analyst' },
  valuation_analyst: { icon: LineChart, color: '#8b5cf6', label: 'Valuation Analyst' },
  news_sentiment_analyst: { icon: Newspaper, color: '#f59e0b', label: 'News Sentiment' },
};

const TRACKED_TICKERS = ['AAPL', 'MSFT', 'GOOG', 'AMZN', 'NVDA', 'META', 'TSLA', 'JPM', 'V', 'WMT'];

export default function ResearchSuitePage() {
  const [ticker, setTicker] = useState('AAPL');
  const [isRunning, setIsRunning] = useState(false);
  const [signals, setSignals] = useState<AnalystSignal[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [expanded, setExpanded] = useState<string | null>(null);

  const runResearch = useCallback(async (t: string) => {
    setTicker(t);
    setIsRunning(true);
    setError(null);
    setSignals([]);

    try {
      const res = await fetch('/api/research/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ticker: t }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Research failed');

      const parsed: AnalystSignal[] = [];
      if (typeof data.analysts === 'object') {
        for (const [key, val] of Object.entries(data.analysts)) {
          const v = val as Record<string, unknown>;
          const rawSignal = (v.signal as string) || 'neutral';
          const rawConfidence = (v.confidence as number) || 0;
          const reasoning = (v.reasoning as string) || '';

          // Try to parse nested JSON from analyst output
          let nestedSignal = rawSignal;
          let nestedConfidence = rawConfidence;
          let details = reasoning;

          try {
            const parsed = JSON.parse(reasoning);
            const tickerData = parsed[t];
            if (tickerData) {
              nestedSignal = (tickerData.signal as string) || rawSignal;
              nestedConfidence = (tickerData.confidence as number) != null
                ? (tickerData.confidence as number) / 100
                : rawConfidence;
              const innerReasoning = tickerData.reasoning as Record<string, unknown>;
              if (innerReasoning && typeof innerReasoning === 'object') {
                details = Object.entries(innerReasoning)
                  .map(([k, r]) => {
                    const rObj = r as Record<string, unknown>;
                    const sig = (rObj.signal as string) || '';
                    const det = (rObj.details as string) || '';
                    return `${k}: ${sig}${det ? ` — ${det}` : ''}`;
                  })
                  .join('\n');
              }
            }
          } catch {
            // not JSON, use as-is
          }

          parsed.push({
            agent: key,
            signal: ['bullish', 'bearish', 'neutral'].includes(nestedSignal) ? nestedSignal as 'bullish' | 'bearish' | 'neutral' : 'neutral',
            confidence: typeof nestedConfidence === 'number' ? nestedConfidence : 0,
            reasoning: details.slice(0, 600) || reasoning.slice(0, 600),
            details: reasoning,
          });
        }
      }
      setSignals(parsed);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Request failed');
    }
    setIsRunning(false);
  }, []);

  return (
    <div className="h-full overflow-auto" style={{ background: 'hsl(var(--background))' }}>
      <div className="max-w-5xl mx-auto p-6 space-y-6">
        {/* Header */}
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-pink-500/20 via-blue-500/20 to-green-500/20 border border-pink-500/20">
            <Search size={24} className="text-pink-400" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-foreground">Research Suite</h1>
            <p className="text-sm text-muted-foreground">Multi-agent stock research — 5 AI analysts</p>
          </div>
        </div>

        {/* Ticker grid */}
        <div className="flex flex-wrap gap-2">
          {TRACKED_TICKERS.map(t => (
            <button
              key={t}
              onClick={() => runResearch(t)}
              disabled={isRunning}
              className={`px-4 py-2 rounded-lg text-sm font-mono font-semibold transition-all border ${
                ticker === t && signals.length > 0
                  ? 'bg-primary/10 text-primary border-primary/30'
                  : 'bg-card text-foreground/70 border-border hover:border-primary/30 hover:text-foreground'
              } disabled:opacity-40`}
            >
              {t}
            </button>
          ))}
        </div>

        {/* Input row */}
        <div className="flex gap-2">
          <input
            value={ticker}
            onChange={(e) => setTicker(e.target.value.toUpperCase())}
            className="flex-1 px-4 py-2 rounded-lg text-sm border bg-card text-foreground font-mono"
            style={{ borderColor: 'hsl(var(--border))' }}
            placeholder="Enter ticker..."
            onKeyDown={(e) => e.key === 'Enter' && runResearch(ticker)}
          />
          <button
            onClick={() => runResearch(ticker)}
            disabled={isRunning || !ticker}
            className="px-6 py-2 rounded-lg text-sm font-semibold text-white transition-all disabled:opacity-40"
            style={{ background: isRunning ? '#6b7280' : 'linear-gradient(135deg, #6366f1, #8b5cf6)' }}
          >
            {isRunning ? (
              <span className="flex items-center gap-2">
                <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                Running...
              </span>
            ) : (
              <span className="flex items-center gap-2">
                <Brain size={16} />
                Research
              </span>
            )}
          </button>
        </div>

        {error && (
          <div className="p-4 rounded-xl border border-red-500/20 bg-red-500/5 text-sm text-red-400">{error}</div>
        )}

        {/* Signals */}
        {signals.length > 0 && (
          <div className="space-y-2">
            <div className="flex items-center gap-2">
              <h2 className="text-sm font-semibold text-foreground/80">{ticker} — Analyst Signals</h2>
              <div className="flex gap-1">
                {signals.map(s => (
                  <div key={s.agent} className={`w-2 h-2 rounded-full ${
                    s.signal === 'bullish' ? 'bg-emerald-400' : s.signal === 'bearish' ? 'bg-red-400' : 'bg-amber-400'
                  }`} />
                ))}
              </div>
            </div>

            <div className="grid gap-2">
              {signals.map((s) => {
                const meta = ANALYST_META[s.agent] || { icon: Brain, color: '#6b7280', label: s.agent };
                const Icon = meta.icon;
                const isExpanded = expanded === s.agent;
                return (
                  <div key={s.agent}
                    className="rounded-xl border transition-all overflow-hidden"
                    style={{
                      background: 'hsl(var(--card))',
                      borderColor: s.signal === 'bullish' ? 'rgba(16,185,129,0.25)' :
                                    s.signal === 'bearish' ? 'rgba(239,68,68,0.25)' : 'hsl(var(--border))',
                    }}>
                    <button
                      onClick={() => setExpanded(isExpanded ? null : s.agent)}
                      className="w-full flex items-start gap-3 p-4 text-left"
                    >
                      <div className="p-2 rounded-lg shrink-0"
                        style={{ background: `${meta.color}15` }}>
                        <Icon size={18} style={{ color: meta.color }} />
                      </div>
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 flex-wrap">
                          <span className="text-sm font-semibold text-foreground/80">{meta.label}</span>
                          <span className={`text-[10px] px-1.5 py-0.5 rounded-full font-medium capitalize ${
                            s.signal === 'bullish' ? 'bg-emerald-500/10 text-emerald-400' :
                            s.signal === 'bearish' ? 'bg-red-500/10 text-red-400' :
                            'bg-amber-500/10 text-amber-400'
                          }`}>
                            {s.signal}
                          </span>
                          <span className="text-[10px] text-muted-foreground/50 font-mono">
                            {(s.confidence * 100).toFixed(0)}% conf
                          </span>
                        </div>
                        <p className="text-xs text-muted-foreground/80 mt-1.5 leading-relaxed whitespace-pre-line">{s.reasoning}</p>
                      </div>
                      {isExpanded ? <ChevronDown size={14} className="text-muted-foreground/30 mt-2 shrink-0" /> :
                                    <ChevronRight size={14} className="text-muted-foreground/30 mt-2 shrink-0" />}
                    </button>
                    {isExpanded && s.details !== s.reasoning && (
                      <div className="px-4 pb-4 pt-0">
                        <div className="p-3 rounded-lg text-[11px] font-mono leading-relaxed whitespace-pre-wrap max-h-48 overflow-auto"
                          style={{ background: 'hsl(var(--muted))', color: 'hsl(var(--muted-foreground))' }}>
                          {s.details}
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* Empty state */}
        {signals.length === 0 && !isRunning && (
          <div className="rounded-xl border p-6 text-center" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
            <Search size={32} className="mx-auto text-muted-foreground/20 mb-3" />
            <p className="text-sm text-muted-foreground/60">Select a ticker or type one in to run the full research pipeline</p>
            <p className="text-xs text-muted-foreground/40 mt-2">5 analysts → consolidated signal → comprehensive analysis</p>
          </div>
        )}
      </div>
    </div>
  );
}
