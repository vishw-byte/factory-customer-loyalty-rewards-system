import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:mobile_scanner/mobile_scanner.dart';
import '../../../core/constants/app_colors.dart';
import '../../../core/utils/code_formatter.dart';
import '../../../core/widgets/primary_button.dart';
import 'claim_controller.dart';
import 'claim_result_dialog.dart';

class ScannerScreen extends ConsumerStatefulWidget {
  const ScannerScreen({super.key});

  @override
  ConsumerState<ScannerScreen> createState() => _ScannerScreenState();
}

class _ScannerScreenState extends ConsumerState<ScannerScreen>
    with WidgetsBindingObserver {
  late final MobileScannerController _cameraController;
  bool _isProcessing = false;
  bool _torchEnabled = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _cameraController = MobileScannerController(
      detectionSpeed: DetectionSpeed.normal,
      facing: CameraFacing.back,
      torchEnabled: false,
    );
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (!_cameraController.value.isInitialized) return;

    if (state == AppLifecycleState.inactive ||
        state == AppLifecycleState.paused) {
      _cameraController.stop();
    } else if (state == AppLifecycleState.resumed) {
      _cameraController.start();
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _cameraController.dispose();
    super.dispose();
  }

  void _onDetect(BarcodeCapture capture) {
    if (_isProcessing) return;

    final barcode = capture.barcodes.firstOrNull;
    if (barcode == null || barcode.rawValue == null) return;

    final rawValue = barcode.rawValue!;
    final normalized = CodeFormatter.normalize(rawValue);

    if (CodeFormatter.isValid(normalized)) {
      _isProcessing = true;
      HapticFeedback.mediumImpact();
      _showConfirmationSheet(normalized);
    }
  }

  Future<void> _handleClaimSubmit(
    BuildContext modalContext,
    String code,
  ) async {
    final nav = Navigator.of(modalContext);
    final result = await ref
        .read(claimControllerProvider.notifier)
        .submitCode(code);
    if (!mounted) return;

    nav.pop();
    setState(() => _isProcessing = false);

    if (result != null) {
      showDialog(
        context: context,
        barrierDismissible: false,
        builder: (dialogCtx) => ClaimResultDialog(
          result: result,
          onClaimAnother: () {
            Navigator.pop(dialogCtx);
            ref.read(claimControllerProvider.notifier).reset();
          },
          onViewWallet: () {
            Navigator.pop(dialogCtx);
            context.go('/wallet');
          },
        ),
      );
    }
  }

  void _showConfirmationSheet(String code) {
    showModalBottomSheet(
      context: context,
      isDismissible: false,
      backgroundColor: AppColors.surface,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      builder: (modalContext) {
        return Consumer(
          builder: (builderContext, ref, _) {
            final claimState = ref.watch(claimControllerProvider);
            final isSubmitting = claimState is ClaimSubmitting;

            return Padding(
              padding: const EdgeInsets.all(24.0),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Center(
                    child: Container(
                      width: 40,
                      height: 4,
                      decoration: BoxDecoration(
                        color: AppColors.border,
                        borderRadius: BorderRadius.circular(2),
                      ),
                    ),
                  ),
                  const SizedBox(height: 20),

                  const Text(
                    'Code Detected',
                    style: TextStyle(
                      fontSize: 20,
                      fontWeight: FontWeight.bold,
                      color: AppColors.textPrimary,
                    ),
                  ),
                  const SizedBox(height: 8),
                  const Text(
                    'Confirm submission to verify authenticity and credit loyalty points to your wallet.',
                    style: TextStyle(
                      fontSize: 13,
                      color: AppColors.textSecondary,
                    ),
                  ),
                  const SizedBox(height: 20),

                  Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 16,
                      vertical: 14,
                    ),
                    decoration: BoxDecoration(
                      color: AppColors.background,
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(
                        color: AppColors.primary.withValues(alpha: 0.5),
                      ),
                    ),
                    child: Center(
                      child: Text(
                        CodeFormatter.formatForDisplay(code),
                        style: const TextStyle(
                          fontFamily: 'monospace',
                          fontSize: 20,
                          fontWeight: FontWeight.bold,
                          letterSpacing: 2,
                          color: AppColors.primaryLight,
                        ),
                      ),
                    ),
                  ),

                  if (claimState is ClaimFailure) ...[
                    const SizedBox(height: 14),
                    Container(
                      padding: const EdgeInsets.all(10),
                      decoration: BoxDecoration(
                        color: AppColors.error.withValues(alpha: 0.15),
                        borderRadius: BorderRadius.circular(8),
                      ),
                      child: Text(
                        claimState.message,
                        style: const TextStyle(
                          color: AppColors.error,
                          fontSize: 13,
                        ),
                      ),
                    ),
                  ],

                  const SizedBox(height: 24),

                  PrimaryButton(
                    text: 'Confirm & Claim Points',
                    isLoading: isSubmitting,
                    icon: Icons.check_circle_outline,
                    onPressed: () => _handleClaimSubmit(modalContext, code),
                  ),
                  const SizedBox(height: 10),

                  OutlinedButton(
                    onPressed: isSubmitting
                        ? null
                        : () {
                            Navigator.pop(modalContext);
                            setState(() => _isProcessing = false);
                            ref.read(claimControllerProvider.notifier).reset();
                          },
                    child: const Text('Cancel & Rescan'),
                  ),
                ],
              ),
            );
          },
        );
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Scan QR Code'),
        actions: [
          IconButton(
            icon: Icon(
              _torchEnabled ? Icons.flash_on : Icons.flash_off,
              color: _torchEnabled
                  ? AppColors.secondary
                  : AppColors.textPrimary,
            ),
            onPressed: () {
              _cameraController.toggleTorch();
              setState(() => _torchEnabled = !_torchEnabled);
            },
          ),
          IconButton(
            icon: const Icon(Icons.flip_camera_ios_outlined),
            onPressed: () => _cameraController.switchCamera(),
          ),
        ],
      ),
      body: Stack(
        alignment: Alignment.center,
        children: [
          // Live Camera Stream
          MobileScanner(controller: _cameraController, onDetect: _onDetect),

          // Viewfinder Cutout Overlay
          Container(
            decoration: ShapeDecoration(
              shape: QrScannerOverlayShape(
                borderColor: AppColors.primary,
                borderRadius: 16,
                borderLength: 32,
                borderWidth: 6,
                cutOutSize: MediaQuery.of(context).size.width * 0.75,
              ),
            ),
          ),

          // Instruction Text Overlay
          Positioned(
            top: 40,
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
              decoration: BoxDecoration(
                color: Colors.black.withValues(alpha: 0.65),
                borderRadius: BorderRadius.circular(20),
              ),
              child: const Row(
                children: [
                  Icon(Icons.qr_code_scanner, color: Colors.white, size: 16),
                  SizedBox(width: 8),
                  Text(
                    'Align QR code inside frame',
                    style: TextStyle(color: Colors.white, fontSize: 13),
                  ),
                ],
              ),
            ),
          ),

          // Manual Entry Bottom Pill
          Positioned(
            bottom: 40,
            left: 24,
            right: 24,
            child: PrimaryButton(
              text: 'Enter Code Manually',
              icon: Icons.keyboard_rounded,
              variant: ButtonVariant.secondary,
              onPressed: () => context.push('/claim-manual'),
            ),
          ),
        ],
      ),
    );
  }
}

