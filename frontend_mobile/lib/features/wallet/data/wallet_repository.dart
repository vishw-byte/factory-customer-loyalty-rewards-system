import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../../core/constants/api_endpoints.dart';
import '../../../core/network/api_error.dart';
import '../../../core/network/dio_client.dart';
import '../domain/wallet_model.dart';
import '../domain/wallet_transaction_model.dart';

final walletRepositoryProvider = Provider<WalletRepository>((ref) {
  final dio = ref.watch(dioProvider);
  return WalletRepository(dio);
});

class WalletRepository {
  final Dio _dio;

  WalletRepository(this._dio);

  Future<WalletModel> getWallet() async {
    try {
      final response = await _dio.get(ApiEndpoints.wallet);
      return WalletModel.fromJson(response.data as Map<String, dynamic>);
    } on DioException catch (e) {
      throw ApiError.fromDioException(e);
    }
  }

  Future<List<WalletTransactionModel>> getTransactions({
    int page = 1,
    int pageSize = 20,
    String? transactionType,
  }) async {
    try {
      final queryParams = {
        'page': page,
        'page_size': pageSize,
        if (transactionType != null && transactionType.isNotEmpty)
          'transaction_type': transactionType.toUpperCase(),
      };

      final response = await _dio.get(
        ApiEndpoints.walletTransactions,
        queryParameters: queryParams,
      );

      final data = response.data as Map<String, dynamic>;
      final items = data['items'] as List<dynamic>? ?? [];
      return items
          .map(
            (item) =>
                WalletTransactionModel.fromJson(item as Map<String, dynamic>),
          )
          .toList();
    } on DioException catch (e) {
      throw ApiError.fromDioException(e);
    }
  }
}
