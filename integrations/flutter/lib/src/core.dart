import 'dart:convert';
import 'dart:ffi';

import 'package:ffi/ffi.dart';

import 'bindings.dart';
import 'hit.dart';

/// A failure of the engine: the sheet cannot be opened, the library speaks another C interface, the call failed.
class GridpinException implements Exception {
  GridpinException(this.message);
  final String message;
  @override
  String toString() => 'GridpinException: $message';
}

Bindings? _bindings;

Bindings _load() {
  final b = _bindings;
  if (b != null) {
    return b;
  }
  final loaded = Bindings(openLibrary());
  checkAbi(loaded.abiVersion());
  return _bindings = loaded;
}

/// Refuse a library that speaks another version of the C interface: its calls would read our arguments wrongly.
void checkAbi(int abi) {
  if (abi != abiVersion) {
    throw GridpinException('the engine library speaks C interface $abi, this package $abiVersion');
  }
}

/// One opened country sheet (or a cut of one), asked offline. Calls are synchronous: a query takes well under a
/// millisecond on a city file. Close it with [close] when done.
class Gridpin {
  Gridpin._(this._b, this._state);

  final Bindings _b;
  Pointer<GridpinState> _state;

  /// Open the sheet file at [path] (`serbia.bin`, a cut made with `gridpin slice`). The file is mapped, not read
  /// into memory.
  static Gridpin open(String path) {
    final b = _load();
    final state = b.stateNew();
    if (state == nullptr) {
      throw GridpinException('the engine could not allocate a state');
    }
    final g = Gridpin._(b, state);
    try {
      g._call(opLoad, 1, [path], null, null);
    } catch (_) {
      g.close();
      rethrow;
    }
    return g;
  }

  bool get isClosed => _state == nullptr;

  /// The best answer for an address line, or `null` when nothing matches.
  GridpinHit? geocode(String query) {
    final hits = candidates(query, 1);
    return hits.isEmpty ? null : hits.first;
  }

  /// Up to [k] answers for an address line, best first.
  List<GridpinHit> candidates(String query, int k) => geocodeAll([query], k: k).first;

  /// Many address lines in one call of the engine; one list of up to [k] answers per line, in order.
  List<List<GridpinHit>> geocodeAll(List<String> queries, {int k = 1}) =>
      _call(opGeocode, k, queries, null, null).map(_hits).toList();

  /// The nearest address to a point, or `null` when the sheet has nothing near it.
  GridpinHit? reverse(double lat, double lon) {
    final hits = reverseAll([lat], [lon]).first;
    return hits.isEmpty ? null : hits.first;
  }

  /// Many points in one call; one list of up to [k] answers per point.
  List<List<GridpinHit>> reverseAll(List<double> lats, List<double> lons, {int k = 1}) {
    if (lats.length != lons.length) {
      throw ArgumentError('lats and lons differ in length: ${lats.length} and ${lons.length}');
    }
    return _call(opReverse, k, null, lats, lons).map(_hits).toList();
  }

  /// Release the sheet. Calling it twice is harmless; a call after it throws [StateError].
  void close() {
    if (_state != nullptr) {
      _b.stateDrop(_state);
      _state = nullptr;
    }
  }

  static List<GridpinHit> _hits(String? row) {
    if (row == null) {
      return const [];
    }
    final list = jsonDecode(row) as List<dynamic>;
    return [
      for (final o in list)
        if (GridpinHit.fromJson(o as Map<String, dynamic>) case final hit?) hit,
    ];
  }

  List<String?> _call(int op, int k, List<String>? texts, List<double>? lats, List<double>? lons) {
    if (_state == nullptr) {
      throw StateError('gridpin: the sheet is closed');
    }
    if (op != opLoad && k < 1) {
      throw ArgumentError('k must be 1 or more, not $k');
    }
    final n = texts?.length ?? lats!.length;
    if (n == 0) {
      return const [];
    }
    return using((arena) {
      var textArg = nullptr.cast<GridpinText>();
      var latArg = nullptr.cast<Double>();
      var lonArg = nullptr.cast<Double>();
      var nullArg = nullptr.cast<Uint8>();
      if (texts != null) {
        textArg = arena<GridpinText>(n);
        for (var i = 0; i < n; i++) {
          final bytes = utf8.encode(texts[i]);
          final data = arena<Uint8>(bytes.isEmpty ? 1 : bytes.length);
          data.asTypedList(bytes.length).setAll(0, bytes);
          textArg[i]
            ..data = data
            ..len = bytes.length
            ..isNull = 0;
        }
      } else {
        latArg = arena<Double>(n);
        lonArg = arena<Double>(n);
        nullArg = arena<Uint8>(n); // zeroed: every point present
        for (var i = 0; i < n; i++) {
          latArg[i] = lats![i];
          lonArg[i] = lons![i];
          nullArg[i] = 0;
        }
      }
      final response = op == opLoad
          ? _b.invoke(_state, op, textArg, latArg, lonArg, nullptr, n)
          : _b.invokeK(_state, op, k, textArg, latArg, lonArg, nullArg, n);
      if (response == nullptr) {
        throw GridpinException('the engine returned no response');
      }
      try {
        final row = arena<GridpinText>();
        final out = <String?>[];
        for (var i = 0; i < n; i++) {
          final status = _b.responseGet(response, i, row);
          final value = row.ref.isNull != 0 ? null : utf8.decode(row.ref.data.asTypedList(row.ref.len));
          if (status == 1) {
            throw GridpinException(value ?? 'the call failed');
          }
          if (status != 0) {
            throw GridpinException('invalid response (status $status)');
          }
          out.add(value);
        }
        return out;
      } finally {
        _b.responseDrop(response); // the rows above are copies: nothing the engine owns outlives this call
      }
    });
  }
}
