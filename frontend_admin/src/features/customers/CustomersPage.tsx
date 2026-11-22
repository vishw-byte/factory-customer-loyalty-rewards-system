import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Info, ArrowRight } from 'lucide-react';
import { Link } from 'react-router-dom';
import { Card } from '../../components/ui/Card';
import { SearchInput } from '../../components/ui/SearchInput';
import { StatusBadge } from '../../components/ui/StatusBadge';
import { redemptionService } from '../../services/redemptionService';

export const CustomersPage: React.FC = () => {
  const [search, setSearch] = useState('');

  // Fetch recent redemptions to aggregate real customer activity
  const { data: redemptionsData, isLoading } = useQuery({
    queryKey: ['customers-from-redemptions'],
    queryFn: () => redemptionService.listRedemptions({ page: 1, page_size: 100 }),
  });

  // Group orders by customer email
  const customerMap = new Map<
    string,
    {
      email: string;
      orderCount: number;
      totalPointsSpent: number;
      lastActive: string;
      latestStatus: string;
    }
  >();

  if (redemptionsData?.items) {
    redemptionsData.items.forEach((item) => {
      const email = item.customer_email || 'anonymous-customer@factory.local';
      const existing = customerMap.get(email);
      if (existing) {
        existing.orderCount += 1;
        existing.totalPointsSpent += item.points_spent;
        if (new Date(item.created_at) > new Date(existing.lastActive)) {
          existing.lastActive = item.created_at;
          existing.latestStatus = item.status;
        }
      } else {
        customerMap.set(email, {
          email,
          orderCount: 1,
          totalPointsSpent: item.points_spent,
          lastActive: item.created_at,
          latestStatus: item.status,
        });
      }
    });
  }

  const customers = Array.from(customerMap.values()).filter((c) =>
    c.email.toLowerCase().includes(search.toLowerCase().trim())
  );

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white tracking-tight">
          Observed Customers (Redemption Activity)
        </h2>
        <p className="text-xs text-slate-400 mt-1">
          Displays active customer profiles observed strictly through reward redemptions. Registered customers who have not placed a redemption are not enumerated.
        </p>
      </div>

      {/* Backend API Notice */}
      <Card className="border-blue-900/40 bg-blue-950/20 p-4 flex items-start gap-3">
        <Info size={18} className="text-blue-400 shrink-0 mt-0.5" />
        <div className="text-xs text-slate-300 leading-relaxed">
          <strong className="text-blue-300">Customer Enumeration Limitation &amp; Data Minimization:</strong> The
          backend does not expose an administrative customer enumeration endpoint (e.g. <code>/api/v1/admin/customers</code>).
          To respect data minimization and prevent full user enumeration, this page only aggregates customer accounts
          directly observed through completed or pending reward redemptions (<code>/api/v1/admin/redemptions</code>).
          Registered customers who have only claimed product codes or who have not initiated any redemptions are not
          included in this view. No passwords, credentials, phone numbers, or unnecessary personal data are queried or displayed.
        </div>
      </Card>

      {/* Search */}
      <div className="w-full sm:w-80">
        <SearchInput
          value={search}
          onChange={setSearch}
          placeholder="Filter by customer email..."
        />
      </div>

      {/* Customer Activity Table */}
      {isLoading ? (
        <div className="h-64 bg-slate-900 border border-slate-800 rounded-xl animate-pulse" />
      ) : customers.length === 0 ? (
        <Card className="text-center py-12 text-slate-400 text-xs">
          No customer redemption activity observed.
        </Card>
      ) : (
        <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-x-auto shadow-sm">
          <table className="w-full text-left text-xs text-slate-200">
            <thead className="bg-slate-950/80 text-slate-400 uppercase font-semibold tracking-wider border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">Observed Customer Email</th>
                <th className="py-3 px-4 text-center">Observed Orders</th>
                <th className="py-3 px-4 text-right">Points Redeemed (Observed)</th>
                <th className="py-3 px-4">Latest Order Status</th>
                <th className="py-3 px-4 text-right">Last Redemption Date</th>
                <th className="py-3 px-4 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/80">
              {customers.map((c) => (
                <tr key={c.email} className="hover:bg-slate-800/40 transition-colors">
                  <td className="py-3.5 px-4 font-mono font-medium text-slate-100">
                    {c.email}
                  </td>
                  <td className="py-3.5 px-4 text-center">
                    <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300 font-semibold">
                      {c.orderCount}
                    </span>
                  </td>
                  <td className="py-3.5 px-4 text-right font-bold text-amber-400">
                    {c.totalPointsSpent.toLocaleString()} pts
                  </td>
                  <td className="py-3.5 px-4">
                    <StatusBadge status={c.latestStatus} />
                  </td>
                  <td className="py-3.5 px-4 text-right text-slate-400">
                    {new Date(c.lastActive).toLocaleDateString()}
                  </td>
                  <td className="py-3.5 px-4 text-right">
                    <Link
                      to={`/redemptions?search=${encodeURIComponent(c.email)}`}
                      className="text-blue-400 hover:text-blue-300 inline-flex items-center gap-1 font-medium"
                    >
                      <span>Orders</span>
                      <ArrowRight size={12} />
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
