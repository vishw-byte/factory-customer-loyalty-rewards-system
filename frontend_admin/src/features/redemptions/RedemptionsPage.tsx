import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link, useSearchParams } from 'react-router-dom';
import { ExternalLink } from 'lucide-react';
import { Button } from '../../components/ui/Button';
import { SearchInput } from '../../components/ui/SearchInput';
import { Pagination } from '../../components/ui/Pagination';
import { StatusBadge } from '../../components/ui/StatusBadge';
import { redemptionService } from '../../services/redemptionService';
import { RedemptionStatus } from '../../types';

export const RedemptionsPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const initialStatus =
    (searchParams.get('status') as RedemptionStatus) || undefined;

  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState<RedemptionStatus | 'ALL'>(
    initialStatus || 'ALL'
  );

  const { data, isLoading } = useQuery({
    queryKey: ['admin-redemptions', page, pageSize, search, statusFilter],
    queryFn: () =>
      redemptionService.listRedemptions({
        page,
        page_size: pageSize,
        search: search.trim() || undefined,
        status: statusFilter === 'ALL' ? undefined : statusFilter,
      }),
  });

  return (
    <div className="space-y-6">
      {/* Title */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white tracking-tight">
            Redemption &amp; Order Fulfillment
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Track customer reward redemptions, assign courier tracking numbers, and manage fulfillment stages
          </p>
        </div>
      </div>

      {/* Filters Bar */}
      <div className="flex flex-col sm:flex-row items-center gap-3">
        <SearchInput
          value={search}
          onChange={(val) => {
            setSearch(val);
            setPage(1);
          }}
          placeholder="Search by customer email or reward name..."
          className="w-full sm:w-80"
        />

        <div className="flex items-center gap-2 self-start sm:self-auto overflow-x-auto pb-1 sm:pb-0">
          <span className="text-xs text-slate-500 shrink-0">Status:</span>
          <div className="flex rounded-lg border border-slate-800 bg-slate-900 p-0.5 text-xs">
            {(
              [
                'ALL',
                'PENDING',
                'SHIPPED',
                'DELIVERED',
                'CANCELLED',
                'REJECTED',
              ] as const
            ).map((filter) => (
              <button
                key={filter}
                onClick={() => {
                  setStatusFilter(filter);
                  setPage(1);
                }}
                className={`px-2.5 py-1 rounded-md transition-colors whitespace-nowrap ${
                  statusFilter === filter
                    ? 'bg-blue-600 text-white font-medium'
                    : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                {filter}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Redemptions Table */}
      {isLoading ? (
        <div className="h-64 bg-slate-900 border border-slate-800 rounded-xl animate-pulse" />
      ) : !data?.items || data.items.length === 0 ? (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-12 text-center text-slate-400 text-sm">
          No redemption records found matching your filters.
        </div>
      ) : (
        <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-x-auto shadow-sm">
          <table className="w-full text-left text-xs text-slate-200">
            <thead className="bg-slate-950/80 text-slate-400 uppercase font-semibold tracking-wider border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">Order ID</th>
                <th className="py-3 px-4">Customer Email</th>
                <th className="py-3 px-4">Reward Item</th>
                <th className="py-3 px-4">Fulfillment Type</th>
                <th className="py-3 px-4">Points Spent</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4">Order Date</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/80">
              {data.items.map((order) => (
                <tr key={order.id} className="hover:bg-slate-800/40 transition-colors">
                  <td className="py-3.5 px-4 font-mono font-bold text-blue-400">
                    <Link
                      to={`/redemptions/${order.id}`}
                      className="hover:underline flex items-center gap-1.5"
                    >
                      <span>{order.id.substring(0, 8)}...</span>
                      <ExternalLink size={12} className="opacity-60" />
                    </Link>
                  </td>
                  <td className="py-3.5 px-4 text-slate-300">
                    {order.customer_email || '—'}
                  </td>
                  <td className="py-3.5 px-4 font-semibold text-slate-100">
                    {order.reward_name}
                  </td>
                  <td className="py-3.5 px-4 text-slate-400">
                    <span className="px-2 py-0.5 rounded bg-slate-800 border border-slate-700 text-[11px] font-mono">
                      {order.reward_type}
                    </span>
                  </td>
                  <td className="py-3.5 px-4 font-bold text-amber-400">
                    {order.points_spent.toLocaleString()} pts
                  </td>
                  <td className="py-3.5 px-4">
                    <StatusBadge status={order.status} />
                  </td>
                  <td className="py-3.5 px-4 text-slate-400">
                    {new Date(order.created_at).toLocaleDateString()}
                  </td>
                  <td className="py-3.5 px-4 text-right">
                    <Link to={`/redemptions/${order.id}`}>
                      <Button variant="ghost" size="sm" className="text-blue-400 hover:text-blue-300">
                        Process Order
                      </Button>
                    </Link>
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
    </div>
  );
};
