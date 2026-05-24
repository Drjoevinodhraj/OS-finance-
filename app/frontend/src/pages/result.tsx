import { FileText } from 'lucide-react';
import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';

export default function ResultPage() {
  const { id } = useParams();
  const [result, setResult] = useState<any>(null);

  useEffect(() => {
    fetch(`/api/workflow/result/${id}`)
      .then(r => r.json())
      .then(setResult)
      .catch(() => setResult({ error: 'Result not found' }));
  }, [id]);

  return (
    <div className="p-6 space-y-6">
      <div className="flex items-center gap-3">
        <FileText className="w-6 h-6 text-blue-500" />
        <h1 className="text-2xl font-bold">Workflow Result</h1>
      </div>
      <div className="rounded-lg border p-4">
        <p className="text-sm font-mono">Workflow ID: {id}</p>
        {result ? (
          <pre className="mt-4 text-sm whitespace-pre-wrap">{JSON.stringify(result, null, 2)}</pre>
        ) : (
          <p className="mt-4 text-sm text-muted-foreground">Loading...</p>
        )}
      </div>
    </div>
  );
}
