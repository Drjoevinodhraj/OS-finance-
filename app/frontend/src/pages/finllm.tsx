import { Sparkles, Send, Bot, User, RefreshCw, Trash2 } from 'lucide-react';
import { useState, useRef, useEffect } from 'react';

interface Message {
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
}

const SUGGESTED_QUESTIONS = [
  "What's the current market outlook for tech stocks?",
  "Analyze AAPL's recent financial performance",
  "Explain the impact of interest rates on stock valuation",
  "What are key metrics for evaluating a company's health?",
  "Compare value investing vs growth investing",
  "How does inflation affect different asset classes?",
];

export default function FinLLMPage() {
  const [messages, setMessages] = useState<Message[]>([
    {
      role: 'assistant',
      content: "Hello! I'm your financial analysis AI. Ask me anything about markets, companies, investing strategies, or financial concepts.",
      timestamp: new Date(),
    },
  ]);
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [modelName] = useState('gpt-4.1');
  const [modelProvider, setModelProvider] = useState('OpenAI');
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim() || loading) return;

    const userMessage: Message = { role: 'user', content: query.trim(), timestamp: new Date() };
    setMessages(prev => [...prev, userMessage]);
    setQuery('');
    setLoading(true);

    try {
      const res = await fetch('/api/finllm/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: query.trim(), model_name: modelName, model_provider: modelProvider }),
      });
      const data = await res.json();
      const assistantMessage: Message = {
        role: 'assistant',
        content: data.response || 'No response generated.',
        timestamp: new Date(),
      };
      setMessages(prev => [...prev, assistantMessage]);
    } catch {
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: 'Error connecting to FinLLM service. Make sure the backend is running and API keys are configured.',
        timestamp: new Date(),
      }]);
    } finally {
      setLoading(false);
    }
  };

  const clearChat = () => {
    setMessages([{
      role: 'assistant',
      content: "Chat cleared. How can I help you with financial analysis?",
      timestamp: new Date(),
    }]);
    inputRef.current?.focus();
  };

  const askSuggested = (q: string) => {
    setQuery(q);
    setTimeout(() => inputRef.current?.focus(), 100);
  };

  return (
    <div className="h-full flex flex-col">
      <div className="flex items-center justify-between px-6 py-3 border-b shrink-0">
        <div className="flex items-center gap-3">
          <Sparkles className="w-6 h-6 text-purple-500" />
          <h1 className="text-xl font-bold">FinLLM Chat</h1>
        </div>
        <div className="flex items-center gap-3">
          <select value={modelProvider} onChange={e => setModelProvider(e.target.value)}
            className="rounded-md border bg-background px-2 py-1 text-xs">
            <option value="OpenAI">OpenAI</option>
            <option value="Anthropic">Anthropic</option>
            <option value="Groq">Groq</option>
            <option value="Ollama">Ollama (Local)</option>
          </select>
          <button onClick={clearChat} className="rounded-lg border px-3 py-1.5 text-xs flex items-center gap-1.5 hover:bg-muted transition-colors">
            <Trash2 className="w-3.5 h-3.5" /> Clear
          </button>
        </div>
      </div>

      <div className="flex-1 overflow-auto">
        <div className="max-w-3xl mx-auto p-4 space-y-4">
          {messages.length === 1 && (
            <div className="mb-4">
              <p className="text-xs text-muted-foreground mb-3 uppercase tracking-wider">Suggested Questions</p>
              <div className="flex flex-wrap gap-2">
                {SUGGESTED_QUESTIONS.map((q, i) => (
                  <button key={i} onClick={() => askSuggested(q)}
                    className="text-xs rounded-full border px-3 py-1.5 hover:bg-muted transition-colors text-muted-foreground hover:text-foreground">
                    {q}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((msg, i) => (
            <div key={i} className={`flex gap-3 ${msg.role === 'user' ? 'justify-end' : ''}`}>
              {msg.role === 'assistant' && (
                <div className="w-8 h-8 rounded-full bg-purple-600 flex items-center justify-center shrink-0">
                  <Bot className="w-4 h-4 text-white" />
                </div>
              )}
              <div className={`max-w-[80%] rounded-lg p-4 ${
                msg.role === 'user'
                  ? 'bg-purple-600 text-white'
                  : 'bg-muted/50 border'
              }`}>
                <p className="text-sm whitespace-pre-wrap leading-relaxed">{msg.content}</p>
                <p className={`text-[10px] mt-2 ${msg.role === 'user' ? 'text-white/60' : 'text-muted-foreground'}`}>
                  {msg.timestamp.toLocaleTimeString()}
                </p>
              </div>
              {msg.role === 'user' && (
                <div className="w-8 h-8 rounded-full bg-blue-600 flex items-center justify-center shrink-0">
                  <User className="w-4 h-4 text-white" />
                </div>
              )}
            </div>
          ))}

          {loading && (
            <div className="flex gap-3">
              <div className="w-8 h-8 rounded-full bg-purple-600 flex items-center justify-center shrink-0">
                <Bot className="w-4 h-4 text-white" />
              </div>
              <div className="rounded-lg border bg-muted/50 p-4">
                <RefreshCw className="w-4 h-4 animate-spin text-muted-foreground" />
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>
      </div>

      <div className="border-t p-4 shrink-0">
        <form onSubmit={handleSubmit} className="max-w-3xl mx-auto flex gap-2">
          <input
            ref={inputRef}
            value={query}
            onChange={e => setQuery(e.target.value)}
            placeholder="Ask a financial question..."
            className="flex-1 rounded-lg border bg-background px-4 py-2.5 text-sm outline-none focus:ring-2 focus:ring-purple-500/50"
            disabled={loading}
          />
          <button type="submit" disabled={loading || !query.trim()}
            className="rounded-lg bg-purple-600 hover:bg-purple-700 disabled:opacity-50 px-4 py-2.5 text-white text-sm flex items-center gap-2 transition-colors">
            {loading ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
            Send
          </button>
        </form>
      </div>
    </div>
  );
}
