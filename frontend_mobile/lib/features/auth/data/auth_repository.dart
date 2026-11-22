import 'dart:convert';
import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../../core/constants/api_endpoints.dart';
import '../../../core/network/api_error.dart';
import '../../../core/network/dio_client.dart';
import '../../../core/storage/secure_storage_service.dart';
import '../domain/token_model.dart';
import '../domain/user_model.dart';

final authRepositoryProvider = Provider<AuthRepository>((ref) {
  final dio = ref.watch(dioProvider);
  final storage = ref.watch(secureStorageServiceProvider);
  return AuthRepository(dio: dio, storage: storage);
});

class AuthRepository {
  final Dio _dio;
  final SecureStorageService _storage;

  AuthRepository({required Dio dio, required SecureStorageService storage})
    : _dio = dio,
      _storage = storage;

  Future<UserModel> register({
    required String email,
    required String password,
    required String fullName,
    String? phone,
  }) async {
    try {
      final payload = {
        'email': email.trim().toLowerCase(),
        'password': password,
        'full_name': fullName.trim(),
        if (phone != null && phone.trim().isNotEmpty) 'phone': phone.trim(),
      };

      final response = await _dio.post(ApiEndpoints.register, data: payload);
      return UserModel.fromJson(response.data as Map<String, dynamic>);
    } on DioException catch (e) {
      throw ApiError.fromDioException(e);
    }
  }

  Future<UserModel> login({
    required String email,
    required String password,
  }) async {
    try {
      final payload = {
        'email': email.trim().toLowerCase(),
        'password': password,
      };

      final response = await _dio.post(ApiEndpoints.login, data: payload);
      final token = TokenModel.fromJson(response.data as Map<String, dynamic>);

      await _storage.saveAccessToken(token.accessToken);
      await _storage.saveRefreshToken(token.refreshToken);

      // Fetch user profile
      final user = await getMe();
      await _storage.saveUserData(jsonEncode(user.toJson()));
      return user;
    } on DioException catch (e) {
      throw ApiError.fromDioException(e);
    }
  }

  Future<UserModel> getMe() async {
    try {
      final response = await _dio.get(ApiEndpoints.me);
      return UserModel.fromJson(response.data as Map<String, dynamic>);
    } on DioException catch (e) {
      throw ApiError.fromDioException(e);
    }
  }

  Future<void> logout() async {
    try {
      final refreshToken = await _storage.getRefreshToken();
      if (refreshToken != null && refreshToken.isNotEmpty) {
        await _dio.post(
          ApiEndpoints.logout,
          data: {'refresh_token': refreshToken},
        );
      }
    } catch (_) {
      // Ignore network errors on logout to guarantee client-side cleanup
    } finally {
      await _storage.clearAllTokens();
    }
  }

  Future<UserModel?> restoreSession() async {
    final token = await _storage.getAccessToken();
    if (token == null || token.isEmpty) return null;

    final cachedUserJson = await _storage.getUserData();
    if (cachedUserJson != null && cachedUserJson.isNotEmpty) {
      try {
        final cachedUser = UserModel.fromJson(
          jsonDecode(cachedUserJson) as Map<String, dynamic>,
        );
        // Refresh profile in background asynchronously
        getMe()
            .then((freshUser) {
              _storage.saveUserData(jsonEncode(freshUser.toJson()));
            })
            .catchError((_) {});
        return cachedUser;
      } catch (_) {}
    }

    // Fallback: fetch directly from /me
    try {
      final user = await getMe();
      await _storage.saveUserData(jsonEncode(user.toJson()));
      return user;
    } catch (_) {
      await _storage.clearAllTokens();
      return null;
    }
  }
}
