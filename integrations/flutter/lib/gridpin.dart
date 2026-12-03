/// Offline geocoding for Flutter: an address to a point and back, from a GridPin sheet file on the device. No network,
/// no API key.
///
/// ```dart
/// final gp = await openAsset('assets/beograd.bin');
/// final hit = gp.geocode('Knez Mihailova 5, Beograd');
/// print('${hit?.lat}, ${hit?.lon} ${hit?.precision}');
/// gp.close();
/// ```
library;

import 'dart:io';

import 'package:flutter/services.dart' show rootBundle;
import 'package:path_provider/path_provider.dart';

import 'src/core.dart';

export 'src/core.dart' show Gridpin, GridpinException;
export 'src/hit.dart' show GridpinHit;

/// Open a sheet shipped as a Flutter asset. The engine maps a file, and an asset lives inside the app package, so the
/// asset is copied once into the app's support folder and opened from there; the copy is made again when its size
/// differs from the asset's (a new app version with a new file) or when [refresh] is true.
Future<Gridpin> openAsset(String asset, {bool refresh = false}) async {
  final data = await rootBundle.load(asset);
  final dir = await getApplicationSupportDirectory();
  final file = File('${dir.path}/gridpin/${asset.split('/').last}');
  if (refresh || !file.existsSync() || file.lengthSync() != data.lengthInBytes) {
    await file.parent.create(recursive: true);
    final tmp = File('${file.path}.part');
    await tmp.writeAsBytes(data.buffer.asUint8List(data.offsetInBytes, data.lengthInBytes), flush: true);
    await tmp.rename(file.path); // whole or nothing: a killed app never leaves half a sheet under the real name
  }
  return Gridpin.open(file.path);
}
