import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../../core/constants/api_endpoints.dart';
import '../../../core/network/api_error.dart';
import '../../../core/network/dio_client.dart';
import '../domain/redemption_detail_model.dart';
import '../domain/redemption_item_model.dart';

final redemptionsRepositoryProvider = Provider<RedemptionsRepository>((ref) {
  final dio = ref.watch(dioProvider);
  return RedemptionsRepository(dio);
});

class RedemptionsRepository {
  final Dio _dio;

  RedemptionsRepository(this._dio);

  Future<List<RedemptionItemModel>> listRedemptions({
    int page = 1,
    int pageSize = 20,
  }) async {
    try {
      final response = await _dio.get(
        ApiEndpoints.redemptions,
        queryParameters: {'page': page, 'page_size': pageSize},
      );

      final data = response.data as Map<String, dynamic>;
      final items = data['items'] as List<dynamic>? ?? [];
      return items
          .map(
            (item) =>
                RedemptionItemModel.fromJson(item as Map<String, dynamic>),
          )
          .toList();
    } on DioException catch (e) {
      throw ApiError.fromDioException(e);
    }
  }

  Future<RedemptionDetailModel> getRedemptionDetail(String redemptionId) async {
    try {
      final response = await _dio.get(
        ApiEndpoints.redemptionDetail(redemptionId),
      );
      return RedemptionDetailModel.fromJson(
        response.data as Map<String, dynamic>,
      );
    } on DioException catch (e) {
      throw ApiError.fromDioException(e);
    }
  }

  Future<RedemptionDetailModel> updateShippingAddress({
    required String redemptionId,
    required String newAddress,
  }) async {
    try {
      final response = await _dio.patch(
        ApiEndpoints.updateShippingAddress(redemptionId),
        data: {'shipping_address': newAddress.trim()},
      );
      return RedemptionDetailModel.fromJson(
        response.data as Map<String, dynamic>,
      );
    } on DioException catch (e) {
      throw ApiError.fromDioException(e);
    }
  }

  Future<Map<String, dynamic>> cancelRedemption(String redemptionId) async {
    try {
      final response = await _dio.post(
        ApiEndpoints.cancelRedemption(redemptionId),
      );
      return response.data as Map<String, dynamic>;
    } on DioException catch (e) {
      throw ApiError.fromDioException(e);
    }
  }
}
