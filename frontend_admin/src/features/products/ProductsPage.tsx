import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import {
  Plus,
  Edit2,
  Power,
  ExternalLink,
  Boxes,
} from 'lucide-react';
import { Button } from '../../components/ui/Button';
import { SearchInput } from '../../components/ui/SearchInput';
import { Pagination } from '../../components/ui/Pagination';
import { StatusBadge } from '../../components/ui/StatusBadge';
import { Modal } from '../../components/ui/Modal';
import { ConfirmDialog } from '../../components/ui/ConfirmDialog';
import { useToast } from '../../components/ui/Toast';
import { productService } from '../../services/productService';
import { getErrorMessage } from '../../services/api';
import { Product, ProductCreate, ProductUpdate } from '../../types';

export const ProductsPage: React.FC = () => {
  const queryClient = useQueryClient();
  const { showSuccess, showError } = useToast();

  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [search, setSearch] = useState('');
  const [activeFilter, setActiveFilter] = useState<'all' | 'true' | 'false'>('all');

  // Modal states
  const [isCreateOpen, setIsCreateOpen] = useState(false);
  const [editingProduct, setEditingProduct] = useState<Product | null>(null);
  const [togglingProduct, setTogglingProduct] = useState<Product | null>(null);

  // Form states
  const [formData, setFormData] = useState<ProductCreate>({
    name: '',
    sku: '',
    category: 'General',
    default_points: 50,
    packaging_type: 'Box',
    description: '',
    image_url: '',
    is_active: true,
  });

  const is_active_param =
    activeFilter === 'all' ? undefined : activeFilter === 'true';

  const { data, isLoading } = useQuery({
    queryKey: ['products', page, pageSize, search, is_active_param],
    queryFn: () =>
      productService.listProducts({
        page,
        page_size: pageSize,
        search: search.trim() || undefined,
        is_active: is_active_param,
      }),
  });

  // Create mutation
  const createMutation = useMutation({
    mutationFn: (payload: ProductCreate) => productService.createProduct(payload),
    onSuccess: () => {
      showSuccess('Product registered successfully.');
      setIsCreateOpen(false);
      resetForm();
      queryClient.invalidateQueries({ queryKey: ['products'] });
    },
    onError: (err) => {
      showError(getErrorMessage(err));
    },
  });

  // Update mutation
  const updateMutation = useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: ProductUpdate }) =>
      productService.updateProduct(id, payload),
    onSuccess: () => {
      showSuccess('Product updated successfully.');
      setEditingProduct(null);
      resetForm();
      queryClient.invalidateQueries({ queryKey: ['products'] });
    },
    onError: (err) => {
      showError(getErrorMessage(err));
    },
  });

  // Toggle status mutation
  const toggleMutation = useMutation({
    mutationFn: ({ id, is_active }: { id: string; is_active: boolean }) =>
      productService.updateProductStatus(id, is_active),
    onSuccess: (updated) => {
      showSuccess(
        `Product marked as ${updated.is_active ? 'ACTIVE' : 'INACTIVE'}.`
      );
      setTogglingProduct(null);
      queryClient.invalidateQueries({ queryKey: ['products'] });
    },
    onError: (err) => {
      showError(getErrorMessage(err));
    },
  });

  const resetForm = () => {
    setFormData({
      name: '',
      sku: '',
      category: 'General',
      default_points: 50,
      packaging_type: 'Box',
      description: '',
      image_url: '',
      is_active: true,
    });
  };

  const handleOpenEdit = (p: Product) => {
    setEditingProduct(p);
    setFormData({
      name: p.name,
      sku: p.sku,
      category: p.category,
      default_points: p.default_points,
      packaging_type: p.packaging_type,
      description: p.description || '',
      image_url: p.image_url || '',
      is_active: p.is_active,
    });
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!formData.name.trim() || !formData.sku.trim()) {
      showError('Product name and unique SKU are mandatory.');
      return;
    }
    if (formData.default_points <= 0) {
      showError('Default points must be greater than zero.');
      return;
    }

    if (editingProduct) {
      updateMutation.mutate({
        id: editingProduct.id,
        payload: {
          name: formData.name.trim(),
          sku: formData.sku.trim().toUpperCase(),
          category: formData.category,
          default_points: Number(formData.default_points),
          packaging_type: formData.packaging_type,
          description: formData.description?.trim() || null,
          image_url: formData.image_url?.trim() || null,
        },
      });
    } else {
      createMutation.mutate({
        ...formData,
        sku: formData.sku.trim().toUpperCase(),
        name: formData.name.trim(),
        default_points: Number(formData.default_points),
        description: formData.description?.trim() || null,
        image_url: formData.image_url?.trim() || null,
      });
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white tracking-tight">
            Product Catalog
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Manage factory manufactured product SKUs, default loyalty points, and packaging types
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
          <span>New Product</span>
        </Button>
      </div>

      {/* Filters Bar */}
      <div className="flex flex-col sm:flex-row items-center gap-3">
        <SearchInput
          value={search}
          onChange={(val) => {
            setSearch(val);
            setPage(1);
          }}
          placeholder="Search by name, SKU, or category..."
          className="w-full sm:w-80"
        />

        <div className="flex items-center gap-2 self-start sm:self-auto">
          <span className="text-xs text-slate-500">Status:</span>
          <div className="flex rounded-lg border border-slate-800 bg-slate-900 p-0.5 text-xs">
            {(['all', 'true', 'false'] as const).map((filter) => (
              <button
                key={filter}
                onClick={() => {
                  setActiveFilter(filter);
                  setPage(1);
                }}
                className={`px-3 py-1 rounded-md transition-colors ${
                  activeFilter === filter
                    ? 'bg-blue-600 text-white font-medium'
                    : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                {filter === 'all'
                  ? 'All'
                  : filter === 'true'
                  ? 'Active'
                  : 'Inactive'}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Products Table */}
      {isLoading ? (
        <div className="h-64 bg-slate-900 border border-slate-800 rounded-xl animate-pulse" />
      ) : !data?.items || data.items.length === 0 ? (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-12 text-center text-slate-400 text-sm">
          No products found matching your search.
        </div>
      ) : (
        <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-x-auto shadow-sm">
          <table className="w-full text-left text-xs text-slate-200">
            <thead className="bg-slate-950/80 text-slate-400 uppercase font-semibold tracking-wider border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">SKU</th>
                <th className="py-3 px-4">Product Name</th>
                <th className="py-3 px-4">Category</th>
                <th className="py-3 px-4">Default Points</th>
                <th className="py-3 px-4">Packaging</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/80">
              {data.items.map((prod) => (
                <tr key={prod.id} className="hover:bg-slate-800/40 transition-colors">
                  <td className="py-3.5 px-4 font-mono font-bold text-blue-400">
                    <Link
                      to={`/products/${prod.id}`}
                      className="hover:underline flex items-center gap-1.5"
                    >
                      <span>{prod.sku}</span>
                      <ExternalLink size={12} className="opacity-60" />
                    </Link>
                  </td>
                  <td className="py-3.5 px-4 font-medium text-slate-100">
                    {prod.name}
                  </td>
                  <td className="py-3.5 px-4 text-slate-400">{prod.category}</td>
                  <td className="py-3.5 px-4 text-amber-400 font-bold">
                    +{prod.default_points} pts
                  </td>
                  <td className="py-3.5 px-4 text-slate-400">
                    {prod.packaging_type}
                  </td>
                  <td className="py-3.5 px-4">
                    <StatusBadge status={prod.is_active ? 'ACTIVE' : 'INACTIVE'} />
                  </td>
                  <td className="py-3.5 px-4 text-right">
                    <div className="flex items-center justify-end gap-1">
                      <Link to={`/batches?product_id=${prod.id}`}>
                        <Button
                          variant="ghost"
                          size="sm"
                          title="View Batches"
                          className="p-1.5"
                        >
                          <Boxes size={14} className="text-slate-400 hover:text-slate-200" />
                        </Button>
                      </Link>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => handleOpenEdit(prod)}
                        title="Edit Product"
                        className="p-1.5"
                      >
                        <Edit2 size={14} className="text-slate-400 hover:text-slate-200" />
                      </Button>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => setTogglingProduct(prod)}
                        title={prod.is_active ? 'Deactivate' : 'Activate'}
                        className={`p-1.5 ${
                          prod.is_active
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

      {/* Create / Edit Product Modal */}
      <Modal
        isOpen={isCreateOpen || editingProduct !== null}
        onClose={() => {
          setIsCreateOpen(false);
          setEditingProduct(null);
        }}
        title={editingProduct ? 'Edit Product' : 'Register New Product'}
        description="Configure product metadata and default customer loyalty point award"
      >
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-300 uppercase">
                Product Title *
              </label>
              <input
                type="text"
                required
                value={formData.name}
                onChange={(e) =>
                  setFormData({ ...formData, name: e.target.value })
                }
                placeholder="Industrial Angle Grinder 850W"
                className="mt-1.5 w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded-lg text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-300 uppercase">
                Stock Keeping Unit (SKU) *
              </label>
              <input
                type="text"
                required
                value={formData.sku}
                onChange={(e) =>
                  setFormData({ ...formData, sku: e.target.value })
                }
                placeholder="AG-850W-01"
                className="mt-1.5 w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded-lg text-sm font-mono text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500 uppercase"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-300 uppercase">
                Category
              </label>
              <input
                type="text"
                value={formData.category}
                onChange={(e) =>
                  setFormData({ ...formData, category: e.target.value })
                }
                placeholder="Power Tools"
                className="mt-1.5 w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded-lg text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-300 uppercase">
                Default Points *
              </label>
              <input
                type="number"
                min="1"
                required
                value={formData.default_points}
                onChange={(e) =>
                  setFormData({
                    ...formData,
                    default_points: Number(e.target.value),
                  })
                }
                placeholder="100"
                className="mt-1.5 w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded-lg text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-300 uppercase">
                Packaging Type
              </label>
              <input
                type="text"
                value={formData.packaging_type}
                onChange={(e) =>
                  setFormData({ ...formData, packaging_type: e.target.value })
                }
                placeholder="Rigid Box"
                className="mt-1.5 w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded-lg text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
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
              placeholder="Provide technical specifications or packaging notes..."
              className="mt-1.5 w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded-lg text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div className="flex items-center justify-end gap-3 pt-4 border-t border-slate-800">
            <Button
              type="button"
              variant="outline"
              onClick={() => {
                setIsCreateOpen(false);
                setEditingProduct(null);
              }}
            >
              Cancel
            </Button>
            <Button
              type="submit"
              isLoading={createMutation.isPending || updateMutation.isPending}
            >
              {editingProduct ? 'Save Changes' : 'Create Product'}
            </Button>
          </div>
        </form>
      </Modal>

      {/* Confirm Status Toggle Dialog */}
      {togglingProduct && (
        <ConfirmDialog
          isOpen={true}
          onClose={() => setTogglingProduct(null)}
          onConfirm={() =>
            toggleMutation.mutate({
              id: togglingProduct.id,
              is_active: !togglingProduct.is_active,
            })
          }
          title={
            togglingProduct.is_active
              ? 'Deactivate Product'
              : 'Activate Product'
          }
          message={`Are you sure you want to mark SKU "${togglingProduct.sku}" as ${
            togglingProduct.is_active ? 'INACTIVE' : 'ACTIVE'
          }?`}
          confirmText={togglingProduct.is_active ? 'Deactivate' : 'Activate'}
          variant={togglingProduct.is_active ? 'danger' : 'primary'}
          isLoading={toggleMutation.isPending}
        />
      )}
    </div>
  );
};
