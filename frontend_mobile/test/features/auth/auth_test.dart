import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:frontend_mobile/core/storage/secure_storage_service.dart';
import 'package:frontend_mobile/features/auth/data/auth_repository.dart';
import 'package:frontend_mobile/features/auth/domain/auth_state.dart';
import 'package:frontend_mobile/features/auth/domain/user_model.dart';
import 'package:frontend_mobile/features/auth/presentation/auth_controller.dart';

class MockAuthRepository extends Mock implements AuthRepository {}

class MockSecureStorageService extends Mock implements SecureStorageService {}

void main() {
  late MockAuthRepository mockAuthRepository;

  setUp(() {
    mockAuthRepository = MockAuthRepository();
  });

  const testUser = UserModel(
    id: 'user-uuid-1234',
    email: 'customer@factory.com',
    fullName: 'Alice Customer',
    phone: '+1234567890',
    role: 'CUSTOMER',
    status: 'ACTIVE',
  );

  group('AuthController Tests', () {
    test(
      'initial state attempts session restoration and emits AuthAuthenticated on success',
      () async {
        when(
          () => mockAuthRepository.restoreSession(),
        ).thenAnswer((_) async => testUser);

        final controller = AuthController(mockAuthRepository);
        await pumpEventQueue();

        expect(controller.state, isA<AuthAuthenticated>());
        final authState = controller.state as AuthAuthenticated;
        expect(authState.user.email, equals('customer@factory.com'));
        expect(authState.user.fullName, equals('Alice Customer'));
      },
    );

    test(
      'initial state emits AuthUnauthenticated when no stored session exists',
      () async {
        when(
          () => mockAuthRepository.restoreSession(),
        ).thenAnswer((_) async => null);

        final controller = AuthController(mockAuthRepository);
        await pumpEventQueue();

        expect(controller.state, isA<AuthUnauthenticated>());
      },
    );

    test(
      'login success updates state to AuthAuthenticated and returns true',
      () async {
        when(
          () => mockAuthRepository.restoreSession(),
        ).thenAnswer((_) async => null);
        when(
          () => mockAuthRepository.login(
            email: 'customer@factory.com',
            password: 'Password123!',
          ),
        ).thenAnswer((_) async => testUser);

        final controller = AuthController(mockAuthRepository);
        await pumpEventQueue();

        final result = await controller.login(
          'customer@factory.com',
          'Password123!',
        );
        expect(result, isTrue);
        expect(controller.state, isA<AuthAuthenticated>());
        expect(
          (controller.state as AuthAuthenticated).user.id,
          equals('user-uuid-1234'),
        );
      },
    );

    test(
      'login failure updates state to AuthError and returns false',
      () async {
        when(
          () => mockAuthRepository.restoreSession(),
        ).thenAnswer((_) async => null);
        when(
          () => mockAuthRepository.login(
            email: 'wrong@factory.com',
            password: 'bad',
          ),
        ).thenThrow(Exception('Invalid email or password'));

        final controller = AuthController(mockAuthRepository);
        await pumpEventQueue();

        final result = await controller.login('wrong@factory.com', 'bad');
        expect(result, isFalse);
        expect(controller.state, isA<AuthError>());
        expect(
          (controller.state as AuthError).message,
          contains('Invalid email or password'),
        );
      },
    );

    test(
      'logout invokes repository logout and sets state to AuthUnauthenticated',
      () async {
        when(
          () => mockAuthRepository.restoreSession(),
        ).thenAnswer((_) async => testUser);
        when(() => mockAuthRepository.logout()).thenAnswer((_) async {});

        final controller = AuthController(mockAuthRepository);
        await pumpEventQueue();

        expect(controller.state, isA<AuthAuthenticated>());

        await controller.logout();
        expect(controller.state, isA<AuthUnauthenticated>());
        verify(() => mockAuthRepository.logout()).called(1);
      },
    );
  });
}
