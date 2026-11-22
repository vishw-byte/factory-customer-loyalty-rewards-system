import 'package:flutter/material.dart';
import '../../../../core/constants/app_colors.dart';
import '../../../../core/utils/date_formatter.dart';
import '../../domain/wallet_transaction_model.dart';

class TransactionTile extends StatelessWidget {
  final WalletTransactionModel transaction;

  const TransactionTile({super.key, required this.transaction});

  @override
  Widget build(BuildContext context) {
    IconData getIcon() {
      if (transaction.isCredit) return Icons.arrow_downward_rounded;
      if (transaction.isDebit) return Icons.arrow_upward_rounded;
      if (transaction.isRefund) return Icons.replay_rounded;
      return Icons.swap_horiz_rounded;
    }

    Color getColor() {
      if (transaction.isCredit) return AppColors.success;
      if (transaction.isDebit) return AppColors.secondary;
      if (transaction.isRefund) return AppColors.info;
      return AppColors.textSecondary;
    }

    String getTitle() {
      if (transaction.isCredit) return 'Product Code Redeemed';
      if (transaction.isDebit) return 'Reward Redeemed';
      if (transaction.isRefund) return 'Redemption Refunded';
      return 'Balance Adjustment';
    }

    final isPositive = transaction.amount > 0;
    final sign = isPositive ? '+' : '';
    final amountText = '$sign${transaction.amount} pts';

    return Container(
      margin: const EdgeInsets.symmetric(vertical: 6),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: AppColors.border, width: 1),
      ),
      child: Row(
        children: [
          Container(
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(
              color: getColor().withValues(alpha: 0.15),
              borderRadius: BorderRadius.circular(10),
            ),
            child: Icon(getIcon(), color: getColor(), size: 20),
          ),
          const SizedBox(width: 14),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  getTitle(),
                  style: const TextStyle(
                    fontSize: 15,
                    fontWeight: FontWeight.w600,
                    color: AppColors.textPrimary,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  transaction.notes ??
                      DateFormatter.formatDateTime(transaction.createdAt),
                  style: const TextStyle(
                    fontSize: 12,
                    color: AppColors.textMuted,
                  ),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),
              ],
            ),
          ),
          const SizedBox(width: 12),
          Column(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              Text(
                amountText,
                style: TextStyle(
                  fontSize: 15,
                  fontWeight: FontWeight.bold,
                  color: isPositive ? AppColors.success : AppColors.textPrimary,
                ),
              ),
              const SizedBox(height: 4),
              Text(
                'Bal: ${transaction.balanceAfter}',
                style: const TextStyle(
                  fontSize: 11,
                  color: AppColors.textMuted,
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}
