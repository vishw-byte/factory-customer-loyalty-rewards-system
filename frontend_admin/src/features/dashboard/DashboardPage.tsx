import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { Card } from '../../components/ui/Card';
import { checkHealth } from '../../services/api';
import { Activity, ShieldCheck, Database, Layers } from 'lucide-react';

export const DashboardPage: React.FC = () => {
  const { data: health, isLoading, isError } = useQuery({
    queryKey: ['system-health'],
    queryFn: checkHealth,
    retry: 1,
    refetchInterval: 30000,
  });

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold tracking-tight text-white">System Foundation Dashboard</h2>
        <p className="text-slate-400 text-sm mt-1">
          Phase 1 Foundation &bull; Backend Connectivity &amp; Micro-frontend Infrastructure
        </p>
      </div>

      {/* KPI / Metric Summary Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-5">
        <Card className="flex items-center gap-4">
          <div className="p-3 bg-blue-500/10 text-blue-400 rounded-lg">
            <Activity size={24} />
          </div>
          <div>
            <div className="text-xs font-medium text-slate-400">API Health Status</div>
            <div className="text-lg font-semibold text-white mt-0.5">
              {isLoading ? (
                <span className="text-slate-500">Checking...</span>
              ) : isError ? (
                <span className="text-amber-500">Standby (Backend Offline)</span>
              ) : (
                <span className="text-emerald-400 capitalize">{health?.status}</span>
              )}
            </div>
          </div>
        </Card>

        <Card className="flex items-center gap-4">
          <div className="p-3 bg-emerald-500/10 text-emerald-400 rounded-lg">
            <ShieldCheck size={24} />
          </div>
          <div>
            <div className="text-xs font-medium text-slate-400">Security Architecture</div>
            <div className="text-lg font-semibold text-white mt-0.5">Keyed HMAC-SHA256</div>
          </div>
        </Card>

        <Card className="flex items-center gap-4">
          <div className="p-3 bg-indigo-500/10 text-indigo-400 rounded-lg">
            <Database size={24} />
          </div>
          <div>
            <div className="text-xs font-medium text-slate-400">Database Engine</div>
            <div className="text-lg font-semibold text-white mt-0.5">PostgreSQL 15+</div>
          </div>
        </Card>

        <Card className="flex items-center gap-4">
          <div className="p-3 bg-amber-500/10 text-amber-400 rounded-lg">
            <Layers size={24} />
          </div>
          <div>
            <div className="text-xs font-medium text-slate-400">Ledger Model</div>
            <div className="text-lg font-semibold text-white mt-0.5">Append-Only Invariant</div>
          </div>
        </Card>
      </div>

      {/* Overview Notice */}
      <Card className="border-blue-900/40 bg-blue-950/20">
        <h3 className="text-base font-semibold text-blue-400">Phase 1 Foundation Ready</h3>
        <p className="text-sm text-slate-300 mt-2 leading-relaxed">
          The administrative web portal scaffolding is active. It connects to the FastAPI backend using TanStack React Query,
          with Tailwind CSS styling and modular feature architecture. Complete business modules (Products, Batches, Redemptions, Fraud)
          will be initialized in subsequent phases per the implementation plan.
        </p>
      </Card>
    </div>
  );
};
