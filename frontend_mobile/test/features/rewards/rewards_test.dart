import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:frontend_mobile/features/rewards/data/rewards_repository.dart';
import 'package:frontend_mobile/features/rewards/domain/redemption_result.dart';
import 'package:frontend_mobile/features/rewards/domain/reward_model.dart';
import 'package:frontend_mobile/features/rewards/presentation/rewards_controller.dart';

class MockRewardsRepository extends Mock implements RewardsRepository {}

void main() {
  late MockRewardsRepository mockRewardsRepository;
  late ProviderContainer container;

  setUp(() {
    mockRewardsRepository = MockRewardsRepository();
    container = ProviderContainer(
      overrides: [
        rewardsRepositoryProvider.overrideWithValue(mockRewardsRepository),
      ],
    );
  });

  tearDown(() {
    container.dispose();
  });

  final testRewards = [
    RewardModel(
      id: 'reward-1',
      name: 'Factory Cap',
      description: 'Embroidered cap',
      imageUrl: 'https://img.local/cap.png',
      pointsRequired: 100,
      stockQuantity: 5,
      createdAt: DateTime.now(),
    ),
    RewardModel(
      id: 'reward-2',
      name: 'Drill Bit Set',
      description: 'HSS bits',
      imageUrl: null,
      pointsRequired: 250,
      stockQuantity: 0, // out of stock
      createdAt: DateTime.now(),
    ),
  ];

  final testRedemptionResult = RedemptionResult(
    success: true,
    redemptionId: 'redemption-uuid-1',
    rewardId: 'reward-1',
    rewardName: 'Factory Cap',
    pointsSpent: 100,
    remainingBalance: 150,
    status: 'PENDING',
    transactionId: 'tx-uuid-1',
    redeemedAt: DateTime.now(),
    message: 'Order placed successfully!',
  );

  group('Rewards Feature Tests', () {
    test(
      'rewardsListProvider lists active rewards and flags stock availability',
      () async {
        when(
          () => mockRewardsRepository.listRewards(
            page: 1,
            pageSize: 50,
            search: null,
          ),
        ).thenAnswer((_) async => testRewards);

        final rewards = await container.read(rewardsListProvider.future);
        expect(rewards.length, equals(2));
        expect(rewards[0].isOutOfStock, isFalse);
        expect(rewards[1].isOutOfStock, isTrue);
      },
    );

    test(
      'redemptionActionProvider calls repository with idempotency key',
      () async {
        const idempotencyKey = 'mock-idempotency-key-uuid';
        const shippingAddress = '123 Main St, Springfield, IL 62701';

        when(
          () => mockRewardsRepository.redeemReward(
            rewardId: 'reward-1',
            idempotencyKey: idempotencyKey,
            shippingAddress: shippingAddress,
            notes: null,
          ),
        ).thenAnswer((_) async => testRedemptionResult);

        final actionService = container.read(redemptionActionProvider);
        final result = await actionService.redeem(
          rewardId: 'reward-1',
          idempotencyKey: idempotencyKey,
          shippingAddress: shippingAddress,
        );

        expect(result.success, isTrue);
        expect(result.pointsSpent, equals(100));
        expect(result.remainingBalance, equals(150));
        expect(result.status, equals('PENDING'));

        verify(
          () => mockRewardsRepository.redeemReward(
            rewardId: 'reward-1',
            idempotencyKey: idempotencyKey,
            shippingAddress: shippingAddress,
            notes: null,
          ),
        ).called(1);
      },
    );
  });
}
