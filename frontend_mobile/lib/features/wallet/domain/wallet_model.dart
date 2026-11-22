class WalletModel {
  final String id;
  final String customerId;
  final int balance;
  final int lifetimeEarned;
  final int lifetimeRedeemed;
  final DateTime updatedAt;

  const WalletModel({
    required this.id,
    required this.customerId,
    required this.balance,
    required this.lifetimeEarned,
    required this.lifetimeRedeemed,
    required this.updatedAt,
  });

  factory WalletModel.fromJson(Map<String, dynamic> json) {
    return WalletModel(
      id: json['id'] as String,
      customerId: json['customer_id'] as String,
      balance: json['balance'] as int? ?? 0,
      lifetimeEarned: json['lifetime_earned'] as int? ?? 0,
      lifetimeRedeemed: json['lifetime_redeemed'] as int? ?? 0,
      updatedAt: json['updated_at'] != null
          ? DateTime.parse(json['updated_at'] as String)
          : DateTime.now(),
    );
  }

  Map<String, dynamic> toJson() => {
    'id': id,
    'customer_id': customerId,
    'balance': balance,
    'lifetime_earned': lifetimeEarned,
    'lifetime_redeemed': lifetimeRedeemed,
    'updated_at': updatedAt.toIso8601String(),
  };
}
