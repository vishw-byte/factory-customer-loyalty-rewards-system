import 'package:flutter_test/flutter_test.dart';
import 'package:frontend_mobile/core/utils/code_formatter.dart';

void main() {
  group('CodeFormatter Crockford Base32 Tests', () {
    test('normalizes lowercase, spaces, and hyphens', () {
      const raw = ' k9b2 - 7r4w - n8m3 - zp5q ';
      final normalized = CodeFormatter.normalize(raw);
      expect(normalized, equals('K9B27R4WN8M3ZP5Q'));
      expect(normalized.length, equals(16));
    });

    test('replaces ambiguous characters I and L with 1, O with 0', () {
      const raw = 'iiii-llll-oooo-0000';
      final normalized = CodeFormatter.normalize(raw);
      expect(normalized, equals('1111111100000000'));
    });

    test('extracts code from QR URL query parameter or path', () {
      const qrUrlWithQuery =
          'https://factory.local/claim?code=K9B27R4WN8M3ZP5Q';
      expect(
        CodeFormatter.normalize(qrUrlWithQuery),
        equals('K9B27R4WN8M3ZP5Q'),
      );

      const qrUrlWithPath = 'https://factory.local/claim/K9B27R4WN8M3ZP5Q';
      expect(
        CodeFormatter.normalize(qrUrlWithPath),
        equals('K9B27R4WN8M3ZP5Q'),
      );
    });

    test('validates 16-character Crockford Base32 strings', () {
      expect(CodeFormatter.isValid('K9B27R4WN8M3ZP5Q'), isTrue);
      expect(CodeFormatter.isValid('0123456789ABCDEF'), isTrue);

      // Short
      expect(CodeFormatter.isValid('K9B27R4W'), isFalse);
      // Long
      expect(CodeFormatter.isValid('K9B27R4WN8M3ZP5QEXTRA'), isFalse);
      // Illegal Crockford characters (U is excluded)
      expect(CodeFormatter.isValid('K9B27R4WN8M3ZPUU'), isFalse);
      // Special characters
      expect(CodeFormatter.isValid('K9B2-7R4W-N8M3-ZP'), isFalse);
    });

    test('formats valid normalized string into chunks for display', () {
      const normalized = 'K9B27R4WN8M3ZP5Q';
      final formatted = CodeFormatter.formatForDisplay(normalized);
      expect(formatted, equals('K9B2-7R4W-N8M3-ZP5Q'));
    });
  });
}
