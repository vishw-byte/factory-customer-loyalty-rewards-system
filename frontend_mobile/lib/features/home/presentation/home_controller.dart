import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../wallet/data/wallet_repository.dart';
import '../../wallet/domain/wallet_model.dart';
import '../../wallet/domain/wallet_transaction_model.dart';

class HomeDashboardData {
  final WalletModel wallet;
  final List<WalletTransactionModel> recentTransactions;

  const HomeDashboardData({
    required this.wallet,
    required this.recentTransactions,
  });
}

final homeDashboardProvider = FutureProvider.autoDispose<HomeDashboardData>((
  ref,
) async {
  final walletRepo = ref.watch(walletRepositoryProvider);

  // Fetch wallet summary & recent transactions concurrently
  final walletFuture = walletRepo.getWallet();
  final txFuture = walletRepo.getTransactions(page: 1, pageSize: 5);

  final results = await Future.wait([walletFuture, txFuture]);

  return HomeDashboardData(
    wallet: results[0] as WalletModel,
    recentTransactions: results[1] as List<WalletTransactionModel>,
  );
});
