// Observers of the package on the host (macOS, Linux): the engine library from GRIDPIN_LIBRARY, the Monaco sheet from
// GRIDPIN_TEST_SHEET, and the CLI from GRIDPIN_TEST_BIN as the neighbouring path every answer is compared with.
//   GRIDPIN_LIBRARY=… GRIDPIN_TEST_SHEET=code/data/mc.bin GRIDPIN_TEST_BIN=code/gridpin/target/release/gridpin flutter test
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:gridpin/gridpin.dart';
import 'package:gridpin/src/core.dart' show checkAbi;

final sheet = Platform.environment['GRIDPIN_TEST_SHEET'] ?? '';
final cli = Platform.environment['GRIDPIN_TEST_BIN'] ?? '';

/// The CLI's top answer for a line, as the JSON object it prints, or null when it prints nothing.
Map<String, dynamic>? cliQuery(String q) {
  final out = (Process.runSync(cli, ['query', sheet, q]).stdout as String).trim();
  if (out.isEmpty) {
    return null;
  }
  return jsonDecode(out.split('\n').first) as Map<String, dynamic>;
}

/// The same number as the engine keeps it: the CLI prints a 32-bit float shortest (0.94), the C interface the same
/// float widened (0.9399999976158142).
double f32(num x) => (Float32List(1)..[0] = x.toDouble())[0];

/// Two answers are one when every field is equal, numbers as the engine's 32-bit floats (coordinates stay 64-bit).
bool sameAnswer(Map<String, dynamic>? a, Map<String, dynamic>? b) {
  if (a == null || b == null) {
    return a == b;
  }
  if (a.keys.toSet().difference(b.keys.toSet()).isNotEmpty || a.length != b.length) {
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
  setUpAll(() {
    expect(sheet, isNotEmpty, reason: 'GRIDPIN_TEST_SHEET');
    expect(cli, isNotEmpty, reason: 'GRIDPIN_TEST_BIN');
  });

  test('a known address is found where the CLI finds it, field for field', () {
    final gp = Gridpin.open(sheet);
    addTearDown(gp.close);
    for (final q in ['6 Rue Grimaldi Monaco', '2 Avenue de la Costa, Monaco', '1 rond point du portier monaco']) {
      final hit = gp.geocode(q);
      final want = cliQuery(q);
      expect(hit, isNotNull, reason: q);
      expect(want, isNotNull, reason: q);
      expect(sameAnswer(hit!.raw, want), isTrue, reason: '$q: ${hit.raw} vs $want');
    }
    final hit = gp.geocode('6 Rue Grimaldi Monaco')!;
    expect(hit.street, 'Rue Grimaldi');
    expect(hit.commune, 'Monaco');
    expect(hit.housenumber, '6');
    expect(hit.lat, closeTo(43.733, 0.002));
    expect(hit.weak, isFalse);
  });

  test('nothing found is null, not a made-up hit', () {
    final gp = Gridpin.open(sheet);
    addTearDown(gp.close);
    for (final q in ['', 'xyzzy plugh', '12345']) {
      expect(gp.geocode(q), cliQuery(q) == null ? isNull : isNotNull, reason: q);
    }
    expect(gp.geocode('xyzzy plugh'), isNull);
  });

  test('the empty object of the engine is no hit', () {
    expect(GridpinHit.fromJson(<String, dynamic>{}), isNull);
    expect(GridpinHit.fromJson(<String, dynamic>{'lat': 1, 'lon': 2})?.lat, 1);
  });

  test('a weak answer stays weak', () {
    final gp = Gridpin.open(sheet);
    addTearDown(gp.close);
    final hit = gp.geocode('Monaco');
    final want = cliQuery('Monaco');
    expect(hit?.weak, want?['weak'] ?? false);
    expect(f32(hit?.confidence ?? -1), f32((want?['confidence'] as num?) ?? -1));
  });

  test('reverse gives the nearest address and its distance', () {
    final gp = Gridpin.open(sheet);
    addTearDown(gp.close);
    final a = gp.geocode('6 Rue Grimaldi Monaco')!;
    final r = gp.reverse(a.lat, a.lon)!;
    expect(r.distanceM, isNotNull);
    expect(r.distanceM!, lessThan(1));
    expect(r.street, 'Rue Grimaldi');
  });

  test('many lines in one call keep their order and count', () {
    final gp = Gridpin.open(sheet);
    addTearDown(gp.close);
    final qs = ['6 Rue Grimaldi Monaco', 'xyzzy plugh', '2 Avenue de la Costa, Monaco'];
    final all = gp.geocodeAll(qs, k: 3);
    expect(all.length, 3);
    expect(all[0].first.street, 'Rue Grimaldi');
    expect(all[1], isEmpty);
    expect(all[2].first.street, 'Avenue de la Costa');
    expect(all[0].length, lessThanOrEqualTo(3));
    expect(gp.geocodeAll(const []), isEmpty);
    final pts = gp.reverseAll([43.733, 43.7375], [7.4189, 7.4238]);
    expect(pts.length, 2);
  });

  test('k below 1 and lats without lons are refused before the engine', () {
    final gp = Gridpin.open(sheet);
    addTearDown(gp.close);
    expect(() => gp.candidates('6 Rue Grimaldi Monaco', 0), throwsArgumentError);
    expect(
      () => gp.reverseAll([43.7], []),
      throwsA(isA<ArgumentError>().having((e) => e.message, 'message', contains('differ'))),
    );
  });

  test('a missing or broken file is an exception, not a crash', () {
    // the engine's own reason reaches the app, not only "it failed"
    expect(
      () => Gridpin.open('/nonexistent/sheet.bin'),
      throwsA(isA<GridpinException>().having((e) => e.message, 'message', contains('/nonexistent/sheet.bin'))),
    );
    final broken = File('${Directory.systemTemp.createTempSync('gridpin').path}/broken.bin')
      ..writeAsBytesSync(List<int>.filled(4096, 7));
    expect(() => Gridpin.open(broken.path), throwsA(isA<GridpinException>()));
  });

  test('close is harmless twice and a call after it throws', () {
    final gp = Gridpin.open(sheet);
    gp.close();
    gp.close();
    expect(gp.isClosed, isTrue);
    expect(() => gp.geocode('6 Rue Grimaldi Monaco'), throwsStateError);
  });

  test('a library of another C interface is refused', () {
    expect(() => checkAbi(1), throwsA(isA<GridpinException>()));
    expect(() => checkAbi(3), throwsA(isA<GridpinException>()));
    checkAbi(2);
  });

  test('k answers come back as the CLI gives them', () {
    final gp = Gridpin.open(sheet);
    addTearDown(gp.close);
    final out = (Process.runSync(cli, ['query', sheet, 'Avenue', '-k', '3']).stdout as String).trim();
    final want = out.isEmpty ? <String>[] : out.split('\n');
    final got = gp.candidates('Avenue', 3);
    expect(got.length, want.length);
    expect(got.length, greaterThan(1));
    for (var i = 0; i < got.length; i++) {
      expect(sameAnswer(got[i].raw, jsonDecode(want[i]) as Map<String, dynamic>), isTrue, reason: '$i');
    }
  });
}
