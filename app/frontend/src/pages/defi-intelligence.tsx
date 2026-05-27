import { useEffect, useState } from 'react';
import { Bot, Cable, Box, Globe, BookOpen, BarChart3, Search, RefreshCw, Wrench, Cpu } from 'lucide-react';

interface Agent {
  id: string;
  name: string;
  description: string;
  category: string;
  protocol: string;
  author: string;
  config: { systemRole: string; model: string };
  mcp_tools: string[];
  tags: string[];
  languages: string[];
}

interface MCPServer {
  id: string;
  name: string;
  version: string;
  description: string;
  language: string;
  tools_count: number;
  env_vars: string[];
}

interface Stats {
  total_agents: number;
  total_mcp_servers: number;
  total_contracts: number;
  total_networks: number;
  total_market_data_modules: number;
  total_standards: number;
  total_tools: number;
  languages: string[];
}

function StatCard({ icon: Icon, label, value }: { icon: any; label: string; value: string | number }) {
  return (
    <div className="rounded-lg border bg-card p-4 hover:bg-accent/50 transition-colors">
      <div className="flex items-center gap-2 text-xs text-muted-foreground mb-1">
        <Icon className="w-3.5 h-3.5 text-yellow-500" /> {label}
      </div>
      <p className="text-xl font-bold">{value}</p>
    </div>
  );
}

const CATEGORY_COLORS: Record<string, string> = {
  'bnb-chain': 'bg-orange-500/10 text-orange-600 border-orange-500/20',
  'defi': 'bg-green-500/10 text-green-600 border-green-500/20',
  'trading': 'bg-blue-500/10 text-blue-600 border-blue-500/20',
  'portfolio': 'bg-purple-500/10 text-purple-600 border-purple-500/20',
  'security': 'bg-red-500/10 text-red-600 border-red-500/20',
  'yield': 'bg-emerald-500/10 text-emerald-600 border-emerald-500/20',
  'infrastructure': 'bg-cyan-500/10 text-cyan-600 border-cyan-500/20',
  'education': 'bg-pink-500/10 text-pink-600 border-pink-500/20',
};

