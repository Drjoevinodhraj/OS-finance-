import { useFlowContext } from '@/contexts/flow-context';
import { cn } from '@/lib/utils';
import { useReactFlow } from '@xyflow/react';
import { AlertTriangle, CheckCircle, Info, XCircle } from 'lucide-react';
import { useEffect, useState } from 'react';

interface ProblemsTabProps {
  className?: string;
}

interface Problem {
  type: 'error' | 'warning' | 'info';
  message: string;
  nodeId?: string;
  nodeName?: string;
}

const VALID_START_NODES = ['portfolio-start-node', 'stock-analyzer-node'];
const VALID_END_NODES = ['investment-report-node', 'json-output-node'];

export function ProblemsTab({ className }: ProblemsTabProps) {
  const { currentFlowId } = useFlowContext();
  const { getNodes, getEdges } = useReactFlow();
  const [problems, setProblems] = useState<Problem[]>([]);

  useEffect(() => {
    const nodes = getNodes();
    const edges = getEdges();
    const issues: Problem[] = [];

    if (nodes.length === 0) {
      issues.push({
        type: 'info',
        message: 'Flow is empty. Add nodes from the component palette to build a workflow.',
      });
      setProblems(issues);
      return;
    }

    // Check for disconnected nodes (no edges connected)
    const connectedNodeIds = new Set<string>();
    edges.forEach(edge => {
      connectedNodeIds.add(edge.source);
      connectedNodeIds.add(edge.target);
    });

    nodes.forEach(node => {
      if (!connectedNodeIds.has(node.id)) {
        const name = (node.data as any)?.name || node.type || node.id;
        issues.push({
          type: 'warning',
          message: `Node "${name}" is not connected to any other nodes`,
          nodeId: node.id,
          nodeName: name,
        });
      }
    });

    // Check for missing start node
    const hasStartNode = nodes.some(n => VALID_START_NODES.includes(n.type || ''));
    if (!hasStartNode) {
      issues.push({
        type: 'warning',
        message: 'No start node (Portfolio Start or Stock Analyzer) in the flow',
      });
    }

    // Check for missing end node
    const hasEndNode = nodes.some(n => VALID_END_NODES.includes(n.type || ''));
    if (!hasEndNode) {
      issues.push({
        type: 'info',
        message: 'No end node (Investment Report or JSON Output) in the flow - results may not be captured',
      });
    }

    // Check for orphaned analyst nodes with no path to end
    const endNodeIds = new Set(
      nodes.filter(n => VALID_END_NODES.includes(n.type || '')).map(n => n.id)
    );
    const startNodeIds = new Set(
      nodes.filter(n => VALID_START_NODES.includes(n.type || '')).map(n => n.id)
    );

    // Build adjacency list
    const outgoingEdges: Record<string, string[]> = {};
    const incomingEdges: Record<string, string[]> = {};
    edges.forEach(edge => {
      if (!outgoingEdges[edge.source]) outgoingEdges[edge.source] = [];
      outgoingEdges[edge.source].push(edge.target);
      if (!incomingEdges[edge.target]) incomingEdges[edge.target] = [];
      incomingEdges[edge.target].push(edge.source);
    });

    // Find nodes reachable from any start node
    const reachableFromStart = new Set<string>();
    const queue = [...startNodeIds];
    while (queue.length > 0) {
      const current = queue.shift()!;
      if (reachableFromStart.has(current)) continue;
      reachableFromStart.add(current);
      (outgoingEdges[current] || []).forEach(next => queue.push(next));
    }

    // Find nodes that can reach any end node (reverse BFS)
    const canReachEnd = new Set<string>();
    const reverseQueue = [...endNodeIds];
    while (reverseQueue.length > 0) {
      const current = reverseQueue.shift()!;
      if (canReachEnd.has(current)) continue;
      canReachEnd.add(current);
      (incomingEdges[current] || []).forEach(prev => reverseQueue.push(prev));
    }

    nodes.forEach(node => {
      if (connectedNodeIds.has(node.id)) {
        const name = (node.data as any)?.name || node.type || node.id;

        if (!reachableFromStart.has(node.id) && startNodeIds.size > 0) {
          issues.push({
            type: 'warning',
            message: `Node "${name}" is not reachable from any start node`,
            nodeId: node.id,
            nodeName: name,
          });
        }

        if (!canReachEnd.has(node.id) && endNodeIds.size > 0) {
          issues.push({
            type: 'warning',
            message: `Node "${name}" has no path to an end node`,
            nodeId: node.id,
            nodeName: name,
          });
        }
      }
    });

    // Check for missing model selection on analyst nodes
    nodes.forEach(node => {
      if (node.type === 'agent-node') {
        const name = (node.data as any)?.name || node.id;
        const selectedModel = (node.data as any)?.selectedModel;
        if (!selectedModel) {
          issues.push({
            type: 'warning',
            message: `Agent "${name}" has no model selected`,
            nodeId: node.id,
            nodeName: name,
          });
        }
      }
    });

    setProblems(issues);
  }, [currentFlowId, getNodes, getEdges]);

  // Re-validate every 3 seconds
  useEffect(() => {
    const interval = setInterval(() => {
      const nodes = getNodes();
      const edges = getEdges();
      const issues: Problem[] = [];

      if (nodes.length === 0) {
        issues.push({
          type: 'info',
          message: 'Flow is empty. Add nodes from the component palette to build a workflow.',
        });
        setProblems(issues);
        return;
      }

      // Re-run validation logic
      const connectedNodeIds = new Set<string>();
      edges.forEach(edge => {
        connectedNodeIds.add(edge.source);
        connectedNodeIds.add(edge.target);
      });

      nodes.forEach(node => {
        if (!connectedNodeIds.has(node.id)) {
          const name = (node.data as any)?.name || node.type || node.id;
          issues.push({
            type: 'warning',
            message: `Node "${name}" is not connected to any other nodes`,
            nodeId: node.id,
            nodeName: name,
          });
        }
      });

      nodes.forEach(node => {
        if (node.type === 'agent-node') {
          const name = (node.data as any)?.name || node.id;
          if (!(node.data as any)?.selectedModel) {
            issues.push({
              type: 'warning',
              message: `Agent "${name}" has no model selected`,
              nodeId: node.id,
              nodeName: name,
            });
          }
        }
      });

      setProblems(issues);
    }, 3000);

    return () => clearInterval(interval);
  }, [currentFlowId, getNodes, getEdges]);

  const iconMap = {
    error: <XCircle size={14} className="text-red-400 shrink-0 mt-0.5" />,
    warning: <AlertTriangle size={14} className="text-yellow-400 shrink-0 mt-0.5" />,
    info: <Info size={14} className="text-blue-400 shrink-0 mt-0.5" />,
  };

  const countByType = {
    error: problems.filter(p => p.type === 'error').length,
    warning: problems.filter(p => p.type === 'warning').length,
    info: problems.filter(p => p.type === 'info').length,
  };

  return (
    <div className={cn(className, "flex flex-col")}>
      {/* Summary bar */}
      <div className="flex items-center gap-3 mb-2 text-xs text-muted-foreground">
        <span>{problems.length} problem{problems.length !== 1 ? 's' : ''}</span>
        {countByType.error > 0 && <span className="text-red-400">{countByType.error} error{countByType.error !== 1 ? 's' : ''}</span>}
        {countByType.warning > 0 && <span className="text-yellow-400">{countByType.warning} warning{countByType.warning !== 1 ? 's' : ''}</span>}
        {countByType.info > 0 && <span className="text-blue-400">{countByType.info} info</span>}
      </div>

      {/* Problem list */}
      <div className="flex-1 bg-background/50 rounded-md p-2 text-sm overflow-auto min-h-0 space-y-0.5">
        {problems.length === 0 ? (
          <div className="flex items-center gap-2 p-3 text-green-400">
            <CheckCircle size={16} />
            <span>No problems detected</span>
          </div>
        ) : (
          problems.map((problem, i) => (
            <div
              key={i}
              className="flex items-start gap-2 p-1.5 rounded hover:bg-ramp-grey-800/50 transition-colors"
            >
              {iconMap[problem.type]}
              <div className="flex-1 min-w-0">
                <span className="text-foreground">{problem.message}</span>
                {problem.nodeName && (
                  <span className="text-muted-foreground ml-1 text-xs">
                    ({problem.nodeName})
                  </span>
                )}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
