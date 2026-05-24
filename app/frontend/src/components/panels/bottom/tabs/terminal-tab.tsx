import { cn } from '@/lib/utils';
import { useCallback, useEffect, useRef, useState } from 'react';

interface TerminalTabProps {
  className?: string;
}

interface TerminalLine {
  text: string;
  type: 'input' | 'output' | 'system' | 'error';
}

const WELCOME_MESSAGE = `Welcome to AI Hedge Fund Terminal
Type 'help' for available commands or 'clear' to clear the screen.`;

const HELP_TEXT = `Available commands:
  help              Show this help message
  clear             Clear terminal
  version           Show version info
  agents            List available agent types
  status            Show flow status
  echo <text>       Echo text back`;

const VERSION_INFO = `AI Hedge Fund Terminal v1.0.0
Frontend: React 18 + Vite 5 + TypeScript
Flow Engine: @xyflow/react v12`;

const AGENTS_LIST = `Available agents:
  - Warren Buffett    (Value Investor)
  - Michael Burry     (Contrarian)
  - Stanley Druckenmiller (Macro)
  - Cathie Wood       (Growth)
  - Charlie Munger    (Value)
  - Bill Ackman       (Activist)
  - Peter Lynch       (Growth at Reasonable Price)
  - Ben Graham        (Deep Value)
  - And more...`;

const ART = `
  ╔══════════════════════════════╗
  ║  AI HEDGE FUND  v2.0        ║
  ║  ─────────────────────       ║
  ║  Where data meets dollars   ║
  ╚══════════════════════════════╝
`;

export function TerminalTab({ className }: TerminalTabProps) {
  const [lines, setLines] = useState<TerminalLine[]>([
    { text: WELCOME_MESSAGE, type: 'system' },
  ]);
  const [input, setInput] = useState('');
  const [history, setHistory] = useState<string[]>([]);
  const [historyIndex, setHistoryIndex] = useState(-1);
  const inputRef = useRef<HTMLInputElement>(null);
  const scrollRef = useRef<HTMLDivElement>(null);

  // Auto-scroll on new output
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [lines]);

  // Focus input when clicking anywhere in the terminal
  const handleContainerClick = useCallback(() => {
    inputRef.current?.focus();
  }, []);

  const executeCommand = useCallback((cmd: string) => {
    const trimmed = cmd.trim();
    if (!trimmed) return;

    setLines(prev => [...prev, { text: `$ ${trimmed}`, type: 'input' }]);
    setHistory(prev => [...prev, trimmed]);
    setHistoryIndex(-1);

    const args = trimmed.split(/\s+/);
    const command = args[0].toLowerCase();

    switch (command) {
      case 'help':
        setLines(prev => [...prev, { text: HELP_TEXT, type: 'output' }]);
        break;

      case 'clear':
        setLines([]);
        break;

      case 'version':
        setLines(prev => [...prev, { text: VERSION_INFO, type: 'output' }]);
        break;

      case 'agents':
        setLines(prev => [...prev, { text: AGENTS_LIST, type: 'output' }]);
        break;

      case 'status':
        setLines(prev => [
          ...prev,
          { text: 'Flow status: IDLE', type: 'output' },
          { text: 'Last run: N/A', type: 'output' },
          { text: 'Use the canvas to build and run a flow.', type: 'output' },
        ]);
        break;

      case 'echo':
        setLines(prev => [...prev, { text: args.slice(1).join(' ') || '', type: 'output' }]);
        break;

      case 'art':
        setLines(prev => [...prev, { text: ART, type: 'system' }]);
        break;

      default:
        setLines(prev => [
          ...prev,
          { text: `Command not found: ${command}. Type 'help' for available commands.`, type: 'error' },
        ]);
    }
  }, []);

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter') {
      executeCommand(input);
      setInput('');
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      if (history.length > 0) {
        const newIndex = historyIndex === -1 ? history.length - 1 : Math.max(0, historyIndex - 1);
        setHistoryIndex(newIndex);
        setInput(history[newIndex]);
      }
    } else if (e.key === 'ArrowDown') {
      e.preventDefault();
      if (historyIndex >= 0) {
        const newIndex = historyIndex + 1;
        if (newIndex >= history.length) {
          setHistoryIndex(-1);
          setInput('');
        } else {
          setHistoryIndex(newIndex);
          setInput(history[newIndex]);
        }
      }
    }
  };

  const typeStyles = {
    input: 'text-green-400',
    output: 'text-foreground',
    system: 'text-blue-400',
    error: 'text-red-400',
  };

  return (
    <div
      className={cn(className, "flex flex-col cursor-text")}
      onClick={handleContainerClick}
    >
      <div
        ref={scrollRef}
        className="flex-1 bg-black/80 rounded-md p-3 font-mono text-sm overflow-auto min-h-0 whitespace-pre-wrap"
      >
        {lines.map((line, i) => (
          <div key={i} className={cn("leading-relaxed", typeStyles[line.type])}>
            {line.text}
          </div>
        ))}

        {/* Input line */}
        <div className="flex items-center mt-1">
          <span className="text-blue-500 shrink-0">$ </span>
          <input
            ref={inputRef}
            type="text"
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            className="flex-1 bg-transparent border-none outline-none text-green-400 font-mono text-sm ml-1 caret-green-400"
            placeholder="Type a command..."
            spellCheck={false}
            autoComplete="off"
          />
        </div>
      </div>
    </div>
  );
}
