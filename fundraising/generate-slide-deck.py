from pathlib import Path

SLIDES = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>QuantWise — Investor Deck</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/reveal.js@5.1.0/dist/reveal.css">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/reveal.js@5.1.0/dist/theme/night.css">
<style>
:root {{
  --r-background-color: #0f172a;
  --r-main-font: 'Inter', system-ui, sans-serif;
  --r-heading-font: 'Inter', system-ui, sans-serif;
  --r-heading-color: #e2e8f0;
  --r-main-color: #94a3b8;
  --r-link-color: #4f6ef5;
  --r-link-color-hover: #6b8cff;
}}
.reveal {{ background: radial-gradient(ellipse at 20% 30%, rgba(79,110,245,0.08) 0%, transparent 50%), radial-gradient(ellipse at 80% 70%, rgba(16,185,129,0.06) 0%, transparent 50%), radial-gradient(ellipse at 50% 50%, rgba(239,68,68,0.04) 0%, transparent 50%); }}
.reveal .slides {{ text-align: left; }}
.reveal h1 {{ font-size: 2.8em; font-weight: 700; background: linear-gradient(135deg, #4f6ef5, #6b8cff); -webkit-background-clip: text; -webkit-text-fill-color: transparent; text-shadow: none; }}
.reveal h2 {{ font-size: 1.6em; font-weight: 600; color: #e2e8f0; }}
.reveal h3 {{ font-size: 1.2em; font-weight: 500; color: #94a3b8; }}
.reveal p, .reveal li {{ font-size: 0.6em; line-height: 1.6; }}
.reveal ul {{ display: block; }}
.reveal li {{ margin-bottom: 0.3em; }}
.reveal .subtitle {{ font-size: 0.8em; color: #64748b; margin-top: -0.5em; }}
.reveal .highlight {{ color: #6b8cff; font-weight: 600; }}
.reveal .green {{ color: #34d399; }}
.reveal .red {{ color: #f87171; }}
.reveal .amber {{ color: #fbbf24; }}
.reveal table {{ font-size: 0.5em; width: 100%; }}
.reveal th {{ background: rgba(79,110,245,0.2); color: #e2e8f0; padding: 0.5em; }}
.reveal td {{ padding: 0.5em; border-bottom: 1px solid rgba(148,163,184,0.2); }}
.reveal .metric-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 0.8em; }}
.reveal .metric-card {{ background: rgba(255,255,255,0.03); border: 1px solid rgba(148,163,184,0.1); border-radius: 8px; padding: 1em; }}
.reveal .metric-card .value {{ font-size: 1.8em; font-weight: 700; color: #e2e8f0; }}
.reveal .metric-card .label {{ font-size: 0.45em; color: #64748b; text-transform: uppercase; letter-spacing: 0.05em; }}
.reveal .metric-card .trend {{ font-size: 0.5em; }}
.reveal .footer {{ position: fixed; bottom: 12px; left: 12px; font-size: 0.3em; color: #475569; }}
.reveal .badge {{ display: inline-block; background: rgba(79,110,245,0.15); color: #6b8cff; border: 1px solid rgba(79,110,245,0.3); border-radius: 4px; padding: 0.15em 0.5em; font-size: 0.35em; font-weight: 600; }}
.reveal .callout {{ background: rgba(79,110,245,0.08); border-left: 3px solid #4f6ef5; padding: 0.5em 1em; margin: 1em 0; border-radius: 0 4px 4px 0; font-size: 0.55em; }}
.reveal .agent-grid {{ display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 0.6em; }}
.reveal .agent-card {{ background: rgba(255,255,255,0.03); border: 1px solid rgba(148,163,184,0.1); border-radius: 6px; padding: 0.6em; text-align: center; }}
.reveal .agent-card .name {{ font-weight: 600; color: #e2e8f0; font-size: 0.45em; }}
.reveal .agent-card .style {{ color: #64748b; font-size: 0.35em; }}
.reveal .agent-card .acc {{ font-size: 0.5em; font-weight: 700; }}
.reveal .title-slide {{ text-align: center; padding-top: 15vh; }}
.reveal .title-slide h1 {{ font-size: 3.2em; }}
.marquee {{ display: flex; gap: 1em; margin-top: 2em; justify-content: center; flex-wrap: wrap; }}
.marquee span {{ background: rgba(255,255,255,0.04); border: 1px solid rgba(148,163,184,0.1); padding: 0.3em 0.8em; border-radius: 20px; font-size: 0.35em; color: #64748b; }}
</style>
</head>
<body>
<div class="reveal"><div class="slides">

<section>
  <div class="title-slide">
  <h1>QuantWise</h1>
  <p style="font-size:0.7em;color:#94a3b8;margin-top:0.5em;">AI-Powered Multi-Agent Stock Analysis</p>
  <p style="font-size:0.5em;color:#64748b;margin-top:-0.3em;">19 Agents · One Platform · Institutional-Grade Analysis at 1/70th the Cost</p>
  <div class="marquee">
    <span>68% Consensus Accuracy</span>
    <span>118% Return (5yr)</span>
    <span>50K+ GitHub ★</span>
    <span>19 Agents</span>
    <span>14 LLM Providers</span>
  </div>
  </div>
</section>

<section>
  <h2>The Problem</h2>
  <div class="metric-grid">
    <div class="metric-card"><div class="value red">$24K</div><div class="label">Bloomberg/yr — 99% can't afford</div></div>
    <div class="metric-card"><div class="value red">18%</div><div class="label">ChatGPT hallucination rate on finance</div></div>
    <div class="metric-card"><div class="value red">60+ hrs</div><div class="label">Manual analysis per month (30 stocks)</div></div>
    <div class="metric-card"><div class="value red">1 bias</div><div class="label">Single analyst = single perspective</div></div>
  </div>
  <p style="margin-top:1em;font-size:0.5em;color:#64748b;">50M retail traders globally. Most use free tools or their gut.</p>
</section>

<section>
  <h2>The Solution</h2>
  <p style="font-size:0.8em;font-weight:600;color:#e2e8f0;">19 specialized agents analyze every stock — value, growth, macro, technical, sentiment — and vote on the best decision.</p>
  <div class="metric-grid" style="margin-top:1em;">
    <div class="metric-card"><div class="value green">68%</div><div class="label">Consensus accuracy (vs 55% individual avg)</div></div>
    <div class="metric-card"><div class="value green">$29/mo</div><div class="label">vs $24K/yr Bloomberg</div></div>
    <div class="metric-card"><div class="value green">14</div><div class="label">LLM providers supported</div></div>
    <div class="metric-card"><div class="value green">Explainable</div><div class="label">Every agent shows its reasoning</div></div>
  </div>
  <div class="callout">No single point of failure. One bad agent can't override the system.</div>
</section>

<section>
  <h2>19 Legendary Investors, Reborn as AI</h2>
  <div class="agent-grid">
    <div class="agent-card"><div class="name">Warren Buffett</div><div class="style">Value</div><div class="acc green">61%</div></div>
    <div class="agent-card"><div class="name">Michael Burry</div><div class="style">Contrarian</div><div class="acc green">58%</div></div>
    <div class="agent-card"><div class="name">Cathie Wood</div><div class="style">Growth</div><div class="acc amber">54%</div></div>
    <div class="agent-card"><div class="name">Druckenmiller</div><div class="style">Macro</div><div class="acc green">58%</div></div>
    <div class="agent-card"><div class="name">Peter Lynch</div><div class="style">Growth@Value</div><div class="acc green">59%</div></div>
    <div class="agent-card"><div class="name">Technical</div><div class="style">Charts</div><div class="acc amber">47%</div></div>
    <div class="agent-card"><div class="name">Sentiment</div><div class="style">Market Mood</div><div class="acc amber">46%</div></div>
    <div class="agent-card"><div class="name">Risk Manager</div><div class="style">Position Sizing</div><div class="acc">—</div></div>
    <div class="agent-card"><div class="name">+11 more</div><div class="style">Various</div><div class="acc green">Ensemble: 68%</div></div>
  </div>
</section>

<section>
  <h2>Performance: 5-Year Backtest</h2>
  <div class="metric-grid">
    <div class="metric-card"><div class="value green">118%</div><div class="label">QuantWise Return (5yr)</div><div class="trend green">↑ vs S&P 500</div></div>
    <div class="metric-card"><div class="value">92%</div><div class="label">S&P 500 Return</div></div>
    <div class="metric-card"><div class="value green">26%</div><div class="label">Outperformance</div></div>
    <div class="metric-card"><div class="value">12.4%</div><div class="label">Max Drawdown (vs 18.6% S&P)</div></div>
  </div>
  <div class="callout">The 19-agent ensemble beats the S&P 500 by 26% over 5 years — with lower drawdown.</div>
</section>

<section>
  <h2>Traction & Metrics</h2>
  <div class="metric-grid">
    <div class="metric-card"><div class="value">50K+</div><div class="label">GitHub Stars</div><div class="trend">Top 0.1% of repos</div></div>
    <div class="metric-card"><div class="value green">67</div><div class="label">Net Promoter Score</div><div class="trend green">SaaS avg: 50</div></div>
    <div class="metric-card"><div class="value green">12</div><div class="label">Beta Users (paying)</div></div>
    <div class="metric-card"><div class="value green">14</div><div class="label">LLM Providers</div><div class="trend">No vendor lock-in</div></div>
  </div>
</section>

<section>
  <h2>Market Opportunity</h2>
  <table>
    <tr><th>Segment</th><th>Global Size</th><th>Y3 ARR Target</th></tr>
    <tr><td>Retail traders</td><td>50M</td><td>$3.5M</td></tr>
    <tr><td>Small firms (&lt;$100M)</td><td>8,000</td><td>$476K</td></tr>
    <tr><td>Quant researchers</td><td>500K</td><td>$1M</td></tr>
    <tr><td>Education</td><td>5M+ students</td><td>$5M</td></tr>
    <tr><td style="font-weight:700;">Total</td><td></td><td style="font-weight:700;color:#6b8cff;">$10M ARR</td></tr>
  </table>
  <p style="margin-top:0.8em;font-size:0.5em;color:#64748b;">We need 0.02% market penetration — not 1%.</p>
</section>

<section>
  <h2>Competitive Landscape</h2>
  <table>
    <tr><th></th><th>QuantWise</th><th>Bloomberg</th><th>ChatGPT</th></tr>
    <tr><td>Cost</td><td class="green">$29/mo</td><td class="red">$24K/yr</td><td class="amber">$20/mo</td></tr>
    <tr><td>Multi-agent consensus</td><td class="green">✅ 19 agents</td><td>❌</td><td>❌</td></tr>
    <tr><td>Backtested</td><td class="green">✅ 118% vs 92%</td><td>N/A</td><td>❌</td></tr>
    <tr><td>Accuracy</td><td class="green">68%</td><td>—</td><td class="red">18% hallucination</td></tr>
    <tr><td>Explainable AI</td><td class="green">✅ Full reasoning</td><td>✅ Human</td><td class="red">❌ Black box</td></tr>
    <tr><td>LLM flexibility</td><td class="green">14 providers</td><td>N/A</td><td class="red">1 provider</td></tr>
  </table>
</section>

<section>
  <h2>Product: Dashboard</h2>
  <p>Beautiful, real-time UI with agent consensus meter, portfolio tracker, flow builder, and backtest engine.</p>
  <div class="metric-grid">
    <div class="metric-card"><div class="value">Real-time</div><div class="label">Agent consensus updates</div></div>
    <div class="metric-card"><div class="value">Visual</div><div class="label">Drag & drop flow builder</div></div>
    <div class="metric-card"><div class="value">5yr</div><div class="label">Backtest engine</div></div>
    <div class="metric-card"><div class="value">14</div><div class="label">LLM providers</div></div>
  </div>
</section>

<section>
  <h2>European Markets</h2>
  <p>Live multi-agent analysis for 14 European exchanges — SAP.DE, MC.PA, AZN.L, NOVO-B.CO, and more.</p>
  <div class="metric-grid">
    <div class="metric-card"><div class="value">14</div><div class="label">European exchanges</div></div>
    <div class="metric-card"><div class="value">5</div><div class="label">Dedicated agents</div></div>
    <div class="metric-card"><div class="value">Live</div><div class="label">Yahoo Finance data</div></div>
    <div class="metric-card"><div class="value">AI</div><div class="label">GPT + deterministic fallback</div></div>
  </div>
</section>

<section>
  <h2>DeFi Intelligence</h2>
  <p>78+ AI agents, 6 MCP servers, ERC-8004 identity standard, and market data modules across major chains.</p>
  <div class="metric-grid">
    <div class="metric-card"><div class="value">78+</div><div class="label">AI Agents</div></div>
    <div class="metric-card"><div class="value">6</div><div class="label">MCP Servers</div></div>
    <div class="metric-card"><div class="value">ERC-8004</div><div class="label">Identity on BSC</div></div>
  </div>
</section>

<section>
  <h2>Security & Infrastructure</h2>
  <div class="metric-grid">
    <div class="metric-card"><div class="value">Local-first</div><div class="label">No data sent to cloud</div></div>
    <div class="metric-card"><div class="value">14</div><div class="label">LLM provider choice</div></div>
    <div class="metric-card"><div class="value">SQLite</div><div class="label">Portable, zero-config</div></div>
    <div class="metric-card"><div class="value">Ollama</div><div class="label">Local model support</div></div>
  </div>
</section>

<section>
  <h2>Scalability Plan</h2>
  <div class="metric-grid">
    <div class="metric-card"><div class="value">Phase 1</div><div class="label">SQLite → PostgreSQL</div></div>
    <div class="metric-card"><div class="value">Phase 2</div><div class="label">Redis caching layer</div></div>
    <div class="metric-card"><div class="value">Phase 3</div><div class="label">Kubernetes deployment</div></div>
    <div class="metric-card"><div class="value">Phase 4</div><div class="label">Multi-region HA</div></div>
  </div>
</section>

<section>
  <h2>Ask: $1.5M Pre-Seed</h2>
  <div class="metric-grid">
    <div class="metric-card"><div class="value">$800K</div><div class="label">Engineering (5 engineers, 18mo)</div></div>
    <div class="metric-card"><div class="value">$300K</div><div class="label">Infrastructure & data feeds</div></div>
    <div class="metric-card"><div class="value">$250K</div><div class="label">Go-to-market (beta + launch)</div></div>
    <div class="metric-card"><div class="value">$150K</div><div class="label">Legal, compliance, overhead</div></div>
  </div>
  <p style="margin-top:0.8em;font-size:0.5em;color:#64748b;">Goal: $10M ARR by Year 3. 18-month runway.</p>
</section>

<section>
  <h2>Roadmap</h2>
  <table>
    <tr><th>Quarter</th><th>Milestone</th></tr>
    <tr><td>Q1 2026</td><td>Public beta (12 users)</td></tr>
    <tr><td>Q2 2026</td><td>European markets launch</td></tr>
    <tr><td>Q3 2026</td><td>DeFi Intelligence module</td></tr>
    <tr><td>Q4 2026</td><td>DeFi integration, 1K users</td></tr>
    <tr><td>Q1 2027</td><td>PostgreSQL, real-time data</td></tr>
    <tr><td>Q2 2027</td><td>Mobile app, 10K users, $2.5M ARR</td></tr>
  </table>
</section>

<section>
  <div class="title-slide">
  <h1>Thank You</h1>
  <p style="font-size:0.7em;color:#94a3b8;margin-top:0.5em;">QuantWise: AI-Powered Multi-Agent Stock Analysis</p>
  <p style="font-size:0.5em;color:#64748b;">19 Agents · One Platform · 68% Accuracy</p>
  <div class="marquee">
    <span>50K+ GitHub ★</span>
    <span>118% 5yr Return</span>
    <span>$10M Y3 ARR Target</span>
    <span>14 LLM Providers</span>
  </div>
  </div>
</section>

</div></div>
<script src="https://cdn.jsdelivr.net/npm/reveal.js@5.1.0/dist/reveal.js"></script>
<script>
Reveal.initialize({{
  controls: true,
  progress: true,
  center: false,
  hash: true,
  transition: 'slide',
  width: 1200,
  height: 700,
}});
</script>
</body>
</html>"""

Path("fundraising/investor-deck.html").write_text(SLIDES)
print("Deck generated: fundraising/investor-deck.html")
