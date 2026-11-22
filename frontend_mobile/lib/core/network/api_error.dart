import 'package:dio/dio.dart';

/// Normalized Application Error representation.
class ApiError implements Exception {
  final String message;
  final int? statusCode;
  final dynamic details;
  final bool isNetworkError;
  final bool isUnauthorized;
  final bool isConflict;
  final bool isRateLimited;

  const ApiError({
    required this.message,
    this.statusCode,
    this.details,
    this.isNetworkError = false,
    this.isUnauthorized = false,
    this.isConflict = false,
    this.isRateLimited = false,
  });

  factory ApiError.fromDioException(DioException error) {
    if (error.type == DioExceptionType.connectionTimeout ||
        error.type == DioExceptionType.sendTimeout ||
        error.type == DioExceptionType.receiveTimeout ||
        error.type == DioExceptionType.connectionError) {
      return const ApiError(
        message:
            'Unable to connect to server. Please check your internet connection.',
        isNetworkError: true,
      );
    }

    final response = error.response;
    if (response == null) {
      return ApiError(
        message: error.message ?? 'An unexpected network error occurred.',
        isNetworkError: true,
      );
    }

    final statusCode = response.statusCode;
    String errorMessage = 'Request failed with status $statusCode.';
    dynamic errorDetails = response.data;

    if (response.data is Map<String, dynamic>) {
      final data = response.data as Map<String, dynamic>;
      if (data.containsKey('detail')) {
        final detail = data['detail'];
        if (detail is String) {
          errorMessage = detail;
        } else if (detail is List && detail.isNotEmpty) {
          // Pydantic validation error format: [{"loc": ..., "msg": ...}]
          final first = detail.first;
          if (first is Map && first.containsKey('msg')) {
            errorMessage = first['msg'].toString();
          } else {
            errorMessage = detail.toString();
          }
        }
      } else if (data.containsKey('message')) {
        errorMessage = data['message'].toString();
      }
    } else if (response.data is String &&
        (response.data as String).isNotEmpty) {
      errorMessage = response.data as String;
    }

    return ApiError(
      message: errorMessage,
      statusCode: statusCode,
      details: errorDetails,
      isUnauthorized: statusCode == 401,
      isConflict: statusCode == 409,
      isRateLimited: statusCode == 429,
    );
  }

  @override
  String toString() => message;
}
