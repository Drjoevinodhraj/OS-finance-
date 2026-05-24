import { Sparkles, Send } from 'lucide-react';
import { useState } from 'react';

export default function FinLLMPage() {
  const [query, setQuery] = useState('');
  const [response, setResponse] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;
    setResponse('Analyzing...');
    try {
      const res = await fetch('/api/finllm/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query }),
      });
      const data = await res.json();
      setResponse(data.response ?? 'No response');
    } catch {
      setResponse('Error connecting to FinLLM service');
    }
  };

  return (
    <div className="p-6 space-y-6">
      <div className="flex items-center gap-3">
        <Sparkles className="w-6 h-6 text-purple-500" />
        <h1 className="text-2xl font-bold">FinLLM Chat</h1>
      </div>
      <form onSubmit={handleSubmit} className="flex gap-2">
        <input
          value={query}
          onChange={e => setQuery(e.target.value)}
          placeholder="Ask a financial question..."
          className="flex-1 rounded-lg border px-4 py-2 text-sm"
        />
        <button type="submit" className="rounded-lg bg-purple-600 px-4 py-2 text-white text-sm flex items-center gap-2">
          <Send className="w-4 h-4" /> Send
        </button>
      </form>
      {response && (
        <div className="rounded-lg border p-4">
          <p className="text-sm whitespace-pre-wrap">{response}</p>
        </div>
      )}
    </div>
  );
}
