class AppConfig {
  static const String appTitle = 'Factory Rewards';
  static const String appVersion = '1.0.0';

  /// Base URL for the FastAPI backend.
  /// Default: Android emulator host loopback (10.0.2.2:8000/api/v1).
  /// For physical devices or web, pass --dart-define=API_BASE_URL=http://HOST_IP:8000/api/v1
  static const String apiBaseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://10.0.2.2:8000/api/v1',
  );

  /// Request timeouts
  static const Duration connectTimeout = Duration(seconds: 10);
  static const Duration receiveTimeout = Duration(seconds: 15);

  /// Key storage keys
  static const String storageAccessTokenKey = 'factory_rewards_access_token';
  static const String storageRefreshTokenKey = 'factory_rewards_refresh_token';
  static const String storageUserKey = 'factory_rewards_user_profile';
}
