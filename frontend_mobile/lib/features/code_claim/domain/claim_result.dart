class ClaimResult {
  final bool success;
  final String productName;
  final String batchNumber;
  final int pointsEarned;
  final int updatedBalance;
  final String transactionReference;
  final DateTime claimedAt;
  final String message;

  const ClaimResult({
    required this.success,
    required this.productName,
    required this.batchNumber,
    required this.pointsEarned,
    required this.updatedBalance,
    required this.transactionReference,
    required this.claimedAt,
    required this.message,
  });

  factory ClaimResult.fromJson(Map<String, dynamic> json) {
    return ClaimResult(
      success: json['success'] as bool? ?? true,
      productName: json['product_name'] as String? ?? 'Factory Product',
      batchNumber: json['batch_number'] as String? ?? '',
      pointsEarned: json['points_earned'] as int? ?? 0,
      updatedBalance: json['updated_balance'] as int? ?? 0,
      transactionReference: json['transaction_reference'] as String? ?? '',
      claimedAt: json['claimed_at'] != null
          ? DateTime.parse(json['claimed_at'] as String)
          : DateTime.now(),
      message: json['message'] as String? ?? 'Code redeemed successfully!',
    );
  }
}
