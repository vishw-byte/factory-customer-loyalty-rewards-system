import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:frontend_mobile/app.dart';

void main() {
  testWidgets('FactoryRewardsApp placeholder smoke test', (WidgetTester tester) async {
    await tester.pumpWidget(
      const ProviderScope(
        child: FactoryRewardsApp(),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Factory Loyalty Rewards'), findsOneWidget);
    expect(find.text('Customer Application Foundation'), findsOneWidget);
  });
}
