import 'package:dio/dio.dart';
import '../config/app_config.dart';
import '../constants/api_endpoints.dart';
import '../storage/secure_storage_service.dart';

class AuthInterceptor extends QueuedInterceptor {
  final SecureStorageService _storageService;
  final Dio _refreshDio;
  final void Function()? onSessionExpired;

  AuthInterceptor({
    required SecureStorageService storageService,
    required Dio refreshDio,
    this.onSessionExpired,
  }) : _storageService = storageService,
       _refreshDio = refreshDio;

  @override
  void onRequest(
    RequestOptions options,
    RequestInterceptorHandler handler,
  ) async {
    // Skip token injection for public auth endpoints
    if (options.path.contains(ApiEndpoints.login) ||
        options.path.contains(ApiEndpoints.register) ||
        options.path.contains(ApiEndpoints.refresh)) {
      return handler.next(options);
    }

    final token = await _storageService.getAccessToken();
    if (token != null && token.isNotEmpty) {
      options.headers['Authorization'] = 'Bearer $token';
    }
    return handler.next(options);
  }

  @override
  void onError(DioException err, ErrorInterceptorHandler handler) async {
    // Check if error is 401 Unauthorized
    if (err.response?.statusCode == 401) {
      // If error occurred on login or refresh itself, do not attempt to refresh
      if (err.requestOptions.path.contains(ApiEndpoints.login) ||
          err.requestOptions.path.contains(ApiEndpoints.refresh)) {
        return handler.next(err);
      }

      final refreshToken = await _storageService.getRefreshToken();
      if (refreshToken != null && refreshToken.isNotEmpty) {
        try {
          // Attempt token rotation
          final refreshResponse = await _refreshDio.post(
            '${AppConfig.apiBaseUrl}${ApiEndpoints.refresh}',
            data: {'refresh_token': refreshToken},
          );

          if (refreshResponse.statusCode == 200 &&
              refreshResponse.data != null) {
            final data = refreshResponse.data as Map<String, dynamic>;
            final newAccessToken = data['access_token'] as String;
            final newRefreshToken = data['refresh_token'] as String;

            await _storageService.saveAccessToken(newAccessToken);
            await _storageService.saveRefreshToken(newRefreshToken);

            // Retry original request with updated access token
            final requestOptions = err.requestOptions;
            requestOptions.headers['Authorization'] = 'Bearer $newAccessToken';

            final retryResponse = await _refreshDio.fetch(requestOptions);
            return handler.resolve(retryResponse);
          }
        } catch (_) {
          // Refresh failed or refresh token expired/revoked
          await _storageService.clearAllTokens();
          onSessionExpired?.call();
          return handler.next(err);
        }
      } else {
        await _storageService.clearAllTokens();
        onSessionExpired?.call();
      }
    }

    return handler.next(err);
  }
}
