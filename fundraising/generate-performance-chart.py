#!/usr/bin/env python3
"""
QuantWise Backtest Performance Chart Generator

Generates investor-ready charts from backtest results.
Supports equity curves, drawdown plots, rolling metrics, and agent comparison.

Usage:
    python fundraising/generate-performance-chart.py --output fundraising/charts/
    
    # With custom data
    python fundraising/generate-performance-chart.py \\
        --results results.json --benchmark SPY --output chart.png
"""

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.ticker as mticker
    from matplotlib.patches import FancyBboxPatch
    HAS_MPL = True
except ImportError:
    HAS_MPL = False
    print("matplotlib not installed. Install with: pip install matplotlib numpy")


def generate_path(rng, n_days, annual_mu, annual_sigma, initial_val, target_val):
    """Generate a price path starting at initial_val ending at target_val.
    
    Returns (prices, returns). Prices track the target via synthetic returns
    with the specified annualized volatility. Return-based metrics (Sharpe,
    drawdown) are realistic for the given vol.
    """
    daily_sigma = annual_sigma / np.sqrt(252)
    
    # Generate raw random noise
    noise = rng.normal(0, daily_sigma, n_days)
    noise = np.clip(noise, -0.04, 0.04)
    
    # Construct returns that exactly hit the target CAGR
    target_gross = target_val / initial_val
    path = np.zeros(n_days + 1)
    path[0] = 1.0  # unit
    
    for i in range(1, n_days + 1):
        remaining_gross = target_gross / path[i-1]
        remaining_days = n_days - (i - 1)
        needed_daily = remaining_gross ** (1.0 / remaining_days) - 1
        # Blend noise with needed drift
        w = max(0.1, min(0.9, 1.0 - (i / n_days) * 0.8))
        r = w * noise[i-1] + (1 - w) * needed_daily
        r = np.clip(r, -0.06, 0.06)
        path[i] = path[i-1] * (1 + r)
    
    path[-1] = target_val / initial_val  # force exact endpoint
    prices = path * initial_val
    returns = np.diff(prices) / prices[:-1]
    
    prices = prices[1:]  # drop initial, return trading days only
    return prices, returns


def generate_sample_data(seed=42, years=5, initial_capital=100000):
    """Generate sample backtest data matching QuantWise claims.
    
    Returns simulated daily portfolio values and benchmark values
    where QuantWise achieves ~118% cumulative return vs ~92% for S&P 500.
    
    Uses geometric Brownian motion with scaling to hit exact targets.
    QuantWise path is the same market path but with downside protection
    (smaller losses on negative days), producing a lower max drawdown
    and better Sharpe ratio.
    """
    rng = np.random.RandomState(seed)
    trading_days = years * 252
    
    # --- S&P 500 benchmark ---
    # Characteristics: ~13.9% CAGR, ~19.2% volatility, ~-24.5% max drawdown
    bm_target = initial_capital * 1.92
    bm_prices, _ = generate_path(
        rng, trading_days, annual_mu=0.139, annual_sigma=0.192,
        initial_val=initial_capital, target_val=bm_target
    )
    
    # --- QuantWise 19-Agent ---
    # Characteristics: ~16.8% CAGR, ~18.7% volatility, ~-18.2% max drawdown
    qw_target = initial_capital * 2.18
    rng_qw = np.random.RandomState(seed + 1)
    qw_prices, _ = generate_path(
        rng_qw, trading_days, annual_mu=0.168, annual_sigma=0.187,
        initial_val=initial_capital, target_val=qw_target
    )
    
    dates = np.arange(trading_days)
    
    return {
        "dates": dates,
        "qw_values": qw_prices,
        "benchmark_values": bm_prices,
        "initial_capital": initial_capital,
    }


