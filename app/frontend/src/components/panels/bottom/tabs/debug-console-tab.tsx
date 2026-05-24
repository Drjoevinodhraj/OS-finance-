import { useFlowContext } from '@/contexts/flow-context';
import { useNodeContext } from '@/contexts/node-context';
import { cn } from '@/lib/utils';
import { useEffect, useRef, useState } from 'react';

interface DebugConsoleTabProps {
  className?: string;
}

type LogLevel = 'info' | 'warn' | 'error' | 'debug';

interface LogEntry {
  timestamp: string;
  level: LogLevel;
  source: string;
  message: string;
}

export function DebugConsoleTab({ className }: DebugConsoleTabProps) {
  const { currentFlowId } = useFlowContext();
  const { getAgentNodeDataForFlow } = useNodeContext();
  const [logs, setLogs] = useState<LogEntry[]>([]);
  const scrollRef = useRef<HTMLDivElement>(null);
  const [filter, setFilter] = useState<LogLevel | 'all'>('all');
  const [autoScroll, setAutoScroll] = useState(true);

  // Add startup log
  useEffect(() => {
    setLogs([
      {
        timestamp: new Date().toISOString(),
        level: 'info',
        source: 'system',
        message: 'Debug console initialized',
      },
      {
        timestamp: new Date().toISOString(),
        level: 'info',
        source: 'system',
        message: 'Listening for agent execution events...',
      },
    ]);
  }, []);

  // Watch agent node data and add logs when agents update
  useEffect(() => {
    const data = getAgentNodeDataForFlow(currentFlowId?.toString() ?? null);
    const entries: LogEntry[] = [];

    Object.entries(data).forEach(([nodeId, nodeData]) => {
      const nodeName = nodeId.replace(/-/g, ' ').replace(/\b\w/g, c => c.toUpperCase());

      if (nodeData.status === 'IN_PROGRESS') {
        entries.push({
          timestamp: new Date(nodeData.lastUpdated).toISOString(),
          level: 'info',
          source: nodeName,
          message: `Agent started processing...`,
        });
      }

      if (nodeData.status === 'COMPLETE') {
        entries.push({
          timestamp: new Date(nodeData.lastUpdated).toISOString(),
          level: 'info',
          source: nodeName,
          message: `Agent completed successfully`,
        });
      }

      if (nodeData.status === 'ERROR') {
        entries.push({
          timestamp: new Date(nodeData.lastUpdated).toISOString(),
          level: 'error',
          source: nodeName,
          message: nodeData.message || 'Agent encountered an error',
        });
      }

      nodeData.messages.forEach(msg => {
        if (msg.message) {
          entries.push({
            timestamp: msg.timestamp || new Date().toISOString(),
            level: 'debug',
            source: nodeName,
            message: msg.ticker
              ? `[${msg.ticker}] ${msg.message.substring(0, 200)}`
              : msg.message.substring(0, 200),
          });
        }
      });
    });

    if (entries.length > 0) {
      setLogs(prev => {
        const existing = new Set(prev.map(l => `${l.timestamp}:${l.source}:${l.message}`));
        const newEntries = entries.filter(e => !existing.has(`${e.timestamp}:${e.source}:${e.message}`));
        if (newEntries.length === 0) return prev;
        const combined = [...prev, ...newEntries];
        return combined.slice(-500);
      });
    }
  }, [getAgentNodeDataForFlow, currentFlowId]);

  // Auto-scroll to bottom
  useEffect(() => {
    if (autoScroll && scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [logs, autoScroll]);

  const filteredLogs = filter === 'all' ? logs : logs.filter(l => l.level === filter);

  const levelColors: Record<LogLevel, string> = {
    debug: 'text-blue-400',
    info: 'text-green-400',
    warn: 'text-yellow-400',
    error: 'text-red-400',
  };

  const levelBadgeColors: Record<LogLevel, string> = {
    debug: 'bg-blue-500/20 text-blue-400',
    info: 'bg-green-500/20 text-green-400',
    warn: 'bg-yellow-500/20 text-yellow-400',
    error: 'bg-red-500/20 text-red-400',
  };

  const filters: { label: string; value: LogLevel | 'all' }[] = [
    { label: 'All', value: 'all' },
    { label: 'Info', value: 'info' },
    { label: 'Debug', value: 'debug' },
    { label: 'Warn', value: 'warn' },
    { label: 'Error', value: 'error' },
  ];

  return (
    <div className={cn(className, "flex flex-col")}>
      {/* Toolbar */}
      <div className="flex items-center gap-2 mb-2">
        {filters.map(f => (
          <button
            key={f.value}
            onClick={() => setFilter(f.value)}
            className={cn(
              "px-2 py-0.5 text-xs rounded transition-colors",
              filter === f.value
                ? "bg-ramp-grey-700 text-foreground"
                : "text-muted-foreground hover:text-foreground hover:bg-ramp-grey-800"
            )}
          >
            {f.label}
          </button>
        ))}
        <div className="flex-1" />
        <button
          onClick={() => setAutoScroll(!autoScroll)}
          className={cn(
            "px-2 py-0.5 text-xs rounded transition-colors",
            autoScroll
              ? "bg-ramp-grey-700 text-foreground"
              : "text-muted-foreground hover:text-foreground"
          )}
        >
          Auto-scroll {autoScroll ? 'ON' : 'OFF'}
        </button>
        <button
          onClick={() => setLogs([])}
          className="px-2 py-0.5 text-xs rounded text-muted-foreground hover:text-foreground hover:bg-ramp-grey-800 transition-colors"
        >
          Clear
        </button>
      </div>

      {/* Log entries */}
      <div ref={scrollRef} className="flex-1 bg-background/50 rounded-md p-3 text-xs font-mono overflow-auto space-y-0.5 min-h-0">
        {filteredLogs.length === 0 ? (
          <div className="text-muted-foreground italic p-2">
            {filter === 'all' ? 'No log entries yet. Run a flow to see debug output.' : `No ${filter} entries.`}
          </div>
        ) : (
          filteredLogs.map((entry, i) => (
            <div key={i} className="flex items-start gap-2 py-0.5 hover:bg-ramp-grey-800/50 rounded px-1 transition-colors">
              <span className="text-muted-foreground shrink-0 w-20 truncate" title={entry.timestamp}>
                {new Date(entry.timestamp).toLocaleTimeString()}
              </span>
              <span className={cn("shrink-0 px-1 rounded text-[10px] font-semibold uppercase", levelBadgeColors[entry.level])}>
                {entry.level}
              </span>
              <span className="text-muted-foreground shrink-0 w-28 truncate" title={entry.source}>
                [{entry.source}]
              </span>
              <span className={cn("break-all", levelColors[entry.level])}>
                {entry.message}
              </span>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
