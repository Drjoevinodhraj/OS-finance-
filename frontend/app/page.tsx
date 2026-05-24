'use client';

import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { listWorkflows, listResults } from '@/lib/api';
import { WorkflowCard } from '@/components/workflow/WorkflowCard';
import { RunModal } from '@/components/workflow/RunModal';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import Link from 'next/link';
import { Activity, Box, History, Cpu, Sigma, PieChart } from 'lucide-react';

export default function DashboardPage() {
  const [modalOpen, setModalOpen] = useState(false);
  const [selectedWorkflow, setSelectedWorkflow] = useState('');

  const { data: wfData } = useQuery({ queryKey: ['workflows'], queryFn: listWorkflows });
  const { data: results } = useQuery({ queryKey: ['results'], queryFn: listResults, refetchInterval: 5000 });

  const workflows = wfData?.workflows ?? [];
  const roles = wfData?.single_roles ?? [];
  const recentResults = results?.slice(-10).reverse() ?? [];

  const runWorkflow = (name: string) => {
    setSelectedWorkflow(name);
    setModalOpen(true);
  };

  return (
    <div className="min-h-screen">
      {/* Header */}
      <header className="border-b border-surface-700 bg-surface-800/50 backdrop-blur-sm sticky top-0 z-40">
        <div className="max-w-7xl mx-auto px-6 h-14 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Activity className="w-6 h-6 text-primary-400" />
            <h1 className="text-lg font-bold text-white">AI Hedge Fund <span className="text-primary-400">Orchestrator</span></h1>
          </div>
          <div className="flex items-center gap-3">
            <Link href="/finllm" className="text-sm text-gray-400 hover:text-primary-400 transition-colors flex items-center gap-1.5">
              <Cpu className="w-4 h-4" /> FinLLM
            </Link>
            <Link href="/quant" className="text-sm text-gray-400 hover:text-primary-400 transition-colors flex items-center gap-1.5">
              <Sigma className="w-4 h-4" /> Quant
            </Link>
            <Link href="/optimization" className="text-sm text-gray-400 hover:text-primary-400 transition-colors flex items-center gap-1.5">
              <PieChart className="w-4 h-4" /> Optimize
            </Link>
            <Link href="/backtest" className="text-sm text-gray-400 hover:text-primary-400 transition-colors flex items-center gap-1.5">
              <Activity className="w-4 h-4" /> Backtest
            </Link>
            <Badge variant="primary">FastAPI Backend</Badge>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6 py-8">
        {/* Stats Row */}
        <div className="grid grid-cols-3 gap-4 mb-8">
          <Card>
            <div className="flex items-center gap-3">
              <Box className="w-8 h-8 text-primary-400" />
              <div>
                <div className="text-2xl font-bold text-white">{workflows.length}</div>
                <div className="text-xs text-gray-400">Workflows</div>
              </div>
            </div>
          </Card>
          <Card>
            <div className="flex items-center gap-3">
              <Activity className="w-8 h-8 text-green-400" />
              <div>
                <div className="text-2xl font-bold text-white">{roles.length}</div>
                <div className="text-xs text-gray-400">Single Roles</div>
              </div>
            </div>
          </Card>
          <Card>
            <div className="flex items-center gap-3">
              <History className="w-8 h-8 text-yellow-400" />
              <div>
                <div className="text-2xl font-bold text-white">{results?.length ?? 0}</div>
                <div className="text-xs text-gray-400">Executions</div>
              </div>
            </div>
          </Card>
        </div>

        {/* Workflows Grid */}
        <section className="mb-10">
          <h2 className="text-lg font-semibold text-white mb-4">Workflows</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {workflows.map(wf => (
              <WorkflowCard key={wf.name} name={wf.name} description={wf.description} onRun={() => runWorkflow(wf.name)} />
            ))}
          </div>
        </section>

        {/* Single Roles */}
        <section className="mb-10">
          <h2 className="text-lg font-semibold text-white mb-4">Single Role Mode</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {roles.map(r => (
              <WorkflowCard key={r.name} name={r.name} description={r.description} isRole onRun={() => runWorkflow(r.name)} />
            ))}
          </div>
        </section>

        {/* Recent Results */}
        {recentResults.length > 0 && (
          <section>
            <h2 className="text-lg font-semibold text-white mb-4">Recent Results</h2>
            <Card>
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-gray-400 border-b border-surface-700">
                    <th className="text-left py-3 px-2 font-medium">Workflow</th>
                    <th className="text-left py-3 px-2 font-medium">ID</th>
                    <th className="text-left py-3 px-2 font-medium">Status</th>
                    <th className="text-right py-3 px-2 font-medium"></th>
                  </tr>
                </thead>
                <tbody>
                  {recentResults.map(r => (
                    <tr key={r.workflow_id} className="border-b border-surface-700/50 hover:bg-surface-700/30">
                      <td className="py-3 px-2 text-white">{r.workflow_name}</td>
                      <td className="py-3 px-2 font-mono text-xs text-gray-400">{r.workflow_id.slice(-20)}</td>
                      <td className="py-3 px-2">
                        <span className={`inline-flex items-center gap-1 ${
                          r.status === 'completed' ? 'text-green-400' :
                          r.status === 'failed' ? 'text-red-400' : 'text-yellow-400'
                        }`}>
                          <span className={`w-1.5 h-1.5 rounded-full ${
                            r.status === 'completed' ? 'bg-green-400' :
                            r.status === 'failed' ? 'bg-red-400' : 'bg-yellow-400'
                          }`} />
                          {r.status}
                        </span>
                      </td>
                      <td className="py-3 px-2 text-right">
                        <Link href={`/result/${r.workflow_id}`}
                          className="text-primary-400 hover:text-primary-300 text-xs font-medium">
                          View &rarr;
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Card>
          </section>
        )}
      </main>

      {modalOpen && (
        <RunModal
          open={modalOpen}
          name={selectedWorkflow}
          onClose={() => setModalOpen(false)}
          onDone={() => {}}
        />
      )}
    </div>
  );
}
