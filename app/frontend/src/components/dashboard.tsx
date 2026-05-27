import { useFlowContext } from '@/contexts/flow-context';
import { useTabsContext } from '@/contexts/tabs-context';
import { cn } from '@/lib/utils';
import { getNodeTypeDefinition } from '@/data/node-mappings';
import { flowService } from '@/services/flow-service';
import { TabService } from '@/services/tab-service';
import { Flow } from '@/types/flow';
import {
  Activity,
  BarChart3,
  ChevronRight,
  Cpu,
  DollarSign,
  FileBarChart,
  FileText,
  GitBranch,
  Globe,
  Layers,
  LineChart,
  Plus,
  ScrollText,
  Settings,
  ShieldAlert,
  ShieldCheck,
  TrendingUp,
  Wallet,
  Zap,
} from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';

interface DashboardProps {
  className?: string;
}

const QUICK_ACTIONS = [
  {
    title: 'New Flow',
    description: 'Create a blank flow to build your trading strategy',
    icon: Plus,
    action: 'newFlow' as const,
    shortcut: '⌘S',
  },
  {
    title: 'Open Settings',
    description: 'Configure API keys, models, and appearance',
    icon: Settings,
    action: 'settings' as const,
    shortcut: '⌘,',
  },
  {
    title: 'Create from Template',
    description: 'Start with a pre-built template (Value Investors, Data Wizards, etc.)',
    icon: GitBranch,
    action: 'template' as const,
    shortcut: '',
  },
];

const AGENTS = [
  { name: 'Warren Buffett', style: 'Value', color: 'from-blue-600/30 to-blue-400/10' },
  { name: 'Bill Ackman', style: 'Activist', color: 'from-purple-600/30 to-purple-400/10' },
  { name: 'Cathie Wood', style: 'Growth', color: 'from-pink-600/30 to-pink-400/10' },
  { name: 'Charlie Munger', style: 'Mental Models', color: 'from-amber-600/30 to-amber-400/10' },
  { name: 'Michael Burry', style: 'Contrarian', color: 'from-red-600/30 to-red-400/10' },
  { name: 'David Tepper', style: 'Distressed', color: 'from-orange-600/30 to-orange-400/10' },
  { name: 'Jim Chanos', style: 'Short Seller', color: 'from-slate-600/30 to-slate-400/10' },
  { name: 'John Paulson', style: 'Merger Arb', color: 'from-teal-600/30 to-teal-400/10' },
  { name: 'Carl Icahn', style: 'Raider', color: 'from-rose-600/30 to-rose-400/10' },
  { name: 'Ken Griffin', style: 'Quant', color: 'from-cyan-600/30 to-cyan-400/10' },
  { name: 'Paul Tudor Jones', style: 'Macro', color: 'from-indigo-600/30 to-indigo-400/10' },
  { name: 'Peter Lynch', style: 'Growth at Value', color: 'from-emerald-600/30 to-emerald-400/10' },
  { name: 'Ray Dalio', style: 'Risk Parity', color: 'from-yellow-600/30 to-yellow-400/10' },
  { name: 'George Soros', style: 'Reflexivity', color: 'from-violet-600/30 to-violet-400/10' },
  { name: 'James Simons', style: 'Quant', color: 'from-lime-600/30 to-lime-400/10' },
  { name: 'RenTech', style: 'ML Models', color: 'from-green-600/30 to-green-400/10' },
  { name: 'Bill Gross', style: 'Fixed Income', color: 'from-sky-600/30 to-sky-400/10' },
  { name: 'Steve Cohen', style: 'Multi-Strategy', color: 'from-fuchsia-600/30 to-fuchsia-400/10' },
  { name: 'Stanley Druckenmiller', style: 'Macro', color: 'from-cyan-700/30 to-cyan-500/10' },
];

