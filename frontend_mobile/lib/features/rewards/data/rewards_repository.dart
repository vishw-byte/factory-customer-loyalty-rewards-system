import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../../core/constants/api_endpoints.dart';
import '../../../core/network/api_error.dart';
import '../../../core/network/dio_client.dart';
import '../domain/redemption_result.dart';
import '../domain/reward_model.dart';

final rewardsRepositoryProvider = Provider<RewardsRepository>((ref) {
  final dio = ref.watch(dioProvider);
  return RewardsRepository(dio);
});

class RewardsRepository {
  final Dio _dio;

  RewardsRepository(this._dio);

  Future<List<RewardModel>> listRewards({
    int page = 1,
    int pageSize = 20,
    String? search,
  }) async {
    try {
      final queryParams = {
        'page': page,
        'page_size': pageSize,
        if (search != null && search.trim().isNotEmpty) 'search': search.trim(),
      };

      final response = await _dio.get(
        ApiEndpoints.rewards,
        queryParameters: queryParams,
      );

      final data = response.data as Map<String, dynamic>;
      final items = data['items'] as List<dynamic>? ?? [];
      return items
          .map((item) => RewardModel.fromJson(item as Map<String, dynamic>))
          .toList();
    } on DioException catch (e) {
      throw ApiError.fromDioException(e);
    }
  }

  Future<RewardModel> getReward(String rewardId) async {
    try {
      final response = await _dio.get(ApiEndpoints.rewardDetail(rewardId));
      return RewardModel.fromJson(response.data as Map<String, dynamic>);
    } on DioException catch (e) {
      throw ApiError.fromDioException(e);
    }
  }

  Future<RedemptionResult> redeemReward({
    required String rewardId,
    required String idempotencyKey,
    String? shippingAddress,
    String? notes,
  }) async {
    try {
      final payload = {
        if (shippingAddress != null && shippingAddress.trim().isNotEmpty)
          'shipping_address': shippingAddress.trim(),
        if (notes != null && notes.trim().isNotEmpty) 'notes': notes.trim(),
      };

      final options = Options(headers: {'Idempotency-Key': idempotencyKey});

      final response = await _dio.post(
        ApiEndpoints.redeemReward(rewardId),
        data: payload,
        options: options,
      );

      return RedemptionResult.fromJson(response.data as Map<String, dynamic>);
    } on DioException catch (e) {
      throw ApiError.fromDioException(e);
    }
  }
}
