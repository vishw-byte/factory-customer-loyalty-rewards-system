import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Link, useSearchParams } from 'react-router-dom';
import {
  Plus,
  Edit2,
  Trash2,
  ExternalLink,
  QrCode,
  Tag,
  CheckCircle,
} from 'lucide-react';
import { Button } from '../../components/ui/Button';
import { SearchInput } from '../../components/ui/SearchInput';
import { Pagination } from '../../components/ui/Pagination';
import { StatusBadge } from '../../components/ui/StatusBadge';
import { Modal } from '../../components/ui/Modal';
import { ConfirmDialog } from '../../components/ui/ConfirmDialog';
import { useToast } from '../../components/ui/Toast';
import { batchService } from '../../services/batchService';
import { productService } from '../../services/productService';
import { getErrorMessage } from '../../services/api';
import { Batch, BatchCreate, BatchStatus, BatchUpdate } from '../../types';

export const BatchesPage: React.FC = () => {
  const queryClient = useQueryClient();
  const { showSuccess, showError } = useToast();
  const [searchParams] = useSearchParams();

  const productIdParam = searchParams.get('product_id') || undefined;

  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState<BatchStatus | 'ALL'>('ALL');
  const [selectedProductId, setSelectedProductId] = useState<string | undefined>(
    productIdParam
  );

  // Modals
  const [isCreateOpen, setIsCreateOpen] = useState(false);
  const [editingBatch, setEditingBatch] = useState<Batch | null>(null);
  const [statusBatch, setStatusBatch] = useState<Batch | null>(null);
  const [deletingBatch, setDeletingBatch] = useState<Batch | null>(null);

  // Form state
  const [formData, setFormData] = useState<BatchCreate>({
    product_id: '',
    batch_number: '',
    quantity: 1000,
    manufacturing_date: new Date().toISOString().split('T')[0],
    expiry_date: '',
    points_override: undefined,
    status: 'PENDING_GENERATION',
  });

  const [targetStatus, setTargetStatus] = useState<BatchStatus>('ACTIVE');

  // Load products for dropdown
  const { data: productsData } = useQuery({
    queryKey: ['products-dropdown'],
    queryFn: () => productService.listProducts({ page_size: 100, is_active: true }),
  });

  // Query batches
  const { data, isLoading } = useQuery({
    queryKey: [
      'batches',
      page,
      pageSize,
      selectedProductId,
      statusFilter,
      search,
    ],
    queryFn: () =>
      batchService.listBatches({
        page,
        page_size: pageSize,
        product_id: selectedProductId,
        status: statusFilter === 'ALL' ? undefined : statusFilter,
        search: search.trim() || undefined,
      }),
  });

  // Create mutation
  const createMutation = useMutation({
    mutationFn: (payload: BatchCreate) => batchService.createBatch(payload),
    onSuccess: (newBatch) => {
      showSuccess(`Batch ${newBatch.batch_number} created successfully.`);
      setIsCreateOpen(false);
      resetForm();
      queryClient.invalidateQueries({ queryKey: ['batches'] });
    },
    onError: (err) => {
      showError(getErrorMessage(err));
    },
  });

  // Update mutation
  const updateMutation = useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: BatchUpdate }) =>
      batchService.updateBatch(id, payload),
    onSuccess: () => {
      showSuccess('Batch parameters updated.');
      setEditingBatch(null);
      resetForm();
      queryClient.invalidateQueries({ queryKey: ['batches'] });
    },
    onError: (err) => {
      showError(getErrorMessage(err));
    },
  });

  // Status transition mutation
  const statusMutation = useMutation({
    mutationFn: ({ id, status }: { id: string; status: BatchStatus }) =>
      batchService.updateBatchStatus(id, status),
    onSuccess: (updated) => {
      showSuccess(`Batch transitioned to ${updated.status}.`);
      setStatusBatch(null);
      queryClient.invalidateQueries({ queryKey: ['batches'] });
    },
    onError: (err) => {
      showError(getErrorMessage(err));
    },
  });

  // Delete mutation
  const deleteMutation = useMutation({
    mutationFn: (id: string) => batchService.deleteBatch(id),
    onSuccess: () => {
      showSuccess('Batch safely deleted.');
      setDeletingBatch(null);
      queryClient.invalidateQueries({ queryKey: ['batches'] });
    },
    onError: (err) => {
      showError(getErrorMessage(err));
    },
  });

  const resetForm = () => {
    setFormData({
      product_id: productsData?.items[0]?.id || '',
      batch_number: '',
      quantity: 1000,
      manufacturing_date: new Date().toISOString().split('T')[0],
      expiry_date: '',
      points_override: undefined,
      status: 'PENDING_GENERATION',
    });
  };

  const handleOpenCreate = () => {
    resetForm();
    if (productsData?.items && productsData.items.length > 0) {
      setFormData((prev) => ({
        ...prev,
        product_id: productsData.items[0].id,
      }));
    }
    setIsCreateOpen(true);
  };

  const handleOpenEdit = (b: Batch) => {
    setEditingBatch(b);
    setFormData({
      product_id: b.product_id,
      batch_number: b.batch_number,
      quantity: b.quantity,
      manufacturing_date: b.manufacturing_date,
      expiry_date: b.expiry_date || '',
      points_override: b.points_override || undefined,
    });
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!formData.product_id) {
      showError('Please select a product SKU.');
      return;
    }
    if (!formData.batch_number.trim()) {
      showError('Batch number is required.');
      return;
    }
    if (formData.quantity <= 0) {
      showError('Quantity must be greater than zero.');
      return;
    }

    if (editingBatch) {
      updateMutation.mutate({
        id: editingBatch.id,
        payload: {
          batch_number: formData.batch_number.trim().toUpperCase(),
          quantity: Number(formData.quantity),
          manufacturing_date: formData.manufacturing_date,
          expiry_date: formData.expiry_date || null,
          points_override: formData.points_override
            ? Number(formData.points_override)
            : null,
        },
      });
    } else {
      createMutation.mutate({
        ...formData,
        batch_number: formData.batch_number.trim().toUpperCase(),
        quantity: Number(formData.quantity),
        expiry_date: formData.expiry_date || null,
        points_override: formData.points_override
          ? Number(formData.points_override)
          : null,
      });
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white tracking-tight">
            Production Batches
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Schedule manufacturing production runs, manage lifecycle states, and generate secure codes
          </p>
        </div>

        <Button onClick={handleOpenCreate} className="flex items-center gap-1.5">
          <Plus size={16} />
          <span>Schedule Batch</span>
        </Button>
      </div>

      {/* Filter Controls */}
      <div className="flex flex-col sm:flex-row items-center gap-3">
        <SearchInput
          value={search}
          onChange={(val) => {
            setSearch(val);
            setPage(1);
          }}
          placeholder="Search by batch number..."
          className="w-full sm:w-72"
        />

        <div className="flex items-center gap-2 w-full sm:w-auto">
          <select
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value as BatchStatus | 'ALL');
              setPage(1);
            }}
            className="w-full sm:w-auto bg-slate-900 border border-slate-800 rounded-lg px-3 py-2 text-xs text-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="ALL">All Statuses</option>
            <option value="DRAFT">DRAFT</option>
            <option value="PENDING_GENERATION">PENDING GENERATION</option>
            <option value="ACTIVE">ACTIVE</option>
            <option value="EXPIRED">EXPIRED</option>
            <option value="VOID">VOID</option>
          </select>

          {productsData?.items && (
            <select
              value={selectedProductId || ''}
              onChange={(e) => {
                setSelectedProductId(e.target.value || undefined);
                setPage(1);
              }}
              className="w-full sm:w-auto bg-slate-900 border border-slate-800 rounded-lg px-3 py-2 text-xs text-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="">All Products</option>
              {productsData.items.map((prod) => (
                <option key={prod.id} value={prod.id}>
                  {prod.sku} - {prod.name}
                </option>
              ))}
            </select>
          )}
        </div>
      </div>

      {/* Batches Table */}
      {isLoading ? (
        <div className="h-64 bg-slate-900 border border-slate-800 rounded-xl animate-pulse" />
      ) : !data?.items || data.items.length === 0 ? (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-12 text-center text-slate-400 text-sm">
          No batches found matching filter criteria.
        </div>
      ) : (
        <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-x-auto shadow-sm">
          <table className="w-full text-left text-xs text-slate-200">
            <thead className="bg-slate-950/80 text-slate-400 uppercase font-semibold tracking-wider border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">Batch Number</th>
                <th className="py-3 px-4">Associated Product</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4 text-right">Units</th>
                <th className="py-3 px-4 text-right">Codes Generated</th>
                <th className="py-3 px-4 text-right">Claimed</th>
                <th className="py-3 px-4">Mfg Date</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/80">
              {data.items.map((batch) => (
                <tr key={batch.id} className="hover:bg-slate-800/40 transition-colors">
                  <td className="py-3.5 px-4 font-mono font-bold text-blue-400">
                    <Link
                      to={`/batches/${batch.id}`}
                      className="hover:underline flex items-center gap-1.5"
                    >
                      <span>{batch.batch_number}</span>
                      <ExternalLink size={12} className="opacity-60" />
                    </Link>
                  </td>
                  <td className="py-3.5 px-4">
                    {batch.product ? (
                      <div>
                        <span className="font-semibold text-slate-200 block">
                          {batch.product.sku}
                        </span>
                        <span className="text-[11px] text-slate-400 block truncate max-w-xs">
                          {batch.product.name}
                        </span>
                      </div>
                    ) : (
                      <span className="text-slate-500 font-mono text-[11px]">
                        {batch.product_id.substring(0, 8)}...
                      </span>
                    )}
                  </td>
                  <td className="py-3.5 px-4">
                    <StatusBadge status={batch.status} />
                  </td>
                  <td className="py-3.5 px-4 text-right font-semibold text-slate-200">
                    {batch.quantity.toLocaleString()}
                  </td>
                  <td className="py-3.5 px-4 text-right text-slate-300">
                    {batch.generated_count.toLocaleString()}
                  </td>
                  <td className="py-3.5 px-4 text-right font-semibold text-purple-400">
                    {batch.claimed_count.toLocaleString()}
                  </td>
                  <td className="py-3.5 px-4 text-slate-400">
                    {batch.manufacturing_date}
                  </td>
                  <td className="py-3.5 px-4 text-right">
                    <div className="flex items-center justify-end gap-1">
                      <Link to={`/batches/${batch.id}`}>
                        <Button
                          variant="ghost"
                          size="sm"
                          title="Generate / Export Codes"
                          className="p-1.5 text-blue-400 hover:text-blue-300"
                        >
                          <QrCode size={14} />
                        </Button>
                      </Link>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => {
                          setStatusBatch(batch);
                          setTargetStatus(batch.status);
                        }}
                        title="Update Status"
                        className="p-1.5 text-slate-400 hover:text-slate-200"
                      >
                        <Tag size={14} />
                      </Button>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => handleOpenEdit(batch)}
                        title="Edit Batch"
                        className="p-1.5 text-slate-400 hover:text-slate-200"
                      >
                        <Edit2 size={14} />
                      </Button>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => setDeletingBatch(batch)}
                        title="Delete Batch"
                        className="p-1.5 text-red-400 hover:text-red-300"
                      >
                        <Trash2 size={14} />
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

      {/* Create / Edit Batch Modal */}
      <Modal
        isOpen={isCreateOpen || editingBatch !== null}
        onClose={() => {
          setIsCreateOpen(false);
          setEditingBatch(null);
        }}
        title={editingBatch ? 'Edit Batch Parameters' : 'Schedule Production Batch'}
        description="Configure unit quantities, dates, and optional product point overrides"
      >
        <form onSubmit={handleSubmit} className="space-y-4">
          {!editingBatch && (
            <div>
              <label className="block text-xs font-semibold text-slate-300 uppercase">
                Associated Product SKU *
              </label>
              <select
                required
                value={formData.product_id}
                onChange={(e) =>
                  setFormData({ ...formData, product_id: e.target.value })
                }
                className="mt-1.5 w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded-lg text-sm text-slate-100 focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value="" disabled>
                  Select Product...
                </option>
                {productsData?.items.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.sku} — {p.name} (+{p.default_points} pts)
                  </option>
                ))}
              </select>
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-300 uppercase">
                Batch Number *
              </label>
              <input
                type="text"
                required
                value={formData.batch_number}
                onChange={(e) =>
                  setFormData({ ...formData, batch_number: e.target.value })
                }
                placeholder="BATCH-2026-DRL-001"
                className="mt-1.5 w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded-lg text-sm font-mono text-slate-100 uppercase placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-300 uppercase">
                Target Unit Quantity *
              </label>
              <input
                type="number"
                min="1"
                required
                value={formData.quantity}
                onChange={(e) =>
                  setFormData({ ...formData, quantity: Number(e.target.value) })
                }
                className="mt-1.5 w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded-lg text-sm text-slate-100 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-300 uppercase">
                Manufacturing Date *
              </label>
              <input
                type="date"
                required
                value={formData.manufacturing_date}
                onChange={(e) =>
                  setFormData({
                    ...formData,
                    manufacturing_date: e.target.value,
                  })
                }
                className="mt-1.5 w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded-lg text-sm text-slate-100 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-300 uppercase">
                Expiry Date (Optional)
              </label>
              <input
                type="date"
                value={formData.expiry_date || ''}
                onChange={(e) =>
                  setFormData({ ...formData, expiry_date: e.target.value })
                }
                className="mt-1.5 w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded-lg text-sm text-slate-100 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-300 uppercase">
              Points Override (Optional)
            </label>
            <input
              type="number"
              min="1"
              value={formData.points_override || ''}
              onChange={(e) =>
                setFormData({
                  ...formData,
                  points_override: e.target.value
                    ? Number(e.target.value)
                    : undefined,
                })
              }
              placeholder="Leave blank to use product default"
              className="mt-1.5 w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded-lg text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div className="flex items-center justify-end gap-3 pt-4 border-t border-slate-800">
            <Button
              type="button"
              variant="outline"
              onClick={() => {
                setIsCreateOpen(false);
                setEditingBatch(null);
              }}
            >
              Cancel
            </Button>
            <Button
              type="submit"
              isLoading={createMutation.isPending || updateMutation.isPending}
            >
              {editingBatch ? 'Save Changes' : 'Schedule Batch'}
            </Button>
          </div>
        </form>
      </Modal>

      {/* Change Status Modal */}
      {statusBatch && (
        <Modal
          isOpen={true}
          onClose={() => setStatusBatch(null)}
          title={`Update Status: ${statusBatch.batch_number}`}
          description="Transition batch through valid manufacturing lifecycle stages"
        >
          <div className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-300 uppercase mb-2">
                Select Lifecycle State
              </label>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                {(
                  [
                    'DRAFT',
                    'PENDING_GENERATION',
                    'ACTIVE',
                    'EXPIRED',
                    'VOID',
                  ] as BatchStatus[]
                ).map((st) => (
                  <button
                    key={st}
                    type="button"
                    onClick={() => setTargetStatus(st)}
                    className={`flex items-center justify-between p-3 rounded-lg border text-xs font-medium text-left transition-colors ${
                      targetStatus === st
                        ? 'border-blue-500 bg-blue-500/10 text-white'
                        : 'border-slate-800 bg-slate-950 text-slate-400 hover:border-slate-700'
                    }`}
                  >
                    <span>{st.replace(/_/g, ' ')}</span>
                    {targetStatus === st && (
                      <CheckCircle size={14} className="text-blue-400" />
                    )}
                  </button>
                ))}
              </div>
            </div>

            <div className="flex items-center justify-end gap-3 pt-4 border-t border-slate-800">
              <Button
                variant="outline"
                onClick={() => setStatusBatch(null)}
                disabled={statusMutation.isPending}
              >
                Cancel
              </Button>
              <Button
                onClick={() =>
                  statusMutation.mutate({
                    id: statusBatch.id,
                    status: targetStatus,
                  })
                }
                isLoading={statusMutation.isPending}
              >
                Apply Status
              </Button>
            </div>
          </div>
        </Modal>
      )}

      {/* Delete Batch Confirm Dialog */}
      {deletingBatch && (
        <ConfirmDialog
          isOpen={true}
          onClose={() => setDeletingBatch(null)}
          onConfirm={() => deleteMutation.mutate(deletingBatch.id)}
          title="Safely Delete Batch"
          message={`Are you sure you want to delete batch "${deletingBatch.batch_number}"? (Note: The backend will reject deletion if any codes have already been generated.)`}
          confirmText="Delete Batch"
          variant="danger"
          isLoading={deleteMutation.isPending}
        />
      )}
    </div>
  );
};
