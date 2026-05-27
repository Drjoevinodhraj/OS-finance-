import { useCallback, useEffect, useMemo, useRef, useState } from 'react';

import { Dashboard } from '@/components/dashboard';
import QuantPage from '@/pages/quant';
import OptimizationPage from '@/pages/optimization';
import FinLLMPage from '@/pages/finllm';
import BacktestPage from '@/pages/backtest';
import ThirdFiPage from '@/pages/thirdfi';
import DeFiIntelligencePage from '@/pages/defi-intelligence';
import EuropeanStocksPage from '@/pages/european-stocks';
import AiFinanceTeamPage from '@/pages/ai-finance-team';
import ResearchSuitePage from '@/pages/research-suite';
import EarningsCalendarPage from '@/pages/earnings-calendar';
import InsiderTradesPage from '@/pages/insider-trades';
import EventStudyPage from '@/pages/event-study';
import FinLLMSentimentPage from '@/pages/finllm-sentiment';
import MLTrainerPage from '@/pages/ml-trainer';
import SignalLabPage from '@/pages/signal-lab';
import FeatureStudioPage from '@/pages/feature-studio';
import RiskManagerPage from '@/pages/risk-manager';
import ExecutionSimulatorPage from '@/pages/execution-simulator';
import OptionsLabPage from '@/pages/options-lab';
import MarketScannerPage from '@/pages/market-scanner';

import { APPS } from './apps';
import { AppWindow } from './AppWindow';
import { Dock } from './Dock';

interface OpenWindow {
  appId: string;
  instanceId: string;
  zIndex: number;
}

interface Ticker {
  symbol: string; price: string; change: string; up: boolean;
}

interface Candle {
  x: number; o: number; h: number; l: number; c: number;
}

let _zCounter = 10;

const TICKERS: Ticker[] = [
  { symbol: 'SPY', price: '546.78', change: '+0.82%', up: true },
  { symbol: 'QQQ', price: '478.23', change: '+1.14%', up: true },
  { symbol: 'IWM', price: '218.45', change: '-0.23%', up: false },
  { symbol: 'TLT', price: '93.67', change: '+0.45%', up: true },
  { symbol: 'AAPL', price: '218.36', change: '+1.87%', up: true },
  { symbol: 'NVDA', price: '1247.50', change: '+3.21%', up: true },
  { symbol: 'MSFT', price: '448.92', change: '+0.56%', up: true },
  { symbol: 'AMZN', price: '198.15', change: '+1.34%', up: true },
  { symbol: 'GOOG', price: '174.60', change: '-0.48%', up: false },
  { symbol: 'META', price: '512.80', change: '+2.05%', up: true },
  { symbol: 'TSLA', price: '248.30', change: '-1.12%', up: false },
  { symbol: 'BTC', price: '68,421', change: '+4.56%', up: true },
  { symbol: 'ETH', price: '3,482', change: '+2.34%', up: true },
  { symbol: 'VIX', price: '13.2', change: '-5.71%', up: false },
  { symbol: 'DXY', price: '104.3', change: '+0.12%', up: true },
];

function generateCandles(n: number): Candle[] {
  let price = 500;
  const candles: Candle[] = [];
  for (let i = 0; i < n; i++) {
    const change = (Math.random() - 0.48) * 6;
    const o = price;
    const c = price + change;
    const h = Math.max(o, c) + Math.random() * 3;
    const l = Math.min(o, c) - Math.random() * 3;
    candles.push({ x: i, o, h, l, c });
    price = c;
  }
  return candles;
}

function LiveCandleChart({ width = 320, height = 160 }: { width?: number; height?: number }) {
  const [candles, setCandles] = useState(() => generateCandles(60));
  const lastPriceRef = useRef(candles[candles.length - 1].c);

  useEffect(() => {
    const interval = setInterval(() => {
      setCandles(prev => {
        const next = [...prev];
        next.shift();
        const o = lastPriceRef.current;
        const change = (Math.random() - 0.48) * 4;
        const c = o + change;
        const h = Math.max(o, c) + Math.random() * 2;
        const l = Math.min(o, c) - Math.random() * 2;
        next.push({ x: next.length, o, h, l, c });
        lastPriceRef.current = c;
        return next;
      });
    }, 1200);
    return () => clearInterval(interval);
  }, []);

  const minP = Math.min(...candles.map(d => d.l)) * 0.998;
  const maxP = Math.max(...candles.map(d => d.h)) * 1.002;
  const range = maxP - minP || 1;
  const y = (p: number) => height - ((p - minP) / range) * (height - 10) - 5;
  const w = width / candles.length;

  return (
    <svg width={width} height={height} className="overflow-visible">
      {candles.map((d, i) => {
        const x = i * w;
        const isUp = d.c >= d.o;
        const color = isUp ? 'rgba(16,185,129,0.6)' : 'rgba(239,68,68,0.6)';
        return (
          <g key={i}>
            <line x1={x + w / 2} y1={y(d.h)} x2={x + w / 2} y2={y(d.l)} stroke={color} strokeWidth={1.2} />
            <rect x={x + w * 0.15} y={y(Math.max(d.o, d.c))} width={w * 0.7} height={Math.max(y(d.c) - y(d.o), 1)} fill={color} rx={1} />
          </g>
        );
      })}
    </svg>
  );
}