const SHORTCUTS = [
  { keys: '⌘B', label: 'Toggle left sidebar' },
  { keys: '⌘I', label: 'Toggle right sidebar' },
  { keys: '⌘J', label: 'Toggle bottom panel' },
  { keys: '⌘,', label: 'Open settings' },
  { keys: '⌘0', label: 'Fit view' },
  { keys: '⌘S', label: 'Save flow' },
  { keys: '⌘Z', label: 'Undo' },
  { keys: '⌘⇧Z', label: 'Redo' },
];

const FINANCE_ROLES = [
  { name: 'Revenue Operations', icon: DollarSign, desc: 'Revenue recognition, billing ops, deal support', color: 'from-emerald-500/20 to-emerald-400/10' },
  { name: 'Financial Control', icon: ShieldCheck, desc: 'Reconciliation, certification, compliance controls', color: 'from-blue-500/20 to-blue-400/10' },
  { name: 'FP&A', icon: LineChart, desc: 'Budgeting, forecasting, variance analysis', color: 'from-violet-500/20 to-violet-400/10' },
  { name: 'Reporting & Visualization', icon: FileBarChart, desc: 'Dashboards, slide decks, exec summaries', color: 'from-amber-500/20 to-amber-400/10' },
  { name: 'Treasury & Cash Management', icon: Wallet, desc: 'Cash flow, liquidity, bank reconciliation', color: 'from-cyan-500/20 to-cyan-400/10', isNew: true },
  { name: 'Tax & Compliance', icon: ScrollText, desc: 'Tax calculations, regulatory filings', color: 'from-rose-500/20 to-rose-400/10', isNew: true },
  { name: 'Investment Analysis', icon: TrendingUp, desc: 'Portfolio analysis, investment memo', color: 'from-indigo-500/20 to-indigo-400/10', isNew: true },
  { name: 'Risk Management', icon: ShieldAlert, desc: 'Risk metrics, exposure monitoring', color: 'from-orange-500/20 to-orange-400/10', isNew: true },
];