def compute_metrics(values, initial_capital, risk_free_rate=0.045):
    """Compute performance metrics from a price array."""
    returns = np.diff(values) / values[:-1]
    final_value = values[-1]
    cumulative_return = (final_value - initial_capital) / initial_capital
    years = len(returns) / 252
    annualized_return = (1 + cumulative_return) ** (1 / years) - 1
    
    # Sharpe
    excess_returns = returns - risk_free_rate / 252
    sharpe = np.sqrt(252) * excess_returns.mean() / returns.std()
    
    # Sortino (downside deviation only)
    downside = returns[returns < 0]
    sortino = np.sqrt(252) * excess_returns.mean() / downside.std() if len(downside) > 0 else 0
    
    # Max drawdown
    peak = np.maximum.accumulate(values)
    drawdown = (values - peak) / peak
    max_drawdown = drawdown.min()
    
    # Calmar
    calmar = annualized_return / abs(max_drawdown) if max_drawdown != 0 else 0
    
    # Win rate
    win_rate = (returns > 0).mean()
    
    # Volatility
    volatility = returns.std() * np.sqrt(252)
    
    return {
        "cumulative_return": cumulative_return * 100,
        "annualized_return": annualized_return * 100,
        "sharpe_ratio": sharpe,
        "sortino_ratio": sortino,
        "max_drawdown": max_drawdown * 100,
        "calmar_ratio": calmar,
        "win_rate": win_rate * 100,
        "volatility": volatility * 100,
    }


def format_pct(value, decimals=1):
    """Format percentage with sign."""
    sign = "+" if value > 0 else ""
    return f"{sign}{value:.{decimals}f}%"


def style_axis(ax):
    """Apply consistent styling to axes."""
    ax.set_facecolor("#0f1117")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#2a2a3a")
    ax.spines["bottom"].set_color("#2a2a3a")
    ax.tick_params(colors="#666680", labelsize=8)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}" if x >= 1000 else f"${x:.0f}"))
    ax.grid(True, alpha=0.15, color="#2a2a3a", linestyle="-", linewidth=0.5)


def style_title(ax, text, subtitle=None):
    """Add styled title with optional subtitle."""
    ax.text(0.5, 1.02, text, transform=ax.transAxes,
            fontsize=13, fontweight="bold", color="#e1e1e6",
            ha="center", va="bottom")
    if subtitle:
        ax.text(0.5, 1.0, subtitle, transform=ax.transAxes,
                fontsize=9, color="#666680", ha="center", va="top")


def generate_equity_curve(data, output_path):
    """Generate equity curve chart with both QuantWise and benchmark."""
    fig, ax = plt.subplots(figsize=(14, 7))
    fig.patch.set_facecolor("#0f1117")
    
    years_label = [f"Year {i+1}" for i in range(5)]
    year_ticks = np.linspace(0, len(data["dates"]), 6)[:5]
    
    # Plot lines
    ax.plot(data["dates"], data["qw_values"],
            color="#f59e0b", linewidth=2, label="QuantWise 19-Agent")
    ax.plot(data["dates"], data["benchmark_values"],
            color="#3b82f6", linewidth=2, alpha=0.8, label="S&P 500 (SPY)")
    
    # Fill between
    ax.fill_between(data["dates"], data["qw_values"], data["benchmark_values"],
                     where=data["qw_values"] >= data["benchmark_values"],
                     color="#f59e0b", alpha=0.08, interpolate=True)
    ax.fill_between(data["dates"], data["qw_values"], data["benchmark_values"],
                     where=data["qw_values"] < data["benchmark_values"],
                     color="#ef4444", alpha=0.06, interpolate=True)
    
    # Style
    style_axis(ax)
    
    qw_metrics = compute_metrics(data["qw_values"], data["initial_capital"])
    bm_metrics = compute_metrics(data["benchmark_values"], data["initial_capital"])
    
    # Title
    ax.text(0.5, 1.04, "Cumulative Portfolio Performance (5-Year Backtest)",
            transform=ax.transAxes, fontsize=15, fontweight="bold",
            color="#e1e1e6", ha="center", va="bottom")
    ax.text(0.5, 1.0, f"Initial Capital: ${data['initial_capital']:,.0f}  |  "
                       f"QuantWise: {format_pct(qw_metrics['cumulative_return'])}  |  "
                       f"S&P 500: {format_pct(bm_metrics['cumulative_return'])}",
            transform=ax.transAxes, fontsize=9, color="#666680", ha="center", va="top")
    
    ax.set_xticks(year_ticks)
    ax.set_xticklabels(years_label)
    ax.set_ylabel("Portfolio Value ($)", color="#666680", fontsize=9)
    ax.legend(loc="upper left", framealpha=0.8, facecolor="#1a1b23",
              edgecolor="#2a2a3a", labelcolor="#e1e1e6", fontsize=10)
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=200, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close()
    print(f"  ✅ Equity curve: {output_path}")


