import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import {
  Package,
  Boxes,
  QrCode,
  CheckCircle2,
  Gift,
  Truck,
  Clock,
  CheckCheck,
  ShieldCheck,
  ArrowRight,
  RefreshCw,
  Plus,
} from 'lucide-react';
import { Card } from '../../components/ui/Card';
import { Button } from '../../components/ui/Button';
import { StatusBadge } from '../../components/ui/StatusBadge';
import { productService } from '../../services/productService';
import { batchService } from '../../services/batchService';
import { codeService } from '../../services/codeService';
import { rewardService } from '../../services/rewardService';
import { redemptionService } from '../../services/redemptionService';
import { checkHealth } from '../../services/api';

export const DashboardPage: React.FC = () => {
  // Query actual backend statistics
  const { data: health } = useQuery({
    queryKey: ['system-health'],
    queryFn: checkHealth,
  });

  const { data: productsData, isLoading: loadingProducts, refetch: refetchProducts } = useQuery({
    queryKey: ['dashboard-products'],
    queryFn: () => productService.listProducts({ page_size: 1 }),
  });

  const { data: batchesData, isLoading: loadingBatches, refetch: refetchBatches } = useQuery({
    queryKey: ['dashboard-batches'],
    queryFn: () => batchService.listBatches({ page_size: 1 }),
  });

  const { data: codesData, isLoading: loadingCodes, refetch: refetchCodes } = useQuery({
    queryKey: ['dashboard-codes'],
    queryFn: () => codeService.listCodes({ page_size: 1 }),
  });

  const { data: claimedCodesData, isLoading: loadingClaimed, refetch: refetchClaimed } = useQuery({
    queryKey: ['dashboard-claimed-codes'],
    queryFn: () => codeService.listCodes({ page_size: 1, status: 'REDEEMED' }),
  });

  const { data: rewardsData, isLoading: loadingRewards, refetch: refetchRewards } = useQuery({
    queryKey: ['dashboard-rewards'],
    queryFn: () => rewardService.listRewards({ page_size: 1 }),
  });

  const { data: redemptionsData, isLoading: loadingRedemptions, refetch: refetchRedemptions } = useQuery({
    queryKey: ['dashboard-redemptions'],
    queryFn: () => redemptionService.listRedemptions({ page_size: 1 }),
  });

  const { data: pendingRedemptionsData, isLoading: loadingPending, refetch: refetchPending } = useQuery({
    queryKey: ['dashboard-pending-redemptions'],
    queryFn: () => redemptionService.listRedemptions({ page_size: 1, status: 'PENDING' }),
  });

  const { data: deliveredRedemptionsData, isLoading: loadingDelivered, refetch: refetchDelivered } = useQuery({
    queryKey: ['dashboard-delivered-redemptions'],
    queryFn: () => redemptionService.listRedemptions({ page_size: 1, status: 'DELIVERED' }),
  });

  // Recent Redemptions activity feed
  const { data: recentRedemptions, isLoading: loadingRecent } = useQuery({
    queryKey: ['dashboard-recent-redemptions'],
    queryFn: () => redemptionService.listRedemptions({ page: 1, page_size: 5 }),
  });

  const handleRefreshAll = () => {
    refetchProducts();
    refetchBatches();
    refetchCodes();
    refetchClaimed();
    refetchRewards();
    refetchRedemptions();
    refetchPending();
    refetchDelivered();
  };

  const statCards = [
    {
      title: 'Catalog Products',
      value: productsData?.total ?? 0,
      loading: loadingProducts,
      icon: Package,
      color: 'text-blue-400 bg-blue-500/10 border-blue-500/20',
      to: '/products',
    },
    {
      title: 'Production Batches',
      value: batchesData?.total ?? 0,
      loading: loadingBatches,
      icon: Boxes,
      color: 'text-indigo-400 bg-indigo-500/10 border-indigo-500/20',
      to: '/batches',
    },
    {
      title: 'Generated Codes',
      value: codesData?.total ?? 0,
      loading: loadingCodes,
      icon: QrCode,
      color: 'text-teal-400 bg-teal-500/10 border-teal-500/20',
      to: '/codes',
    },
    {
      title: 'Codes Claimed',
      value: claimedCodesData?.total ?? 0,
      loading: loadingClaimed,
      icon: CheckCircle2,
      color: 'text-purple-400 bg-purple-500/10 border-purple-500/20',
      to: '/codes?status=REDEEMED',
    },
    {
      title: 'Available Rewards',
      value: rewardsData?.total ?? 0,
      loading: loadingRewards,
      icon: Gift,
      color: 'text-emerald-400 bg-emerald-500/10 border-emerald-500/20',
      to: '/rewards',
    },
    {
      title: 'Total Redemptions',
      value: redemptionsData?.total ?? 0,
      loading: loadingRedemptions,
      icon: Truck,
      color: 'text-amber-400 bg-amber-500/10 border-amber-500/20',
      to: '/redemptions',
    },
    {
      title: 'Pending Fulfillment',
      value: pendingRedemptionsData?.total ?? 0,
      loading: loadingPending,
      icon: Clock,
      color: 'text-orange-400 bg-orange-500/10 border-orange-500/20',
      to: '/redemptions?status=PENDING',
    },
    {
      title: 'Delivered Orders',
      value: deliveredRedemptionsData?.total ?? 0,
      loading: loadingDelivered,
      icon: CheckCheck,
      color: 'text-cyan-400 bg-cyan-500/10 border-cyan-500/20',
      to: '/redemptions?status=DELIVERED',
    },
  ];

  return (
    <div className="space-y-8">
      {/* Title & Actions Bar */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl sm:text-2xl font-bold tracking-tight text-white">
            Manufacturing &amp; Loyalty Overview
          </h2>
          <p className="text-xs sm:text-sm text-slate-400 mt-1">
            Real-time telemetry and management controls powered by FastAPI backend
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <Button
            variant="outline"
            size="sm"
            onClick={handleRefreshAll}
            className="flex items-center gap-2"
          >
            <RefreshCw size={14} />
            <span>Refresh</span>
          </Button>
          <Link to="/products">
            <Button size="sm" className="flex items-center gap-1.5">
              <Plus size={16} />
              <span>New Product</span>
            </Button>
          </Link>
        </div>
      </div>

      {/* KPI Stats Grid */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {statCards.map((stat) => (
          <Link key={stat.title} to={stat.to} className="group">
            <Card className="h-full border-slate-800 bg-slate-900 group-hover:border-slate-700 transition-all p-4">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-400 truncate">
                  {stat.title}
                </span>
                <div className={`p-2 rounded-lg border ${stat.color}`}>
                  <stat.icon size={16} />
                </div>
              </div>
              <div className="mt-3">
                {stat.loading ? (
                  <div className="h-7 bg-slate-800 rounded w-16 animate-pulse" />
                ) : (
                  <span className="text-2xl font-bold text-white tracking-tight">
                    {stat.value.toLocaleString()}
                  </span>
                )}
              </div>
            </Card>
          </Link>
        ))}
      </div>

      {/* Security Architecture & Health Status Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        <Card className="border-blue-900/40 bg-blue-950/20 p-5 flex items-start gap-4">
          <div className="p-3 bg-blue-500/10 text-blue-400 rounded-xl border border-blue-500/20 shrink-0">
            <ShieldCheck size={22} />
          </div>
          <div>
            <h4 className="text-sm font-semibold text-blue-400">
              Zero-Plaintext Code Security
            </h4>
            <p className="text-xs text-slate-300 mt-1.5 leading-relaxed">
              Codes are stored strictly as HMAC-SHA256 digests. The administrative client
              never receives or stores plaintext codes.
            </p>
          </div>
        </Card>

        <Card className="border-emerald-900/40 bg-emerald-950/20 p-5 flex items-start gap-4">
          <div className="p-3 bg-emerald-500/10 text-emerald-400 rounded-xl border border-emerald-500/20 shrink-0">
            <CheckCheck size={22} />
          </div>
          <div>
            <h4 className="text-sm font-semibold text-emerald-400">
              Append-Only Ledger &amp; Invariants
            </h4>
            <p className="text-xs text-slate-300 mt-1.5 leading-relaxed">
              Wallets follow application append-only records. PostgreSQL partial unique
              index enforces single-refund uniqueness per redemption.
            </p>
          </div>
        </Card>

        <Card className="border-slate-800 bg-slate-900 p-5 flex items-start gap-4">
          <div className="p-3 bg-slate-800 text-slate-400 rounded-xl border border-slate-700 shrink-0">
            <Boxes size={22} />
          </div>
          <div>
            <h4 className="text-sm font-semibold text-slate-200">
              Live Runtime Health (Live /health)
            </h4>
            <p className="text-xs text-slate-400 mt-1 font-mono">
              Status: <span className="text-emerald-400">{health?.status || 'Active'}</span>
            </p>
            <p className="text-xs text-slate-400 font-mono mt-0.5">
              Version: {health?.version || '1.0.0'} &bull; {health?.environment || 'production'}
            </p>
          </div>
        </Card>
      </div>

      {/* Recent Redemptions Table Feed */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-base font-bold text-white">Recent Redemptions</h3>
            <p className="text-xs text-slate-400 mt-0.5">
              Latest customer reward orders awaiting processing or delivery
            </p>
          </div>
          <Link
            to="/redemptions"
            className="flex items-center gap-1.5 text-xs font-semibold text-blue-400 hover:text-blue-300 transition-colors"
          >
            <span>View All Orders</span>
            <ArrowRight size={14} />
          </Link>
        </div>

        {loadingRecent ? (
          <div className="h-32 bg-slate-900 border border-slate-800 rounded-xl animate-pulse" />
        ) : !recentRedemptions?.items || recentRedemptions.items.length === 0 ? (
          <Card className="text-center py-10 text-slate-400 text-xs">
            No redemptions recorded yet.
          </Card>
        ) : (
          <div className="overflow-x-auto bg-slate-900 border border-slate-800 rounded-xl">
            <table className="w-full text-left text-xs text-slate-200">
              <thead className="bg-slate-950/80 text-slate-400 uppercase font-semibold tracking-wider border-b border-slate-800">
                <tr>
                  <th className="py-3 px-4">Order ID</th>
                  <th className="py-3 px-4">Customer</th>
                  <th className="py-3 px-4">Reward</th>
                  <th className="py-3 px-4">Points</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4 text-right">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/80">
                {recentRedemptions.items.map((r) => (
                  <tr
                    key={r.id}
                    className="hover:bg-slate-800/40 transition-colors cursor-pointer"
                  >
                    <td className="py-3 px-4 font-mono text-[11px] text-blue-400">
                      <Link to={`/redemptions/${r.id}`}>
                        {r.id.substring(0, 8)}...
                      </Link>
                    </td>
                    <td className="py-3 px-4 text-slate-300">
                      {r.customer_email || '—'}
                    </td>
                    <td className="py-3 px-4 font-medium text-slate-100">
                      {r.reward_name}
                    </td>
                    <td className="py-3 px-4 text-amber-400 font-semibold">
                      {r.points_spent} pts
                    </td>
                    <td className="py-3 px-4">
                      <StatusBadge status={r.status} />
                    </td>
                    <td className="py-3 px-4 text-right text-slate-400">
                      {new Date(r.created_at).toLocaleDateString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
