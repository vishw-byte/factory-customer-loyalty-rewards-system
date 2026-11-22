import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:mocktail/mocktail.dart';
import 'package:frontend_mobile/app.dart';
import 'package:frontend_mobile/features/auth/data/auth_repository.dart';

class MockAuthRepository extends Mock implements AuthRepository {}

void main() {
  testWidgets(
    'FactoryRewardsApp smoke test initializes router and renders Welcome screen',
    (WidgetTester tester) async {
      final mockAuth = MockAuthRepository();
      when(() => mockAuth.restoreSession()).thenAnswer((_) async => null);

      await tester.pumpWidget(
        ProviderScope(
          overrides: [authRepositoryProvider.overrideWithValue(mockAuth)],
          child: const FactoryRewardsApp(),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('Welcome Back'), findsOneWidget);
      expect(find.text('Sign In'), findsOneWidget);
    },
  );
}
