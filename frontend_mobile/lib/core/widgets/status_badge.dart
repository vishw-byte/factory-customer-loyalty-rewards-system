import 'package:flutter/material.dart';
import '../constants/app_colors.dart';

class StatusBadge extends StatelessWidget {
  final String status;

  const StatusBadge({super.key, required this.status});

  @override
  Widget build(BuildContext context) {
    Color getStatusColor() {
      switch (status.toUpperCase()) {
        case 'COMPLETED':
        case 'DELIVERED':
        case 'ACTIVE':
          return AppColors.success;
        case 'SHIPPED':
        case 'PROCESSING':
          return AppColors.info;
        case 'PENDING':
          return AppColors.warning;
        case 'CANCELLED':
        case 'REJECTED':
        case 'REVOKED':
          return AppColors.error;
        default:
          return AppColors.textMuted;
      }
    }

    final color = getStatusColor();

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.15),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: color.withValues(alpha: 0.4), width: 1),
      ),
      child: Text(
        status.toUpperCase(),
        style: TextStyle(
          color: color,
          fontSize: 11,
          fontWeight: FontWeight.bold,
          letterSpacing: 0.5,
        ),
      ),
    );
  }
}
