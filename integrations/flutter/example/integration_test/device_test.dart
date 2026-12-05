// The package on a phone: Android emulator or iPhone simulator in CI (job flutter-android, flutter-ios). The app's
// assets carry the Monaco smoke sheet (mc.bin) and the CLI's answers to the same lines on the host (expected.jsonl);
// every answer on the device must equal the CLI's, field for field.
import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter/services.dart' show rootBundle;
import 'package:flutter_test/flutter_test.dart';
import 'package:gridpin/gridpin.dart';
import 'package:integration_test/integration_test.dart';

double f32(num x) => (Float32List(1)..[0] = x.toDouble())[0];

bool sameAnswer(Map<String, dynamic>? a, Map<String, dynamic>? b) {
  if (a == null || b == null) {
    return a == b;
  }
  if (a.length != b.length || a.keys.toSet().difference(b.keys.toSet()).isNotEmpty) {
    return false;
  }
  for (final k in a.keys) {
    final x = a[k], y = b[k];
    if (x is num && y is num) {
      if ((k == 'lat' || k == 'lon') ? x != y : f32(x) != f32(y)) {
        return false;
      }
    } else if (jsonEncode(x) != jsonEncode(y)) {
      return false;
    }
  }
  return true;
}

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  testWidgets('every answer on the device equals the CLI on the host', (tester) async {
    final lines = const LineSplitter().convert(await rootBundle.loadString('assets/expected.jsonl'));
    expect(lines, isNotEmpty);
    final gp = await openAsset('assets/mc.bin');
    var found = 0;
    for (final line in lines) {
      final row = jsonDecode(line) as Map<String, dynamic>;
      final want = row['want'] as Map<String, dynamic>?;
      final point = row['reverse'] as List?;
      final q = point == null ? row['q'] as String : 'reverse $point';
      final hit = point == null
          ? gp.geocode(q)
          : gp.reverse((point[0] as num).toDouble(), (point[1] as num).toDouble());
      expect(sameAnswer(hit?.raw, want), isTrue, reason: '$q: ${hit?.raw} vs $want');
      if (hit != null) {
        found++;
      }
    }
    expect(found, greaterThan(0), reason: 'the sheet answered nothing: the device ran no real query');
    gp.close();
    expect(gp.isClosed, isTrue);
  });

  testWidgets('a missing file is an exception, not a crash of the app', (tester) async {
    expect(() => Gridpin.open('/nonexistent/gridpin.bin'), throwsA(isA<GridpinException>()));
  });
}
