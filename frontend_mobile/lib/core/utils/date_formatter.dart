import 'package:intl/intl.dart';

class DateFormatter {
  static final DateFormat _dateTimeFormat = DateFormat('MMM d, yyyy • h:mm a');
  static final DateFormat _dateFormat = DateFormat('MMM d, yyyy');
  static final DateFormat _timeFormat = DateFormat('h:mm a');

  static String formatDateTime(DateTime? dateTime) {
    if (dateTime == null) return '—';
    return _dateTimeFormat.format(dateTime.toLocal());
  }

  static String formatDate(DateTime? dateTime) {
    if (dateTime == null) return '—';
    return _dateFormat.format(dateTime.toLocal());
  }

  static String formatTime(DateTime? dateTime) {
    if (dateTime == null) return '—';
    return _timeFormat.format(dateTime.toLocal());
  }

  static String parseAndFormat(String? isoString) {
    if (isoString == null || isoString.isEmpty) return '—';
    try {
      final parsed = DateTime.parse(isoString);
      return formatDateTime(parsed);
    } catch (_) {
      return isoString;
    }
  }
}
