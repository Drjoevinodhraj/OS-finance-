import { FileText, ArrowLeft, RefreshCw, CheckCircle, XCircle, Clock, AlertTriangle } from 'lucide-react';
import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';

interface FlowRun {
  id: number;
  flow_id: number;
  status: string;
  run_number: number;
  created_at: string;
  updated_at: string | null;
  started_at: string | null;
  completed_at: string | null;
  request_data: any;
  results: any;
  error_message: string | null;
}

export default function ResultPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [result, setResult] = useState<FlowRun | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeSection, setActiveSection] = useState<string>('overview');

  useEffect(() => {
    if (!id) return;
    setLoading(true);
    fetch(`/api/workflow/result/${id}`)
      .then(r => {
        if (!r.ok) throw new Error('Result not found');
        return r.json();
      })
      .then(setResult)
      .catch(err => setError(err.message))
      .finally(() => setLoading(false));
  }, [id]);

  const formatDate = (d: string | null) => {
    if (!d) return '—';
    return new Date(d).toLocaleString();
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'COMPLETE':
        return <span className="inline-flex items-center gap-1 rounded-full bg-green-500/20 px-2.5 py-0.5 text-xs font-medium text-green-600"><CheckCircle className="w-3 h-3" /> Complete</span>;
      case 'IN_PROGRESS':
        return <span className="inline-flex items-center gap-1 rounded-full bg-blue-500/20 px-2.5 py-0.5 text-xs font-medium text-blue-600"><RefreshCw className="w-3 h-3 animate-spin" /> In Progress</span>;
      case 'ERROR':
        return <span className="inline-flex items-center gap-1 rounded-full bg-red-500/20 px-2.5 py-0.5 text-xs font-medium text-red-600"><XCircle className="w-3 h-3" /> Error</span>;
      default:
        return <span className="inline-flex items-center gap-1 rounded-full bg-muted px-2.5 py-0.5 text-xs font-medium text-muted-foreground"><Clock className="w-3 h-3" /> {status}</span>;
    }
  };

  if (loading) {
    return (
      <div className="h-full flex items-center justify-center">
        <div className="flex items-center gap-3 text-muted-foreground">
          <RefreshCw className="w-5 h-5 animate-spin" />
          <span>Loading workflow result...</span>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="h-full flex items-center justify-center">
        <div className="text-center space-y-3">
          <AlertTriangle className="w-12 h-12 text-red-500 mx-auto" />
          <h2 className="text-lg font-semibold">Result Not Found</h2>
          <p className="text-sm text-muted-foreground">Workflow run #{id} could not be found</p>
          <button onClick={() => navigate('/')}
            className="inline-flex items-center gap-2 text-sm text-blue-600 hover:text-blue-700">
            <ArrowLeft className="w-4 h-4" /> Back to Dashboard
          </button>
        </div>
      </div>
    );
  }

  if (!result) return null;

  const sections = [
    { id: 'overview', label: 'Overview' },
    { id: 'request', label: 'Request Data' },
    { id: 'results', label: 'Results' },
    { id: 'raw', label: 'Raw JSON' },
  ];

  const renderJson = (data: any) => {
    if (!data) return <span className="text-muted-foreground italic">No data</span>;
    return (
      <pre className="text-xs font-mono whitespace-pre-wrap bg-muted/30 rounded-lg p-4 max-h-96 overflow-auto">
        {JSON.stringify(data, null, 2)}
      </pre>
    );
  };

  return (
    <div className="h-full overflow-auto p-6 space-y-6">
      <div className="flex items-center gap-3">
        <button onClick={() => navigate('/dashboard')} className="p-1.5 rounded-lg hover:bg-muted transition-colors">
          <ArrowLeft className="w-5 h-5" />
        </button>
        <FileText className="w-6 h-6 text-blue-500" />
        <h1 className="text-2xl font-bold">Workflow Result</h1>
        <div className="ml-auto">{getStatusBadge(result.status)}</div>
      </div>

      <div className="rounded-lg border bg-card p-5">
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-sm">
          <div>
            <span className="text-muted-foreground text-xs">Run ID</span>
            <p className="font-mono font-medium">#{result.run_number}</p>
          </div>
          <div>
            <span className="text-muted-foreground text-xs">Flow ID</span>
            <p className="font-mono font-medium">#{result.flow_id}</p>
          </div>
          <div>
            <span className="text-muted-foreground text-xs">Created</span>
            <p className="font-mono text-xs">{formatDate(result.created_at)}</p>
          </div>
          <div>
            <span className="text-muted-foreground text-xs">Completed</span>
            <p className="font-mono text-xs">{formatDate(result.completed_at)}</p>
          </div>
        </div>
      </div>

      <div className="flex gap-1 border-b">
        {sections.map(s => (
          <button key={s.id} onClick={() => setActiveSection(s.id)}
            className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
              activeSection === s.id
                ? 'border-blue-500 text-blue-600'
                : 'border-transparent text-muted-foreground hover:text-foreground'
            }`}>
            {s.label}
          </button>
        ))}
      </div>

      <div className="rounded-lg border bg-card p-5">
        {activeSection === 'overview' && (
          <div className="space-y-4">
            <div>
              <h3 className="text-sm font-semibold mb-2">Status Timeline</h3>
              <div className="space-y-2 text-sm">
                <div className="flex items-center gap-3">
                  <div className="w-2 h-2 rounded-full bg-blue-500" />
                  <span className="text-muted-foreground">Created:</span>
                  <span className="font-mono text-xs">{formatDate(result.created_at)}</span>
                </div>
                {result.started_at && (
                  <div className="flex items-center gap-3">
                    <div className="w-2 h-2 rounded-full bg-yellow-500" />
                    <span className="text-muted-foreground">Started:</span>
                    <span className="font-mono text-xs">{formatDate(result.started_at)}</span>
                  </div>
                )}
                {result.completed_at && (
                  <div className="flex items-center gap-3">
                    <div className="w-2 h-2 rounded-full bg-green-500" />
                    <span className="text-muted-foreground">Completed:</span>
                    <span className="font-mono text-xs">{formatDate(result.completed_at)}</span>
                  </div>
                )}
              </div>
            </div>
            {result.error_message && (
              <div className="rounded-lg bg-red-500/10 border border-red-500/30 p-3">
                <div className="flex items-center gap-2 text-sm text-red-600">
                  <XCircle className="w-4 h-4" />
                  <span className="font-medium">Error</span>
                </div>
                <p className="text-sm mt-1 text-red-600/80">{result.error_message}</p>
              </div>
            )}
          </div>
        )}

        {activeSection === 'request' && renderJson(result.request_data)}
        {activeSection === 'results' && renderJson(result.results)}
        {activeSection === 'raw' && renderJson(result)}
      </div>
    </div>
  );
}
