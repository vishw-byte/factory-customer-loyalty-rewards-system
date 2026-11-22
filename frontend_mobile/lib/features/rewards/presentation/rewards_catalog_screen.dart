import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import '../../../core/constants/app_colors.dart';
import '../../../core/widgets/empty_state_view.dart';
import '../../../core/widgets/error_view.dart';
import '../../../core/widgets/loading_indicator.dart';
import 'rewards_controller.dart';
import 'widgets/reward_card.dart';

class RewardsCatalogScreen extends ConsumerWidget {
  const RewardsCatalogScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final rewardsAsync = ref.watch(rewardsListProvider);
    final searchController = TextEditingController(
      text: ref.watch(rewardSearchQueryProvider),
    );

    return Scaffold(
      appBar: AppBar(title: const Text('Rewards Catalog')),
      body: RefreshIndicator(
        onRefresh: () async {
          ref.invalidate(rewardsListProvider);
        },
        child: CustomScrollView(
          physics: const AlwaysScrollableScrollPhysics(),
          slivers: [
            // Search Bar Header
            SliverToBoxAdapter(
              child: Padding(
                padding: const EdgeInsets.fromLTRB(16, 12, 16, 16),
                child: TextField(
                  controller: searchController,
                  onSubmitted: (query) {
                    ref.read(rewardSearchQueryProvider.notifier).state = query
                        .trim();
                  },
                  decoration: InputDecoration(
                    hintText: 'Search merchandise, apparel & parts...',
                    prefixIcon: const Icon(
                      Icons.search,
                      color: AppColors.textMuted,
                    ),
                    suffixIcon: searchController.text.isNotEmpty
                        ? IconButton(
                            icon: const Icon(
                              Icons.clear,
                              color: AppColors.textMuted,
                            ),
                            onPressed: () {
                              searchController.clear();
                              ref
                                      .read(rewardSearchQueryProvider.notifier)
                                      .state =
                                  '';
                            },
                          )
                        : null,
                  ),
                ),
              ),
            ),

            // Rewards Grid Content
            rewardsAsync.when(
              data: (rewards) {
                if (rewards.isEmpty) {
                  return const SliverFillRemaining(
                    child: EmptyStateView(
                      title: 'No Rewards Found',
                      description:
                          'No rewards match your search or catalog is updating.',
                      icon: Icons.inventory_2_outlined,
                    ),
                  );
                }

                return SliverPadding(
                  padding: const EdgeInsets.symmetric(horizontal: 16),
                  sliver: SliverGrid(
                    gridDelegate:
                        const SliverGridDelegateWithFixedCrossAxisCount(
                          crossAxisCount: 2,
                          mainAxisSpacing: 16,
                          crossAxisSpacing: 16,
                          childAspectRatio: 0.72,
                        ),
                    delegate: SliverChildBuilderDelegate((context, index) {
                      final reward = rewards[index];
                      return RewardCard(
                        reward: reward,
                        onTap: () => context.push('/rewards/${reward.id}'),
                      );
                    }, childCount: rewards.length),
                  ),
                );
              },
              loading: () => const SliverFillRemaining(
                child: LoadingIndicator(message: 'Loading factory rewards...'),
              ),
              error: (e, _) => SliverFillRemaining(
                child: ErrorView(
                  message: e.toString(),
                  onRetry: () => ref.invalidate(rewardsListProvider),
                ),
              ),
            ),

            const SliverToBoxAdapter(child: SizedBox(height: 32)),
          ],
        ),
      ),
    );
  }
}
