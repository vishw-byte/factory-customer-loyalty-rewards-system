import 'package:flutter/material.dart';
import '../constants/app_colors.dart';

class PointsBadge extends StatelessWidget {
  final int points;
  final double fontSize;
  final bool isLarge;

  const PointsBadge({
    super.key,
    required this.points,
    this.fontSize = 14,
    this.isLarge = false,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: EdgeInsets.symmetric(
        horizontal: isLarge ? 16 : 10,
        vertical: isLarge ? 8 : 4,
      ),
      decoration: BoxDecoration(
        color: AppColors.secondary.withValues(alpha: 0.15),
        borderRadius: BorderRadius.circular(isLarge ? 12 : 20),
        border: Border.all(
          color: AppColors.secondary.withValues(alpha: 0.4),
          width: 1,
        ),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(
            Icons.stars_rounded,
            size: isLarge ? 22 : 16,
            color: AppColors.secondary,
          ),
          const SizedBox(width: 6),
          Text(
            '$points pts',
            style: TextStyle(
              fontSize: isLarge ? 18 : fontSize,
              fontWeight: FontWeight.bold,
              color: AppColors.secondary,
            ),
          ),
        ],
      ),
    );
  }
}
