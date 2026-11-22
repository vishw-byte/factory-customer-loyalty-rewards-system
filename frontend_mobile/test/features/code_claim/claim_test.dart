import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:frontend_mobile/core/network/api_error.dart';
import 'package:frontend_mobile/features/code_claim/data/claim_repository.dart';
import 'package:frontend_mobile/features/code_claim/domain/claim_result.dart';
import 'package:frontend_mobile/features/code_claim/presentation/claim_controller.dart';

class MockClaimRepository extends Mock implements ClaimRepository {}

void main() {
  late MockClaimRepository mockClaimRepository;
  late ProviderContainer container;

  setUp(() {
    mockClaimRepository = MockClaimRepository();
    container = ProviderContainer(
      overrides: [
        claimRepositoryProvider.overrideWithValue(mockClaimRepository),
      ],
    );
  });

  tearDown(() {
    container.dispose();
  });

  final testClaimResult = ClaimResult(
    success: true,
    productName: 'Factory Cordless Drill',
    batchNumber: 'BATCH-2026-001',
    pointsEarned: 50,
    updatedBalance: 150,
    transactionReference: 'tx-uuid-1234',
    claimedAt: DateTime(2026, 11, 22),
    message: 'Code successfully redeemed!',
  );

  group('ClaimController Tests', () {
    test(
      'submitting invalid format code fails immediately without network call',
      () async {
        final controller = container.read(claimControllerProvider.notifier);

        final result = await controller.submitCode('TOO-SHORT');
        expect(result, isNull);
        expect(container.read(claimControllerProvider), isA<ClaimFailure>());
        final failure = container.read(claimControllerProvider) as ClaimFailure;
        expect(failure.message, contains('Invalid code format'));
        verifyNever(() => mockClaimRepository.claimCode(any()));
      },
    );

    test('successful code claim updates state to ClaimSuccess', () async {
      when(
        () => mockClaimRepository.claimCode('K9B27R4WN8M3ZP5Q'),
      ).thenAnswer((_) async => testClaimResult);

      final controller = container.read(claimControllerProvider.notifier);

      final result = await controller.submitCode('K9B2-7R4W-N8M3-ZP5Q');
      expect(result, isNotNull);
      expect(result!.pointsEarned, equals(50));
      expect(result.productName, equals('Factory Cordless Drill'));

      final state = container.read(claimControllerProvider);
      expect(state, isA<ClaimSuccess>());
      expect((state as ClaimSuccess).result.updatedBalance, equals(150));
      verify(() => mockClaimRepository.claimCode('K9B27R4WN8M3ZP5Q')).called(1);
    });

    test('already redeemed code maps to conflict ClaimFailure', () async {
      when(() => mockClaimRepository.claimCode('K9B27R4WN8M3ZP5Q')).thenThrow(
        const ApiError(
          message: 'Product code has already been redeemed',
          statusCode: 409,
          isConflict: true,
        ),
      );

      final controller = container.read(claimControllerProvider.notifier);

      final result = await controller.submitCode('K9B2-7R4W-N8M3-ZP5Q');
      expect(result, isNull);

      final state = container.read(claimControllerProvider);
      expect(state, isA<ClaimFailure>());
      final failure = state as ClaimFailure;
      expect(failure.isConflict, isTrue);
      expect(failure.message, contains('already been redeemed'));
    });

    test('HTTP 429 rate limit activates security cooldown timer', () async {
      when(() => mockClaimRepository.claimCode('K9B27R4WN8M3ZP5Q')).thenThrow(
        const ApiError(
          message: 'Rate limit exceeded',
          statusCode: 429,
          isRateLimited: true,
        ),
      );

      final controller = container.read(claimControllerProvider.notifier);

      final result = await controller.submitCode('K9B2-7R4W-N8M3-ZP5Q');
      expect(result, isNull);

      final state = container.read(claimControllerProvider);
      expect(state, isA<ClaimFailure>());
      final failure = state as ClaimFailure;
      expect(failure.isCooldown, isTrue);
      expect(failure.cooldownSecondsRemaining, greaterThan(0));
    });
  });
}
