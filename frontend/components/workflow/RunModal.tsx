'use client';

import { useState } from 'react';
import { X, Play } from 'lucide-react';
import { Button } from '../ui/Button';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { runWorkflow } from '@/lib/api';
import { toast } from 'sonner';

interface RunModalProps {
  open: boolean;
  name: string;
  onClose: () => void;
  onDone: (id: string) => void;
}

export function RunModal({ open, name, onClose, onDone }: RunModalProps) {
  const [company, setCompany] = useState('');
  const [ticker, setTicker] = useState('');
  const [rawCsv, setRawCsv] = useState('');
  const [extraJson, setExtraJson] = useState('{\n  "budgeted_revenue": 120000\n}');
  const [mode, setMode] = useState('full');
  const [role, setRole] = useState('');
  const [skipSteps, setSkipSteps] = useState('');

  const qc = useQueryClient();

  const { mutate, isPending } = useMutation({
    mutationFn: () => {
      let extra = {};
      try { extra = extraJson ? JSON.parse(extraJson) : {}; } catch { /* ignore */ }
      return runWorkflow(name, {
        company: company || undefined,
        ticker: ticker || undefined,
        raw_csv: rawCsv || undefined,
        extra_data: extra,
        mode,
        role: role || undefined,
        skip_steps: skipSteps || undefined,
      });
    },
    onSuccess: (data) => {
      toast.success(`Workflow ${data.status}`);
      qc.invalidateQueries({ queryKey: ['results'] });
      onDone(data.workflow_id);
      onClose();
    },
    onError: (err: Error) => toast.error(err.message),
  });

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60" onClick={onClose}>
      <div className="bg-surface-800 border border-surface-700 rounded-xl p-6 w-full max-w-lg max-h-[85vh] overflow-y-auto" onClick={e => e.stopPropagation()}>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold text-white">Run: {name}</h2>
          <button onClick={onClose} className="text-gray-400 hover:text-white"><X className="w-5 h-5" /></button>
        </div>

        <div className="space-y-3">
          <div>
            <label className="block text-xs text-gray-400 mb-1">Company</label>
            <input value={company} onChange={e => setCompany(e.target.value)} placeholder="Acme Corp" className="w-full bg-surface-900 border border-surface-700 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500" />
          </div>
          <div>
            <label className="block text-xs text-gray-400 mb-1">Ticker <span className="text-gray-600">(research)</span></label>
            <input value={ticker} onChange={e => setTicker(e.target.value)} placeholder="AAPL" className="w-full bg-surface-900 border border-surface-700 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500" />
          </div>
          <div>
            <label className="block text-xs text-gray-400 mb-1">CSV Data</label>
            <textarea value={rawCsv} onChange={e => setRawCsv(e.target.value)} rows={3} placeholder="date,product,region,amount,quantity,customer_type&#10;2024-01-01,Widget Pro,NA,120000,10,Enterprise" className="w-full bg-surface-900 border border-surface-700 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500 font-mono resize-y" />
          </div>
          <div>
            <label className="block text-xs text-gray-400 mb-1">Extra Data (JSON)</label>
            <textarea value={extraJson} onChange={e => setExtraJson(e.target.value)} rows={3} className="w-full bg-surface-900 border border-surface-700 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500 font-mono resize-y" />
          </div>
          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="block text-xs text-gray-400 mb-1">Mode</label>
              <select value={mode} onChange={e => setMode(e.target.value)} className="w-full bg-surface-900 border border-surface-700 rounded-lg px-3 py-2 text-sm text-white">
                <option value="full">Full</option>
                <option value="single-role">Single Role</option>
                <option value="partial">Partial</option>
              </select>
            </div>
            <div>
              <label className="block text-xs text-gray-400 mb-1">Role</label>
              <input value={role} onChange={e => setRole(e.target.value)} placeholder="revenue-analyst" className="w-full bg-surface-900 border border-surface-700 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500" />
            </div>
            <div>
              <label className="block text-xs text-gray-400 mb-1">Skip Steps</label>
              <input value={skipSteps} onChange={e => setSkipSteps(e.target.value)} placeholder="delivery" className="w-full bg-surface-900 border border-surface-700 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500" />
            </div>
          </div>
        </div>

        <div className="flex gap-3 mt-6">
          <Button onClick={() => mutate()} disabled={isPending} variant="primary" className="flex-1 justify-center">
            {isPending ? 'Running...' : <><Play className="w-4 h-4" /> Run Workflow</>}
          </Button>
          <Button onClick={onClose} variant="secondary">Cancel</Button>
        </div>
      </div>
    </div>
  );
}