function DesktopWidgets() {
  const [time, setTime] = useState(new Date());
  useEffect(() => {
    const t = setInterval(() => setTime(new Date()), 1000);
    return () => clearInterval(t);
  }, []);

  return (
    <div className="fixed top-9 right-4 z-30 flex gap-3 pointer-events-none">
      {/* System clock */}
      <div className="px-3 py-1.5 rounded-lg border backdrop-blur-xl pointer-events-auto"
        style={{
          background: 'hsla(var(--background) / 0.5)',
          borderColor: 'hsla(var(--border) / 0.3)',
        }}>
        <div className="text-xs font-mono font-medium tabular-nums text-foreground/90">
          {time.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}
        </div>
        <div className="text-[9px] text-muted-foreground/50 font-mono">
          {time.toLocaleDateString([], { month: 'short', day: 'numeric', year: 'numeric' })}
        </div>
      </div>

      {/* System stats */}
      <div className="px-3 py-1.5 rounded-lg border backdrop-blur-xl pointer-events-auto"
        style={{
          background: 'hsla(var(--background) / 0.5)',
          borderColor: 'hsla(var(--border) / 0.3)',
        }}>
        <div className="flex items-center gap-2 text-[10px] font-mono text-muted-foreground/70">
          <span className="flex items-center gap-1">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
            LLM
          </span>
          <span className="flex items-center gap-1">
            <span className="w-1.5 h-1.5 rounded-full bg-blue-400 animate-pulse" style={{ animationDelay: '0.5s' }} />
            API
          </span>
          <span className="flex items-center gap-1">
            <span className="w-1.5 h-1.5 rounded-full bg-amber-400 animate-pulse" style={{ animationDelay: '1s' }} />
            DB
          </span>
        </div>
        <div className="text-[8px] text-muted-foreground/40 mt-0.5">All systems nominal</div>
      </div>
    </div>
  );
}

