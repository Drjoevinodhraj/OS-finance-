'use client';

import { use, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { getResult } from '@/lib/api';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import Link from 'next/link';
import { ArrowLeft, CheckCircle, XCircle, Clock, FileText, List, Terminal } from 'lucide-react';

export default function ResultPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [tab, setTab] = useState<'steps' | 'reports' | 'log'>('steps');

  const { data, isLoading } = useQuery({
    queryKey: ['result', id],
    queryFn: () => getResult(id),
    refetchInterval: (q) => q.state.data?.status === 'running' ? 2000 : false,
  });

  if (isLoading) return (
    <div className="min-h-screen flex items-center justify-center">
      <div className="animate-spin w-6 h-6 border-2 border-primary-400 border-t-transparent rounded-full" />
    </div>
  );

  if (!data) return (
    <div className="min-h-screen flex items-center justify-center text-gray-400">Result not found</div>
  );

  const statusColor = data.status === 'completed' ? 'text-green-400' :
    data.status === 'failed' ? 'text-red-400' : 'text-yellow-400';

  return (
    <div className="min-h-screen">
      <header className="border-b border-surface-700 bg-surface-800/50 backdrop-blur-sm sticky top-0 z-40">
        <div className="max-w-5xl mx-auto px-6 h-14 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Link href="/" className="text-gray-400 hover:text-white"><ArrowLeft className="w-5 h-5" /></Link>
            <h1 className="text-lg font-bold text-white">{data.workflow_name}</h1>
            <span className={`text-sm font-medium ${statusColor}`}>{data.status}</span>
            <Badge variant="neutral">{data.workflow_id.slice(0, 12)}...</Badge>
          </div>
          {data.duration_seconds != null && (
            <span className="text-sm text-gray-400">{data.duration_seconds}s</span>
          )}
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-6 py-6">
        {/* Tabs */}
        <div className="flex gap-1 mb-6 border-b border-surface-700">
          {[
            { key: 'steps', label: 'Steps', icon: List },
            { key: 'reports', label: 'Reports', icon: FileText },
            { key: 'log', label: 'Execution Log', icon: Terminal },
          ].map(t => (
            <button key={t.key} onClick={() => setTab(t.key as typeof tab)}
              className={`flex items-center gap-2 px-4 py-2.5 text-sm font-medium border-b-2 transition-colors ${
                tab === t.key ? 'border-primary-400 text-primary-400' : 'border-transparent text-gray-400 hover:text-gray-200'
              }`}>
              <t.icon className="w-4 h-4" /> {t.label}
            </button>
          ))}
        </div>

        {/* Steps Tab */}
        {tab === 'steps' && (
          <div className="space-y-4">
            <Card>
              <h3 className="text-sm font-semibold text-gray-300 mb-3">Step Execution</h3>
              <div className="space-y-2">
                {data.step_records.map(s => (
                  <div key={s.step_id} className="flex items-center justify-between p-3 rounded-lg bg-surface-900/50">
                    <div>
                      <div className="text-sm font-medium text-white">{s.step_id}</div>
                      <div className="text-xs text-gray-400">{s.description}</div>
                    </div>
                    <div className="flex items-center gap-2">
                      {s.status === 'completed' ? <CheckCircle className="w-4 h-4 text-green-400" /> :
                       s.status === 'failed' ? <XCircle className="w-4 h-4 text-red-400" /> :
                       <Clock className="w-4 h-4 text-yellow-400" />}
                      <span className={`text-xs font-medium ${
                        s.status === 'completed' ? 'text-green-400' :
                        s.status === 'failed' ? 'text-red-400' : 'text-yellow-400'
                      }`}>{s.status}</span>
                      {s.error && <span className="text-xs text-red-400 ml-2">{s.error}</span>}
                    </div>
                  </div>
                ))}
              </div>
            </Card>

            {data.checkpoints?.length > 0 && (
              <Card>
                <h3 className="text-sm font-semibold text-gray-300 mb-3">Quality Gates</h3>
                <div className="space-y-2">
                  {data.checkpoints.map(c => (
                    <div key={c.gate} className="flex items-center gap-3 text-sm">
                      {c.passed ? <CheckCircle className="w-4 h-4 text-green-400" /> : <XCircle className="w-4 h-4 text-red-400" />}
                      <span className="text-gray-300">{c.gate}</span>
                      <span className="text-gray-500">{c.message}</span>
                    </div>
                  ))}
                </div>
              </Card>
            )}

            <Card>
              <h3 className="text-sm font-semibold text-gray-300 mb-3">Result Data</h3>
              <pre className="bg-surface-900 rounded-lg p-4 text-xs text-gray-400 overflow-x-auto max-h-96">
                {JSON.stringify(data.results, null, 2)}
              </pre>
            </Card>
          </div>
        )}

        {/* Reports Tab */}
        {tab === 'reports' && (
          <div className="space-y-4">
            {Object.entries(data.results).map(([stepId, result]) => {
              const report = (result as Record<string, unknown>)?.report as string | undefined;
              const handoff = (result as Record<string, unknown>)?.handoff as string | undefined;
              if (!report && !handoff) return null;
              return (
                <Card key={stepId}>
                  <h3 className="text-sm font-semibold text-primary-400 mb-2 capitalize">{stepId}</h3>
                  {report && <pre className="bg-surface-900 rounded-lg p-4 text-xs text-gray-300 overflow-x-auto whitespace-pre-wrap">{report}</pre>}
                  {handoff && (
                    <div className="mt-3 border-l-2 border-primary-400 pl-4">
                      <h4 className="text-xs text-gray-500 mb-1">Handoff</h4>
                      <pre className="text-xs text-gray-400 whitespace-pre-wrap">{handoff}</pre>
                    </div>
                  )}
                </Card>
              );
            })}
          </div>
        )}

        {/* Log Tab */}
        {tab === 'log' && (
          <Card>
            <pre className="text-xs text-gray-300 whitespace-pre-wrap font-mono leading-relaxed">
              {data.execution_log}
            </pre>
          </Card>
        )}
      </main>
    </div>
  );
}
