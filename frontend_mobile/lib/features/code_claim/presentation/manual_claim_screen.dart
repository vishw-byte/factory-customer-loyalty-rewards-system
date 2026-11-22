import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import '../../../core/constants/app_colors.dart';
import '../../../core/utils/code_formatter.dart';
import '../../../core/widgets/primary_button.dart';
import 'claim_controller.dart';
import 'claim_result_dialog.dart';

class ManualClaimScreen extends ConsumerStatefulWidget {
  const ManualClaimScreen({super.key});

  @override
  ConsumerState<ManualClaimScreen> createState() => _ManualClaimScreenState();
}

class _ManualClaimScreenState extends ConsumerState<ManualClaimScreen> {
  final _controller = TextEditingController();
  String _formattedDisplay = '';

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  void _onCodeChanged(String value) {
    final normalized = CodeFormatter.normalize(value);
    final formatted = CodeFormatter.formatForDisplay(normalized);
    setState(() {
      _formattedDisplay = formatted;
    });
  }

  void _pasteFromClipboard() async {
    final data = await Clipboard.getData(Clipboard.kTextPlain);
    if (data?.text != null) {
      final normalized = CodeFormatter.normalize(data!.text!);
      _controller.text = normalized;
      _onCodeChanged(normalized);
    }
  }

  void _submit() async {
    final raw = _controller.text.trim();
    if (raw.isEmpty) return;

    final result = await ref
        .read(claimControllerProvider.notifier)
        .submitCode(raw);
    if (result != null && mounted) {
      _controller.clear();
      setState(() => _formattedDisplay = '');

      showDialog(
        context: context,
        barrierDismissible: false,
        builder: (_) => ClaimResultDialog(
          result: result,
          onClaimAnother: () {
            Navigator.pop(context);
            ref.read(claimControllerProvider.notifier).reset();
          },
          onViewWallet: () {
            Navigator.pop(context);
            context.go('/wallet');
          },
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final claimState = ref.watch(claimControllerProvider);
    final isSubmitting = claimState is ClaimSubmitting;

    return Scaffold(
      appBar: AppBar(title: const Text('Enter Product Code')),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24.0),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              // Scratch-off instruction banner
              Container(
                padding: const EdgeInsets.all(16),
                decoration: BoxDecoration(
                  color: AppColors.surface,
                  borderRadius: BorderRadius.circular(16),
                  border: Border.all(color: AppColors.border),
                ),
                child: Row(
                  children: [
                    Container(
                      padding: const EdgeInsets.all(10),
                      decoration: BoxDecoration(
                        color: AppColors.secondary.withValues(alpha: 0.15),
                        shape: BoxShape.circle,
                      ),
                      child: const Icon(
                        Icons.pin_outlined,
                        color: AppColors.secondary,
                        size: 24,
                      ),
                    ),
                    const SizedBox(width: 14),
                    const Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'Concealed Code',
                            style: TextStyle(
                              fontSize: 15,
                              fontWeight: FontWeight.bold,
                              color: AppColors.textPrimary,
                            ),
                          ),
                          SizedBox(height: 2),
                          Text(
                            'Gently scratch the silver foil inside your packaging box to reveal the 16-character code.',
                            style: TextStyle(
                              fontSize: 12,
                              color: AppColors.textSecondary,
                              height: 1.3,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),

              const SizedBox(height: 28),

              // Code Display Box
              Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 20,
                  vertical: 20,
                ),
                decoration: BoxDecoration(
                  color: AppColors.background,
                  borderRadius: BorderRadius.circular(16),
                  border: Border.all(
                    color: _formattedDisplay.length == 19
                        ? AppColors.primary
                        : AppColors.border,
                    width: 1.5,
                  ),
                ),
                child: Column(
                  children: [
                    Text(
                      _formattedDisplay.isNotEmpty
                          ? _formattedDisplay
                          : '____-____-____-____',
                      style: TextStyle(
                        fontFamily: 'monospace',
                        fontSize: 22,
                        fontWeight: FontWeight.bold,
                        letterSpacing: 2,
                        color: _formattedDisplay.isNotEmpty
                            ? AppColors.textPrimary
                            : AppColors.textMuted,
                      ),
                    ),
                    const SizedBox(height: 6),
                    Text(
                      '${CodeFormatter.normalize(_controller.text).length} / 16 characters',
                      style: const TextStyle(
                        fontSize: 11,
                        color: AppColors.textMuted,
                      ),
                    ),
                  ],
                ),
              ),

              const SizedBox(height: 20),

              // Raw Input Field (Hidden or styled as helper)
              TextField(
                controller: _controller,
                onChanged: _onCodeChanged,
                textCapitalization: TextCapitalization.characters,
                maxLength: 24, // allows hyphens if pasted
                autocorrect: false,
                enableSuggestions: false,
                style: const TextStyle(
                  color: AppColors.textPrimary,
                  fontSize: 16,
                ),
                decoration: InputDecoration(
                  counterText: '',
                  labelText: 'Type or Paste Code',
                  hintText: 'e.g. K9B2-7R4W-N8M3-ZP5Q',
                  prefixIcon: const Icon(
                    Icons.edit_outlined,
                    color: AppColors.textMuted,
                  ),
                  suffixIcon: IconButton(
                    icon: const Icon(
                      Icons.paste_rounded,
                      color: AppColors.primaryLight,
                    ),
                    tooltip: 'Paste from clipboard',
                    onPressed: _pasteFromClipboard,
                  ),
                ),
              ),

              const SizedBox(height: 16),

              // Error or Feedback Message
              if (claimState is ClaimFailure) ...[
                Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: AppColors.error.withValues(alpha: 0.15),
                    borderRadius: BorderRadius.circular(10),
                    border: Border.all(
                      color: AppColors.error.withValues(alpha: 0.4),
                    ),
                  ),
                  child: Row(
                    children: [
                      const Icon(
                        Icons.error_outline,
                        color: AppColors.error,
                        size: 20,
                      ),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Text(
                          claimState.message,
                          style: const TextStyle(
                            color: AppColors.error,
                            fontSize: 13,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 20),
              ],

              const SizedBox(height: 12),

              // Submit Button
              PrimaryButton(
                text: 'Claim Loyalty Points',
                isLoading: isSubmitting,
                onPressed:
                    CodeFormatter.isValid(
                      CodeFormatter.normalize(_controller.text),
                    )
                    ? _submit
                    : null,
                icon: Icons.check_circle_outline,
              ),

              const SizedBox(height: 16),

              // Alternative: Back to Camera Scan
              OutlinedButton.icon(
                onPressed: () => context.pop(),
                icon: const Icon(Icons.qr_code_scanner, size: 18),
                label: const Text('Scan with Camera Instead'),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
