import 'dart:async';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../../core/network/api_error.dart';
import '../../../core/utils/code_formatter.dart';
import '../../home/presentation/home_controller.dart';
import '../../wallet/presentation/wallet_controller.dart';
import '../data/claim_repository.dart';
import '../domain/claim_result.dart';

sealed class ClaimState {
  const ClaimState();
}

class ClaimInitial extends ClaimState {
  const ClaimInitial();
}

class ClaimSubmitting extends ClaimState {
  const ClaimSubmitting();
}

class ClaimSuccess extends ClaimState {
  final ClaimResult result;
  const ClaimSuccess(this.result);
}

class ClaimFailure extends ClaimState {
  final String message;
  final bool isConflict;
  final bool isCooldown;
  final int cooldownSecondsRemaining;

  const ClaimFailure({
    required this.message,
    this.isConflict = false,
    this.isCooldown = false,
    this.cooldownSecondsRemaining = 0,
  });
}

final claimControllerProvider =
    StateNotifierProvider.autoDispose<ClaimController, ClaimState>((ref) {
      final repository = ref.watch(claimRepositoryProvider);
      return ClaimController(repository, ref);
    });

class ClaimController extends StateNotifier<ClaimState> {
  final ClaimRepository _repository;
  final Ref _ref;
  bool _isSubmitting = false;
  Timer? _cooldownTimer;

  ClaimController(this._repository, this._ref) : super(const ClaimInitial());

  @override
  void dispose() {
    _cooldownTimer?.cancel();
    super.dispose();
  }

  Future<ClaimResult?> submitCode(String rawCode) async {
    if (_isSubmitting) return null;

    final normalized = CodeFormatter.normalize(rawCode);
    if (!CodeFormatter.isValid(normalized)) {
      state = const ClaimFailure(
        message:
            'Invalid code format. Codes must be exactly 16 alphanumeric characters.',
      );
      return null;
    }

    _isSubmitting = true;
    state = const ClaimSubmitting();

    try {
      final result = await _repository.claimCode(normalized);
      state = ClaimSuccess(result);

      // Invalidate wallet & home providers to trigger live balance refresh
      _ref.invalidate(walletProvider);
      _ref.invalidate(walletTransactionsProvider);
      _ref.invalidate(homeDashboardProvider);

      return result;
    } catch (e) {
      if (e is ApiError) {
        if (e.isRateLimited) {
          _startCooldown(900); // 15-minute standard cooldown
          state = const ClaimFailure(
            message:
                'Too many failed claim attempts. A 15-minute security cooldown is active.',
            isCooldown: true,
            cooldownSecondsRemaining: 900,
          );
        } else if (e.isConflict) {
          state = ClaimFailure(
            message: e.message.isNotEmpty
                ? e.message
                : 'This product code has already been redeemed.',
            isConflict: true,
          );
        } else {
          state = ClaimFailure(message: e.message);
        }
      } else {
        state = ClaimFailure(message: e.toString());
      }
      return null;
    } finally {
      _isSubmitting = false;
    }
  }

  void _startCooldown(int seconds) {
    _cooldownTimer?.cancel();
    int remaining = seconds;
    _cooldownTimer = Timer.periodic(const Duration(seconds: 1), (timer) {
      remaining--;
      if (remaining <= 0) {
        timer.cancel();
        state = const ClaimInitial();
      } else {
        state = ClaimFailure(
          message:
              'Security cooldown active. Please wait before claiming again.',
          isCooldown: true,
          cooldownSecondsRemaining: remaining,
        );
      }
    });
  }

  void reset() {
    _cooldownTimer?.cancel();
    _isSubmitting = false;
    state = const ClaimInitial();
  }
}
