import React, { useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Truck,
  ArrowLeft,
  CheckCircle2,
} from 'lucide-react';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { StatusBadge } from '../../components/ui/StatusBadge';
import { Modal } from '../../components/ui/Modal';
import { ConfirmDialog } from '../../components/ui/ConfirmDialog';
import { useToast } from '../../components/ui/Toast';
import { redemptionService } from '../../services/redemptionService';
import { getErrorMessage } from '../../services/api';
import { RedemptionStatus } from '../../types';

export const RedemptionDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const queryClient = useQueryClient();
  const { showSuccess, showError } = useToast();

  // Modals
  const [isShipModalOpen, setIsShipModalOpen] = useState(false);
  const [trackingNumber, setTrackingNumber] = useState('');
  const [shipNotes, setShipNotes] = useState('');

  const [isDeliverModalOpen, setIsDeliverModalOpen] = useState(false);

  const [isRejectModalOpen, setIsRejectModalOpen] = useState(false);
  const [rejectionReason, setRejectionReason] = useState('');
  const [rejectNotes, setRejectNotes] = useState('');

  const { data: order, isLoading } = useQuery({
    queryKey: ['redemption-detail', id],
    queryFn: () => redemptionService.getRedemptionDetail(id!),
    enabled: !!id,
  });

  // Status mutation
  const statusMutation = useMutation({
    mutationFn: ({
      status,
      tracking_number,
      rejection_reason,
      notes,
    }: {
      status: RedemptionStatus;
      tracking_number?: string;
      rejection_reason?: string;
      notes?: string;
    }) =>
      redemptionService.updateRedemptionStatus(id!, {
        status,
        tracking_number: tracking_number?.trim() || undefined,
        rejection_reason: rejection_reason?.trim() || undefined,
        notes: notes?.trim() || undefined,
      }),
    onSuccess: (updated) => {
      showSuccess(`Order status updated to ${updated.status}.`);
      setIsShipModalOpen(false);
      setIsDeliverModalOpen(false);
      setIsRejectModalOpen(false);
      queryClient.invalidateQueries({ queryKey: ['redemption-detail', id] });
      queryClient.invalidateQueries({ queryKey: ['admin-redemptions'] });
    },
    onError: (err) => {
      showError(getErrorMessage(err));
    },
  });

  const handleShipSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!trackingNumber.trim()) {
      showError('Tracking number cannot be empty when marking as SHIPPED.');
      return;
    }
    statusMutation.mutate({
      status: 'SHIPPED',
      tracking_number: trackingNumber.trim(),
      notes: shipNotes.trim() || undefined,
    });
  };

  const handleRejectSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!rejectionReason.trim()) {
      showError('Rejection justification is strictly mandatory.');
      return;
    }
    statusMutation.mutate({
      status: 'REJECTED',
      rejection_reason: rejectionReason.trim(),
      notes: rejectNotes.trim() || undefined,
    });
  };

  if (isLoading) {
    return (
      <div className="space-y-6">
        <div className="h-8 bg-slate-900 rounded w-1/4 animate-pulse" />
        <div className="h-48 bg-slate-900 rounded-xl animate-pulse" />
      </div>
    );
  }

  if (!order) {
    return (
      <div className="text-center py-16 text-slate-400">
        <p className="text-base font-semibold">Redemption order not found.</p>
        <Link to="/redemptions" className="mt-4 inline-block text-blue-400 hover:underline text-sm">
          Return to Redemptions
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Top Bar */}
      <div className="flex items-center justify-between">
        <Link
          to="/redemptions"
          className="inline-flex items-center gap-2 text-xs text-slate-400 hover:text-slate-200 transition-colors"
        >
          <ArrowLeft size={16} />
          <span>Back to Redemptions</span>
        </Link>

        {/* Action Controls based on backend status lifecycle */}
        <div className="flex items-center gap-2">
          {order.status === 'PENDING' && (
            <>
              <Button
                size="sm"
                variant="danger"
                onClick={() => {
                  setRejectionReason('');
                  setRejectNotes('');
                  setIsRejectModalOpen(true);
                }}
              >
                Reject &amp; Refund Order
              </Button>
              <Button
                size="sm"
                onClick={() => {
                  setTrackingNumber(order.tracking_number || '');
                  setShipNotes('');
                  setIsShipModalOpen(true);
                }}
                className="flex items-center gap-1.5"
              >
                <Truck size={16} />
                <span>Ship Order</span>
              </Button>
            </>
          )}

          {order.status === 'SHIPPED' && (
            <Button
              size="sm"
              onClick={() => setIsDeliverModalOpen(true)}
              className="flex items-center gap-1.5 bg-emerald-600 hover:bg-emerald-500"
            >
              <CheckCircle2 size={16} />
              <span>Confirm Delivered</span>
            </Button>
          )}
        </div>
      </div>

      {/* Order Header Card */}
      <Card className="border-slate-800 bg-slate-900 p-6 space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-slate-800">
          <div>
            <div className="flex items-center gap-3">
              <h2 className="text-2xl font-bold font-mono text-white tracking-tight">
                Order #{order.id.substring(0, 8)}
              </h2>
              <StatusBadge status={order.status} />
            </div>
            <p className="text-xs text-slate-500 font-mono mt-1">UUID: {order.id}</p>
          </div>

          <div className="bg-amber-500/10 border border-amber-500/20 px-4 py-2 rounded-xl text-amber-400 font-bold text-lg">
            {order.points_spent.toLocaleString()} Points Spent
          </div>
        </div>

        {/* Fulfillment Timeline */}
        <div>
          <h4 className="text-xs uppercase font-semibold text-slate-400 mb-3">
            Fulfillment Stage Timeline
          </h4>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
            <div
              className={`p-3 rounded-xl border ${
                order.created_at
                  ? 'border-blue-500/40 bg-blue-950/20 text-blue-300'
                  : 'border-slate-800 bg-slate-950 text-slate-500'
              }`}
            >
              <div className="font-semibold text-slate-200">1. Placed (Pending)</div>
              <div className="text-[11px] text-slate-400 mt-1">
                {new Date(order.created_at).toLocaleString()}
              </div>
            </div>

            <div
              className={`p-3 rounded-xl border ${
                order.shipped_at
                  ? 'border-blue-500/40 bg-blue-950/20 text-blue-300'
                  : 'border-slate-800 bg-slate-950 text-slate-500'
              }`}
            >
              <div className="font-semibold text-slate-200">2. Dispatched (Shipped)</div>
              <div className="text-[11px] text-slate-400 mt-1">
                {order.shipped_at
                  ? new Date(order.shipped_at).toLocaleString()
                  : 'Awaiting Dispatch'}
              </div>
            </div>

            <div
              className={`p-3 rounded-xl border ${
                order.delivered_at
                  ? 'border-emerald-500/40 bg-emerald-950/20 text-emerald-300'
                  : order.status === 'REJECTED' || order.status === 'CANCELLED'
                  ? 'border-red-500/40 bg-red-950/20 text-red-300'
                  : 'border-slate-800 bg-slate-950 text-slate-500'
              }`}
            >
              <div className="font-semibold text-slate-200">
                {order.status === 'REJECTED'
                  ? 'Terminal: Rejected & Refunded'
                  : order.status === 'CANCELLED'
                  ? 'Terminal: Cancelled'
                  : '3. Completed (Delivered)'}
              </div>
              <div className="text-[11px] text-slate-400 mt-1">
                {order.delivered_at
                  ? new Date(order.delivered_at).toLocaleString()
                  : order.cancelled_at
                  ? new Date(order.cancelled_at).toLocaleString()
                  : 'Awaiting Delivery'}
              </div>
            </div>
          </div>
        </div>

        {/* Details Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 pt-4 border-t border-slate-800">
          {/* Customer & Reward Details */}
          <div className="space-y-4">
            <h4 className="text-xs uppercase font-semibold text-slate-400">
              Customer &amp; Reward Specifications
            </h4>
            <div className="bg-slate-950 border border-slate-800 rounded-xl p-4 space-y-3 text-xs">
              <div className="flex justify-between">
                <span className="text-slate-500">Customer Name:</span>
                <span className="text-slate-200 font-medium">{order.customer_name || '—'}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Customer Email:</span>
                <span className="text-slate-200 font-mono">{order.customer_email || '—'}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Reward Item:</span>
                <span className="text-slate-200 font-semibold">{order.reward_name}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Reward Type:</span>
                <span className="text-slate-300 font-mono">{order.reward_type}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Idempotency Key:</span>
                <span className="text-slate-400 font-mono text-[10px]">
                  {order.idempotency_key || '—'}
                </span>
              </div>
            </div>
          </div>

          {/* Delivery & Tracking Details */}
          <div className="space-y-4">
            <h4 className="text-xs uppercase font-semibold text-slate-400">
              Delivery Address &amp; Courier Tracking
            </h4>
            <div className="bg-slate-950 border border-slate-800 rounded-xl p-4 space-y-3 text-xs">
              <div>
                <span className="text-slate-500 block">Confirmed Shipping Address:</span>
                <p className="text-slate-200 mt-1 font-medium bg-slate-900/60 p-2.5 rounded-lg border border-slate-800/80 leading-relaxed whitespace-pre-wrap">
                  {order.shipping_address || (
                    <span className="text-slate-500 italic">No physical delivery address (Digital voucher)</span>
                  )}
                </p>
              </div>

              <div className="flex justify-between items-center pt-2 border-t border-slate-800/80">
                <span className="text-slate-500">Courier Tracking #:</span>
                <span className="text-blue-400 font-mono font-bold">
                  {order.tracking_number || 'Unassigned'}
                </span>
              </div>

              {order.rejection_reason && (
                <div className="pt-2 border-t border-slate-800/80">
                  <span className="text-red-400 block font-semibold">Rejection Justification:</span>
                  <p className="text-red-300 mt-1 bg-red-950/30 border border-red-900/40 p-2.5 rounded-lg">
                    {order.rejection_reason}
                  </p>
                </div>
              )}
            </div>
          </div>
        </div>
      </Card>

      {/* Ship Order Modal */}
      <Modal
        isOpen={isShipModalOpen}
        onClose={() => setIsShipModalOpen(false)}
        title="Dispatch Order (SHIPPED)"
        description="Assign courier tracking information and advance order fulfillment"
      >
        <form onSubmit={handleShipSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-300 uppercase">
              Courier Tracking Number *
            </label>
            <input
              type="text"
              required
              value={trackingNumber}
              onChange={(e) => setTrackingNumber(e.target.value)}
              placeholder="e.g. FEDEX-8921820412"
              className="mt-1.5 w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded-lg text-sm font-mono text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-300 uppercase">
              Operational Notes (Optional)
            </label>
            <input
              type="text"
              value={shipNotes}
              onChange={(e) => setShipNotes(e.target.value)}
              placeholder="e.g. Dispatched via standard ground"
              className="mt-1.5 w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded-lg text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div className="flex items-center justify-end gap-3 pt-4 border-t border-slate-800">
            <Button
              type="button"
              variant="outline"
              onClick={() => setIsShipModalOpen(false)}
              disabled={statusMutation.isPending}
            >
              Cancel
            </Button>
            <Button type="submit" isLoading={statusMutation.isPending}>
              Confirm Shipment
            </Button>
          </div>
        </form>
      </Modal>

      {/* Deliver Order Confirm Dialog */}
      <ConfirmDialog
        isOpen={isDeliverModalOpen}
        onClose={() => setIsDeliverModalOpen(false)}
        onConfirm={() =>
          statusMutation.mutate({
            status: 'DELIVERED',
          })
        }
        title="Confirm Order Delivered"
        message="Mark this order as DELIVERED? This moves the order into its terminal completed status."
        confirmText="Confirm Delivered"
        variant="primary"
        isLoading={statusMutation.isPending}
      />

      {/* Reject & Refund Modal */}
      <Modal
        isOpen={isRejectModalOpen}
        onClose={() => setIsRejectModalOpen(false)}
        title="Reject Order &amp; Refund Points"
        description="Irreversible financial action: restores points to customer wallet & restocks inventory"
      >
        <form onSubmit={handleRejectSubmit} className="space-y-4">
          <div className="p-3 bg-red-950/40 border border-red-900/60 rounded-xl text-xs text-red-300 leading-relaxed">
            Rejecting this order will atomically refund{' '}
            <strong>{order.points_spent} points</strong> to the customer's digital
            wallet, restock the reward inventory count by 1, and mark the order
            as REJECTED.
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-300 uppercase">
              Rejection Reason *
            </label>
            <textarea
              rows={3}
              required
              value={rejectionReason}
              onChange={(e) => setRejectionReason(e.target.value)}
              placeholder="e.g. Undeliverable shipping destination, discontinued replacement unit..."
              className="mt-1.5 w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded-lg text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-red-500"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-300 uppercase">
              Internal Notes (Optional)
            </label>
            <input
              type="text"
              value={rejectNotes}
              onChange={(e) => setRejectNotes(e.target.value)}
              placeholder="e.g. Handled by shift manager"
              className="mt-1.5 w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded-lg text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-slate-700"
            />
          </div>

          <div className="flex items-center justify-end gap-3 pt-4 border-t border-slate-800">
            <Button
              type="button"
              variant="outline"
              onClick={() => setIsRejectModalOpen(false)}
              disabled={statusMutation.isPending}
            >
              Cancel
            </Button>
            <Button
              type="submit"
              variant="danger"
              isLoading={statusMutation.isPending}
            >
              Reject &amp; Refund Order
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
