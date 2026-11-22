/// Crockford Base32 Product Code Normalization and Formatter.
///
/// Backend Rules:
/// - 16-character alphanumeric Crockford Base32 token.
/// - Alphabet: 0-9, A-Z (excluding I, L, O, U).
/// - Ambiguous substitutions:
///     - 'i' / 'I' -> '1'
///     - 'l' / 'L' -> '1'
///     - 'o' / 'O' -> '0'
/// - Hyphens and spaces are stripped during normalization.
/// - Display format: XXXX-XXXX-XXXX-XXXX
class CodeFormatter {
  static const String validCrockfordChars = '0123456789ABCDEFGHJKMNPQRSTVWXYZ';

  /// Normalizes raw input from user typing or QR scanner.
  /// Converts to uppercase, replaces ambiguous characters, and strips whitespace/hyphens.
  static String normalize(String raw) {
    if (raw.isEmpty) return '';
    String cleaned = raw.trim();

    // Remove URL prefixes if a full URL or query was scanned
    if (cleaned.contains('?') ||
        cleaned.toLowerCase().startsWith('http://') ||
        cleaned.toLowerCase().startsWith('https://')) {
      final uri = Uri.tryParse(cleaned);
      if (uri != null) {
        final codeParam = uri.queryParameters.entries
            .where((e) => e.key.toLowerCase() == 'code')
            .map((e) => e.value)
            .firstOrNull;
        if (codeParam != null && codeParam.isNotEmpty) {
          cleaned = codeParam;
        } else {
          final segments = uri.pathSegments.where((s) => s.isNotEmpty).toList();
          if (segments.isNotEmpty) {
            cleaned = segments.last;
          }
        }
      }
    }

    // Convert to uppercase
    cleaned = cleaned.toUpperCase();

    // Strip hyphens and whitespace
    cleaned = cleaned.replaceAll(RegExp(r'[\s\-_]'), '');

    // Crockford Base32 character substitutions
    final buffer = StringBuffer();
    for (int i = 0; i < cleaned.length; i++) {
      final char = cleaned[i];
      if (char == 'I' || char == 'L') {
        buffer.write('1');
      } else if (char == 'O') {
        buffer.write('0');
      } else {
        buffer.write(char);
      }
    }

    return buffer.toString();
  }

  /// Validates whether a normalized string meets the exact 16-character Crockford Base32 specification.
  static bool isValid(String normalized) {
    if (normalized.length != 16) return false;
    for (int i = 0; i < normalized.length; i++) {
      if (!validCrockfordChars.contains(normalized[i])) {
        return false;
      }
    }
    return true;
  }

  /// Formats a 16-character normalized string into hyphenated chunks: XXXX-XXXX-XXXX-XXXX.
  static String formatForDisplay(String code) {
    final normalized = normalize(code);
    if (normalized.length <= 4) return normalized;
    final chunks = <String>[];
    for (int i = 0; i < normalized.length; i += 4) {
      final end = (i + 4 <= normalized.length) ? i + 4 : normalized.length;
      chunks.add(normalized.substring(i, end));
    }
    return chunks.join('-');
  }
}
