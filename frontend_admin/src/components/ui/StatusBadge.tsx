import React from 'react';
import {
  BatchStatus,
  CodeStatus,
  RedemptionStatus,
  RewardStatus,
} from '../../types';

interface StatusBadgeProps {
  status:
    | BatchStatus
    | CodeStatus
    | RedemptionStatus
    | RewardStatus
    | 'ACTIVE'
    | 'INACTIVE'
    | string;
  className?: string;
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({
  status,
  className = '',
}) => {
  const getStyle = (s: string) => {
    switch (s.toUpperCase()) {
      // Success states
      case 'ACTIVE':
      case 'DELIVERED':
      case 'COMPLETED':
        return 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30';

      // Pending / Progress states
      case 'PENDING':
      case 'PENDING_GENERATION':
      case 'SHIPPED':
      case 'DRAFT':
        return 'bg-blue-500/10 text-blue-400 border-blue-500/30';

      // Neutral / Claimed states
      case 'REDEEMED':
      case 'CLAIMED':
        return 'bg-purple-500/10 text-purple-400 border-purple-500/30';

      // Inactive / Warning states
      case 'INACTIVE':
      case 'EXPIRED':
        return 'bg-amber-500/10 text-amber-400 border-amber-500/30';

      // Terminal Negative / Revoked states
      case 'CANCELLED':
      case 'REJECTED':
      case 'REVOKED':
      case 'VOID':
        return 'bg-red-500/10 text-red-400 border-red-500/30';

      default:
        return 'bg-slate-700/50 text-slate-300 border-slate-600/50';
    }
  };

  const formatText = (s: string) => {
    return s.replace(/_/g, ' ');
  };

  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${getStyle(
        status
      )} ${className}`}
    >
      <span className="mr-1.5 h-1.5 w-1.5 rounded-full bg-current" />
      {formatText(status)}
    </span>
  );
};
