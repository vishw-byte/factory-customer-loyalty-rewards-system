enum TransactionType { credit, debit, adjustment, refund }

class WalletTransactionModel {
  final String id;
  final String walletId;
  final int amount;
  final String transactionType;
  final String referenceType;
  final String? referenceId;
  final int balanceAfter;
  final String? notes;
  final DateTime createdAt;

  const WalletTransactionModel({
    required this.id,
    required this.walletId,
    required this.amount,
    required this.transactionType,
    required this.referenceType,
    this.referenceId,
    required this.balanceAfter,
    this.notes,
    required this.createdAt,
  });

  factory WalletTransactionModel.fromJson(Map<String, dynamic> json) {
    return WalletTransactionModel(
      id: json['id'] as String,
      walletId: json['wallet_id'] as String,
      amount: json['amount'] as int? ?? 0,
      transactionType: (json['transaction_type'] as String? ?? 'CREDIT')
          .toUpperCase(),
      referenceType: (json['reference_type'] as String? ?? 'PRODUCT_CODE')
          .toUpperCase(),
      referenceId: json['reference_id'] as String?,
      balanceAfter: json['balance_after'] as int? ?? 0,
      notes: json['notes'] as String?,
      createdAt: json['created_at'] != null
          ? DateTime.parse(json['created_at'] as String)
          : DateTime.now(),
    );
  }

  bool get isCredit => transactionType == 'CREDIT';
  bool get isDebit => transactionType == 'DEBIT';
  bool get isRefund => transactionType == 'REFUND';
}
