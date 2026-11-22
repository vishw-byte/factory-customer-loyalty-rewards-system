import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:frontend_mobile/features/redemptions/data/redemptions_repository.dart';
import 'package:frontend_mobile/features/redemptions/domain/redemption_detail_model.dart';
import 'package:frontend_mobile/features/redemptions/domain/redemption_item_model.dart';
import 'package:frontend_mobile/features/redemptions/presentation/redemptions_controller.dart';

class MockRedemptionsRepository extends Mock implements RedemptionsRepository {}

void main() {
  late MockRedemptionsRepository mockRedemptionsRepository;
  late ProviderContainer container;

  setUp(() {
    mockRedemptionsRepository = MockRedemptionsRepository();
    container = ProviderContainer(
      overrides: [
        redemptionsRepositoryProvider.overrideWithValue(
          mockRedemptionsRepository,
        ),
      ],
    );
  });

  tearDown(() {
    container.dispose();
  });

  final testOrders = [
    RedemptionItemModel(
      id: 'order-1',
      rewardId: 'reward-1',
      rewardName: 'Factory Cap',
      rewardType: 'PHYSICAL_GOOD',
      pointsSpent: 100,
      status: 'PENDING',
      createdAt: DateTime.now(),
      updatedAt: DateTime.now(),
    ),
    RedemptionItemModel(
      id: 'order-2',
      rewardId: 'reward-2',
      rewardName: 'Digital Gift Card',
      rewardType: 'DIGITAL_VOUCHER',
      pointsSpent: 50,
      status: 'COMPLETED',
      createdAt: DateTime.now(),
      updatedAt: DateTime.now(),
    ),
  ];

  final testDetail = RedemptionDetailModel(
    id: 'order-1',
    rewardId: 'reward-1',
    rewardName: 'Factory Cap',
    rewardType: 'PHYSICAL_GOOD',
    pointsSpent: 100,
    status: 'SHIPPED',
    createdAt: DateTime.now(),
    updatedAt: DateTime.now(),
    shippedAt: DateTime.now(),
    shippingAddress: '123 Main Street, Detroit, MI 48201',
    trackingNumber: 'TRACK-1234567890',
  );

  group('Redemptions Feature Tests', () {
    test('customerRedemptionsProvider fetches order history', () async {
      when(
        () => mockRedemptionsRepository.listRedemptions(page: 1, pageSize: 50),
      ).thenAnswer((_) async => testOrders);

      final orders = await container.read(customerRedemptionsProvider.future);
      expect(orders.length, equals(2));
      expect(orders[0].isPending, isTrue);
      expect(orders[1].isShipped, isFalse);
    });

    test(
      'redemptionDetailProvider returns detailed order with tracking & address',
      () async {
        when(
          () => mockRedemptionsRepository.getRedemptionDetail('order-1'),
        ).thenAnswer((_) async => testDetail);

        final detail = await container.read(
          redemptionDetailProvider('order-1').future,
        );
        expect(detail.id, equals('order-1'));
        expect(detail.isShipped, isTrue);
        expect(detail.trackingNumber, equals('TRACK-1234567890'));
        expect(detail.shippingAddress, contains('Detroit'));
      },
    );

    test('cancellation service calls cancel on pending orders', () async {
      when(
        () => mockRedemptionsRepository.cancelRedemption('order-1'),
      ).thenAnswer(
        (_) async => {
          'success': true,
          'redemption_id': 'order-1',
          'status': 'CANCELLED',
          'refunded_points': 100,
          'new_balance': 250,
          'message': 'Order successfully cancelled and points refunded.',
        },
      );

      final cancelService = container.read(redemptionCancellationProvider);
      final response = await cancelService.cancel('order-1');

      expect(response['success'], isTrue);
      expect(response['status'], equals('CANCELLED'));
      expect(response['refunded_points'], equals(100));
      verify(
        () => mockRedemptionsRepository.cancelRedemption('order-1'),
      ).called(1);
    });
  });
}