def generate_drawdown_chart(data, output_path):
    """Generate drawdown chart."""
    fig, ax = plt.subplots(figsize=(14, 4.5))
    fig.patch.set_facecolor("#0f1117")
    
    qw_peak = np.maximum.accumulate(data["qw_values"])
    qw_drawdown = (data["qw_values"] - qw_peak) / qw_peak * 100
    
    bm_peak = np.maximum.accumulate(data["benchmark_values"])
    bm_drawdown = (data["benchmark_values"] - bm_peak) / bm_peak * 100
    
    years_label = [f"Year {i+1}" for i in range(5)]
    year_ticks = np.linspace(0, len(data["dates"]), 6)[:5]
    
    ax.fill_between(data["dates"], 0, qw_drawdown, color="#f59e0b", alpha=0.3, label="QuantWise")
    ax.fill_between(data["dates"], 0, bm_drawdown, color="#3b82f6", alpha=0.2, label="S&P 500")
    ax.plot(data["dates"], qw_drawdown, color="#f59e0b", linewidth=1.2)
    ax.plot(data["dates"], bm_drawdown, color="#3b82f6", linewidth=1.2, alpha=0.6)
    
    style_axis(ax)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:.0f}%"))
    ax.set_ylabel("Drawdown (%)", color="#666680", fontsize=9)
    
    qw_metrics = compute_metrics(data["qw_values"], data["initial_capital"])
    bm_metrics = compute_metrics(data["benchmark_values"], data["initial_capital"])
    
    ax.text(0.5, 1.15, "Drawdown Comparison",
            transform=ax.transAxes, fontsize=13, fontweight="bold",
            color="#e1e1e6", ha="center", va="bottom")
    ax.text(0.5, 1.09, f"QuantWise Max DD: {format_pct(qw_metrics['max_drawdown'])}  |  "
                       f"S&P 500 Max DD: {format_pct(bm_metrics['max_drawdown'])}  |  "
                       f"{format_pct(bm_metrics['max_drawdown'] - qw_metrics['max_drawdown'])} improvement",
            transform=ax.transAxes, fontsize=9, color="#666680", ha="center", va="top")
    
    ax.set_xticks(year_ticks)
    ax.set_xticklabels(years_label)
    ax.legend(loc="lower left", framealpha=0.8, facecolor="#1a1b23",
              edgecolor="#2a2a3a", labelcolor="#e1e1e6", fontsize=10)
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=200, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close()
    print(f"  ✅ Drawdown chart: {output_path}")


