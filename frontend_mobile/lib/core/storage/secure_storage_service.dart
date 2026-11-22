import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import '../config/app_config.dart';

final secureStorageServiceProvider = Provider<SecureStorageService>((ref) {
  const storage = FlutterSecureStorage(
    aOptions: AndroidOptions(encryptedSharedPreferences: true),
    iOptions: IOSOptions(accessibility: KeychainAccessibility.first_unlock),
  );
  return SecureStorageService(storage);
});

class SecureStorageService {
  final FlutterSecureStorage _storage;

  SecureStorageService(this._storage);

  Future<void> saveAccessToken(String token) async {
    await _storage.write(key: AppConfig.storageAccessTokenKey, value: token);
  }

  Future<String?> getAccessToken() async {
    return await _storage.read(key: AppConfig.storageAccessTokenKey);
  }

  Future<void> saveRefreshToken(String token) async {
    await _storage.write(key: AppConfig.storageRefreshTokenKey, value: token);
  }

  Future<String?> getRefreshToken() async {
    return await _storage.read(key: AppConfig.storageRefreshTokenKey);
  }

  Future<void> saveUserData(String userJson) async {
    await _storage.write(key: AppConfig.storageUserKey, value: userJson);
  }

  Future<String?> getUserData() async {
    return await _storage.read(key: AppConfig.storageUserKey);
  }

  Future<void> clearAllTokens() async {
    await _storage.delete(key: AppConfig.storageAccessTokenKey);
    await _storage.delete(key: AppConfig.storageRefreshTokenKey);
    await _storage.delete(key: AppConfig.storageUserKey);
  }
}
