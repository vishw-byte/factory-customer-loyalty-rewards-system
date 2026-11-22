import 'redemption_item_model.dart';

class RedemptionDetailModel extends RedemptionItemModel {
  final String? shippingAddress;
  final String? trackingNumber;
  final String? rejectionReason;

  const RedemptionDetailModel({
    required super.id,
    required super.rewardId,
    required super.rewardName,
    required super.rewardType,
    required super.pointsSpent,
    required super.status,
    required super.createdAt,
    required super.updatedAt,
    super.shippedAt,
    super.deliveredAt,
    super.cancelledAt,
    this.shippingAddress,
    this.trackingNumber,
    this.rejectionReason,
  });

  factory RedemptionDetailModel.fromJson(Map<String, dynamic> json) {
    final base = RedemptionItemModel.fromJson(json);
    return RedemptionDetailModel(
      id: base.id,
      rewardId: base.rewardId,
      rewardName: base.rewardName,
      rewardType: base.rewardType,
      pointsSpent: base.pointsSpent,
      status: base.status,
      createdAt: base.createdAt,
      updatedAt: base.updatedAt,
      shippedAt: base.shippedAt,
      deliveredAt: base.deliveredAt,
      cancelledAt: base.cancelledAt,
      shippingAddress: json['shipping_address'] as String?,
      trackingNumber: json['tracking_number'] as String?,
      rejectionReason: json['rejection_reason'] as String?,
    );
  }
}