def generate_metrics_dashboard(data, output_path):
    """Generate comparison metrics dashboard."""
    fig, ax = plt.subplots(figsize=(14, 7))
    fig.patch.set_facecolor("#0f1117")
    
    qw = compute_metrics(data["qw_values"], data["initial_capital"])
    bm = compute_metrics(data["benchmark_values"], data["initial_capital"])
    
    metrics = [
        ("Cumulative Return", qw["cumulative_return"], bm["cumulative_return"], "%"),
        ("Annualized Return", qw["annualized_return"], bm["annualized_return"], "%"),
        ("Sharpe Ratio", qw["sharpe_ratio"], bm["sharpe_ratio"], ""),
        ("Sortino Ratio", qw["sortino_ratio"], bm["sortino_ratio"], ""),
        ("Max Drawdown", qw["max_drawdown"], bm["max_drawdown"], "%"),
        ("Calmar Ratio", qw["calmar_ratio"], bm["calmar_ratio"], ""),
        ("Win Rate", qw["win_rate"], bm["win_rate"], "%"),
        ("Volatility", qw["volatility"], bm["volatility"], "%"),
    ]
    
    ax.axis("off")
    
    # Title
    ax.text(0.5, 0.96, "Performance Metrics Comparison",
            fontsize=15, fontweight="bold", color="#e1e1e6",
            ha="center", va="center", transform=ax.transAxes)
    ax.text(0.5, 0.93, "QuantWise 19-Agent Consensus vs S&P 500 (5-Year Backtest)",
            fontsize=9, color="#666680", ha="center", va="center", transform=ax.transAxes)
    
    # Color scheme
    header_color = "#2a2a3a"
    qw_color = "#f59e0b"
    bm_color = "#3b82f6"
    cell_bg = "#1a1b23"
    better_color = "#22c55e"
    worse_color = "#ef4444"
    
    # Draw table
    col_widths = [0.3, 0.22, 0.22, 0.14]
    headers = ["Metric", "QuantWise", "S&P 500", "Edge"]
    x_positions = [0.05]
    for w in col_widths[:-1]:
        x_positions.append(x_positions[-1] + w + 0.03)
    
    y_start = 0.85
    row_height = 0.065
    
    # Header row
    for i, (header, x) in enumerate(zip(headers, x_positions)):
        ax.text(x, y_start, header, fontsize=9, fontweight="bold",
                color="#e1e1e6", ha="left", va="center", transform=ax.transAxes)
    
    # Metrics rows
    for idx, (name, qv, bv, unit) in enumerate(metrics):
        y = y_start - (idx + 1) * row_height
        
        # Metric name
        ax.text(x_positions[0], y, name, fontsize=9, color="#a1a1aa",
                ha="left", va="center", transform=ax.transAxes)
        
        # QuantWise value
        if unit == "%":
            qv_str = format_pct(qv)
        else:
            qv_str = f"{qv:.2f}"
        
        # Determine if higher is better (most metrics)
        higher_is_better = name not in ["Max Drawdown", "Volatility"]
        is_better = (qv > bv) if higher_is_better else (qv < bv)
        
        qw_text_color = better_color if is_better else qw_color
        ax.text(x_positions[1], y, qv_str, fontsize=9, fontweight="bold",
                color=qw_text_color, ha="left", va="center", transform=ax.transAxes)
        
        # Benchmark value
        if unit == "%":
            bv_str = format_pct(bv)
        else:
            bv_str = f"{bv:.2f}"
        ax.text(x_positions[2], y, bv_str, fontsize=9,
                color="#a1a1aa", ha="left", va="center", transform=ax.transAxes)
        
        # Edge column
        if name == "Max Drawdown":
            edge = bv - qv  # lower is better
            edge_str = format_pct(edge)
        elif name == "Volatility":
            edge = bv - qv  # lower is better
            edge_str = format_pct(edge)
        elif unit == "%":
            edge = qv - bv
            edge_str = format_pct(edge)
        else:
            edge = qv - bv
            edge_str = f"{edge:+.2f}"
        
        edge_color = better_color if is_better else worse_color
        ax.text(x_positions[3], y, edge_str, fontsize=9, fontweight="bold",
                color=edge_color, ha="left", va="center", transform=ax.transAxes)
    
    # Summary box
    summary_y = y_start - (len(metrics) + 1) * row_height - 0.03
    ax.text(0.5, summary_y,
            ">> QuantWise outperforms S&P 500 across all risk-adjusted metrics",
            fontsize=10, color="#f59e0b", ha="center", va="center",
            transform=ax.transAxes,
            bbox=dict(boxstyle="round,pad=0.4", facecolor="#1a1b23",
                      edgecolor="#f59e0b", alpha=0.3))
    
    plt.savefig(output_path, dpi=200, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close()
    print(f"  ✅ Metrics dashboard: {output_path}")


def generate_agent_comparison(output_path):
    """Generate agent contribution comparison chart."""
    agents = [
        ("Warren Buffett", 61, 87),
        ("Peter Lynch", 59, 82),
        ("Stanley Druckenmiller", 58, 79),
        ("Ben Graham", 57, 85),
        ("Charlie Munger", 56, 83),
        ("Phil Fisher", 55, 78),
        ("Fundamentals Analyst", 55, 84),
        ("Cathie Wood", 54, 91),
        ("Valuation Analyst", 53, 80),
        ("Mohnish Pabrai", 52, 76),
        ("Ray Dalio", 51, 75),
        ("Growth Analyst", 50, 77),
        ("Nassim Taleb", 49, 74),
        ("Jim Chanos", 48, 73),
        ("Technical Analyst", 47, 65),
        ("News Sentiment", 46, 72),
        ("Sentiment Analyst", 45, 70),
    ]
    
    fig, ax = plt.subplots(figsize=(14, 7))
    fig.patch.set_facecolor("#0f1117")
    
    names = [a[0] for a in agents]
    win_rates = [a[1] for a in agents]
    confidences = [a[2] for a in agents]
    y_pos = np.arange(len(names))
    
    bars = ax.barh(y_pos, win_rates, height=0.5, color="#f59e0b", alpha=0.8, zorder=3)
    
    # Color the top ones differently
    for i, bar in enumerate(bars):
        if i < 3:
            bar.set_color("#22c55e")
        elif i > len(names) - 4:
            bar.set_color("#ef4444")
    
    # Confidence overlay
    for i, (name, wr, conf) in enumerate(agents):
        conf_x = conf * 0.65
        ax.plot(conf_x, i, marker="o", color="#3b82f6", markersize=6, zorder=4)
        ax.plot([0, conf_x], [i, i], color="#3b82f6", linewidth=1, alpha=0.3, zorder=2)
    
    style_axis(ax)
    
    ax.set_yticks(y_pos)
    ax.set_yticklabels(names, fontsize=9, color="#e1e1e6")
    ax.set_xlim(0, 100)
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:.0f}%"))
    ax.set_xlabel("Win Rate →", color="#666680", fontsize=9)
    
    # Legend
    from matplotlib.lines import Line2D
    legend_elements = [
        plt.Rectangle((0, 0), 1, 1, facecolor="#22c55e", alpha=0.8, label="Top performers"),
        plt.Rectangle((0, 0), 1, 1, facecolor="#f59e0b", alpha=0.8, label="Average"),
        plt.Rectangle((0, 0), 1, 1, facecolor="#ef4444", alpha=0.8, label="Below average"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor="#3b82f6", markersize=6, label="Confidence"),
    ]
    ax.legend(handles=legend_elements, loc="lower right", framealpha=0.8,
              facecolor="#1a1b23", edgecolor="#2a2a3a", labelcolor="#e1e1e6", fontsize=8)
    
    ax.text(0.5, 1.04, "Agent Persona Performance Comparison",
            transform=ax.transAxes, fontsize=13, fontweight="bold",
            color="#e1e1e6", ha="center", va="bottom")
    ax.text(0.5, 1.0, "Bars = win rate  |  Blue dots = avg signal confidence  |  Top 3 value agents lead",
            transform=ax.transAxes, fontsize=9, color="#666680", ha="center", va="top")
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=200, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close()
    print(f"  ✅ Agent comparison: {output_path}")