class QrScannerOverlayShape extends ShapeBorder {
  final Color borderColor;
  final double borderWidth;
  final Color overlayColor;
  final double borderRadius;
  final double borderLength;
  final double cutOutSize;

  const QrScannerOverlayShape({
    this.borderColor = Colors.blue,
    this.borderWidth = 4.0,
    this.overlayColor = const Color.fromRGBO(0, 0, 0, 80),
    this.borderRadius = 0,
    this.borderLength = 40,
    this.cutOutSize = 250,
  });

  @override
  EdgeInsetsGeometry get dimensions => EdgeInsets.zero;

  @override
  Path getInnerPath(Rect rect, {TextDirection? textDirection}) {
    return Path()
      ..fillType = PathFillType.evenOdd
      ..addPath(getOuterPath(rect), Offset.zero);
  }

  @override
  Path getOuterPath(Rect rect, {TextDirection? textDirection}) {
    Path getLeftTopPath(Rect rect) {
      return Path()
        ..moveTo(rect.left, rect.bottom)
        ..lineTo(rect.left, rect.top)
        ..lineTo(rect.right, rect.top);
    }

    return getLeftTopPath(rect)
      ..lineTo(rect.right, rect.bottom)
      ..lineTo(rect.left, rect.bottom)
      ..close();
  }

  @override
  void paint(Canvas canvas, Rect rect, {TextDirection? textDirection}) {
    final width = rect.width;
    final height = rect.height;
    final top = (height - cutOutSize) / 2;
    final left = (width - cutOutSize) / 2;

    final backgroundPaint = Paint()..color = overlayColor;
    final cutOutRect = Rect.fromLTWH(left, top, cutOutSize, cutOutSize);

    // Draw dark overlay around cut-out
    canvas.drawPath(
      Path.combine(
        PathOperation.difference,
        Path()..addRect(rect),
        Path()..addRRect(
          RRect.fromRectAndRadius(cutOutRect, Radius.circular(borderRadius)),
        ),
      ),
      backgroundPaint,
    );

    // Draw corners
    final borderPaint = Paint()
      ..color = borderColor
      ..style = PaintingStyle.stroke
      ..strokeWidth = borderWidth
      ..strokeCap = StrokeCap.round;

    final path = Path()
      // Top left
      ..moveTo(left, top + borderLength)
      ..lineTo(left, top + borderRadius)
      ..arcToPoint(
        Offset(left + borderRadius, top),
        radius: Radius.circular(borderRadius),
      )
      ..lineTo(left + borderLength, top)
      // Top right
      ..moveTo(left + cutOutSize - borderLength, top)
      ..lineTo(left + cutOutSize - borderRadius, top)
      ..arcToPoint(
        Offset(left + cutOutSize, top + borderRadius),
        radius: Radius.circular(borderRadius),
      )
      ..lineTo(left + cutOutSize, top + borderLength)
      // Bottom right
      ..moveTo(left + cutOutSize, top + cutOutSize - borderLength)
      ..lineTo(left + cutOutSize, top + cutOutSize - borderRadius)
      ..arcToPoint(
        Offset(left + cutOutSize - borderRadius, top + cutOutSize),
        radius: Radius.circular(borderRadius),
      )
      ..lineTo(left + cutOutSize - borderLength, top + cutOutSize)
      // Bottom left
      ..moveTo(left + borderLength, top + cutOutSize)
      ..lineTo(left + borderRadius, top + cutOutSize)
      ..arcToPoint(
        Offset(left, top + cutOutSize - borderRadius),
        radius: Radius.circular(borderRadius),
      )
      ..lineTo(left, top + cutOutSize - borderLength);

    canvas.drawPath(path, borderPaint);
  }

  @override
  ShapeBorder scale(double t) => this;
}