export default function DeFiIntelligencePage() {
  const [stats, setStats] = useState<Stats | null>(null);
  const [agents, setAgents] = useState<Agent[]>([]);
  const [mcpServers, setMcpServers] = useState<MCPServer[]>([]);
  const [tab, setTab] = useState<'overview' | 'agents' | 'mcp' | 'contracts'>('overview');
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      fetch('/api/defi-intelligence/stats').then(r => r.json()),
      fetch('/api/defi-intelligence/agents?limit=200').then(r => r.json()),
      fetch('/api/defi-intelligence/mcp-servers').then(r => r.json()),
    ]).then(([s, a, m]) => {
      setStats(s);
      setAgents(a.agents || []);
      setMcpServers(m.servers || []);
    }).catch(() => {}).finally(() => setLoading(false));
  }, []);

  const filteredAgents = agents.filter(a =>
    !search || a.name.toLowerCase().includes(search.toLowerCase()) ||
    a.description.toLowerCase().includes(search.toLowerCase()) ||
    a.category.toLowerCase().includes(search.toLowerCase())
  );

  if (loading) {
    return (
      <div className="h-full flex items-center justify-center">
        <RefreshCw className="w-6 h-6 animate-spin text-muted-foreground" />
      </div>
    );
  }

  return (
    <div className="h-full overflow-auto p-6 space-y-6">
      <div className="flex items-center gap-3">
        <Cpu className="w-6 h-6 text-yellow-500" />
        <h1 className="text-2xl font-bold">BNB Chain AI Toolkit</h1>
      </div>

      {stats && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <StatCard icon={Bot} label="AI Agents" value={stats.total_agents} />
          <StatCard icon={Cable} label="MCP Servers" value={stats.total_mcp_servers} />
          <StatCard icon={Wrench} label="Total Tools" value={stats.total_tools.toLocaleString()} />
          <StatCard icon={Globe} label="Networks" value={stats.total_networks} />
        </div>
      )}

      <div className="flex gap-1 border-b">
        {([
          { id: 'overview', label: 'Overview', icon: BarChart3 },
          { id: 'agents', label: `Agents (${stats?.total_agents || 0})`, icon: Bot },
          { id: 'mcp', label: `MCP Servers (${stats?.total_mcp_servers || 0})`, icon: Cable },
          { id: 'contracts', label: 'Contracts', icon: Box },
        ] as const).map(t => (
          <button key={t.id} onClick={() => setTab(t.id)}
            className={`flex items-center gap-2 px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
              tab === t.id ? 'border-yellow-500 text-yellow-600' : 'border-transparent text-muted-foreground hover:text-foreground'
            }`}>
            <t.icon className="w-4 h-4" /> {t.label}
          </button>
        ))}
      </div>

      {tab === 'overview' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* MCP Servers */}
          <div className="rounded-lg border bg-card p-5">
            <h3 className="font-semibold text-sm mb-4 flex items-center gap-2">
              <Cable className="w-4 h-4 text-yellow-500" /> MCP Servers
            </h3>
            <div className="space-y-3">
              {mcpServers.map(s => (
                <div key={s.id} className="p-3 rounded-lg border hover:bg-accent/30 transition-colors">
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-medium">{s.name}</span>
                    <span className="text-xs px-1.5 py-0.5 rounded bg-muted font-mono">{s.language}</span>
                  </div>
                  <p className="text-xs text-muted-foreground mt-1">{s.description}</p>
                  <div className="flex gap-3 mt-2 text-xs text-muted-foreground">
                    <span>📦 v{s.version}</span>
                    <span>🔧 {s.tools_count.toLocaleString()} tools</span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Standards & Market Data */}
          <div className="space-y-4">
            <div className="rounded-lg border bg-card p-5">
              <h3 className="font-semibold text-sm mb-3 flex items-center gap-2">
                <BookOpen className="w-4 h-4 text-blue-500" /> Standards
              </h3>
              <p className="text-xs text-muted-foreground">
                ERC-8004 — On-chain AI agent identity, reputation, and trust protocol deployed on BSC and opBNB.
                IdentityRegistry, ReputationRegistry, and ValidationRegistry contracts with CREATE2 vanity addresses.
              </p>
              <div className="flex gap-2 mt-3">
                <span className="text-[10px] font-mono bg-blue-500/10 text-blue-600 px-2 py-0.5 rounded">ERC-8004</span>
                <span className="text-[10px] font-mono bg-purple-500/10 text-purple-600 px-2 py-0.5 rounded">W3AG</span>
              </div>
            </div>
            <div className="rounded-lg border bg-card p-5">
              <h3 className="font-semibold text-sm mb-3 flex items-center gap-2">
                <BarChart3 className="w-4 h-4 text-green-500" /> Market Data
              </h3>
              <p className="text-xs text-muted-foreground">
                CoinGecko, DeFiLlama, Fear & Greed Index, and 200+ crypto news sources.
                Edge Runtime compatible with built-in caching.
              </p>
              <div className="mt-3 space-y-1 text-xs text-muted-foreground">
                <div className="flex justify-between"><span>Crypto Market Data</span><span className="font-mono">@nirholas/crypto-market-data</span></div>
                <div className="flex justify-between"><span>Crypto News</span><span className="font-mono">200+ sources, 150+ endpoints</span></div>
              </div>
            </div>
          </div>
        </div>
      )}

      {tab === 'agents' && (
        <div className="space-y-4">
          <div className="flex items-center gap-3 rounded-lg border bg-card px-4 py-2">
            <Search className="w-4 h-4 text-muted-foreground" />
            <input value={search} onChange={e => setSearch(e.target.value)}
              placeholder="Search agents by name, description, or category..."
              className="bg-transparent text-sm flex-1 outline-none" />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3">
            {filteredAgents.slice(0, 100).map(a => (
              <div key={a.id} className="rounded-lg border bg-card p-3 hover:shadow-md transition-all">
                <div className="flex items-start justify-between mb-2">
                  <span className={`text-[10px] px-1.5 py-0.5 rounded-full border font-medium ${
                    CATEGORY_COLORS[a.category] || 'bg-muted text-muted-foreground border-muted'
                  }`}>
                    {a.category}
                  </span>
                  {a.protocol && (
                    <span className="text-[10px] text-muted-foreground font-mono">{a.protocol}</span>
                  )}
                </div>
                <h4 className="text-sm font-semibold truncate">{a.name}</h4>
                <p className="text-[11px] text-muted-foreground mt-1 line-clamp-2">{a.description}</p>
                <div className="flex flex-wrap gap-1 mt-2">
                  {(a.tags || []).slice(0, 3).map((t: string) => (
                    <span key={t} className="text-[9px] bg-muted px-1.5 py-0.5 rounded">{t}</span>
                  ))}
                  {(a.mcp_tools || []).length > 0 && (
                    <span className="text-[9px] bg-yellow-500/10 text-yellow-600 px-1.5 py-0.5 rounded">
                      🔌 {(a.mcp_tools || []).length} MCP tools
                    </span>
                  )}
                </div>
              </div>
            ))}
          </div>
          {filteredAgents.length === 0 && (
            <p className="text-sm text-muted-foreground text-center py-8">No agents match your search.</p>
          )}
        </div>
      )}

      {tab === 'mcp' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {mcpServers.map(s => (
            <div key={s.id} className="rounded-lg border bg-card p-5 hover:shadow-md transition-all">
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-2">
                  <Cable className="w-5 h-5 text-yellow-500" />
                  <h3 className="font-semibold">{s.name}</h3>
                </div>
                <span className="text-xs px-2 py-0.5 rounded-full bg-muted font-mono">{s.language}</span>
              </div>
              <p className="text-sm text-muted-foreground">{s.description}</p>
              <div className="flex flex-wrap gap-3 mt-4 text-xs">
                <span className="flex items-center gap-1">📦 <span className="font-mono">v{s.version}</span></span>
                <span className="flex items-center gap-1">🔧 <span className="font-mono">{s.tools_count.toLocaleString()} tools</span></span>
              </div>
              {s.env_vars && s.env_vars.length > 0 && (
                <div className="mt-3 pt-3 border-t">
                  <p className="text-[10px] text-muted-foreground uppercase tracking-wider mb-1">Required Env Vars</p>
                  <div className="flex flex-wrap gap-1">
                    {s.env_vars.slice(0, 6).map(v => (
                      <span key={v} className="text-[10px] font-mono bg-muted px-1.5 py-0.5 rounded">{v}</span>
                    ))}
                    {s.env_vars.length > 6 && (
                      <span className="text-[10px] text-muted-foreground">+{s.env_vars.length - 6} more</span>
                    )}
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {tab === 'contracts' && (
        <div className="rounded-lg border bg-card p-5">
          <h3 className="font-semibold text-sm mb-4">ERC-8004 Deployments</h3>
          <div className="overflow-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b text-left">
                  <th className="px-3 py-2 font-medium text-xs text-muted-foreground">Network</th>
                  <th className="px-3 py-2 font-medium text-xs text-muted-foreground">Chain ID</th>
                  <th className="px-3 py-2 font-medium text-xs text-muted-foreground">Contract</th>
                  <th className="px-3 py-2 font-medium text-xs text-muted-foreground">Address</th>
                </tr>
              </thead>
              <tbody>
                {[
                  { network: 'BSC Mainnet', chain: '56', contract: 'IdentityRegistry', addr: '0x8004A169FB4a3325136EB29fA0ceB6D2e539a432' },
                  { network: 'BSC Mainnet', chain: '56', contract: 'ReputationRegistry', addr: '0x8004BAa17C55a88189AE136b182e5fdA19dE9b63' },
                  { network: 'BSC Testnet', chain: '97', contract: 'IdentityRegistry', addr: '0x8004A818BFB912233c491871b3d84c89A494BD9e' },
                  { network: 'BSC Testnet', chain: '97', contract: 'ReputationRegistry', addr: '0x8004B663056A597Dffe9eCcC1965A193B7388713' },
                  { network: 'BSC Testnet', chain: '97', contract: 'ValidationRegistry', addr: '0x8004Cb1BF31DAf7788923b405b754f57acEB4272' },
                  { network: 'opBNB Mainnet', chain: '204', contract: 'IdentityRegistry', addr: '0x8004A169FB4a3325136EB29fA0ceB6D2e539a432' },
                  { network: 'opBNB Mainnet', chain: '204', contract: 'ReputationRegistry', addr: '0x8004BAa17C55a88189AE136b182e5fdA19dE9b63' },
                  { network: 'opBNB Testnet', chain: '5611', contract: 'IdentityRegistry', addr: '0x8004A818BFB912233c491871b3d84c89A494BD9e' },
                  { network: 'opBNB Testnet', chain: '5611', contract: 'ReputationRegistry', addr: '0x8004B663056A597Dffe9eCcC1965A193B7388713' },
                  { network: 'opBNB Testnet', chain: '5611', contract: 'ValidationRegistry', addr: '0x8004Cb1BF31DAf7788923b405b754f57acEB4272' },
                ].map((r, i) => (
                  <tr key={i} className="border-b hover:bg-muted/30">
                    <td className="px-3 py-2 font-medium text-xs">{r.network}</td>
                    <td className="px-3 py-2 font-mono text-xs">{r.chain}</td>
                    <td className="px-3 py-2 text-xs">{r.contract}</td>
                    <td className="px-3 py-2 font-mono text-[11px] text-yellow-600">{r.addr}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
