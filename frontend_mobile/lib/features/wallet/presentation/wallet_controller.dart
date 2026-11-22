import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../data/wallet_repository.dart';
import '../domain/wallet_model.dart';
import '../domain/wallet_transaction_model.dart';

final walletProvider = FutureProvider.autoDispose<WalletModel>((ref) async {
  final repository = ref.watch(walletRepositoryProvider);
  return await repository.getWallet();
});

final selectedTransactionFilterProvider = StateProvider<String?>((ref) => null);

final walletTransactionsProvider =
    FutureProvider.autoDispose<List<WalletTransactionModel>>((ref) async {
      final repository = ref.watch(walletRepositoryProvider);
      final filter = ref.watch(selectedTransactionFilterProvider);
      return await repository.getTransactions(
        page: 1,
        pageSize: 50,
        transactionType: filter,
      );
    });