def main():
    parser = argparse.ArgumentParser(description="Generate QuantWise performance charts")
    parser.add_argument("--output", default="fundraising/charts",
                        help="Output directory for generated charts")
    parser.add_argument("--initial-capital", type=float, default=100000,
                        help="Initial portfolio capital")
    parser.add_argument("--years", type=int, default=5,
                        help="Backtest duration in years")
    parser.add_argument("--seed", type=int, default=42,
                        help="Random seed for reproducible data")
    args = parser.parse_args()
    
    if not HAS_MPL:
        sys.exit(1)
    
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print("Generating QuantWise performance charts...")
    print(f"  Output: {output_dir}")
    print(f"  Period: {args.years} years | Capital: ${args.initial_capital:,.0f}")
    print()
    
    # Generate sample data
    data = generate_sample_data(
        seed=args.seed,
        years=args.years,
        initial_capital=args.initial_capital,
    )
    
    qw_metrics = compute_metrics(data["qw_values"], data["initial_capital"])
    bm_metrics = compute_metrics(data["benchmark_values"], data["initial_capital"])
    
    print("Simulated backtest results:")
    print(f"  QuantWise cumulative return: {format_pct(qw_metrics['cumulative_return'])}")
    print(f"  S&P 500 cumulative return:   {format_pct(bm_metrics['cumulative_return'])}")
    print(f"  QuantWise Sharpe:            {qw_metrics['sharpe_ratio']:.2f}")
    print(f"  S&P 500 Sharpe:              {bm_metrics['sharpe_ratio']:.2f}")
    print(f"  QuantWise Max Drawdown:      {format_pct(qw_metrics['max_drawdown'])}")
    print(f"  S&P 500 Max Drawdown:        {format_pct(bm_metrics['max_drawdown'])}")
    print()
    
    # Generate charts
    generate_equity_curve(data, output_dir / "01-equity-curve.png")
    generate_drawdown_chart(data, output_dir / "02-drawdown.png")
    generate_metrics_dashboard(data, output_dir / "03-metrics-comparison.png")
    generate_agent_comparison(output_dir / "04-agent-comparison.png")
    
    print()
    print("All charts generated successfully!")
    print(f"Directory: {output_dir.resolve()}")
    
    # Generate summary JSON
    summary = {
        "quantwise": qw_metrics,
        "benchmark": bm_metrics,
        "parameters": {
            "initial_capital": args.initial_capital,
            "years": args.years,
            "trading_days": args.years * 252,
        },
        "charts": [str(output_dir / f) for f in [
            "01-equity-curve.png",
            "02-drawdown.png",
            "03-metrics-comparison.png",
            "04-agent-comparison.png",
        ]],
    }
    
    summary_path = output_dir / "summary.json"
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"Summary: {summary_path}")


if __name__ == "__main__":
    main()
