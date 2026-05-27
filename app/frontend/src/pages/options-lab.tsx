import { Activity, TrendingUp, BarChart3, DollarSign, Calculator } from 'lucide-react';
import { useCallback, useState } from 'react';

interface OptionResult {
  price: number; delta: number; gamma: number; vega: number; theta: number; rho: number;
  intrinsic_value: number; time_value: number; d1: number; d2: number;
}

interface StrategyResult {
  name: string; description: string; premium: number; break_even?: number;
  max_profit: string | number; max_loss: string | number;
  break_even_upper?: number; break_even_lower?: number;
  delta?: number; theta?: number;
}

export default function OptionsLabPage() {
  const [spot, setSpot] = useState('100');
  const [strike, setStrike] = useState('105');
  const [time, setTime] = useState('1.0');
  const [rate, setRate] = useState('5');
  const [vol, setVol] = useState('20');
  const [optionType, setOptionType] = useState('call');
  const [result, setResult] = useState<OptionResult | null>(null);
  const [strategies, setStrategies] = useState<Record<string, StrategyResult> | null>(null);
  const [loading, setLoading] = useState(false);

  const calculate = useCallback(async () => {
    setLoading(true);
    const params = { spot: parseFloat(spot), strike: parseFloat(strike), time: parseFloat(time), rate: parseFloat(rate) / 100, vol: parseFloat(vol) / 100, option_type: optionType };
    try {
      const [priceRes, stratRes] = await Promise.all([
        fetch('/api/options/price', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(params) }),
        fetch('/api/options/strategies', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ spot: params.spot, time: params.time, rate: params.rate, vol: params.vol }) }),
      ]);
      setResult((await priceRes.json()));
      setStrategies((await stratRes.json()).strategies);
    } catch { /* ignore */ }
    setLoading(false);
  }, [spot, strike, time, rate, vol, optionType]);

  return (
    <div className="h-full overflow-auto" style={{ background: 'hsl(var(--background))' }}>
      <div className="max-w-6xl mx-auto p-6 space-y-6">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-yellow-500/20 via-orange-500/20 to-red-500/20 border border-yellow-500/20">
            <Activity size={24} className="text-yellow-400" />
          </div>
          <div><h1 className="text-xl font-bold text-foreground">Options Lab</h1><p className="text-sm text-muted-foreground">Black-Scholes pricing, Greeks, and strategy analysis</p></div>
        </div>

        <div className="grid grid-cols-3 sm:grid-cols-6 gap-2">
          {[
            { key: 'spot', label: 'Spot Price', value: spot, set: setSpot },
            { key: 'strike', label: 'Strike', value: strike, set: setStrike },
            { key: 'time', label: 'Time (yr)', value: time, set: setTime },
            { key: 'rate', label: 'Rate (%)', value: rate, set: setRate },
            { key: 'vol', label: 'Vol (%)', value: vol, set: setVol },
          ].map(f => (
            <div key={f.key}>
              <label className="text-[10px] text-muted-foreground/60 font-semibold">{f.label}</label>
              <input value={f.value} onChange={e => f.set(e.target.value)}
                className="w-full mt-1 px-3 py-2 rounded-lg text-xs border bg-card text-foreground font-mono" style={{ borderColor: 'hsl(var(--border))' }} />
            </div>
          ))}
          <div>
            <label className="text-[10px] text-muted-foreground/60 font-semibold">Type</label>
            <select value={optionType} onChange={e => setOptionType(e.target.value)}
              className="w-full mt-1 px-3 py-2 rounded-lg text-xs border bg-card text-foreground font-mono" style={{ borderColor: 'hsl(var(--border))' }}>
              <option value="call">Call</option><option value="put">Put</option>
            </select>
          </div>
        </div>

        <button onClick={calculate} disabled={loading}
          className="px-6 py-2 rounded-lg text-sm font-semibold text-white transition-all disabled:opacity-40"
          style={{ background: loading ? '#6b7280' : 'linear-gradient(135deg, #f59e0b, #f97316)' }}>
          {loading ? <span className="flex items-center gap-2"><span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" /> Calculating...</span>
            : <span className="flex items-center gap-2"><Calculator size={16} /> Price Option</span>}
        </button>

        {result && (
          <>
            <div className="grid grid-cols-4 gap-3">
              {[
                { label: 'Price', value: `$${result.price.toFixed(2)}`, color: '#34d399', icon: DollarSign },
                { label: 'Delta', value: result.delta.toFixed(4), color: '#06b6d4', icon: TrendingUp },
                { label: 'Gamma', value: result.gamma.toFixed(4), color: '#8b5cf6', icon: BarChart3 },
                { label: 'Vega', value: result.vega.toFixed(4), color: '#f59e0b', icon: Activity },
              ].map(s => {
                const Icon = s.icon;
                return <div key={s.label} className="p-4 rounded-xl border" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
                  <div className="flex items-center gap-2 mb-2"><Icon size={14} style={{ color: s.color }} /><span className="text-[11px] text-muted-foreground/60">{s.label}</span></div>
                  <span className="text-xl font-bold font-mono" style={{ color: s.color }}>{s.value}</span>
                </div>;
              })}
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div className="p-4 rounded-xl border" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
                <h3 className="text-xs font-semibold text-muted-foreground/60 mb-3">Option Greeks</h3>
                {[
                  { label: 'Delta', value: result.delta, desc: 'Price sensitivity to underlying' },
                  { label: 'Gamma', value: result.gamma, desc: 'Delta sensitivity to underlying' },
                  { label: 'Theta', value: result.theta, desc: 'Time decay' },
                  { label: 'Vega', value: result.vega, desc: 'Sensitivity to volatility' },
                  { label: 'Rho', value: result.rho, desc: 'Sensitivity to interest rate' },
                ].map(g => (
                  <div key={g.label} className="flex items-center justify-between py-1.5 border-b border-border/30 last:border-0">
                    <div><span className="text-xs text-muted-foreground/70">{g.label}</span><span className="text-[10px] text-muted-foreground/40 ml-2">{g.desc}</span></div>
                    <span className="text-xs font-mono font-semibold text-foreground/80">{g.value.toFixed(4)}</span>
                  </div>
                ))}
              </div>

              <div className="p-4 rounded-xl border" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
                <h3 className="text-xs font-semibold text-muted-foreground/60 mb-3">Value Breakdown</h3>
                {[
                  { label: 'Intrinsic Value', value: result.intrinsic_value },
                  { label: 'Time Value', value: result.time_value },
                  { label: 'Total Premium', value: result.price },
                  { label: 'd1', value: result.d1 },
                  { label: 'd2', value: result.d2 },
                ].map(g => (
                  <div key={g.label} className="flex items-center justify-between py-1.5 border-b border-border/30 last:border-0">
                    <span className="text-xs text-muted-foreground/70">{g.label}</span>
                    <span className="text-xs font-mono font-semibold text-foreground/80">{g.value.toFixed(4)}</span>
                  </div>
                ))}
              </div>
            </div>
          </>
        )}

        {result && (
          <div className="rounded-xl border overflow-hidden" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
            <div className="p-3 border-b text-xs font-semibold text-muted-foreground/60" style={{ borderColor: 'hsl(var(--border))' }}>Option Strategies</div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 p-3">
              {strategies && Object.entries(strategies).map(([key, s]) => (
                <div key={key} className="p-3 rounded-lg border" style={{ background: 'hsl(var(--muted))', borderColor: 'hsl(var(--border))' }}>
                  <div className="flex items-start justify-between mb-2">
                    <div><div className="text-xs font-semibold text-foreground/80">{s.name}</div><div className="text-[10px] text-muted-foreground/60 mt-0.5">{s.description}</div></div>
                    <span className="text-xs font-mono font-bold text-emerald-400">${s.premium?.toFixed(2)}</span>
                  </div>
                  <div className="flex gap-3 text-[10px] text-muted-foreground/70">
                    <span>Break-even: {s.break_even != null ? `$${s.break_even}` : s.break_even_upper != null ? `$${s.break_even_lower}–$${s.break_even_upper}` : '-'}</span>
                    <span>Max Loss: {typeof s.max_loss === 'number' ? `$${s.max_loss.toFixed(2)}` : s.max_loss}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {!result && !loading && (
          <div className="rounded-xl border p-8 text-center" style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
            <Activity size={32} className="mx-auto text-muted-foreground/20 mb-3" />
            <p className="text-sm text-muted-foreground/60">Enter parameters and click Price Option</p>
          </div>
        )}
      </div>
    </div>
  );
}
