import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { Layout } from './components/layout';
import { Toaster } from './components/ui/sonner';
import Dashboard from './components/dashboard';
import QuantPage from './pages/quant';
import OptimizationPage from './pages/optimization';
import FinLLMPage from './pages/finllm';
import BacktestPage from './pages/backtest';
import ResultPage from './pages/result';
import FlowPage from './pages/flow';

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<><Layout /><Toaster /></>} />
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/quant" element={<QuantPage />} />
        <Route path="/optimization" element={<OptimizationPage />} />
        <Route path="/finllm" element={<FinLLMPage />} />
        <Route path="/backtest" element={<BacktestPage />} />
        <Route path="/result/:id" element={<ResultPage />} />
        <Route path="/flow" element={<FlowPage />} />
      </Routes>
      <Toaster />
    </BrowserRouter>
  );
}
