class RewardModel {
  final String id;
  final String name;
  final String? description;
  final String? imageUrl;
  final int pointsRequired;
  final int stockQuantity;
  final DateTime createdAt;

  const RewardModel({
    required this.id,
    required this.name,
    this.description,
    this.imageUrl,
    required this.pointsRequired,
    required this.stockQuantity,
    required this.createdAt,
  });

  factory RewardModel.fromJson(Map<String, dynamic> json) {
    return RewardModel(
      id: json['id'] as String,
      name: json['name'] as String,
      description: json['description'] as String?,
      imageUrl: json['image_url'] as String?,
      pointsRequired: json['points_required'] as int? ?? 0,
      stockQuantity: json['stock_quantity'] as int? ?? 0,
      createdAt: json['created_at'] != null
          ? DateTime.parse(json['created_at'] as String)
          : DateTime.now(),
    );
  }

  bool get isOutOfStock => stockQuantity <= 0;
}