function ScrollingTicker() {
  return (
    <div className="fixed bottom-0 left-0 right-0 h-7 z-30 overflow-hidden border-t pointer-events-auto"
      style={{
        background: 'hsla(var(--background) / 0.7)',
        borderColor: 'hsla(var(--border) / 0.3)',
        backdropFilter: 'blur(16px)',
        WebkitBackdropFilter: 'blur(16px)',
      }}
    >
      <div className="flex h-full animate-ticker">
        {[...TICKERS, ...TICKERS, ...TICKERS].map((t, i) => (
          <div key={i} className="flex items-center gap-2 px-4 whitespace-nowrap text-[11px] font-mono border-r"
            style={{ borderColor: 'hsla(var(--border) / 0.2)' }}>
            <span className="font-semibold text-foreground/80">{t.symbol}</span>
            <span className="text-foreground/60">${t.price}</span>
            <span className={t.up ? 'text-emerald-400' : 'text-red-400'}>{t.change}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

function DesktopBackground() {
  return (
    <div className="fixed inset-0 -z-10 overflow-hidden">
      {/* Deep space gradient */}
      <div className="absolute inset-0"
        style={{
          background: `
            radial-gradient(ellipse at 15% 25%, rgba(79,110,245,0.18) 0%, transparent 55%),
            radial-gradient(ellipse at 75% 15%, rgba(16,185,129,0.10) 0%, transparent 40%),
            radial-gradient(ellipse at 50% 75%, rgba(139,92,246,0.12) 0%, transparent 50%),
            radial-gradient(ellipse at 85% 60%, rgba(236,72,153,0.06) 0%, transparent 40%),
            radial-gradient(ellipse at 30% 80%, rgba(251,191,36,0.05) 0%, transparent 35%)
          `,
        }}
      />

      {/* Animated floating orbs */}
      <div className="absolute top-[20%] left-[15%] w-96 h-96 rounded-full opacity-20"
        style={{
          background: 'radial-gradient(circle, rgba(79,110,245,0.3), transparent)',
          filter: 'blur(60px)',
          animation: 'orbFloat 20s ease-in-out infinite',
        }}
      />
      <div className="absolute top-[60%] right-[20%] w-80 h-80 rounded-full opacity-15"
        style={{
          background: 'radial-gradient(circle, rgba(16,185,129,0.25), transparent)',
          filter: 'blur(50px)',
          animation: 'orbFloat 25s ease-in-out infinite reverse',
        }}
      />
      <div className="absolute top-[40%] right-[40%] w-64 h-64 rounded-full opacity-10"
        style={{
          background: 'radial-gradient(circle, rgba(139,92,246,0.2), transparent)',
          filter: 'blur(40px)',
          animation: 'orbFloat 18s ease-in-out infinite 5s',
        }}
      />

      {/* Precision grid */}
      <div className="absolute inset-0 opacity-[0.04]"
        style={{
          backgroundImage: `
            linear-gradient(hsla(var(--foreground) / 0.2) 1px, transparent 1px),
            linear-gradient(90deg, hsla(var(--foreground) / 0.2) 1px, transparent 1px)
          `,
          backgroundSize: '40px 40px',
          maskImage: 'radial-gradient(ellipse at 50% 40%, black 30%, transparent 70%)',
          WebkitMaskImage: 'radial-gradient(ellipse at 50% 40%, black 30%, transparent 70%)',
        }}
      />

      {/* Secondary finer grid */}
      <div className="absolute inset-0 opacity-[0.02]"
        style={{
          backgroundImage: `
            linear-gradient(hsla(var(--foreground) / 0.15) 1px, transparent 1px),
            linear-gradient(90deg, hsla(var(--foreground) / 0.15) 1px, transparent 1px)
          `,
          backgroundSize: '10px 10px',
          maskImage: 'radial-gradient(ellipse at 50% 40%, black 20%, transparent 70%)',
          WebkitMaskImage: 'radial-gradient(ellipse at 50% 40%, black 20%, transparent 70%)',
        }}
      />

      {/* Live candle chart background */}
      <div className="absolute bottom-24 right-10 opacity-[0.15]">
        <LiveCandleChart width={320} height={160} />
      </div>
      <div className="absolute top-32 left-10 opacity-[0.10] scale-75">
        <LiveCandleChart width={280} height={140} />
      </div>

      {/* Glow line accents */}
      <svg className="absolute top-0 left-0 w-full h-full opacity-[0.04]" viewBox="0 0 1440 900" preserveAspectRatio="none">
        <path d="M0,500 Q360,300 720,450 T1440,350" stroke="hsla(var(--foreground) / 0.5)" strokeWidth="1" fill="none" />
        <path d="M0,600 Q360,450 720,550 T1440,480" stroke="hsla(var(--foreground) / 0.3)" strokeWidth="0.5" fill="none" />
        <path d="M0,350 Q360,550 720,380 T1440,450" stroke="hsla(var(--foreground) / 0.2)" strokeWidth="0.5" fill="none" />
      </svg>

      {/* Status bar ambient line */}
      <div className="absolute bottom-8 left-0 right-0 h-px opacity-[0.1]"
        style={{
          background: 'linear-gradient(90deg, transparent, hsla(var(--foreground) / 0.5), transparent)',
        }}
      />

      <style>{`
        @keyframes tickerScroll {
          0% { transform: translateX(0); }
          100% { transform: translateX(-33.33%); }
        }
        .animate-ticker {
          animation: tickerScroll 30s linear infinite;
          will-change: transform;
        }
        @keyframes orbFloat {
          0%, 100% { transform: translate(0, 0) scale(1); }
          33% { transform: translate(30px, -40px) scale(1.1); }
          66% { transform: translate(-20px, 20px) scale(0.95); }
        }
      `}</style>
    </div>
  );
}

function EmptyState() {
  const [quotes] = useState(() => [
    { q: 'Price is what you pay. Value is what you get.', a: 'Warren Buffett' },
    { q: 'The stock market is a device for transferring money from the impatient to the patient.', a: 'Warren Buffett' },
    { q: 'Be fearful when others are greedy, and greedy when others are fearful.', a: 'Warren Buffett' },
    { q: 'Risk comes from not knowing what you\'re doing.', a: 'Warren Buffett' },
    { q: 'It\'s not whether you\'re right or wrong that\'s important, but how much money you make when you\'re right and how much you lose when you\'re wrong.', a: 'George Soros' },
    { q: 'The big money is not in the buying and selling, but in the waiting.', a: 'Charlie Munger' },
    { q: 'In the business world, the rearview mirror is always clearer than the windshield.', a: 'Warren Buffett' },
    { q: 'Wide diversification is only required when investors do not understand what they are doing.', a: 'Warren Buffett' },
  ]);
  const [quote, setQuote] = useState(quotes[Math.floor(Math.random() * quotes.length)]);

  useEffect(() => {
    const t = setInterval(() => {
      setQuote(quotes[Math.floor(Math.random() * quotes.length)]);
    }, 8000);
    return () => clearInterval(t);
  }, [quotes]);

  return (
    <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
      <div className="text-center max-w-lg px-8">
        <div className="relative mb-8">
          <div className="text-[10rem] font-bold leading-none tracking-tighter select-none bg-gradient-to-b from-foreground/[0.04] to-foreground/[0.01] bg-clip-text text-transparent">
            QW
          </div>
          <div className="absolute inset-0 flex items-center justify-center">
            <div className="text-center">
              <div className="text-lg font-semibold text-foreground/30 tracking-widest uppercase">QuantWise</div>
              <div className="text-[10px] text-muted-foreground/20 font-mono mt-1">v2 Quantitative Trading Stack</div>
            </div>
          </div>
        </div>

        <div className="h-16 flex items-center justify-center">
          <div className="transition-all duration-700">
            <p className="text-sm text-muted-foreground/40 italic leading-relaxed">&ldquo;{quote.q}&rdquo;</p>
            <p className="text-[10px] text-muted-foreground/25 mt-1.5">&mdash; {quote.a}</p>
          </div>
        </div>

        <div className="mt-6 flex items-center justify-center gap-1.5">
          <span className="w-1.5 h-1.5 rounded-full bg-blue-500/40 animate-pulse" />
          <span className="text-[10px] text-muted-foreground/20 font-mono tracking-wider">CLICK AN APP IN THE DOCK</span>
          <span className="w-1.5 h-1.5 rounded-full bg-blue-500/40 animate-pulse" style={{ animationDelay: '0.5s' }} />
        </div>
      </div>
    </div>
  );
}

export function Desktop() {
  const [windows, setWindows] = useState<OpenWindow[]>([]);
  const [focusedApp, setFocusedApp] = useState<string | null>(null);

  const closeWindow = useCallback((instanceId: string) => {
    setWindows(prev => {
      const next = prev.filter(w => w.instanceId !== instanceId);
      if (focusedApp === instanceId) {
        setFocusedApp(next.length > 0 ? next[next.length - 1].instanceId : null);
      }
      return next;
    });
  }, [focusedApp]);

  const focusWindow = useCallback((instanceId: string) => {
    _zCounter += 1;
    setWindows(prev => prev.map(w =>
      w.instanceId === instanceId ? { ...w, zIndex: _zCounter } : w
    ));
    setFocusedApp(instanceId);
  }, []);

  const openApp = useCallback((appId: string) => {
    const app = APPS.find(a => a.id === appId);
    if (!app) return;

    if (appId === 'flow') {
      window.location.href = '/flow';
      return;
    }

    const existing = windows.find(w => w.appId === appId);
    if (existing) {
      focusWindow(existing.instanceId);
      return;
    }

    _zCounter += 1;
    const instanceId = `${appId}-${Date.now()}`;
    setWindows(prev => [...prev, { appId, instanceId, zIndex: _zCounter }]);
    setFocusedApp(instanceId);
  }, [windows, focusWindow]);

  const openApps = useMemo(() =>
    windows.map(w => w.appId),
    [windows]
  );

  return (
    <div className="h-screen w-screen overflow-hidden relative bg-background select-none">
      <DesktopBackground />

      {/* Menu bar */}
      <div className="fixed top-0 left-0 right-0 h-9 z-40 flex items-center px-4 gap-2"
        style={{
          background: 'hsla(var(--background) / 0.55)',
          backdropFilter: 'blur(24px)',
          WebkitBackdropFilter: 'blur(24px)',
          borderBottom: '1px solid hsla(var(--border) / 0.2)',
        }}
      >
        <div className="flex items-center gap-2">
          <div className="w-5 h-5 rounded-md flex items-center justify-center text-white text-[10px] font-bold"
            style={{ background: 'linear-gradient(135deg, #4f6ef5, #6b8cff)' }}>
            Q
          </div>
          <span className="text-xs font-semibold text-foreground/90">QuantWise</span>
          <span className="text-[8px] text-muted-foreground/40 font-mono border px-1 rounded"
            style={{ borderColor: 'hsla(var(--border) / 0.3)' }}>
            OS
          </span>
        </div>

        <div className="flex items-center gap-1 ml-4 text-[11px] text-muted-foreground/70">
          {['File', 'Edit', 'View', 'Finance', 'Analysis', 'Window', 'Help'].map(m => (
            <span key={m} className="px-2 py-0.5 rounded hover:bg-white/5 hover:text-foreground/80 cursor-default transition-colors">
              {m}
            </span>
          ))}
        </div>

        <div className="flex-1" />

        {/* Right side menu items */}
        <div className="flex items-center gap-3 text-[10px] text-muted-foreground/50 font-mono">
          <span className="flex items-center gap-1">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-400/60" />
            Connected
          </span>
          <span className="text-muted-foreground/30">|</span>
          <span>Ollama 4 models</span>
        </div>
      </div>

      {/* Desktop widgets */}
      <DesktopWidgets />

      {/* Desktop windows */}
      {windows.map((w, idx) => {
        const app = APPS.find(a => a.id === w.appId);
        if (!app) return null;
        const defaults: Record<string, { w: number; h: number }> = {
          'earnings-calendar': { w: 1000, h: 680 },
          'research-suite': { w: 900, h: 680 },
          'finance-team': { w: 900, h: 700 },
          dashboard: { w: 1024, h: 700 },
          quant: { w: 800, h: 600 },
          optimization: { w: 900, h: 650 },
          backtest: { w: 1000, h: 680 },
          finllm: { w: 700, h: 550 },
          'european-stocks': { w: 1050, h: 700 },
          'defi-intelligence': { w: 950, h: 650 },
          thirdfi: { w: 850, h: 600 },
          'insider-trades': { w: 950, h: 680 },
          'event-study': { w: 900, h: 650 },
          'finllm-sentiment': { w: 800, h: 600 },
          'ml-trainer': { w: 850, h: 620 },
          'signal-lab': { w: 850, h: 620 },
          'feature-studio': { w: 950, h: 680 },
          'risk-manager': { w: 950, h: 680 },
          'execution-simulator': { w: 900, h: 650 },
          'options-lab': { w: 900, h: 700 },
          'market-scanner': { w: 1000, h: 680 },
        };
        const d = defaults[app.id] || { w: 800, h: 600 };
        return (
          <AppWindow
            key={w.instanceId}
            id={w.instanceId}
            title={app.title}
            icon={<app.icon size={16} color={app.color} />}
            color={app.color}
            initialWidth={d.w}
            initialHeight={d.h}
            initialX={60 + idx * 30}
            initialY={40 + idx * 25}
            onClose={closeWindow}
            onFocus={focusWindow}
            zIndex={w.zIndex}
            isFocused={focusedApp === w.instanceId}
          >
            {renderApp(app.id)}
          </AppWindow>
        );
      })}

      {/* Empty desktop */}
      {windows.length === 0 && <EmptyState />}

      {/* Scrolling ticker */}
      <ScrollingTicker />

      {/* Dock */}
      <Dock
        openApps={openApps}
        onOpenApp={openApp}
        onFocusApp={focusWindow}
        focusedApp={focusedApp ? windows.find(w => w.instanceId === focusedApp)?.appId ?? null : null}
      />
    </div>
  );
}

function renderApp(appId: string) {
  switch (appId) {
    case 'earnings-calendar':
      return <EarningsCalendarPage />;
    case 'research-suite':
      return <ResearchSuitePage />;
    case 'finance-team':
      return <AiFinanceTeamPage />;
    case 'dashboard':
      return <Dashboard className="h-full" />;
    case 'quant':
      return <QuantPage />;
    case 'optimization':
      return <OptimizationPage />;
    case 'backtest':
      return <BacktestPage />;
    case 'finllm':
      return <FinLLMPage />;
    case 'european-stocks':
      return <EuropeanStocksPage />;
    case 'defi-intelligence':
      return <DeFiIntelligencePage />;
    case 'thirdfi':
      return <ThirdFiPage />;
    case 'insider-trades':
      return <InsiderTradesPage />;
    case 'event-study':
      return <EventStudyPage />;
    case 'finllm-sentiment':
      return <FinLLMSentimentPage />;
    case 'ml-trainer':
      return <MLTrainerPage />;
    case 'signal-lab':
      return <SignalLabPage />;
    case 'feature-studio':
      return <FeatureStudioPage />;
    case 'risk-manager':
      return <RiskManagerPage />;
    case 'execution-simulator':
      return <ExecutionSimulatorPage />;
    case 'options-lab':
      return <OptionsLabPage />;
    case 'market-scanner':
      return <MarketScannerPage />;
    default:
      return <div className="p-8 text-muted-foreground">App not found</div>;
  }
}
