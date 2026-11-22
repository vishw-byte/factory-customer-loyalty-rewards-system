import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../../core/constants/app_colors.dart';
import '../../../core/widgets/error_view.dart';
import '../../../core/widgets/loading_indicator.dart';
import '../../../core/widgets/points_badge.dart';
import '../../../core/widgets/primary_button.dart';
import '../../wallet/presentation/wallet_controller.dart';
import 'rewards_controller.dart';
import 'widgets/redeem_modal.dart';

class RewardDetailScreen extends ConsumerWidget {
  final String rewardId;

  const RewardDetailScreen({super.key, required this.rewardId});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final rewardAsync = ref.watch(rewardDetailProvider(rewardId));
    final walletAsync = ref.watch(walletProvider);
    final userBalance = walletAsync.valueOrNull?.balance ?? 0;

    return Scaffold(
      appBar: AppBar(title: const Text('Reward Details')),
      body: rewardAsync.when(
        data: (reward) {
          final hasEnough = userBalance >= reward.pointsRequired;
          final isOutOfStock = reward.isOutOfStock;

          return SingleChildScrollView(
            padding: const EdgeInsets.all(20),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                // Reward Image
                Container(
                  height: 240,
                  width: double.infinity,
                  decoration: BoxDecoration(
                    color: AppColors.surface,
                    borderRadius: BorderRadius.circular(20),
                    border: Border.all(color: AppColors.border),
                  ),
                  clipBehavior: Clip.antiAlias,
                  child:
                      reward.imageUrl != null &&
                          reward.imageUrl!.startsWith('http')
                      ? Image.network(
                          reward.imageUrl!,
                          fit: BoxFit.cover,
                          errorBuilder: (_, __, ___) => _fallbackImage(),
                        )
                      : _fallbackImage(),
                ),

                const SizedBox(height: 24),

                // Name & Points
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Expanded(
                      child: Text(
                        reward.name,
                        style: const TextStyle(
                          fontSize: 24,
                          fontWeight: FontWeight.bold,
                          color: AppColors.textPrimary,
                        ),
                      ),
                    ),
                    PointsBadge(points: reward.pointsRequired, isLarge: true),
                  ],
                ),

                const SizedBox(height: 12),

                // Stock Status
                Row(
                  children: [
                    Container(
                      width: 8,
                      height: 8,
                      decoration: BoxDecoration(
                        color: isOutOfStock
                            ? AppColors.error
                            : AppColors.success,
                        shape: BoxShape.circle,
                      ),
                    ),
                    const SizedBox(width: 8),
                    Text(
                      isOutOfStock
                          ? 'Out of Stock'
                          : 'In Stock (${reward.stockQuantity} units available)',
                      style: TextStyle(
                        color: isOutOfStock
                            ? AppColors.error
                            : AppColors.success,
                        fontSize: 13,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ],
                ),

                const SizedBox(height: 24),
                const Divider(),
                const SizedBox(height: 20),

                // Description
                const Text(
                  'About this Reward',
                  style: TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.bold,
                    color: AppColors.textPrimary,
                  ),
                ),
                const SizedBox(height: 8),
                Text(
                  reward.description ??
                      'Genuine factory quality merchandise and replacement accessories.',
                  style: const TextStyle(
                    fontSize: 14,
                    color: AppColors.textSecondary,
                    height: 1.5,
                  ),
                ),

                const SizedBox(height: 32),

                // Action Callout / Button
                PrimaryButton(
                  text: isOutOfStock
                      ? 'Item Out of Stock'
                      : (hasEnough
                            ? 'Redeem for ${reward.pointsRequired} Points'
                            : 'Need ${reward.pointsRequired - userBalance} More Points'),
                  icon: Icons.shopping_bag_outlined,
                  onPressed: (!isOutOfStock && hasEnough)
                      ? () {
                          showModalBottomSheet(
                            context: context,
                            isScrollControlled: true,
                            backgroundColor: AppColors.surface,
                            shape: const RoundedRectangleBorder(
                              borderRadius: BorderRadius.vertical(
                                top: Radius.circular(24),
                              ),
                            ),
                            builder: (_) => RedeemModal(reward: reward),
                          );
                        }
                      : null,
                ),
              ],
            ),
          );
        },
        loading: () => const LoadingIndicator(),
        error: (e, _) => ErrorView(
          message: e.toString(),
          onRetry: () => ref.invalidate(rewardDetailProvider(rewardId)),
        ),
      ),
    );
  }

  Widget _fallbackImage() {
    return Center(
      child: Icon(
        Icons.card_giftcard_rounded,
        size: 72,
        color: AppColors.primary.withValues(alpha: 0.5),
      ),
    );
  }
}
