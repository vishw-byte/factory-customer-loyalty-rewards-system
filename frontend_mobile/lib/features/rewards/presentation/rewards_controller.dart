import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../home/presentation/home_controller.dart';
import '../../wallet/presentation/wallet_controller.dart';
import '../data/rewards_repository.dart';
import '../domain/redemption_result.dart';
import '../domain/reward_model.dart';

final rewardSearchQueryProvider = StateProvider<String>((ref) => '');

final rewardsListProvider = FutureProvider.autoDispose<List<RewardModel>>((
  ref,
) async {
  final repository = ref.watch(rewardsRepositoryProvider);
  final searchQuery = ref.watch(rewardSearchQueryProvider);
  return await repository.listRewards(
    page: 1,
    pageSize: 50,
    search: searchQuery.isNotEmpty ? searchQuery : null,
  );
});

final rewardDetailProvider = FutureProvider.autoDispose
    .family<RewardModel, String>((ref, id) async {
      final repository = ref.watch(rewardsRepositoryProvider);
      return await repository.getReward(id);
    });

final redemptionActionProvider = Provider.autoDispose<RedemptionActionService>((
  ref,
) {
  final repo = ref.watch(rewardsRepositoryProvider);
  return RedemptionActionService(repo, ref);
});

class RedemptionActionService {
  final RewardsRepository _repository;
  final Ref _ref;

  RedemptionActionService(this._repository, this._ref);

  Future<RedemptionResult> redeem({
    required String rewardId,
    required String idempotencyKey,
    String? shippingAddress,
    String? notes,
  }) async {
    final result = await _repository.redeemReward(
      rewardId: rewardId,
      idempotencyKey: idempotencyKey,
      shippingAddress: shippingAddress,
      notes: notes,
    );

    // Refresh wallet, transactions, and catalog stock
    _ref.invalidate(walletProvider);
    _ref.invalidate(walletTransactionsProvider);
    _ref.invalidate(rewardsListProvider);
    _ref.invalidate(homeDashboardProvider);

    return result;
  }
}
