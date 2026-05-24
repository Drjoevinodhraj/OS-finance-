'use client';

import { useQuery } from '@tanstack/react-query';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import Link from 'next/link';
import { ArrowLeft, Cpu, MessageSquare, BarChart3, Box, Github, ExternalLink, Play } from 'lucide-react';

type ModelInfo = {
  name: string;
  parameters: string;
  purpose: string;
  base_model: string;
  huggingface: string;
  technique: string;
  limitations: string[];
  benchmarks?: Record<string, string>;
  workflow: string;
};

type WorkflowInfo = {
  name: string;
  description: string;
  input: string;
};

export default function FinLLMPage() {
  const { data, isLoading } = useQuery({
    queryKey: ['finllm'],
    queryFn: () => fetch('/api/finllm').then(r => r.json()),
  });

  if (isLoading) return (
    <div className="min-h-screen flex items-center justify-center">
      <div className="animate-spin w-6 h-6 border-2 border-primary-400 border-t-transparent rounded-full" />
    </div>
  );

  const models: ModelInfo[] = data?.models ?? [];
  const workflows: WorkflowInfo[] = data?.workflows ?? [];

  return (
    <div className="min-h-screen">
      <header className="border-b border-surface-700 bg-surface-800/50 backdrop-blur-sm sticky top-0 z-40">
        <div className="max-w-6xl mx-auto px-6 h-14 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Link href="/" className="text-gray-400 hover:text-white"><ArrowLeft className="w-5 h-5" /></Link>
            <Cpu className="w-6 h-6 text-primary-400" />
            <h1 className="text-lg font-bold text-white">FinLLM <span className="text-primary-400">Models</span></h1>
            <Badge variant="primary">Integration</Badge>
          </div>
          <a href={data?.source} target="_blank" className="text-gray-400 hover:text-white flex items-center gap-1.5 text-sm">
            <Github className="w-4 h-4" /> peremartra/FinLLMOpt <ExternalLink className="w-3 h-3" />
          </a>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-6 py-8">
        {/* Overview */}
        <div className="mb-8">
          <p className="text-gray-400 text-sm">
            Optimized Financial Large Language Models — efficient, domain-specific AI for finance.
            Integrated via HuggingFace Transformers with auto device detection.
          </p>
          <div className="flex gap-2 mt-3">
            <Badge variant="primary">Apache-2.0</Badge>
            <Badge variant="secondary">360M - 1B params</Badge>
            <Badge variant="success">Transformers</Badge>
          </div>
        </div>

        {/* Architecture Diagram */}
        <Card className="mb-8">
          <h2 className="text-sm font-semibold text-gray-300 mb-4 flex items-center gap-2">
            <Box className="w-4 h-4 text-primary-400" /> Architecture
          </h2>
          <div className="bg-surface-900 rounded-lg p-6">
            <div className="flex items-center justify-center gap-2 text-xs flex-wrap">
              <div className="bg-surface-700 rounded-lg px-4 py-3 text-center min-w-[100px]">
                <div className="text-primary-400 font-semibold mb-1">User</div>
                <div className="text-gray-500">Query</div>
              </div>
              <div className="text-gray-600 text-lg">→</div>
              <div className="bg-surface-700 rounded-lg px-4 py-3 text-center min-w-[120px]">
                <div className="text-green-400 font-semibold mb-1">Workflow</div>
                <div className="text-gray-500">AgentStep</div>
              </div>
              <div className="text-gray-600 text-lg">→</div>
              <div className="bg-surface-700 rounded-lg px-4 py-3 text-center min-w-[120px]">
                <div className="text-yellow-400 font-semibold mb-1">Adapter</div>
                <div className="text-gray-500">finllm.py</div>
              </div>
              <div className="text-gray-600 text-lg">→</div>
              <div className="bg-surface-700 rounded-lg px-4 py-3 text-center min-w-[120px]">
                <div className="text-blue-400 font-semibold mb-1">HuggingFace</div>
                <div className="text-gray-500">Transformers</div>
              </div>
              <div className="text-gray-600 text-lg">→</div>
              <div className="bg-surface-700 rounded-lg px-4 py-3 text-center min-w-[100px]">
                <div className="text-purple-400 font-semibold mb-1">Model</div>
                <div className="text-gray-500">GPU/CPU</div>
              </div>
            </div>
          </div>
        </Card>

        {/* Models Grid */}
        <h2 className="text-lg font-semibold text-white mb-4">Models</h2>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-10">
          {models.map(model => (
            <Card key={model.name}>
              <div className="flex items-start justify-between mb-4">
                <div>
                  <div className="flex items-center gap-2 mb-1">
                    <h3 className="text-lg font-semibold text-white">{model.name}</h3>
                    <Badge variant="primary">{model.parameters}</Badge>
                  </div>
                  <p className="text-sm text-gray-400">{model.purpose}</p>
                </div>
                {model.name === 'FinChat-XS' ? (
                  <MessageSquare className="w-8 h-8 text-primary-400/30" />
                ) : (
                  <BarChart3 className="w-8 h-8 text-green-400/30" />
                )}
              </div>

              <div className="space-y-2 text-sm mb-4">
                <div className="flex justify-between">
                  <span className="text-gray-500">Base Model</span>
                  <span className="text-gray-300 font-mono text-xs">{model.base_model}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-500">HuggingFace</span>
                  <a href={`https://huggingface.co/${model.huggingface}`} target="_blank"
                     className="text-primary-400 hover:text-primary-300 font-mono text-xs flex items-center gap-1">
                    {model.huggingface} <ExternalLink className="w-3 h-3" />
                  </a>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-500">Technique</span>
                  <span className="text-gray-300 text-xs text-right max-w-[250px]">{model.technique}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-500">Workflow</span>
                  <Badge variant="secondary">{model.workflow}</Badge>
                </div>
              </div>

              {model.benchmarks && (
                <div className="bg-surface-900 rounded-lg p-3 mb-4">
                  <div className="text-xs text-gray-500 mb-2 font-medium">Benchmarks</div>
                  <div className="grid grid-cols-3 gap-2 text-center">
                    {Object.entries(model.benchmarks).map(([key, val]) => (
                      <div key={key}>
                        <div className="text-green-400 font-semibold text-sm">{val}</div>
                        <div className="text-gray-500 text-xs">{key.replace(/_/g, ' ')}</div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              <div className="mb-4">
                <div className="text-xs text-gray-500 mb-1.5 font-medium">Limitations</div>
                <ul className="text-xs text-gray-400 space-y-0.5 list-disc list-inside">
                  {model.limitations.map((l, i) => <li key={i}>{l}</li>)}
                </ul>
              </div>

              <Link href={`/result/${model.workflow}`}
                className="inline-flex items-center gap-2 text-sm text-primary-400 hover:text-primary-300 font-medium">
                <Play className="w-3.5 h-3.5" /> Run this model &rarr;
              </Link>
            </Card>
          ))}
        </div>

        {/* Workflows & Examples */}
        <h2 className="text-lg font-semibold text-white mb-4">Workflows & Examples</h2>
        <div className="space-y-4 mb-10">
          {workflows.map(wf => (
            <Card key={wf.name}>
              <div className="flex items-start justify-between mb-2">
                <div>
                  <div className="flex items-center gap-2 mb-1">
                    <h3 className="text-sm font-semibold text-white">{wf.name}</h3>
                    <Badge variant="primary">workflow</Badge>
                  </div>
                  <p className="text-xs text-gray-400">{wf.description}</p>
                </div>
                <Link href={`/result/${wf.name}`}
                  className="flex items-center gap-1.5 text-xs text-primary-400 hover:text-primary-300 font-medium whitespace-nowrap">
                  <Play className="w-3.5 h-3.5" /> Run
                </Link>
              </div>
              <pre className="bg-surface-900 rounded-lg p-3 text-xs text-gray-400 overflow-x-auto mt-2">
                curl -X POST http://localhost:8000/api/workflows/{wf.name}/run \<br/>
                {"  "}-H 'Content-Type: application/json' \<br/>
                {"  "}-d '{wf.input}'
              </pre>
            </Card>
          ))}
        </div>

        {/* Code Example */}
        <h2 className="text-lg font-semibold text-white mb-4">Code Example</h2>
        <Card className="mb-8">
          <pre className="bg-surface-900 rounded-lg p-4 text-xs text-gray-300 overflow-x-auto">
{`from src.orchestrator.agents.finllm import finchat_agent, finsent_agent

# Financial chat
result = finchat_agent({"query": "What are ETFs?"})
print(result["response"])

# Sentiment analysis
result = finsent_agent({"text": "Bullish on tech stocks for Q3"})
print(result["sentiment"], result["raw_output"])`}
          </pre>
        </Card>

        {/* Dependencies */}
        <Card>
          <h2 className="text-sm font-semibold text-gray-300 mb-3">Dependencies</h2>
          <div className="flex flex-wrap gap-2">
            {['transformers>=4.57.6', 'accelerate>=1.10.1', 'bitsandbytes>=0.42.0', 'peft>=0.17.1', 'torch>=2.8.0'].join(' ')}
            <div className="w-full mt-2 bg-surface-900 rounded-lg p-3 text-xs text-gray-400 font-mono">
              pip install transformers accelerate bitsandbytes peft
            </div>
          </div>
        </Card>
      </main>
    </div>
  );
}
