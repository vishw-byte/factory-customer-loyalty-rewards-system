import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import {
  Plus,
  Edit2,
  Power,
  ExternalLink,
} from 'lucide-react';
import { Button } from '../../components/ui/Button';
import { SearchInput } from '../../components/ui/SearchInput';
import { Pagination } from '../../components/ui/Pagination';
import { StatusBadge } from '../../components/ui/StatusBadge';
import { Modal } from '../../components/ui/Modal';
import { ConfirmDialog } from '../../components/ui/ConfirmDialog';
import { useToast } from '../../components/ui/Toast';
import { rewardService } from '../../services/rewardService';
import { getErrorMessage } from '../../services/api';
import { Reward, RewardCreate, RewardStatus, RewardUpdate } from '../../types';

export const RewardsPage: React.FC = () => {
  const queryClient = useQueryClient();
  const { showSuccess, showError } = useToast();

  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState<RewardStatus | 'ALL'>('ALL');

  // Modals
  const [isCreateOpen, setIsCreateOpen] = useState(false);
  const [editingReward, setEditingReward] = useState<Reward | null>(null);
  const [togglingReward, setTogglingReward] = useState<Reward | null>(null);

  // Form state
  const [formData, setFormData] = useState<RewardCreate>({
    name: '',
    description: '',
    image_url: '',
    points_required: 500,
    stock_quantity: 10,
    status: 'ACTIVE',
  });

  const { data, isLoading } = useQuery({
    queryKey: ['admin-rewards', page, pageSize, search, statusFilter],
    queryFn: () =>
      rewardService.listRewards({
        page,
        page_size: pageSize,
        search: search.trim() || undefined,
        status: statusFilter === 'ALL' ? undefined : statusFilter,
      }),
  });

  // Create mutation
  const createMutation = useMutation({
    mutationFn: (payload: RewardCreate) => rewardService.createReward(payload),
    onSuccess: (newReward) => {
      showSuccess(`Reward "${newReward.name}" created.`);
      setIsCreateOpen(false);
      resetForm();
      queryClient.invalidateQueries({ queryKey: ['admin-rewards'] });
    },
    onError: (err) => {
      showError(getErrorMessage(err));
    },
  });

  // Update mutation
  const updateMutation = useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: RewardUpdate }) =>
      rewardService.updateReward(id, payload),
    onSuccess: () => {
      showSuccess('Reward updated successfully.');
      setEditingReward(null);
      resetForm();
      queryClient.invalidateQueries({ queryKey: ['admin-rewards'] });
    },
    onError: (err) => {
      showError(getErrorMessage(err));
    },
  });

  // Status toggle mutation
  const toggleMutation = useMutation({
    mutationFn: ({ id, status }: { id: string; status: RewardStatus }) =>
      rewardService.updateRewardStatus(id, status),
    onSuccess: (updated) => {
      showSuccess(`Reward status updated to ${updated.status}.`);
      setTogglingReward(null);
      queryClient.invalidateQueries({ queryKey: ['admin-rewards'] });
    },
    onError: (err) => {
      showError(getErrorMessage(err));
    },
  });

  const resetForm = () => {
    setFormData({
      name: '',
      description: '',
      image_url: '',
      points_required: 500,
      stock_quantity: 10,
      status: 'ACTIVE',
    });
  };

  const handleOpenEdit = (r: Reward) => {
    setEditingReward(r);
    setFormData({
      name: r.name,
      description: r.description || '',
      image_url: r.image_url || '',
      points_required: r.points_required,
      stock_quantity: r.stock_quantity,
      status: r.status,
    });
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!formData.name.trim()) {
      showError('Reward name is required.');
      return;
    }
    if (formData.points_required <= 0) {
      showError('Points required must be greater than zero.');
      return;
    }
    if (formData.stock_quantity < 0) {
      showError('Stock quantity cannot be negative.');
      return;
    }

    if (editingReward) {
      updateMutation.mutate({
        id: editingReward.id,
        payload: {
          name: formData.name.trim(),
          description: formData.description?.trim() || null,
          image_url: formData.image_url?.trim() || null,
          points_required: Number(formData.points_required),
          stock_quantity: Number(formData.stock_quantity),
        },
      });
    } else {
      createMutation.mutate({
        ...formData,
        name: formData.name.trim(),
        description: formData.description?.trim() || null,
        image_url: formData.image_url?.trim() || null,
        points_required: Number(formData.points_required),
        stock_quantity: Number(formData.stock_quantity),
      });
    }
  };

  return (
    <div className="space-y-6">
      {/* Title */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white tracking-tight">
            Rewards Catalog Management
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Configure redeemable merchandise, replacement components, and vouchers for customers
          </p>
        </div>

        <Button
          onClick={() => {
            resetForm();
            setIsCreateOpen(true);
          }}
          className="flex items-center gap-1.5"
        >
          <Plus size={16} />
          <span>New Reward</span>
        </Button>
      </div>

      {/* Filters */}
      <div className="flex flex-col sm:flex-row items-center gap-3">
        <SearchInput
          value={search}
          onChange={(val) => {
            setSearch(val);
            setPage(1);
          }}
          placeholder="Search by reward name..."
          className="w-full sm:w-72"
        />

        <div className="flex items-center gap-2 self-start sm:self-auto">
          <span className="text-xs text-slate-500">Status:</span>
          <div className="flex rounded-lg border border-slate-800 bg-slate-900 p-0.5 text-xs">
            {(['ALL', 'ACTIVE', 'INACTIVE'] as const).map((filter) => (
              <button
                key={filter}
                onClick={() => {
                  setStatusFilter(filter);
                  setPage(1);
                }}
                className={`px-3 py-1 rounded-md transition-colors ${
                  statusFilter === filter
                    ? 'bg-blue-600 text-white font-medium'
                    : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                {filter === 'ALL'
                  ? 'All'
                  : filter === 'ACTIVE'
                  ? 'Active'
                  : 'Inactive'}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Rewards Table */}
      {isLoading ? (
        <div className="h-64 bg-slate-900 border border-slate-800 rounded-xl animate-pulse" />
      ) : !data?.items || data.items.length === 0 ? (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-12 text-center text-slate-400 text-sm">
          No rewards found matching your criteria.
        </div>
      ) : (
        <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-x-auto shadow-sm">
          <table className="w-full text-left text-xs text-slate-200">
            <thead className="bg-slate-950/80 text-slate-400 uppercase font-semibold tracking-wider border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">Reward Name</th>
                <th className="py-3 px-4">Points Required</th>
                <th className="py-3 px-4 text-right">Available Stock</th>
                <th className="py-3 px-4 text-right">Total Redeemed</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4">Created</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/80">
              {data.items.map((reward) => (
                <tr key={reward.id} className="hover:bg-slate-800/40 transition-colors">
                  <td className="py-3.5 px-4 font-medium text-slate-100">
                    <Link
                      to={`/rewards/${reward.id}`}
                      className="hover:text-blue-400 hover:underline flex items-center gap-1.5"
                    >
                      <span>{reward.name}</span>
                      <ExternalLink size={12} className="opacity-60" />
                    </Link>
                  </td>
                  <td className="py-3.5 px-4 font-bold text-amber-400">
                    {reward.points_required.toLocaleString()} pts
                  </td>
                  <td className="py-3.5 px-4 text-right">
                    <span
                      className={`font-semibold ${
                        reward.stock_quantity > 0
                          ? 'text-emerald-400'
                          : 'text-red-400'
                      }`}
                    >
                      {reward.stock_quantity.toLocaleString()}
                    </span>
                  </td>
                  <td className="py-3.5 px-4 text-right font-medium text-slate-300">
                    {reward.redeemed_count.toLocaleString()}
                  </td>
                  <td className="py-3.5 px-4">
                    <StatusBadge status={reward.status} />
                  </td>
                  <td className="py-3.5 px-4 text-slate-400">
                    {new Date(reward.created_at).toLocaleDateString()}
                  </td>
                  <td className="py-3.5 px-4 text-right">
                    <div className="flex items-center justify-end gap-1">
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => handleOpenEdit(reward)}
                        title="Edit Reward"
                        className="p-1.5 text-slate-400 hover:text-slate-200"
                      >
                        <Edit2 size={14} />
                      </Button>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => setTogglingReward(reward)}
                        title={
                          reward.status === 'ACTIVE'
                            ? 'Deactivate Reward'
                            : 'Activate Reward'
                        }
                        className={`p-1.5 ${
                          reward.status === 'ACTIVE'
                            ? 'text-red-400 hover:text-red-300'
                            : 'text-emerald-400 hover:text-emerald-300'
                        }`}
                      >
                        <Power size={14} />
                      </Button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          <div className="px-4 border-t border-slate-800">
            <Pagination
              page={page}
              pages={data.pages}
              total={data.total}
              pageSize={pageSize}
              onPageChange={setPage}
              onPageSizeChange={(newSize) => {
                setPageSize(newSize);
                setPage(1);
              }}
            />
          </div>
        </div>
      )}

      {/* Create / Edit Reward Modal */}
      <Modal
        isOpen={isCreateOpen || editingReward !== null}
        onClose={() => {
          setIsCreateOpen(false);
          setEditingReward(null);
        }}
        title={editingReward ? 'Edit Reward' : 'Create New Reward'}
        description="Set points cost, stock inventory, and item description"
      >
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-300 uppercase">
              Reward Name *
            </label>
            <input
              type="text"
              required
              value={formData.name}
              onChange={(e) =>
                setFormData({ ...formData, name: e.target.value })
              }
              placeholder="Factory Replacement Carbon Brush Set"
              className="mt-1.5 w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded-lg text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-300 uppercase">
                Points Required *
              </label>
              <input
                type="number"
                min="1"
                required
                value={formData.points_required}
                onChange={(e) =>
                  setFormData({
                    ...formData,
                    points_required: Number(e.target.value),
                  })
                }
                className="mt-1.5 w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded-lg text-sm text-slate-100 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-300 uppercase">
                Stock Quantity *
              </label>
              <input
                type="number"
                min="0"
                required
                value={formData.stock_quantity}
                onChange={(e) =>
                  setFormData({
                    ...formData,
                    stock_quantity: Number(e.target.value),
                  })
                }
                className="mt-1.5 w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded-lg text-sm text-slate-100 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-300 uppercase">
              Image URL (Optional)
            </label>
            <input
              type="url"
              value={formData.image_url || ''}
              onChange={(e) =>
                setFormData({ ...formData, image_url: e.target.value })
              }
              placeholder="https://cdn.factoryrewards.local/images/brush-set.png"
              className="mt-1.5 w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded-lg text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-300 uppercase">
              Description (Optional)
            </label>
            <textarea
              rows={3}
              value={formData.description || ''}
              onChange={(e) =>
                setFormData({ ...formData, description: e.target.value })
              }
              placeholder="Provide item specifications, compatibility notes, or voucher details..."
              className="mt-1.5 w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded-lg text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div className="flex items-center justify-end gap-3 pt-4 border-t border-slate-800">
            <Button
              type="button"
              variant="outline"
              onClick={() => {
                setIsCreateOpen(false);
                setEditingReward(null);
              }}
            >
              Cancel
            </Button>
            <Button
              type="submit"
              isLoading={createMutation.isPending || updateMutation.isPending}
            >
              {editingReward ? 'Save Changes' : 'Create Reward'}
            </Button>
          </div>
        </form>
      </Modal>

      {/* Confirm Status Toggle */}
      {togglingReward && (
        <ConfirmDialog
          isOpen={true}
          onClose={() => setTogglingReward(null)}
          onConfirm={() =>
            toggleMutation.mutate({
              id: togglingReward.id,
              status:
                togglingReward.status === 'ACTIVE' ? 'INACTIVE' : 'ACTIVE',
            })
          }
          title={
            togglingReward.status === 'ACTIVE'
              ? 'Deactivate Reward'
              : 'Activate Reward'
          }
          message={`Are you sure you want to mark reward "${togglingReward.name}" as ${
            togglingReward.status === 'ACTIVE' ? 'INACTIVE' : 'ACTIVE'
          }? Customers will not be able to redeem inactive rewards.`}
          confirmText={
            togglingReward.status === 'ACTIVE' ? 'Deactivate' : 'Activate'
          }
          variant={togglingReward.status === 'ACTIVE' ? 'danger' : 'primary'}
          isLoading={toggleMutation.isPending}
        />
      )}
    </div>
  );
};
