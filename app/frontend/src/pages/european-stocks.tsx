import { useEffect, useState, useCallback } from 'react';
import { BarChart3, TrendingUp, Activity, Globe, RefreshCw, Search, PieChart, Brain, Newspaper } from 'lucide-react';

interface EuropeanStock {
  symbol: string;
  name: string;
  exchange: string;
  sector: string;
}

interface MarketData {
  symbol: string;
  company_name: string;
  exchange: string;
  currency: string;
  current_price: number;
  market_cap: number;
  pe_ratio: number;
  dividend_yield: number;
  change: number;
  change_percent: number;
  volume: number;
  '52_week_high': number;
  '52_week_low': number;
}

interface TechnicalResult {
  status: string;
  data: {
    symbol: string;
    indicators: Record<string, any>;
    patterns: Record<string, any>;
    signals: Record<string, any>;
  };
}

interface SentimentResult {
  status: string;
  data: {
    overall_sentiment: string;
    sentiment_score: number;
    article_count: number;
    sentiment_distribution: { positive: number; neutral: number; negative: number };
    articles: Array<{ title: string; source: string; published_at: string; sentiment: string; sentiment_score: number; url: string }>;
  };
}

interface AIAnalysisResult {
  status: string;
  data: {
    stock_data: any;
    analysis: Record<string, string>;
  };
}

const EXCHANGE_FLAGS: Record<string, string> = {
  'Xetra': '🇩🇪',
  'Euronext Paris': '🇫🇷',
  'London Stock Exchange': '🇬🇧',
  'Copenhagen': '🇩🇰',
  'Bolsa de Madrid': '🇪🇸',
  'SIX Swiss Exchange': '🇨🇭',
};

