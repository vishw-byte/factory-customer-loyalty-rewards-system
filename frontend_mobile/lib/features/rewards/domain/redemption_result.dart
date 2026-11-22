class RedemptionResult {
  final bool success;
  final String redemptionId;
  final String rewardId;
  final String rewardName;
  final int pointsSpent;
  final int remainingBalance;
  final String status;
  final String transactionId;
  final DateTime redeemedAt;
  final String message;

  const RedemptionResult({
    required this.success,
    required this.redemptionId,
    required this.rewardId,
    required this.rewardName,
    required this.pointsSpent,
    required this.remainingBalance,
    required this.status,
    required this.transactionId,
    required this.redeemedAt,
    required this.message,
  });

  factory RedemptionResult.fromJson(Map<String, dynamic> json) {
    return RedemptionResult(
      success: json['success'] as bool? ?? true,
      redemptionId: json['redemption_id'] as String,
      rewardId: json['reward_id'] as String,
      rewardName: json['reward_name'] as String,
      pointsSpent: json['points_spent'] as int? ?? 0,
      remainingBalance: json['remaining_balance'] as int? ?? 0,
      status: json['status'] as String? ?? 'PENDING',
      transactionId: json['transaction_id'] as String,
      redeemedAt: json['redeemed_at'] != null
          ? DateTime.parse(json['redeemed_at'] as String)
          : DateTime.now(),
      message: json['message'] as String? ?? 'Reward successfully redeemed!',
    );
  }
}
