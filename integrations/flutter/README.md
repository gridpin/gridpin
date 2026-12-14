# gridpin — offline geocoding for Flutter

An address to a point and back, on the device: no network, no API key, no request leaves the phone. The answers come
from a GridPin sheet file — a country, or a city cut from one — that the app carries or downloads once.

```dart
import 'package:gridpin/gridpin.dart';

final gp = await openAsset('assets/beograd.bin');   // or Gridpin.open('/path/to/serbia.bin')
final hit = gp.geocode('Knez Mihailova 5, Beograd');
if (hit != null && !hit.weak) {
  print('${hit.lat}, ${hit.lon} — ${hit.street} ${hit.housenumber}, ${hit.commune}');
}
final near = gp.reverse(44.8154522, 20.4593897);    // the nearest address to a point
gp.close();
```

## The file on the device

A country sheet is tens of megabytes to more than a gigabyte; most apps need one city. Cut it with the GridPin command
line, from the free sheet of the country:

```bash
gridpin slice serbia.bin --bbox 20.20,44.70,20.65,44.95 --out beograd.bin   # 7 MB, every address of Belgrade
```

Put the file under `assets/` and list it in `pubspec.yaml`. `openAsset` copies it once into the app's support folder,
because the engine maps a file rather than reading it into memory; a new file in a new app version replaces the copy.
To download a sheet instead, save it where you like and open it with `Gridpin.open(path)`.

## Answers

`geocode` returns the best answer or `null`; `candidates(line, k)` up to `k`; `geocodeAll(lines)` many lines in one
call. Each `GridpinHit` carries `lat`, `lon`, `precision` (`house`, `interp`, `near`, `street`, `city`), `street`,
`housenumber`, `commune`, `postcode`, `confidence` and `weak`: **an answer with `weak: true` needs a check before
use** — a city instead of a house, or a street read with a correction. `raw` is the engine's whole JSON object, the
same one `gridpin query` prints.

Calls are synchronous and fast: on a city file a query takes well under a millisecond, opening the file a few tens of
milliseconds. One opened sheet is used from the isolate that opened it.

## Platforms

Android (arm64-v8a, armeabi-v7a, x86_64; Android 7.0 and later) and iOS 13 and later. The engine ships prebuilt in the
package; the app needs neither Rust nor the Android NDK.

**iOS release builds.** On iOS the engine is linked into the app, and Dart finds its functions by name in the app
itself. A release build strips those names by default, and `Gridpin.open` then fails to find the engine. As the Flutter
guide to [binding to native code](https://docs.flutter.dev/platform-integration/ios/c-interop) says, open
`ios/Runner.xcworkspace` in Xcode, select the **Runner** target, and under **Build Settings > Strip Style** change
**All Symbols** to **Non-Global Symbols**. Debug builds and the simulator need nothing.

## Licence

The package and the engine: Apache-2.0.

**Which sheet may go inside your app.** A sheet of the free release, or a cut made from one, may be shipped inside an
app, a paid one included, on the terms of the licences of its sources: they, not GridPin, decide what you may do with
the data, and several require attribution when you redistribute it. The sources and the notices are in
`ATTRIBUTIONS.md` of the release and in each file (`gridpin meta <file>`); put the attribution where your app shows
its licences. The world sheet of towns (`world_places.bin`) is OpenStreetMap data under the ODbL: an app that
carries it shares that database and must offer it under the ODbL. The paid sheets (Starter, Pro, Snapshot) are not redistributed, and an app that carries a file
redistributes it: shipping a paid sheet inside a product is OEM, arranged by email at contact@gridpin.dev.
See [gridpin.dev/terms](https://gridpin.dev/from/pub-dev/terms).
