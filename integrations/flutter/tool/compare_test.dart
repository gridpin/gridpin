// Kinds 2 and 4 of feature-testing: the package against the CLI on real lines. Not a unit test (needs a country
// sheet and the CLI's answers); run by hand:
//   GRIDPIN_LIBRARY=… COMPARE_SHEET=serbia.bin COMPARE_QUERIES=q.jsonl COMPARE_ANSWERS=a.jsonl (gridpin batch -k 1)
//   flutter test tool/compare_test.dart
// Prints rows, rows equal field for field, the first differences, open time and query time.
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:gridpin/src/core.dart';

double f32(num x) => (Float32List(1)..[0] = x.toDouble())[0];

bool same(Map<String, dynamic>? a, Map<String, dynamic>? b) {
  if (a == null || b == null) return a == b;
  if (a.length != b.length) return false;
  for (final k in a.keys) {
    final x = a[k], y = b[k];
    if (x is num && y is num) {
      if ((k == 'lat' || k == 'lon') ? x != y : f32(x) != f32(y)) return false;
    } else if (jsonEncode(x) != jsonEncode(y)) {
      return false;
    }
  }
  return true;
}

void main() {
  test('package = CLI on every line', () {
    final env = Platform.environment;
    final qs =
        File(env['COMPARE_QUERIES']!).readAsLinesSync().map((l) => (jsonDecode(l) as Map)['q'] as String).toList();
    final want = File(env['COMPARE_ANSWERS']!).readAsLinesSync().map((l) {
      final r = (jsonDecode(l) as Map)['results'] as List;
      return r.isEmpty ? null : r.first as Map<String, dynamic>;
    }).toList();
    final w = Stopwatch()..start();
    final gp = Gridpin.open(env['COMPARE_SHEET']!);
    final openMs = w.elapsedMicroseconds / 1000;
    w.reset();
    final got = <Map<String, dynamic>?>[for (final q in qs) gp.geocode(q)?.raw];
    final perQuery = w.elapsedMicroseconds / 1000 / qs.length;
    gp.close();
    var equal = 0;
    final diffs = <String>[];
    for (var i = 0; i < qs.length; i++) {
      if (same(got[i], want[i])) {
        equal++;
      } else if (diffs.length < 5) {
        diffs.add('${qs[i]}: ${got[i]} vs ${want[i]}');
      }
    }
    print('rows ${qs.length}, equal $equal, open ${openMs.toStringAsFixed(1)} ms, '
        'query ${perQuery.toStringAsFixed(3)} ms each');
    diffs.forEach(print);
    expect(equal, qs.length);
  });
}
