import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { Toaster } from './components/ui/sonner';
import { Dashboard } from './components/dashboard';
import QuantPage from './pages/quant';
import OptimizationPage from './pages/optimization';
import FinLLMPage from './pages/finllm';
import BacktestPage from './pages/backtest';
import ResultPage from './pages/result';
import ThirdFiPage from './pages/thirdfi';
import DeFiIntelligencePage from './pages/defi-intelligence';
import EuropeanStocksPage from './pages/european-stocks';
import AiFinanceTeamPage from './pages/ai-finance-team';
import ResearchSuitePage from './pages/research-suite';
import EarningsCalendarPage from './pages/earnings-calendar';
import InsiderTradesPage from './pages/insider-trades';
import EventStudyPage from './pages/event-study';
import FinLLMSentimentPage from './pages/finllm-sentiment';
import MLTrainerPage from './pages/ml-trainer';
import SignalLabPage from './pages/signal-lab';
import FeatureStudioPage from './pages/feature-studio';
import RiskManagerPage from './pages/risk-manager';
import ExecutionSimulatorPage from './pages/execution-simulator';
import OptionsLabPage from './pages/options-lab';
import MarketScannerPage from './pages/market-scanner';
import { Layout } from './components/Layout';
import { Desktop } from './components/os/Desktop';

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Desktop />} />
        <Route path="/flow" element={<Layout />} />
        <Route path="/earnings-calendar" element={<EarningsCalendarPage />} />
        <Route path="/research-suite" element={<ResearchSuitePage />} />
        <Route path="/finance-team" element={<AiFinanceTeamPage />} />
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/quant" element={<QuantPage />} />
        <Route path="/optimization" element={<OptimizationPage />} />
        <Route path="/finllm" element={<FinLLMPage />} />
        <Route path="/backtest" element={<BacktestPage />} />
        <Route path="/result/:id" element={<ResultPage />} />
        <Route path="/thirdfi" element={<ThirdFiPage />} />
        <Route path="/defi-intelligence" element={<DeFiIntelligencePage />} />
        <Route path="/european-stocks" element={<EuropeanStocksPage />} />
        <Route path="/insider-trades" element={<InsiderTradesPage />} />
        <Route path="/event-study" element={<EventStudyPage />} />
        <Route path="/finllm-sentiment" element={<FinLLMSentimentPage />} />
        <Route path="/ml-trainer" element={<MLTrainerPage />} />
        <Route path="/signal-lab" element={<SignalLabPage />} />
        <Route path="/feature-studio" element={<FeatureStudioPage />} />
        <Route path="/risk-manager" element={<RiskManagerPage />} />
        <Route path="/execution-simulator" element={<ExecutionSimulatorPage />} />
        <Route path="/options-lab" element={<OptionsLabPage />} />
        <Route path="/market-scanner" element={<MarketScannerPage />} />
      </Routes>
      <Toaster />
    </BrowserRouter>
  );
}
