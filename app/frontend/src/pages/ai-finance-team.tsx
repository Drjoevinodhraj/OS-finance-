import { AlertCircle, Brain, CheckCircle2, ChevronRight, DollarSign, FileBarChart, FileText, ShieldCheck, Upload, X } from 'lucide-react';
import { useCallback, useRef, useState } from 'react';

interface StepRecord {
  step_id: string;
  description: string;
  status: string;
  result?: Record<string, unknown>;
}

interface FinalOutput {
  status?: string;
  deliverables?: {
    executive_summary?: string;
    slides?: unknown[];
    full_report?: string;
    finllm_narrative?: string;
  };
  metrics?: {
    total_revenue?: number;
    growth_rate?: number;
    verification?: string;
    ai_sentiment?: string;
  };
  flags?: string[];
  data_intake?: {
    transactions_processed?: number;
    notes?: string[];
  };
  finllm?: {
    sentiment?: string;
    narrative?: string;
    models?: string[];
  };
}

const STEP_META: Record<string, { icon: typeof DollarSign; color: string; label: string }> = {
  init: { icon: AlertCircle, color: '#6b7280', label: 'Init & Validation' },
  'data-intake': { icon: Upload, color: '#3b82f6', label: 'Data Intake' },
  'revenue-analyst': { icon: DollarSign, color: '#10b981', label: 'Revenue Analyst' },
  'financial-controller': { icon: ShieldCheck, color: '#8b5cf6', label: 'Financial Controller' },
  'finllm-sentiment': { icon: Brain, color: '#ec4899', label: 'AI Sentiment' },
  'finllm-chat': { icon: Brain, color: '#f59e0b', label: 'AI Narrative' },
  'report-generator': { icon: FileBarChart, color: '#06b6d4', label: 'Report Generator' },
  delivery: { icon: FileText, color: '#6366f1', label: 'Delivery' },
};

function sampleCSV(): string {
  return [
    'date,product,region,revenue,units,customer',
    '2026-01-05,Enterprise API,North America,45000,3,AcmeBank',
    '2026-01-12,Cloud Storage,Europe,32000,5,DataCorp',
    '2026-01-19,Enterprise API,Asia Pacific,28000,2,NipponTech',
    '2026-01-26,Analytics Suite,North America,55000,4,MegaCorp',
    '2026-02-02,Cloud Storage,North America,38000,6,StartupInc',
    '2026-02-09,Enterprise API,Europe,41000,3,FinServ',
    '2026-02-16,Analytics Suite,Europe,33000,3,DataCorp',
    '2026-02-23,Cloud Storage,Asia Pacific,25000,4,NipponTech',
    '2026-03-02,Enterprise API,North America,52000,4,MegaCorp',
    '2026-03-09,Analytics Suite,North America,61000,5,AcmeBank',
    '2026-03-16,Cloud Storage,Europe,29000,4,FinServ',
    '2026-03-23,Enterprise API,Asia Pacific,35000,3,NipponTech',
    '2026-03-30,Analytics Suite,Europe,48000,4,DataCorp',
  ].join('\n');
}

