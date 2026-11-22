import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../../core/constants/api_endpoints.dart';
import '../../../core/network/api_error.dart';
import '../../../core/network/dio_client.dart';
import '../domain/claim_result.dart';

final claimRepositoryProvider = Provider<ClaimRepository>((ref) {
  final dio = ref.watch(dioProvider);
  return ClaimRepository(dio);
});

class ClaimRepository {
  final Dio _dio;

  ClaimRepository(this._dio);

  Future<ClaimResult> claimCode(String rawCode) async {
    try {
      final payload = {'product_code': rawCode.trim()};
      final response = await _dio.post(ApiEndpoints.claimCode, data: payload);
      return ClaimResult.fromJson(response.data as Map<String, dynamic>);
    } on DioException catch (e) {
      throw ApiError.fromDioException(e);
    }
  }
}
