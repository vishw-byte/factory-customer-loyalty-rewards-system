import React from 'react';
import { useParams, Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { ArrowLeft, Award } from 'lucide-react';
import { Card } from '../../components/ui/Card';
import { StatusBadge } from '../../components/ui/StatusBadge';
import { rewardService } from '../../services/rewardService';

export const RewardDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();

  const { data: reward, isLoading } = useQuery({
    queryKey: ['reward', id],
    queryFn: () => rewardService.getReward(id!),
    enabled: !!id,
  });

  if (isLoading) {
    return (
      <div className="space-y-6">
        <div className="h-8 bg-slate-900 rounded w-1/4 animate-pulse" />
        <div className="h-48 bg-slate-900 rounded-xl animate-pulse" />
      </div>
    );
  }

  if (!reward) {
    return (
      <div className="text-center py-16 text-slate-400">
        <p className="text-base font-semibold">Reward not found.</p>
        <Link to="/rewards" className="mt-4 inline-block text-blue-400 hover:underline text-sm">
          Return to Rewards
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <Link
        to="/rewards"
        className="inline-flex items-center gap-2 text-xs text-slate-400 hover:text-slate-200 transition-colors"
      >
        <ArrowLeft size={16} />
        <span>Back to Rewards Catalog</span>
      </Link>

      <Card className="border-slate-800 bg-slate-900 p-6 space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-slate-800">
          <div>
            <div className="flex items-center gap-3">
              <h2 className="text-2xl font-bold text-white tracking-tight">
                {reward.name}
              </h2>
              <StatusBadge status={reward.status} />
            </div>
            <p className="text-xs text-slate-500 font-mono mt-1">
              UUID: {reward.id}
            </p>
          </div>

          <div className="flex items-center gap-2 bg-amber-500/10 border border-amber-500/20 px-4 py-2 rounded-xl text-amber-400 font-bold text-lg">
            <Award size={20} />
            <span>{reward.points_required.toLocaleString()} Points</span>
          </div>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-xs font-mono">
          <div className="bg-slate-950 border border-slate-800 p-3.5 rounded-xl">
            <span className="text-slate-500 block uppercase text-[10px]">Available Stock</span>
            <span
              className={`text-base font-bold mt-1 block ${
                reward.stock_quantity > 0 ? 'text-emerald-400' : 'text-red-400'
              }`}
            >
              {reward.stock_quantity.toLocaleString()} units
            </span>
          </div>

          <div className="bg-slate-950 border border-slate-800 p-3.5 rounded-xl">
            <span className="text-slate-500 block uppercase text-[10px]">Total Redeemed</span>
            <span className="text-base font-bold text-slate-200 mt-1 block">
              {reward.redeemed_count.toLocaleString()} times
            </span>
          </div>

          <div className="bg-slate-950 border border-slate-800 p-3.5 rounded-xl">
            <span className="text-slate-500 block uppercase text-[10px]">Catalog Entry</span>
            <span className="text-slate-200 font-medium text-xs mt-1 block">
              {new Date(reward.created_at).toLocaleDateString()}
            </span>
          </div>

          <div className="bg-slate-950 border border-slate-800 p-3.5 rounded-xl">
            <span className="text-slate-500 block uppercase text-[10px]">Last Updated</span>
            <span className="text-slate-200 font-medium text-xs mt-1 block">
              {new Date(reward.updated_at).toLocaleDateString()}
            </span>
          </div>
        </div>

        {reward.description && (
          <div className="pt-4 border-t border-slate-800">
            <h4 className="text-xs uppercase font-semibold text-slate-400">Description</h4>
            <p className="text-sm text-slate-300 mt-1 leading-relaxed">{reward.description}</p>
          </div>
        )}
      </Card>
    </div>
  );
};