export default function AiFinanceTeamPage() {
  const [company, setCompany] = useState('Acme Corp');
  const [period, setPeriod] = useState('Q1 2026');
  const [csvData, setCsvData] = useState('');
  const [useFinLLM, setUseFinLLM] = useState(false);
  const [isRunning, setIsRunning] = useState(false);
  const [steps, setSteps] = useState<StepRecord[]>([]);
  const [finalOutput, setFinalOutput] = useState<FinalOutput | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<'pipeline' | 'summary' | 'report'>('pipeline');
  const resultsRef = useRef<HTMLDivElement>(null);

  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      const reader = new FileReader();
      reader.onload = (ev) => setCsvData(ev.target?.result as string);
      reader.readAsText(file);
    }
  };

  const loadSample = () => {
    setCsvData(sampleCSV());
    setCompany('Acme Corp');
    setPeriod('Q1 2026');
  };

  const runWorkflow = useCallback(async () => {
    setIsRunning(true);
    setError(null);
    setFinalOutput(null);
    setSteps([]);
    setActiveTab('pipeline');

    try {
      const response = await fetch('/api/finance-team/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          company_name: company,
          period,
          raw_csv: csvData || undefined,
          with_finllm: useFinLLM,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || 'Workflow failed');
      }

      if (data.result?.step_records) {
        setSteps(data.result.step_records);
      }
      if (data.result?.final_output) {
        setFinalOutput(data.result.final_output);
      }
      if (data.status === 'failed' || data.status === 'halted') {
        setError(data.error || 'Workflow halted');
      }

      setIsRunning(false);
      setTimeout(() => resultsRef.current?.scrollIntoView({ behavior: 'smooth' }), 100);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to run workflow');
      setIsRunning(false);
    }
  }, [company, period, csvData, useFinLLM]);

  const getStepIcon = (stepId: string) => {
    const meta = STEP_META[stepId];
    if (!meta) return <div className="w-2 h-2 rounded-full bg-muted-foreground/30" />;
    return <meta.icon size={16} style={{ color: meta.color }} />;
  };

  const getStepStatus = (status: string) => {
    switch (status) {
      case 'completed': return 'complete';
      case 'failed': return 'error';
      case 'running': return 'running';
      default: return 'pending';
    }
  };

  return (
    <div className="h-full overflow-auto" style={{ background: 'hsl(var(--background))' }}>
      <div className="max-w-4xl mx-auto p-6 space-y-6">
        {/* Header */}
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-emerald-500/20 via-blue-500/20 to-indigo-500/20 border border-emerald-500/20">
            <DollarSign size={24} className="text-emerald-400" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-foreground">AI Finance Team</h1>
            <p className="text-sm text-muted-foreground">
              Automated financial analysis pipeline — Revenue Analyst → Controller → Report Generator
            </p>
          </div>
        </div>

        {/* Input form */}
        <div className="rounded-xl border p-5 space-y-4"
          style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
          <h2 className="text-sm font-semibold text-foreground/80">Run Configuration</h2>

          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <label className="text-xs font-medium text-muted-foreground">Company Name</label>
              <input
                value={company}
                onChange={(e) => setCompany(e.target.value)}
                className="w-full px-3 py-2 rounded-lg text-sm border bg-background text-foreground"
                style={{ borderColor: 'hsl(var(--border))' }}
                placeholder="e.g. Acme Corp"
              />
            </div>
            <div className="space-y-1.5">
              <label className="text-xs font-medium text-muted-foreground">Period</label>
              <input
                value={period}
                onChange={(e) => setPeriod(e.target.value)}
                className="w-full px-3 py-2 rounded-lg text-sm border bg-background text-foreground"
                style={{ borderColor: 'hsl(var(--border))' }}
                placeholder="e.g. Q1 2026"
              />
            </div>
          </div>

          {/* CSV Upload */}
          <div className="space-y-1.5">
            <label className="text-xs font-medium text-muted-foreground">Transaction Data (CSV)</label>
            {csvData ? (
              <div className="flex items-center gap-2 px-3 py-2 rounded-lg border text-sm"
                style={{ background: 'hsl(var(--muted))', borderColor: 'hsl(var(--border))' }}>
                <FileText size={14} className="text-emerald-400" />
                <span className="flex-1 text-muted-foreground truncate">
                  {csvData.split('\n').length - 1} rows loaded
                </span>
                <button onClick={() => setCsvData('')} className="p-1 hover:bg-background rounded transition-colors">
                  <X size={14} className="text-muted-foreground" />
                </button>
              </div>
            ) : (
              <div className="flex gap-2">
                <label className="flex-1 flex items-center justify-center gap-2 px-4 py-3 rounded-lg border border-dashed cursor-pointer hover:bg-accent/30 transition-colors text-sm text-muted-foreground"
                  style={{ borderColor: 'hsl(var(--border))' }}>
                  <Upload size={16} />
                  Upload CSV
                  <input type="file" accept=".csv" onChange={handleFileUpload} className="hidden" />
                </label>
                <button onClick={loadSample}
                  className="px-4 py-3 rounded-lg border text-sm text-muted-foreground hover:bg-accent/30 transition-colors"
                  style={{ borderColor: 'hsl(var(--border))' }}>
                  Load Sample
                </button>
              </div>
            )}
          </div>

          {/* Options */}
          <div className="flex items-center gap-4">
            <label className="flex items-center gap-2 text-sm text-muted-foreground cursor-pointer">
              <input
                type="checkbox"
                checked={useFinLLM}
                onChange={(e) => setUseFinLLM(e.target.checked)}
                className="rounded border-muted-foreground/30"
              />
              <Brain size={14} className="text-pink-400" />
              Enhance with FinLLM (sentiment + narrative)
            </label>
          </div>

          {/* Run button */}
          <button
            onClick={runWorkflow}
            disabled={isRunning || !company || !csvData}
            className="w-full py-2.5 rounded-lg text-sm font-semibold text-white transition-all disabled:opacity-40"
            style={{
              background: isRunning ? 'linear-gradient(135deg, #6b7280, #9ca3af)' : 'linear-gradient(135deg, #10b981, #059669)',
            }}
          >
            {isRunning ? (
              <span className="flex items-center justify-center gap-2">
                <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                Running Pipeline...
              </span>
            ) : (
              <span className="flex items-center justify-center gap-2">
                <ShieldCheck size={16} />
                Run AI Finance Team
              </span>
            )}
          </button>
        </div>

        {/* Results */}
        {(steps.length > 0 || finalOutput || error) && (
          <div ref={resultsRef} className="space-y-4">
            {error && (
              <div className="p-4 rounded-xl border border-red-500/20 bg-red-500/5 flex items-start gap-3">
                <AlertCircle size={18} className="text-red-400 shrink-0 mt-0.5" />
                <div>
                  <p className="text-sm font-medium text-red-400">Workflow Error</p>
                  <p className="text-xs text-red-300/70 mt-1">{error}</p>
                </div>
              </div>
            )}

            {/* Tabs */}
            <div className="flex gap-1 p-1 rounded-lg border"
              style={{ background: 'hsl(var(--muted))', borderColor: 'hsl(var(--border))' }}>
              {(['pipeline', 'summary', 'report'] as const).map(tab => (
                <button
                  key={tab}
                  onClick={() => setActiveTab(tab)}
                  className={`flex-1 py-1.5 text-xs font-medium rounded-md transition-all capitalize ${
                    activeTab === tab ? 'bg-background text-foreground shadow-sm' : 'text-muted-foreground hover:text-foreground'
                  }`}
                >
                  {tab === 'pipeline' ? 'Pipeline Steps' : tab === 'summary' ? 'Executive Summary' : 'Full Report'}
                </button>
              ))}
            </div>

            {/* Tab content */}
            {activeTab === 'pipeline' && steps.length > 0 && (
              <div className="rounded-xl border overflow-hidden"
                style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
                <div className="p-4 border-b" style={{ borderColor: 'hsl(var(--border))' }}>
                  <h3 className="text-sm font-semibold text-foreground/80">Workflow Execution</h3>
                  <p className="text-xs text-muted-foreground mt-0.5">
                    {steps.filter(s => s.status === 'completed').length} / {steps.length} steps completed
                  </p>
                </div>
                <div className="divide-y" style={{ borderColor: 'hsl(var(--border))' }}>
                  {steps.map((step, i) => {
                    const status = getStepStatus(step.status);
                    const meta = STEP_META[step.step_id];
                    return (
                      <div key={step.step_id} className="p-4 flex items-start gap-3">
                        <div className="relative flex flex-col items-center pt-0.5">
                          <div className={`w-7 h-7 rounded-lg flex items-center justify-center transition-all ${
                            status === 'complete' ? 'bg-emerald-500/15' :
                            status === 'error' ? 'bg-red-500/15' :
                            'bg-muted'
                          }`}>
                            {status === 'complete' ? (
                              <CheckCircle2 size={15} className="text-emerald-400" />
                            ) : status === 'error' ? (
                              <X size={15} className="text-red-400" />
                            ) : (
                              getStepIcon(step.step_id)
                            )}
                          </div>
                          {i < steps.length - 1 && (
                            <div className="w-px h-4 bg-border mt-1" />
                          )}
                        </div>
                        <div className="flex-1 min-w-0">
                          <div className="flex items-center gap-2">
                            <span className="text-sm font-medium text-foreground/80">
                              {meta?.label || step.step_id}
                            </span>
                            <span className={`text-[10px] px-1.5 py-0.5 rounded-full font-medium capitalize ${
                              status === 'complete' ? 'bg-emerald-500/10 text-emerald-400' :
                              status === 'error' ? 'bg-red-500/10 text-red-400' :
                              'bg-muted text-muted-foreground'
                            }`}>
                              {step.status}
                            </span>
                          </div>
                          <p className="text-xs text-muted-foreground/70 mt-0.5">{step.description}</p>
                        </div>
                        <ChevronRight size={14} className="text-muted-foreground/30 mt-1.5 shrink-0" />
                      </div>
                    );
                  })}
                </div>
              </div>
            )}

            {activeTab === 'summary' && finalOutput && (
              <div className="rounded-xl border p-5 space-y-4"
                style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
                <h3 className="text-sm font-semibold text-foreground/80">Executive Summary</h3>

                <div className="grid grid-cols-3 gap-3">
                  <div className="p-3 rounded-lg border" style={{ borderColor: 'hsl(var(--border))' }}>
                    <div className="text-[10px] text-muted-foreground uppercase tracking-wider">Total Revenue</div>
                    <div className="text-xl font-bold text-emerald-400 mt-1">
                      ${(finalOutput.metrics?.total_revenue ?? 0).toLocaleString()}
                    </div>
                  </div>
                  <div className="p-3 rounded-lg border" style={{ borderColor: 'hsl(var(--border))' }}>
                    <div className="text-[10px] text-muted-foreground uppercase tracking-wider">Growth Rate</div>
                    <div className="text-xl font-bold text-blue-400 mt-1">
                      {finalOutput.metrics?.growth_rate != null ? `${(finalOutput.metrics.growth_rate * 100).toFixed(1)}%` : 'N/A'}
                    </div>
                  </div>
                  <div className="p-3 rounded-lg border" style={{ borderColor: 'hsl(var(--border))' }}>
                    <div className="text-[10px] text-muted-foreground uppercase tracking-wider">Verification</div>
                    <div className="text-xl font-bold text-purple-400 mt-1 capitalize">
                      {finalOutput.metrics?.verification || 'Pending'}
                    </div>
                  </div>
                </div>

                {finalOutput.finllm?.narrative && (
                  <div className="p-4 rounded-lg border bg-gradient-to-br from-pink-500/5 via-purple-500/5 to-blue-500/5"
                    style={{ borderColor: 'hsl(var(--border))' }}>
                    <div className="flex items-center gap-2 mb-2">
                      <Brain size={14} className="text-pink-400" />
                      <span className="text-xs font-semibold text-foreground/70">AI-Generated Narrative</span>
                    </div>
                    <p className="text-sm text-muted-foreground/80 leading-relaxed">
                      {finalOutput.finllm.narrative}
                    </p>
                  </div>
                )}

                {finalOutput.deliverables?.executive_summary && (
                  <div className="p-4 rounded-lg border" style={{ borderColor: 'hsl(var(--border))' }}>
                    <h4 className="text-xs font-semibold text-foreground/70 mb-2">Detailed Summary</h4>
                    <p className="text-sm text-muted-foreground/80 leading-relaxed whitespace-pre-wrap">
                      {finalOutput.deliverables.executive_summary as string}
                    </p>
                  </div>
                )}
              </div>
            )}

            {activeTab === 'report' && finalOutput && (
              <div className="rounded-xl border p-5 space-y-4"
                style={{ background: 'hsl(var(--card))', borderColor: 'hsl(var(--border))' }}>
                <h3 className="text-sm font-semibold text-foreground/80">Final Output</h3>

                {finalOutput.flags && finalOutput.flags.length > 0 && (
                  <div className="p-3 rounded-lg bg-amber-500/5 border border-amber-500/20">
                    <p className="text-xs font-medium text-amber-400 mb-1">Flags</p>
                    {finalOutput.flags.map((f, i) => (
                      <p key={i} className="text-xs text-amber-300/70">• {f}</p>
                    ))}
                  </div>
                )}

                <pre className="p-4 rounded-lg text-xs font-mono leading-relaxed overflow-auto max-h-96"
                  style={{ background: 'hsl(var(--muted))' }}>
                  {JSON.stringify(finalOutput, null, 2)}
                </pre>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
