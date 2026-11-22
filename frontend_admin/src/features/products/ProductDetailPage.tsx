import React from 'react';
import { useParams, Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  ArrowLeft,
  Award,
  Plus,
} from 'lucide-react';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { StatusBadge } from '../../components/ui/StatusBadge';
import { productService } from '../../services/productService';
import { batchService } from '../../services/batchService';

export const ProductDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();

  const { data: product, isLoading: loadingProduct } = useQuery({
    queryKey: ['product', id],
    queryFn: () => productService.getProduct(id!),
    enabled: !!id,
  });

  const { data: batchesData, isLoading: loadingBatches } = useQuery({
    queryKey: ['product-batches', id],
    queryFn: () => batchService.listBatches({ product_id: id }),
    enabled: !!id,
  });

  if (loadingProduct) {
    return (
      <div className="space-y-6">
        <div className="h-8 bg-slate-900 rounded w-1/4 animate-pulse" />
        <div className="h-48 bg-slate-900 rounded-xl animate-pulse" />
      </div>
    );
  }

  if (!product) {
    return (
      <div className="text-center py-16 text-slate-400">
        <p className="text-base font-semibold">Product not found.</p>
        <Link to="/products" className="mt-4 inline-block text-blue-400 hover:underline text-sm">
          Return to Product Catalog
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Top Bar */}
      <div className="flex items-center justify-between">
        <Link
          to="/products"
          className="inline-flex items-center gap-2 text-xs text-slate-400 hover:text-slate-200 transition-colors"
        >
          <ArrowLeft size={16} />
          <span>Back to Products</span>
        </Link>

        <Link to={`/batches?product_id=${product.id}`}>
          <Button size="sm" className="flex items-center gap-1.5">
            <Plus size={16} />
            <span>Schedule Batch</span>
          </Button>
        </Link>
      </div>

      {/* Product Hero Info Card */}
      <Card className="border-slate-800 bg-slate-900 p-6 space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-slate-800">
          <div>
            <div className="flex items-center gap-3">
              <h2 className="text-2xl font-bold text-white tracking-tight">
                {product.name}
              </h2>
              <StatusBadge status={product.is_active ? 'ACTIVE' : 'INACTIVE'} />
            </div>
            <p className="font-mono text-sm font-semibold text-blue-400 mt-1">
              SKU: {product.sku}
            </p>
          </div>

          <div className="flex items-center gap-2 bg-amber-500/10 border border-amber-500/20 px-4 py-2 rounded-xl text-amber-400 font-bold text-lg">
            <Award size={20} />
            <span>+{product.default_points} Points</span>
          </div>
        </div>

        {/* Specs Grid */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-xs">
          <div>
            <span className="text-slate-500 block uppercase font-semibold">Category</span>
            <span className="text-slate-200 text-sm font-medium mt-0.5 block">{product.category}</span>
          </div>
          <div>
            <span className="text-slate-500 block uppercase font-semibold">Packaging Type</span>
            <span className="text-slate-200 text-sm font-medium mt-0.5 block">{product.packaging_type}</span>
          </div>
          <div>
            <span className="text-slate-500 block uppercase font-semibold">Created</span>
            <span className="text-slate-200 text-sm font-medium mt-0.5 block">
              {new Date(product.created_at).toLocaleDateString()}
            </span>
          </div>
          <div>
            <span className="text-slate-500 block uppercase font-semibold">Last Modified</span>
            <span className="text-slate-200 text-sm font-medium mt-0.5 block">
              {new Date(product.updated_at).toLocaleDateString()}
            </span>
          </div>
        </div>

        {product.description && (
          <div className="pt-4 border-t border-slate-800">
            <h4 className="text-xs uppercase font-semibold text-slate-400">Description</h4>
            <p className="text-sm text-slate-300 mt-1 leading-relaxed">{product.description}</p>
          </div>
        )}
      </Card>

      {/* Associated Batches */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="text-lg font-bold text-white">Associated Production Batches</h3>
          <span className="text-xs text-slate-400">
            {batchesData?.total ?? 0} batches registered
          </span>
        </div>

        {loadingBatches ? (
          <div className="h-32 bg-slate-900 border border-slate-800 rounded-xl animate-pulse" />
        ) : !batchesData?.items || batchesData.items.length === 0 ? (
          <Card className="text-center py-8 text-slate-400 text-xs">
            No production batches scheduled for this product yet.
          </Card>
        ) : (
          <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-200">
              <thead className="bg-slate-950/80 text-slate-400 uppercase font-semibold tracking-wider border-b border-slate-800">
                <tr>
                  <th className="py-3 px-4">Batch Number</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4">Quantity</th>
                  <th className="py-3 px-4">Codes Generated</th>
                  <th className="py-3 px-4">Claimed</th>
                  <th className="py-3 px-4 text-right">Mfg Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/80">
                {batchesData.items.map((b) => (
                  <tr key={b.id} className="hover:bg-slate-800/40 transition-colors">
                    <td className="py-3 px-4 font-mono font-bold text-blue-400">
                      <Link to={`/batches/${b.id}`} className="hover:underline">
                        {b.batch_number}
                      </Link>
                    </td>
                    <td className="py-3 px-4">
                      <StatusBadge status={b.status} />
                    </td>
                    <td className="py-3 px-4 text-slate-300">{b.quantity.toLocaleString()}</td>
                    <td className="py-3 px-4 text-slate-300">{b.generated_count.toLocaleString()}</td>
                    <td className="py-3 px-4 text-purple-400 font-semibold">{b.claimed_count.toLocaleString()}</td>
                    <td className="py-3 px-4 text-right text-slate-400">{b.manufacturing_date}</td>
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
