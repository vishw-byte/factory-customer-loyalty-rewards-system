import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../home/presentation/home_controller.dart';
import '../../wallet/presentation/wallet_controller.dart';
import '../data/redemptions_repository.dart';
import '../domain/redemption_detail_model.dart';
import '../domain/redemption_item_model.dart';

final customerRedemptionsProvider =
    FutureProvider.autoDispose<List<RedemptionItemModel>>((ref) async {
      final repo = ref.watch(redemptionsRepositoryProvider);
      return await repo.listRedemptions(page: 1, pageSize: 50);
    });

final redemptionDetailProvider = FutureProvider.autoDispose
    .family<RedemptionDetailModel, String>((ref, id) async {
      final repo = ref.watch(redemptionsRepositoryProvider);
      return await repo.getRedemptionDetail(id);
    });

final redemptionCancellationProvider =
    Provider.autoDispose<RedemptionCancellationService>((ref) {
      final repo = ref.watch(redemptionsRepositoryProvider);
      return RedemptionCancellationService(repo, ref);
    });

class RedemptionCancellationService {
  final RedemptionsRepository _repo;
  final Ref _ref;

  RedemptionCancellationService(this._repo, this._ref);

  Future<Map<String, dynamic>> cancel(String redemptionId) async {
    final response = await _repo.cancelRedemption(redemptionId);

    // Refresh orders, wallet balance, and transactions upon refund
    _ref.invalidate(customerRedemptionsProvider);
    _ref.invalidate(redemptionDetailProvider(redemptionId));
    _ref.invalidate(walletProvider);
    _ref.invalidate(walletTransactionsProvider);
    _ref.invalidate(homeDashboardProvider);

    return response;
  }

  Future<RedemptionDetailModel> updateAddress({
    required String redemptionId,
    required String newAddress,
  }) async {
    final updated = await _repo.updateShippingAddress(
      redemptionId: redemptionId,
      newAddress: newAddress,
    );

    _ref.invalidate(redemptionDetailProvider(redemptionId));
    return updated;
  }
}
