import 'dart:math';

/// Secure CSPRNG UUIDv4 Generator.
/// Generates RFC 4122 compliant UUIDs for client-side idempotency keys without external dependencies.
class UuidGenerator {
  static final Random _secureRandom = Random.secure();

  /// Generates a random v4 UUID string (e.g. "a1b2c3d4-e5f6-4a7b-8c9d-0e1f2a3b4c5d").
  static String v4() {
    final bytes = List<int>.generate(16, (_) => _secureRandom.nextInt(256));

    // Set version to 0100 (4)
    bytes[6] = (bytes[6] & 0x0f) | 0x40;
    // Set variant to 10xx (RFC 4122)
    bytes[8] = (bytes[8] & 0x3f) | 0x80;

    final hex = bytes.map((b) => b.toRadixString(16).padLeft(2, '0')).join();

    return '${hex.substring(0, 8)}-${hex.substring(8, 12)}-${hex.substring(12, 16)}-${hex.substring(16, 20)}-${hex.substring(20, 32)}';
  }
}
