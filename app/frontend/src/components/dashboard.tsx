import { useFlowContext } from '@/contexts/flow-context';
import { useTabsContext } from '@/contexts/tabs-context';
import { cn } from '@/lib/utils';
import { flowService } from '@/services/flow-service';
import { TabService } from '@/services/tab-service';
import { Flow } from '@/types/flow';
import {
  Activity,
  BarChart3,
  ChevronRight,
  FileText,
  GitBranch,
  LineChart,
  Plus,
  Settings,
  Sparkles,
  TrendingUp,
  Zap,
} from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';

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
              <h1 className="text-2xl font-bold text-foreground">AI Hedge Fund</h1>
              <p className="text-sm text-muted-foreground">Build and run AI-powered trading strategies</p>
            </div>
          </div>

          {/* Quick Stats */}
          <div className="grid grid-cols-3 gap-4">
            <div className="p-4 rounded-lg border bg-card">
              <div className="flex items-center gap-2 text-sm text-muted-foreground mb-1">
                <Activity size={14} />
                <span>Agents</span>
              </div>
              <div className="text-2xl font-semibold">19</div>
              <div className="text-xs text-muted-foreground mt-1">Famous investor personas</div>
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

        {/* Feature Highlights */}
        <div>
          <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider mb-3">Powered By</h2>
          <div className="grid grid-cols-3 gap-4">
            {[
              { icon: Sparkles, label: '19 AI Agents', desc: 'Famous investor personas + analysts' },
              { icon: LineChart, label: 'Rust Quant Engine', desc: 'Stochastic simulation & portfolio optimization' },
              { icon: BarChart3, label: 'Backtesting', desc: 'Historical performance simulation' },
            ].map(f => (
              <div key={f.label} className="flex items-start gap-3 p-4 rounded-lg border bg-card">
                <div className="p-2 rounded-lg bg-primary/5 text-primary">
                  <f.icon size={16} />
                </div>
                <div>
                  <div className="text-sm font-medium">{f.label}</div>
                  <div className="text-xs text-muted-foreground mt-0.5">{f.desc}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
