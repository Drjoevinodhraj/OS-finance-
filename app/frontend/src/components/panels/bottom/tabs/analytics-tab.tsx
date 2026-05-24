import { AnalyticsPanel } from '@/components/charts/analytics-panel';
import { useFlowContext } from '@/contexts/flow-context';
import { useNodeContext } from '@/contexts/node-context';
import { cn } from '@/lib/utils';

interface AnalyticsTabProps {
  className?: string;
}

export function AnalyticsTab({ className }: AnalyticsTabProps) {
  const { currentFlowId } = useFlowContext();
  const { getAgentNodeDataForFlow, getOutputNodeDataForFlow } = useNodeContext();

  const flowId = currentFlowId?.toString() ?? null;
  const agentData = getAgentNodeDataForFlow(flowId);
  const outputData = getOutputNodeDataForFlow(flowId);

  const backtestAgent = agentData['backtest'];
  const backtestResults = backtestAgent?.backtestResults || [];

  const backtestMetrics = outputData?.performance_metrics;

  return (
    <div className={cn("h-full", className)}>
      <AnalyticsPanel
        backtestResults={backtestResults}
        performanceMetrics={backtestMetrics}
        analystSignals={outputData?.analyst_signals}
      />
    </div>
  );
}