export default function EuropeanStocksPage() {
  const [stocks, setStocks] = useState<EuropeanStock[]>([]);
  const [selectedSymbol, setSelectedSymbol] = useState<string>('SAP.DE');
  const [marketData, setMarketData] = useState<MarketData | null>(null);
  const [technicalResult, setTechnicalResult] = useState<TechnicalResult | null>(null);
  const [sentimentResult, setSentimentResult] = useState<SentimentResult | null>(null);
  const [aiResult, setAiResult] = useState<AIAnalysisResult | null>(null);
  const [activeTab, setActiveTab] = useState<'overview' | 'technical' | 'sentiment' | 'ai'>('overview');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => {
    fetch('/api/europe/popular')
      .then(r => r.json())
      .then(d => setStocks(d.stocks || []))
      .catch(() => {});
  }, []);

  const filteredStocks = stocks.filter(s =>
    s.symbol.toLowerCase().includes(searchQuery.toLowerCase()) ||
    s.name.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const fetchAll = useCallback(async (symbol: string) => {
    setLoading(true);
    setError(null);
    try {
      const [priceRes, techRes, sentRes, aiRes] = await Promise.allSettled([
        fetch(`/api/europe/price?symbol=${encodeURIComponent(symbol)}`).then(r => r.json()),
        fetch(`/api/europe/technical?symbol=${encodeURIComponent(symbol)}&period=200`).then(r => r.json()),
        fetch(`/api/europe/sentiment?symbol=${encodeURIComponent(symbol)}&days=7`).then(r => r.json()),
        fetch(`/api/europe/ai-analysis?symbol=${encodeURIComponent(symbol)}`).then(r => r.json()),
      ]);

      if (priceRes.status === 'fulfilled') {
        const data = priceRes.value;
        if (data.status === 'success' && data.data?.[symbol]) {
          setMarketData(data.data[symbol]);
        }
      }
      if (techRes.status === 'fulfilled') setTechnicalResult(techRes.value);
      if (sentRes.status === 'fulfilled') setSentimentResult(sentRes.value);
      if (aiRes.status === 'fulfilled') setAiResult(aiRes.value);
    } catch (err: any) {
      setError(err.message || 'Service unavailable');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (selectedSymbol) fetchAll(selectedSymbol);
  }, [selectedSymbol, fetchAll]);

  const formatCurrency = (v: number | undefined | null, currency?: string) => {
    if (v == null) return '—';
    const sym = currency === 'EUR' ? '€' : currency === 'GBP' ? '£' : currency === 'CHF' ? 'CHF ' : '$';
    return `${sym}${v.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  };

  const formatLarge = (v: number | undefined | null) => {
    if (v == null) return '—';
    if (v >= 1e12) return `${(v / 1e12).toFixed(2)}T`;
    if (v >= 1e9) return `${(v / 1e9).toFixed(2)}B`;
    if (v >= 1e6) return `${(v / 1e6).toFixed(2)}M`;
    return v.toLocaleString();
  };

  const signals = technicalResult?.data?.signals;
  const overallSignal = signals?.overall?.signal || 'Neutral';
  const signalColor = overallSignal === 'Strong Buy' || overallSignal === 'Buy' ? 'text-green-500' :
    overallSignal === 'Strong Sell' || overallSignal === 'Sell' ? 'text-red-500' : 'text-yellow-500';
  const signalBg = overallSignal === 'Strong Buy' || overallSignal === 'Buy' ? 'bg-green-500/10' :
    overallSignal === 'Strong Sell' || overallSignal === 'Sell' ? 'bg-red-500/10' : 'bg-yellow-500/10';

  const patternData = technicalResult?.data?.patterns;
  const detectedPatterns = patternData?.summary?.detected_patterns || [];

  const sentimentData = sentimentResult?.data;
  const sentDist = sentimentData?.sentiment_distribution || { positive: 0, neutral: 0, negative: 0 };
  const sentTotal = sentDist.positive + sentDist.neutral + sentDist.negative || 1;

  const aiAnalysis = aiResult?.data?.analysis;

  return (
    <div className="min-h-screen bg-background">
      <div className="max-w-7xl mx-auto p-6 space-y-6">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Globe className="w-6 h-6 text-emerald-500" />
            <h1 className="text-2xl font-bold">European Markets</h1>
          </div>
          <button onClick={() => fetchAll(selectedSymbol)} disabled={loading}
            className="rounded-lg bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 px-4 py-2 text-white text-sm flex items-center gap-2 transition-colors">
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
        </div>

        {error && (
          <div className="rounded-lg border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-600">
            {error}
          </div>
        )}

        {/* Stock Selector */}
        <div className="rounded-lg border bg-card p-5 space-y-4">
          <div className="flex items-center gap-3">
            <Search className="w-4 h-4 text-muted-foreground" />
            <input type="text" placeholder="Search European stocks (e.g. SAP.DE, MC.PA, AZN.L)..."
              value={searchQuery} onChange={e => setSearchQuery(e.target.value)}
              className="bg-transparent text-sm flex-1 outline-none" />
          </div>
          <div className="flex flex-wrap gap-2 max-h-32 overflow-y-auto">
            {filteredStocks.map(s => (
              <button key={s.symbol} onClick={() => setSelectedSymbol(s.symbol)}
                className={`px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${
                  selectedSymbol === s.symbol
                    ? 'bg-emerald-600 text-white'
                    : 'bg-muted text-muted-foreground hover:bg-muted/80'
                }`}>
                {EXCHANGE_FLAGS[s.exchange] || '🇪🇺'} {s.symbol}
              </button>
            ))}
          </div>
          <div className="text-xs text-muted-foreground">
            Use Yahoo Finance suffix: .DE (Xetra), .PA (Paris), .L (London), .MI (Milan), .MC (Madrid), .SW (Swiss), .CO (Copenhagen), .ST (Stockholm)
          </div>
        </div>

        {loading && (
          <div className="flex items-center justify-center py-16">
            <RefreshCw className="w-8 h-8 animate-spin text-muted-foreground" />
          </div>
        )}

        {marketData && !loading && (
          <>
            {/* Price Overview */}
            <div className="rounded-lg border bg-card p-5">
              <div className="flex items-start justify-between">
                <div>
                  <div className="flex items-center gap-3 mb-1">
                    <h2 className="text-xl font-bold">{marketData.company_name || marketData.symbol}</h2>
                    <span className="text-xs bg-muted px-2 py-0.5 rounded-full font-mono">{marketData.symbol}</span>
                    {EXCHANGE_FLAGS[marketData.exchange] && (
                      <span className="text-xs text-muted-foreground">{EXCHANGE_FLAGS[marketData.exchange]} {marketData.exchange}</span>
                    )}
                  </div>
                  <div className="flex items-baseline gap-3">
                    <span className="text-3xl font-bold">{formatCurrency(marketData.current_price, marketData.currency)}</span>
                    <span className={`text-sm font-medium ${(marketData.change_percent || 0) >= 0 ? 'text-green-500' : 'text-red-500'}`}>
                      {marketData.change != null ? `${marketData.change >= 0 ? '+' : ''}${marketData.change.toFixed(2)}` : ''}
                      {' '}({marketData.change_percent != null ? `${marketData.change_percent >= 0 ? '+' : ''}${marketData.change_percent.toFixed(2)}%` : ''})
                    </span>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <span className={`text-xs font-semibold px-2.5 py-1 rounded-full ${signalBg} ${signalColor}`}>
                    {overallSignal}
                  </span>
                  <span className="text-xs text-muted-foreground">{marketData.currency}</span>
                </div>
              </div>
            </div>

            {/* Key Metrics */}
            <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-6 gap-3">
              {[
                { label: 'Market Cap', value: formatLarge(marketData.market_cap), icon: BarChart3 },
                { label: 'P/E Ratio', value: marketData.pe_ratio?.toFixed(2) ?? '—', icon: Activity },
                { label: 'Dividend Yield', value: marketData.dividend_yield != null ? `${marketData.dividend_yield.toFixed(2)}%` : '—', icon: TrendingUp },
                { label: 'Volume', value: formatLarge(marketData.volume), icon: BarChart3 },
                { label: '52W High', value: formatCurrency(marketData['52_week_high'], marketData.currency), icon: TrendingUp },
                { label: '52W Low', value: formatCurrency(marketData['52_week_low'], marketData.currency), icon: TrendingUp },
              ].map((m, i) => (
                <div key={i} className="rounded-lg border bg-card p-3">
                  <div className="flex items-center gap-1.5 text-xs text-muted-foreground mb-1">
                    <m.icon className="w-3 h-3" /> {m.label}
                  </div>
                  <p className="text-sm font-semibold">{m.value}</p>
                </div>
              ))}
            </div>

            {/* Tab Navigation */}
            <div className="flex gap-1 rounded-lg border bg-card p-1">
              {[
                { id: 'overview', label: 'Overview', icon: BarChart3 },
                { id: 'technical', label: 'Technical', icon: Activity },
                { id: 'sentiment', label: 'Sentiment', icon: Newspaper },
                { id: 'ai', label: 'AI Analysis', icon: Brain },
              ].map(tab => (
                <button key={tab.id} onClick={() => setActiveTab(tab.id as any)}
                  className={`flex items-center gap-2 px-4 py-2 rounded-md text-sm font-medium transition-colors flex-1 justify-center ${
                    activeTab === tab.id ? 'bg-emerald-600 text-white' : 'text-muted-foreground hover:bg-muted/50'
                  }`}>
                  <tab.icon className="w-4 h-4" /> {tab.label}
                </button>
              ))}
            </div>

            {/* Tab Content */}
            {activeTab === 'overview' && (
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                {/* Technical Signal Summary */}
                {signals && (
                  <div className="rounded-lg border bg-card p-5">
                    <h3 className="font-semibold text-sm mb-4 flex items-center gap-2">
                      <Activity className="w-4 h-4 text-emerald-500" />
                      Signal Summary
                    </h3>
                    <div className="space-y-3">
                      {[
                        { name: 'Moving Averages', signal: signals.moving_averages?.trend === 'Bullish' ? 'Buy' : signals.moving_averages?.trend === 'Bearish' ? 'Sell' : 'Neutral' },
                        { name: 'RSI', signal: signals.rsi?.signal },
                        { name: 'MACD', signal: signals.macd?.signal },
                        { name: 'Bollinger Bands', signal: signals.bollinger?.signal },
                        { name: 'Ichimoku Cloud', signal: signals.ichimoku?.signal },
                        { name: 'Parabolic SAR', signal: signals.psar?.signal },
                      ].filter(s => s.signal != null).map(s => (
                        <div key={s.name} className="flex items-center justify-between text-sm">
                          <span className="text-muted-foreground">{s.name}</span>
                          <span className={`font-medium ${
                            s.signal?.includes('Buy') ? 'text-green-500' :
                            s.signal?.includes('Sell') ? 'text-red-500' : 'text-yellow-500'
                          }`}>{s.signal}</span>
                        </div>
                      ))}
                      <div className="pt-2 border-t flex items-center justify-between text-sm font-semibold">
                        <span>Overall</span>
                        <span className={signalColor}>{overallSignal} ({signals.overall?.confidence != null ? `${(signals.overall.confidence * 100).toFixed(0)}%` : ''})</span>
                      </div>
                    </div>
                  </div>
                )}

                {/* Pattern Detection */}
                <div className="rounded-lg border bg-card p-5">
                  <h3 className="font-semibold text-sm mb-4 flex items-center gap-2">
                    <PieChart className="w-4 h-4 text-emerald-500" />
                    Chart Patterns
                  </h3>
                  {detectedPatterns.length > 0 ? (
                    <div className="space-y-2">
                      {detectedPatterns.map((p: string) => (
                        <div key={p} className="flex items-center gap-2 text-sm">
                          <span className="w-2 h-2 rounded-full bg-emerald-500" />
                          <span className="capitalize">{p.replace(/_/g, ' ')}</span>
                        </div>
                      ))}
                      <p className="text-xs text-muted-foreground mt-2">{detectedPatterns.length} pattern{detectedPatterns.length > 1 ? 's' : ''} detected</p>
                    </div>
                  ) : (
                    <div className="text-sm text-muted-foreground">
                      <p>No significant chart patterns detected for current data range.</p>
                      <p className="text-xs mt-1">Try a longer analysis period for more comprehensive pattern detection.</p>
                    </div>
                  )}

                  {/* RSI + MACD Mini View */}
                  {signals?.rsi && (
                    <div className="mt-4 pt-3 border-t">
                      <div className="text-xs text-muted-foreground mb-2">Key Indicators</div>
                      <div className="grid grid-cols-2 gap-3">
                        <div className="p-2 rounded bg-muted/30">
                          <span className="text-[10px] text-muted-foreground">RSI (14)</span>
                          <p className={`text-lg font-bold ${(signals.rsi.value || 50) > 70 ? 'text-red-500' : (signals.rsi.value || 50) < 30 ? 'text-green-500' : ''}`}>
                            {signals.rsi.value?.toFixed(1) || '—'}
                          </p>
                        </div>
                        <div className="p-2 rounded bg-muted/30">
                          <span className="text-[10px] text-muted-foreground">MACD Hist</span>
                          <p className={`text-lg font-bold ${(signals.macd?.histogram_positive) ? 'text-green-500' : 'text-red-500'}`}>
                            {signals.macd?.histogram_positive ? 'Positive' : 'Negative'}
                          </p>
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            )}

            {activeTab === 'technical' && (
              <div className="rounded-lg border bg-card p-5">
                <h3 className="font-semibold text-sm mb-4">Technical Indicators</h3>
                {technicalResult?.data?.indicators && (
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                    {Object.entries(technicalResult.data.indicators).map(([key, val]: [string, any]) => (
                      <div key={key} className="p-3 rounded-lg bg-muted/30">
                        <h4 className="text-xs font-semibold text-muted-foreground uppercase mb-2">{key}</h4>
                        {typeof val === 'object' ? (
                          <div className="space-y-1">
                            {Object.entries(val).map(([k, v]: [string, any]) => (
                              <div key={k} className="flex justify-between text-xs">
                                <span className="text-muted-foreground">{k}</span>
                                <span className="font-mono font-medium">{typeof v === 'number' ? v.toFixed(4) : String(v)}</span>
                              </div>
                            ))}
                          </div>
                        ) : (
                          <p className="text-sm font-mono">{typeof val === 'number' ? val.toFixed(4) : String(val)}</p>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            {activeTab === 'sentiment' && (
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                <div className="rounded-lg border bg-card p-5">
                  <h3 className="font-semibold text-sm mb-4 flex items-center gap-2">
                    <Newspaper className="w-4 h-4 text-emerald-500" />
                    Sentiment Overview
                  </h3>
                  {sentimentData ? (
                    <>
                      <div className="flex items-center gap-4 mb-4">
                        <div className={`text-3xl font-bold ${
                          sentimentData.overall_sentiment === 'positive' ? 'text-green-500' :
                          sentimentData.overall_sentiment === 'negative' ? 'text-red-500' : 'text-yellow-500'
                        }`}>
                          {sentimentData.overall_sentiment === 'positive' ? '😊' :
                           sentimentData.overall_sentiment === 'negative' ? '😟' : '😐'}
                        </div>
                        <div>
                          <p className="text-lg font-semibold capitalize">{sentimentData.overall_sentiment}</p>
                          <p className="text-xs text-muted-foreground">{sentimentData.article_count} articles • Score: {(sentimentData.sentiment_score * 100).toFixed(1)}%</p>
                        </div>
                      </div>
                      <div className="flex gap-2">
                        {[
                          { label: 'Positive', count: sentDist.positive, color: 'bg-green-500' },
                          { label: 'Neutral', count: sentDist.neutral, color: 'bg-yellow-500' },
                          { label: 'Negative', count: sentDist.negative, color: 'bg-red-500' },
                        ].map(s => (
                          <div key={s.label} className="flex-1 p-2 rounded bg-muted/30 text-center">
                            <div className="text-lg font-bold">{s.count}</div>
                            <div className="text-[10px] text-muted-foreground">{s.label}</div>
                            <div className="mt-1 h-1.5 rounded-full bg-muted overflow-hidden">
                              <div className={`h-full rounded-full ${s.color}`} style={{ width: `${(s.count / sentTotal) * 100}%` }} />
                            </div>
                          </div>
                        ))}
                      </div>
                    </>
                  ) : (
                    <p className="text-sm text-muted-foreground">No sentiment data available</p>
                  )}
                </div>

                <div className="rounded-lg border bg-card p-5">
                  <h3 className="font-semibold text-sm mb-4">Recent News</h3>
                  <div className="space-y-3 max-h-64 overflow-y-auto">
                    {sentimentData?.articles?.slice(0, 10).map((a, i) => (
                      <div key={i} className="p-2 rounded hover:bg-muted/50 transition-colors">
                        <div className="flex items-start gap-2">
                          <span className={`mt-0.5 w-2 h-2 rounded-full shrink-0 ${
                            a.sentiment === 'positive' ? 'bg-green-500' :
                            a.sentiment === 'negative' ? 'bg-red-500' : 'bg-yellow-500'
                          }`} />
                          <div className="flex-1 min-w-0">
                            <p className="text-xs font-medium line-clamp-2">{a.title}</p>
                            <p className="text-[10px] text-muted-foreground mt-0.5">
                              {a.source} • {a.published_at?.slice(0, 10)}
                            </p>
                          </div>
                        </div>
                      </div>
                    ))}
                    {(!sentimentData?.articles?.length) && (
                      <p className="text-sm text-muted-foreground">No recent news articles</p>
                    )}
                  </div>
                </div>
              </div>
            )}

            {activeTab === 'ai' && (
              <div className="rounded-lg border bg-card p-5">
                <h3 className="font-semibold text-sm mb-4 flex items-center gap-2">
                  <Brain className="w-4 h-4 text-emerald-500" />
                  AI-Powered Analysis
                </h3>
                {aiAnalysis ? (
                  <div className="space-y-4">
                    <div className={`p-3 rounded-lg ${
                      aiAnalysis.overall_sentiment?.includes('Bullish') ? 'bg-green-500/10' :
                      aiAnalysis.overall_sentiment?.includes('Bearish') ? 'bg-red-500/10' : 'bg-yellow-500/10'
                    }`}>
                      <span className="text-xs text-muted-foreground">Overall Sentiment</span>
                      <p className="text-lg font-bold">{aiAnalysis.overall_sentiment || 'Neutral'}</p>
                    </div>
                    {[
                      { key: 'price_analysis', label: 'Price Action' },
                      { key: 'technical_summary', label: 'Technical Summary' },
                      { key: 'volume_insights', label: 'Volume Analysis' },
                      { key: 'support_resistance', label: 'Support & Resistance' },
                      { key: 'risk_assessment', label: 'Risk Assessment' },
                      { key: 'short_term_outlook', label: 'Short-term Outlook' },
                      { key: 'key_levels', label: 'Key Levels' },
                      { key: 'trading_suggestion', label: 'Trading Framework' },
                    ].map(section => (
                      aiAnalysis[section.key] && (
                        <div key={section.key}>
                          <h4 className="text-xs font-semibold text-muted-foreground uppercase mb-1">{section.label}</h4>
                          <p className="text-sm leading-relaxed">{aiAnalysis[section.key]}</p>
                        </div>
                      )
                    ))}
                    <div className="pt-3 border-t text-[10px] text-muted-foreground">
                      <p>⚠ Educational purposes only. Not financial advice. Some data may be simulated when API keys are unavailable.</p>
                    </div>
                  </div>
                ) : (
                  <div className="text-center py-8 text-sm text-muted-foreground">
                    <Brain className="w-8 h-8 mx-auto mb-2 opacity-50" />
                    <p>AI analysis loading or unavailable</p>
                    <p className="text-xs mt-1">Set OPENAI_API_KEY for AI-powered analysis</p>
                  </div>
                )}
              </div>
            )}
          </>
        )}

        {!marketData && !loading && (
          <div className="text-center py-16 text-muted-foreground">
            <Globe className="w-12 h-12 mx-auto mb-3 opacity-30" />
            <p>Select a European stock above to begin analysis</p>
            <p className="text-xs mt-1">Data sourced from Yahoo Finance via multi-agent analysis pipeline</p>
          </div>
        )}

        {/* Agent Status Footer */}
        <div className="rounded-lg border bg-card p-4 text-xs text-muted-foreground">
          <div className="flex items-center gap-2 mb-2">
            <Brain className="w-3 h-3" />
            <span className="font-medium">Multi-Agent Pipeline</span>
          </div>
          <div className="flex flex-wrap gap-2">
            {['Market Data Agent', 'Technical Analysis Agent', 'Risk Assessment Agent', 'News Sentiment Agent', 'AI Analysis Agent'].map(a => (
              <span key={a} className="px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-500 text-[10px]">
                ✓ {a}
              </span>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
