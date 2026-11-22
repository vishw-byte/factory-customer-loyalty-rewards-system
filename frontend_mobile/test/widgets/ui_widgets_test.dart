import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:frontend_mobile/core/widgets/app_text_field.dart';
import 'package:frontend_mobile/core/widgets/points_badge.dart';
import 'package:frontend_mobile/core/widgets/primary_button.dart';
import 'package:frontend_mobile/core/widgets/status_badge.dart';
import 'package:frontend_mobile/features/wallet/domain/wallet_transaction_model.dart';
import 'package:frontend_mobile/features/wallet/presentation/widgets/transaction_tile.dart';

void main() {
  group('UI Core Widgets Tests', () {
    testWidgets(
      'PrimaryButton renders text and triggers callback when clicked',
      (tester) async {
        bool clicked = false;
        await tester.pumpWidget(
          MaterialApp(
            home: Scaffold(
              body: PrimaryButton(
                text: 'Submit Claim',
                onPressed: () => clicked = true,
              ),
            ),
          ),
        );

        expect(find.text('Submit Claim'), findsOneWidget);
        await tester.tap(find.byType(ElevatedButton));
        expect(clicked, isTrue);
      },
    );

    testWidgets('PrimaryButton shows loading spinner when isLoading is true', (
      tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: PrimaryButton(
              text: 'Submitting',
              isLoading: true,
              onPressed: () {},
            ),
          ),
        ),
      );

      expect(find.byType(CircularProgressIndicator), findsOneWidget);
      expect(find.text('Submitting'), findsNothing);
    });

    testWidgets('AppTextField renders label, hint, and allows text input', (
      tester,
    ) async {
      final controller = TextEditingController();
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: AppTextField(
              controller: controller,
              label: 'Email Address',
              hint: 'user@example.com',
            ),
          ),
        ),
      );

      expect(find.text('Email Address'), findsOneWidget);
      await tester.enterText(find.byType(TextFormField), 'test@domain.com');
      expect(controller.text, equals('test@domain.com'));
    });

    testWidgets('PointsBadge displays point total and icon', (tester) async {
      await tester.pumpWidget(
        const MaterialApp(home: Scaffold(body: PointsBadge(points: 350))),
      );

      expect(find.text('350 pts'), findsOneWidget);
      expect(find.byIcon(Icons.stars_rounded), findsOneWidget);
    });

    testWidgets('StatusBadge formats status text in uppercase', (tester) async {
      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(body: StatusBadge(status: 'shipped')),
        ),
      );

      expect(find.text('SHIPPED'), findsOneWidget);
    });

    testWidgets('TransactionTile renders credit amounts with positive sign', (
      tester,
    ) async {
      final tx = WalletTransactionModel(
        id: '1',
        walletId: 'w1',
        amount: 50,
        transactionType: 'CREDIT',
        referenceType: 'PRODUCT_CODE',
        balanceAfter: 150,
        notes: 'Redeemed Drill Code',
        createdAt: DateTime(2026, 11, 22),
      );

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(body: TransactionTile(transaction: tx)),
        ),
      );

      expect(find.text('+50 pts'), findsOneWidget);
      expect(find.text('Product Code Redeemed'), findsOneWidget);
    });
  });
}
