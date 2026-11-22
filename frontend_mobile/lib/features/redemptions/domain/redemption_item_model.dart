class RedemptionItemModel {
  final String id;
  final String rewardId;
  final String rewardName;
  final String rewardType;
  final int pointsSpent;
  final String status;
  final DateTime createdAt;
  final DateTime updatedAt;
  final DateTime? shippedAt;
  final DateTime? deliveredAt;
  final DateTime? cancelledAt;

  const RedemptionItemModel({
    required this.id,
    required this.rewardId,
    required this.rewardName,
    required this.rewardType,
    required this.pointsSpent,
    required this.status,
    required this.createdAt,
    required this.updatedAt,
    this.shippedAt,
    this.deliveredAt,
    this.cancelledAt,
  });

  factory RedemptionItemModel.fromJson(Map<String, dynamic> json) {
    return RedemptionItemModel(
      id: json['id'] as String,
      rewardId: json['reward_id'] as String,
      rewardName: json['reward_name'] as String? ?? 'Factory Reward',
      rewardType: json['reward_type'] as String? ?? 'PHYSICAL_GOOD',
      pointsSpent: json['points_spent'] as int? ?? 0,
      status: (json['status'] as String? ?? 'PENDING').toUpperCase(),
      createdAt: json['created_at'] != null
          ? DateTime.parse(json['created_at'] as String)
          : DateTime.now(),
      updatedAt: json['updated_at'] != null
          ? DateTime.parse(json['updated_at'] as String)
          : DateTime.now(),
      shippedAt: json['shipped_at'] != null
          ? DateTime.parse(json['shipped_at'] as String)
          : null,
      deliveredAt: json['delivered_at'] != null
          ? DateTime.parse(json['delivered_at'] as String)
          : null,
      cancelledAt: json['cancelled_at'] != null
          ? DateTime.parse(json['cancelled_at'] as String)
          : null,
    );
  }

  bool get isPending => status == 'PENDING';
  bool get isShipped => status == 'SHIPPED';
  bool get isDelivered => status == 'DELIVERED';
  bool get isCancelled => status == 'CANCELLED';
  bool get isRejected => status == 'REJECTED';
}
