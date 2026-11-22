class ApiEndpoints {
  // Authentication
  static const String register = '/auth/register';
  static const String login = '/auth/login';
  static const String refresh = '/auth/refresh';
  static const String logout = '/auth/logout';
  static const String me = '/auth/me';

  // Customer Code Claiming
  static const String claimCode = '/customer/codes/claim';

  // Customer Wallet & Transactions
  static const String wallet = '/customer/wallet';
  static const String walletTransactions = '/customer/wallet/transactions';

  // Customer Rewards Catalog
  static const String rewards = '/customer/rewards';
  static String rewardDetail(String rewardId) => '/customer/rewards/$rewardId';
  static String redeemReward(String rewardId) =>
      '/customer/rewards/$rewardId/redeem';

  // Customer Redemptions & Order Actions
  static const String redemptions = '/customer/redemptions';
  static String redemptionDetail(String redemptionId) =>
      '/customer/redemptions/$redemptionId';
  static String updateShippingAddress(String redemptionId) =>
      '/customer/redemptions/$redemptionId/address';
  static String cancelRedemption(String redemptionId) =>
      '/customer/redemptions/$redemptionId/cancel';
}
