'use client';

import { Play, Calendar, Settings } from 'lucide-react';
import { Badge } from '../ui/Badge';
import { Button } from '../ui/Button';
import { Card } from '../ui/Card';

interface WorkflowCardProps {
  name: string;
  description: string;
  isRole?: boolean;
  onRun: () => void;
}

export function WorkflowCard({ name, description, isRole, onRun }: WorkflowCardProps) {
  return (
    <Card hoverable>
      <div className="flex items-start justify-between mb-3">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <h3 className="text-lg font-semibold text-white truncate">{name}</h3>
            <Badge variant={isRole ? 'warning' : 'primary'}>{isRole ? 'role' : 'workflow'}</Badge>
          </div>
          <p className="text-sm text-gray-400 line-clamp-2">{description}</p>
        </div>
      </div>
      <div className="flex gap-2 mt-4">
        <Button onClick={onRun} variant="primary" className="flex-1">
          <Play className="w-4 h-4" /> Run
        </Button>
        <Button variant="secondary"><Calendar className="w-4 h-4" /></Button>
        <Button variant="ghost"><Settings className="w-4 h-4" /></Button>
      </div>
    </Card>
  );
}
