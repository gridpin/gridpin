// The package frees every response of the engine: memory stays flat over many calls. Run by hand with the Monaco
// sheet; the same run with response_drop removed must grow. On macOS the footprint is read with vmmap: resident memory hides a leak.
//   GRIDPIN_LIBRARY=… GRIDPIN_TEST_SHEET=code/data/mc.bin flutter test tool/leak_test.dart
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:gridpin/src/core.dart';

/// Physical footprint of this process, MB (`vmmap -summary`): RSS on macOS hides leaked pages that were compressed.
int footprintMb() {
  final out = Process.runSync('vmmap', ['-summary', '$pid']).stdout as String;
  final m = RegExp(r'Physical footprint:\s+([0-9.]+)([KMG])').firstMatch(out)!;
  final v = double.parse(m.group(1)!);
  return switch (m.group(2)) { 'G' => (v * 1024).round(), 'K' => (v / 1024).round(), _ => v.round() };
}

void main() {
  test('200 000 calls keep the footprint flat', () {
    final gp = Gridpin.open(Platform.environment['GRIDPIN_TEST_SHEET']!);
    final marks = <int>[];
    for (var round = 0; round < 5; round++) {
      for (var i = 0; i < 40000; i++) {
        gp.geocode('6 Rue Grimaldi Monaco');
      }
      marks.add(footprintMb());
    }
    gp.close();
    print('Physical footprint, MB, after each 40 000 calls: $marks');
    expect(marks.last - marks[1], lessThan(20));
  });
}
