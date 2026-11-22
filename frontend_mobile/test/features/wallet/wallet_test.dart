import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:frontend_mobile/features/wallet/data/wallet_repository.dart';
import 'package:frontend_mobile/features/wallet/domain/wallet_model.dart';
import 'package:frontend_mobile/features/wallet/domain/wallet_transaction_model.dart';
import 'package:frontend_mobile/features/wallet/presentation/wallet_controller.dart';

class MockWalletRepository extends Mock implements WalletRepository {}

void main() {
  late MockWalletRepository mockWalletRepository;
  late ProviderContainer container;

  setUp(() {
    mockWalletRepository = MockWalletRepository();
    container = ProviderContainer(
      overrides: [
        walletRepositoryProvider.overrideWithValue(mockWalletRepository),
      ],
    );
  });

  tearDown(() {
    container.dispose();
  });

  final testWallet = WalletModel(
    id: 'wallet-1',
    customerId: 'cust-1',
    balance: 250,
    lifetimeEarned: 350,
    lifetimeRedeemed: 100,
    updatedAt: DateTime.now(),
  );

  final testTransactions = [
    WalletTransactionModel(
      id: 'tx-1',
      walletId: 'wallet-1',
      amount: 50,
      transactionType: 'CREDIT',
      referenceType: 'PRODUCT_CODE',
      balanceAfter: 250,
      notes: 'Code claim #1',
      createdAt: DateTime.now(),
    ),
    WalletTransactionModel(
      id: 'tx-2',
      walletId: 'wallet-1',
      amount: -100,
      transactionType: 'DEBIT',
      referenceType: 'REDEMPTION',
      balanceAfter: 200,
      notes: 'Cap reward',
      createdAt: DateTime.now(),
    ),
    WalletTransactionModel(
      id: 'tx-3',
      walletId: 'wallet-1',
      amount: 100,
      transactionType: 'REFUND',
      referenceType: 'REDEMPTION',
      balanceAfter: 300,
      notes: 'Cap refund',
      createdAt: DateTime.now(),
    ),
  ];

  group('Wallet Feature Tests', () {
    test(
      'walletProvider loads authoritative wallet data from repository',
      () async {
        when(
          () => mockWalletRepository.getWallet(),
        ).thenAnswer((_) async => testWallet);

        final wallet = await container.read(walletProvider.future);
        expect(wallet.balance, equals(250));
        expect(wallet.lifetimeEarned, equals(350));
        expect(wallet.lifetimeRedeemed, equals(100));
      },
    );

    test(
      'walletTransactionsProvider loads ledger and supports filtering',
      () async {
        when(
          () => mockWalletRepository.getTransactions(
            page: 1,
            pageSize: 50,
            transactionType: null,
          ),
        ).thenAnswer((_) async => testTransactions);

        final allTxs = await container.read(walletTransactionsProvider.future);
        expect(allTxs.length, equals(3));
        expect(allTxs[0].isCredit, isTrue);
        expect(allTxs[1].isDebit, isTrue);
        expect(allTxs[2].isRefund, isTrue);

        // Apply filter
        when(
          () => mockWalletRepository.getTransactions(
            page: 1,
            pageSize: 50,
            transactionType: 'CREDIT',
          ),
        ).thenAnswer((_) async => [testTransactions[0]]);

        container.read(selectedTransactionFilterProvider.notifier).state =
            'CREDIT';

        final creditTxs = await container.read(
          walletTransactionsProvider.future,
        );
        expect(creditTxs.length, equals(1));
        expect(creditTxs.first.amount, equals(50));
      },
    );
  });
}