export function Dashboard({ className }: DashboardProps) {
  const { createNewFlow } = useFlowContext();
  const { openTab } = useTabsContext();
  const [recentFlows, setRecentFlows] = useState<Flow[]>([]);
  const [isLoadingFlows, setIsLoadingFlows] = useState(true);
  const [flowError, setFlowError] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;
    const fetchFlows = async () => {
      try {
        const flows = await flowService.getFlows();
        if (mounted) {
          const sorted = flows.sort(
            (a, b) => new Date(b.updated_at || b.created_at).getTime() - new Date(a.updated_at || a.created_at).getTime()
          );
          setRecentFlows(sorted.slice(0, 5));
          setFlowError(null);
        }
      } catch {
        if (mounted) {
          setFlowError('Could not connect to backend');
        }
      } finally {
        if (mounted) setIsLoadingFlows(false);
      }
    };
    fetchFlows();
    return () => { mounted = false; };
  }, []);

  const handleOpenFlow = useCallback((flow: Flow) => {
    const tabData = TabService.createFlowTab(flow);
    openTab(tabData);
  }, [openTab]);

  const handleQuickAction = useCallback((action: 'newFlow' | 'settings' | 'template') => {
    switch (action) {
      case 'newFlow':
        createNewFlow();
        break;
      case 'settings':
        openTab(TabService.createSettingsTab());
        break;
      case 'template':
        break;
    }
  }, [createNewFlow, openTab]);

  const handleAgentClick = useCallback(async (agentName: string) => {
    try {
      const nodeTypeDef = await getNodeTypeDefinition(agentName);
      if (!nodeTypeDef) return;
      const node = nodeTypeDef.createNode({ x: 250, y: 150 });
      const flow = await flowService.createFlow({
        name: `${agentName} Analysis`,
        description: `AI-powered analysis using the ${agentName} persona`,
        nodes: [node],
        edges: [],
      });
      openTab(TabService.createFlowTab(flow));
    } catch (error) {
      console.error('Failed to create flow for agent:', error);
    }
  }, [openTab]);

  const formatDate = (dateStr: string) => {
    try {
      const d = new Date(dateStr);
      const now = new Date();
      const diff = now.getTime() - d.getTime();
      const mins = Math.floor(diff / 60000);
      if (mins < 1) return 'Just now';
      if (mins < 60) return `${mins}m ago`;
      const hours = Math.floor(mins / 60);
      if (hours < 24) return `${hours}h ago`;
      const days = Math.floor(hours / 24);
      if (days < 7) return `${days}d ago`;
      return d.toLocaleDateString();
    } catch {
      return dateStr;
    }
  };

  return (
    <div className={cn("h-full overflow-auto", className)}>
      <div className="max-w-5xl mx-auto p-8 space-y-10">
        {/* Hero Section */}
        <div className="space-y-4">
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-gradient-to-br from-blue-500/20 via-indigo-500/20 to-purple-500/20 border border-blue-500/20">
              <TrendingUp size={28} className="text-blue-400" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-foreground">QuantWise</h1>
              <p className="text-sm text-muted-foreground">Build and run AI-powered trading strategies</p>
            </div>
          </div>

          {/* Quick Stats */}
          <div className="grid grid-cols-3 gap-4">
            <div className="p-4 rounded-lg border bg-gradient-to-br from-blue-500/10 via-indigo-500/10 to-purple-500/10 relative overflow-hidden group">
              <div className="absolute inset-0 bg-gradient-to-br from-blue-500/5 to-purple-500/5 opacity-0 group-hover:opacity-100 transition-opacity" />
              <div className="relative z-10">
                <div className="flex items-center justify-between mb-1">
                  <div className="flex items-center gap-2 text-sm text-muted-foreground">
                    <Activity size={14} />
                    <span>Agents</span>
                  </div>
                  <span className="text-[10px] font-mono text-blue-400 bg-blue-500/10 px-1.5 py-0.5 rounded">19 personas</span>
                </div>
                <div className="text-3xl font-bold bg-gradient-to-r from-blue-400 via-indigo-400 to-purple-400 bg-clip-text text-transparent">19</div>
                <div className="flex flex-wrap gap-1 mt-2 max-h-0 group-hover:max-h-40 overflow-hidden transition-all duration-300">
                  {AGENTS.slice(0, 9).map(a => (
                    <span key={a.name} className="text-[10px] px-1.5 py-0.5 rounded-full bg-gradient-to-r bg-card border text-muted-foreground/70 truncate max-w-28">
                      {a.name}
                    </span>
                  ))}
                  <span className="text-[10px] px-1.5 py-0.5 rounded-full bg-gradient-to-r bg-card border text-blue-400">+10 more</span>
                </div>
              </div>
            </div>
            <div className="p-4 rounded-lg border bg-card">
              <div className="flex items-center gap-2 text-sm text-muted-foreground mb-1">
                <BarChart3 size={14} />
                <span>Workflows</span>
              </div>
              <div className="text-2xl font-semibold">16</div>
              <div className="text-xs text-muted-foreground mt-1">Saga pattern workflows</div>
            </div>
            <div className="p-4 rounded-lg border bg-card">
              <div className="flex items-center gap-2 text-sm text-muted-foreground mb-1">
                <Zap size={14} />
                <span>Saved Flows</span>
              </div>
              <div className="text-2xl font-semibold">
                {isLoadingFlows ? '...' : recentFlows.length}
              </div>
              <div className="text-xs text-muted-foreground mt-1">
                {flowError ? 'Backend offline' : `${recentFlows.length} total`}
              </div>
            </div>
          </div>
        </div>

        {/* Quick Actions */}
        <div>
          <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider mb-3">Quick Actions</h2>
          <div className="grid grid-cols-3 gap-4">
            {QUICK_ACTIONS.map(action => (
              <button
                key={action.title}
                onClick={() => handleQuickAction(action.action)}
                className="group p-4 rounded-lg border bg-card hover:bg-accent/50 transition-all text-left relative overflow-hidden"
              >
                <div className="flex items-start gap-3">
                  <div className="p-2 rounded-lg bg-primary/10 text-primary group-hover:bg-primary/20 transition-colors">
                    <action.icon size={18} />
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="font-medium text-sm flex items-center gap-2">
                      {action.title}
                      {action.shortcut && (
                        <span className="text-[10px] text-muted-foreground ml-auto opacity-0 group-hover:opacity-100 transition-opacity">
                          {action.shortcut}
                        </span>
                      )}
                    </div>
                    <div className="text-xs text-muted-foreground mt-1">{action.description}</div>
                  </div>
                  <ChevronRight size={14} className="text-muted-foreground mt-1 opacity-0 group-hover:opacity-100 transition-opacity shrink-0" />
                </div>
              </button>
            ))}
          </div>
        </div>

        {/* Recent Flows */}
        <div>
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider">Recent Flows</h2>
          </div>
          <div className="rounded-lg border bg-card overflow-hidden">
            {isLoadingFlows ? (
              <div className="p-8 text-center text-sm text-muted-foreground">
                <div className="animate-pulse">Loading flows...</div>
              </div>
            ) : flowError ? (
              <div className="p-8 text-center">
                <p className="text-sm text-muted-foreground mb-1">{flowError}</p>
                <p className="text-xs text-muted-foreground/60">Start the backend server at localhost:8000 to see your saved flows</p>
              </div>
            ) : recentFlows.length === 0 ? (
              <div className="p-8 text-center">
                <FileText size={32} className="mx-auto text-muted-foreground/40 mb-2" />
                <p className="text-sm text-muted-foreground">No flows yet</p>
                <p className="text-xs text-muted-foreground/60 mt-1">Create a new flow to get started</p>
              </div>
            ) : (
              <div className="divide-y">
                {recentFlows.map(flow => (
                  <button
                    key={flow.id}
                    onClick={() => handleOpenFlow(flow)}
                    className="flex items-center gap-4 w-full px-4 py-3 hover:bg-accent/30 transition-colors text-left group"
                  >
                    <div className="p-1.5 rounded-md bg-blue-500/10 text-blue-400">
                      <GitBranch size={14} />
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="text-sm font-medium truncate">{flow.name}</div>
                      {flow.description && (
                        <div className="text-xs text-muted-foreground truncate">{flow.description}</div>
                      )}
                    </div>
                    <div className="text-xs text-muted-foreground shrink-0">
                      {formatDate(flow.updated_at || flow.created_at)}
                    </div>
                    <ChevronRight size={14} className="text-muted-foreground opacity-0 group-hover:opacity-100 transition-opacity shrink-0" />
                  </button>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Keyboard Shortcuts */}
        <div>
          <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider mb-3">Keyboard Shortcuts</h2>
          <div className="grid grid-cols-2 gap-x-8 gap-y-1.5 rounded-lg border bg-card p-4">
            {SHORTCUTS.map(s => (
              <div key={s.keys} className="flex items-center justify-between py-0.5">
                <span className="text-xs text-muted-foreground">{s.label}</span>
                <kbd className="px-1.5 py-0.5 text-[10px] font-mono rounded bg-muted text-muted-foreground border">
                  {s.keys}
                </kbd>
              </div>
            ))}
          </div>
        </div>

        {/* All 19 Agents Showcase */}
        <div>
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider">19 Agent Personas</h2>
            <span className="text-[10px] text-blue-400 bg-blue-500/10 px-2 py-0.5 rounded-full">Hover to expand</span>
          </div>
          <div className="rounded-lg border bg-card p-4">
            <div className="grid grid-cols-4 gap-2">
              {AGENTS.map(a => (
                <button
                  key={a.name}
                  onClick={() => handleAgentClick(a.name)}
                  className="group/agent flex items-center gap-2 p-2 rounded-lg hover:bg-accent/50 transition-all cursor-pointer text-left w-full"
                >
                  <div className={`w-2 h-2 rounded-full bg-gradient-to-br ${a.color} shrink-0`} />
                  <div className="min-w-0 flex-1">
                    <div className="text-xs font-medium truncate">{a.name}</div>
                    <div className="text-[10px] text-muted-foreground/60 truncate">{a.style}</div>
                  </div>
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* AI Finance Team — Expanded Role Structure */}
        <div>
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2">
              <DollarSign size={16} className="text-emerald-400" />
              <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider">AI Finance Team</h2>
            </div>
            <span className="text-[10px] text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded-full">8 roles</span>
          </div>
          <div className="rounded-lg border bg-gradient-to-br from-emerald-500/5 via-blue-500/5 to-indigo-500/5 p-4 mb-4">
            <div className="flex items-start gap-3">
              <div className="p-2 rounded-lg bg-emerald-500/10 text-emerald-400 shrink-0">
                <DollarSign size={20} />
              </div>
              <div>
                <div className="text-sm font-semibold text-foreground">Automated financial analysis pipeline</div>
                <p className="text-xs text-muted-foreground mt-1 leading-relaxed">
                  Three collaborative roles — Revenue Analyst, Financial Controller, and Report Generator —
                  orchestrated via a Saga pattern. Failed steps trigger reverse-order compensation.
                </p>
              </div>
            </div>
          </div>
          <div className="grid grid-cols-4 gap-3">
            {FINANCE_ROLES.map(role => (
              <div
                key={role.name}
                className="p-3 rounded-lg border bg-card hover:bg-accent/50 transition-all group"
              >
                <div className="flex items-center gap-2 mb-2">
                  <div className={`p-1.5 rounded-lg bg-gradient-to-br ${role.color} shrink-0`}>
                    <role.icon size={16} className="text-foreground/80" />
                  </div>
                  <span className="text-xs font-semibold truncate">{role.name}</span>
                  {role.isNew && (
                    <span className="text-[9px] font-medium text-emerald-400 bg-emerald-500/15 px-1.5 py-0.5 rounded-full ml-auto shrink-0">new</span>
                  )}
                </div>
                <p className="text-[10px] text-muted-foreground/70 leading-relaxed">{role.desc}</p>
              </div>
            ))}
          </div>
        </div>

        {/* Quantitative Analysis Engine */}
        <div>
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2">
              <Cpu size={16} className="text-cyan-400" />
              <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider">Quantitative Analysis Engine</h2>
            </div>
            <span className="text-[10px] font-mono text-cyan-400 bg-cyan-500/10 px-2 py-0.5 rounded-full">stochastic-rs v2.2.0</span>
          </div>
          <div className="rounded-lg border bg-gradient-to-br from-cyan-500/5 via-blue-500/5 to-indigo-500/5 p-4 mb-4">
            <div className="flex items-start gap-3">
              <div className="p-2 rounded-lg bg-cyan-500/10 text-cyan-400 shrink-0">
                <Cpu size={20} />
              </div>
              <div>
                <div className="text-sm font-semibold text-foreground">Powered by stochastic-rs</div>
                <p className="text-xs text-muted-foreground mt-1 leading-relaxed">
                  A Rust library with Python bindings providing 120+ stochastic processes, option pricing models, risk metrics, and MLE calibration — all SIMD-optimized for maximum performance.
                </p>
                <p className="text-[10px] text-muted-foreground/60 mt-2">
                  Language: Rust (PyO3) • Capabilities: 120+ stochastic processes, option pricing, risk metrics, statistics, fixed income, copulas, MLE calibration
                </p>
              </div>
            </div>
          </div>
          <h3 className="text-xs font-medium text-muted-foreground/80 uppercase tracking-wider mb-2">Quant Workflows</h3>
          <div className="grid grid-cols-2 gap-3">
            {[
              { name: 'monte-carlo', desc: 'Run Monte Carlo simulation using any supported process' },
              { name: 'option-pricing', desc: 'Price options via BSM, Heston, or SABR' },
              { name: 'risk-analysis', desc: 'Compute risk metrics from price/return series' },
              { name: 'full-quant', desc: 'End-to-end quant analysis: risk + MC + options + report' },
            ].map(w => (
              <button
                key={w.name}
                className="flex items-center gap-3 p-3 rounded-lg border bg-card hover:bg-accent/50 transition-all text-left group"
              >
                <div className="flex-1 min-w-0">
                  <div className="text-xs font-mono font-medium text-cyan-400">{w.name}</div>
                  <div className="text-[10px] text-muted-foreground mt-0.5 truncate">{w.desc}</div>
                </div>
                <ChevronRight size={12} className="text-muted-foreground shrink-0 opacity-0 group-hover:opacity-100 transition-opacity" />
              </button>
            ))}
          </div>
        </div>

        {/* ThirdFi DeFi Index Funds */}
        <div>
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2">
              <Layers size={16} className="text-indigo-400" />
              <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider">DeFi Index Funds</h2>
            </div>
            <span className="text-[10px] text-indigo-400 bg-indigo-500/10 px-2 py-0.5 rounded-full">powered by ThirdFi</span>
          </div>
          <div className="rounded-lg border bg-gradient-to-br from-indigo-500/5 via-purple-500/5 to-pink-500/5 p-4 mb-4">
            <div className="flex items-start gap-3">
              <div className="p-2 rounded-lg bg-indigo-500/10 text-indigo-400 shrink-0">
                <Layers size={20} />
              </div>
              <div>
                <div className="text-sm font-semibold text-foreground">Multi-chain DeFi index fund platform</div>
                <p className="text-xs text-muted-foreground mt-1 leading-relaxed">
                  Tokenised crypto index funds deployed across Avalanche, BSC, Ethereum, Polygon, and Aurora.
                  Market-cap weighted, staking, and stablecoin yield strategies with on-chain portfolio management.
                </p>
                <div className="flex flex-wrap gap-1.5 mt-2">
                  {['MWI', 'BNI', 'LCI', 'STI'].map(t => (
                    <span key={t} className="text-[10px] bg-indigo-500/10 text-indigo-400 px-2 py-0.5 rounded-full font-mono">{t}</span>
                  ))}
                </div>
              </div>
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            {[
              { name: 'Explore Funds', desc: 'View all index funds, compositions, and performance', action: '/thirdfi' },
              { name: 'Fund Compositions', desc: 'Target vs current allocation with deviation tracking', action: '/thirdfi' },
              { name: 'Smart Contracts', desc: 'Deployed contract addresses and ABIs across chains', action: '/thirdfi' },
              { name: 'Cross-Chain', desc: 'cBridge and Multichain adapters for cross-chain liquidity', action: '/thirdfi' },
            ].map(w => (
              <Link key={w.name} to={w.action}
                className="flex items-center gap-3 p-3 rounded-lg border bg-card hover:bg-accent/50 transition-all text-left group"
              >
                <div className="flex-1 min-w-0">
                  <div className="text-xs font-medium text-indigo-400">{w.name}</div>
                  <div className="text-[10px] text-muted-foreground mt-0.5 truncate">{w.desc}</div>
                </div>
                <ChevronRight size={12} className="text-muted-foreground shrink-0 opacity-0 group-hover:opacity-100 transition-opacity" />
              </Link>
            ))}
          </div>
        </div>

        {/* European Markets */}
        <div>
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2">
              <Globe size={16} className="text-emerald-400" />
              <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider">European Markets</h2>
            </div>
            <span className="text-[10px] text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded-full">5 agents</span>
          </div>
          <div className="rounded-lg border bg-gradient-to-br from-emerald-500/5 via-green-500/5 to-teal-500/5 p-4 mb-4">
            <div className="flex items-start gap-3">
              <div className="p-2 rounded-lg bg-emerald-500/10 text-emerald-400 shrink-0">
                <Globe size={20} />
              </div>
              <div>
                <div className="text-sm font-semibold text-foreground">Multi-agent European stock analysis</div>
                <p className="text-xs text-muted-foreground mt-1 leading-relaxed">
                  Powered by Yahoo Finance — analyse stocks across 12 European exchanges (Xetra, Euronext, LSE, SIX, and more).
                  Technical analysis, chart patterns, news sentiment, risk metrics, and AI-powered insights.
                </p>
                <p className="text-[10px] text-muted-foreground/60 mt-2">
                  Exchanges: Xetra (.DE), Paris (.PA), London (.L), Milan (.MI), Madrid (.MC), Swiss (.SW) and more
                </p>
              </div>
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            {[
              { name: 'Stock Explorer', desc: 'Browse and select from 12 major European stocks', action: '/european-stocks' },
              { name: 'Technical Analysis', desc: 'RSI, MACD, Bollinger, Ichimoku, chart patterns', action: '/european-stocks' },
              { name: 'News Sentiment', desc: 'Real-time news analysis with TextBlob scoring', action: '/european-stocks' },
              { name: 'AI Analysis', desc: 'GPT-powered comprehensive stock reports (optional)', action: '/european-stocks' },
            ].map(w => (
              <Link key={w.name} to={w.action}
                className="flex items-center gap-3 p-3 rounded-lg border bg-card hover:bg-accent/50 transition-all text-left group"
              >
                <div className="flex-1 min-w-0">
                  <div className="text-xs font-medium text-emerald-400">{w.name}</div>
                  <div className="text-[10px] text-muted-foreground mt-0.5 truncate">{w.desc}</div>
                </div>
                <ChevronRight size={12} className="text-muted-foreground shrink-0 opacity-0 group-hover:opacity-100 transition-opacity" />
              </Link>
            ))}
          </div>
        </div>

        {/* DeFi Intelligence */}
        <div>
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2">
              <Cpu size={16} className="text-yellow-500" />
              <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider">DeFi Intelligence</h2>
            </div>
            <span className="text-[10px] text-yellow-500 bg-yellow-500/10 px-2 py-0.5 rounded-full">AI agents & MCP</span>
          </div>
          <div className="rounded-lg border bg-gradient-to-br from-yellow-500/5 via-orange-500/5 to-amber-500/5 p-4 mb-4">
            <div className="flex items-start gap-3">
              <div className="p-2 rounded-lg bg-yellow-500/10 text-yellow-500 shrink-0">
                <Cpu size={20} />
              </div>
              <div>
                <div className="text-sm font-semibold text-foreground">On-chain AI agent ecosystem</div>
                <p className="text-xs text-muted-foreground mt-1 leading-relaxed">
                  78+ AI agents, 6 MCP servers, ERC-8004 identity standard, and market data modules
                  — a complete toolkit for building AI-powered DeFi applications across major chains.
                </p>
                <div className="flex flex-wrap gap-1.5 mt-2">
                  {['Agents', 'MCP Servers', 'ERC-8004', 'Market Data'].map(t => (
                    <span key={t} className="text-[10px] bg-yellow-500/10 text-yellow-500 px-2 py-0.5 rounded-full">{t}</span>
                  ))}
                </div>
              </div>
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            {[
              { name: 'AI Agent Catalog', desc: 'Browse 78+ agents by category and protocol', action: '/defi-intelligence' },
              { name: 'MCP Server Registry', desc: '6 servers with tool counts and env config', action: '/defi-intelligence' },
              { name: 'ERC-8004 Contracts', desc: 'Identity & reputation on BSC/opBNB', action: '/defi-intelligence' },
              { name: 'Market Data', desc: 'CoinGecko, DeFiLlama, crypto news endpoints', action: '/defi-intelligence' },
            ].map(w => (
              <Link key={w.name} to={w.action}
                className="flex items-center gap-3 p-3 rounded-lg border bg-card hover:bg-accent/50 transition-all text-left group"
              >
                <div className="flex-1 min-w-0">
                  <div className="text-xs font-medium text-yellow-500">{w.name}</div>
                  <div className="text-[10px] text-muted-foreground mt-0.5 truncate">{w.desc}</div>
                </div>
                <ChevronRight size={12} className="text-muted-foreground shrink-0 opacity-0 group-hover:opacity-100 transition-opacity" />
              </Link>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
