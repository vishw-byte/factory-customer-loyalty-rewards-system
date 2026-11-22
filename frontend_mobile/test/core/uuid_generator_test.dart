import 'package:flutter_test/flutter_test.dart';
import 'package:frontend_mobile/core/utils/uuid_generator.dart';

void main() {
  group('UuidGenerator Tests', () {
    final uuidRegex = RegExp(
      r'^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$',
      caseSensitive: false,
    );

    test('generates valid RFC 4122 v4 UUID string', () {
      final uuid = UuidGenerator.v4();
      expect(uuid.length, equals(36));
      expect(uuidRegex.hasMatch(uuid), isTrue);
      // Check version 4 character at index 14
      expect(uuid[14], equals('4'));
      // Check variant character at index 19 (8, 9, a, or b)
      expect(['8', '9', 'a', 'b'].contains(uuid[19].toLowerCase()), isTrue);
    });

    test('generates 1000 unique UUIDs without collision', () {
      final set = <String>{};
      for (int i = 0; i < 1000; i++) {
        final uuid = UuidGenerator.v4();
        expect(set.contains(uuid), isFalse);
        set.add(uuid);
      }
      expect(set.length, equals(1000));
    });
  });
}
