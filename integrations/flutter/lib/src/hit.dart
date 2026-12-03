/// One answer of the engine: the JSON object `gridpin query` prints, with its fields typed.
class GridpinHit {
  GridpinHit._(this.raw)
      : lat = (raw['lat'] as num).toDouble(),
        lon = (raw['lon'] as num).toDouble(),
        precision = raw['precision'] as String? ?? '',
        confidence = (raw['confidence'] as num?)?.toDouble() ?? 0,
        score = (raw['score'] as num?)?.toDouble() ?? 0,
        street = raw['street'] as String? ?? '',
        housenumber = raw['housenumber'] as String?,
        commune = raw['commune'] as String? ?? '',
        postcode = raw['postcode'] as String? ?? '',
        flags = List<String>.unmodifiable((raw['flags'] as List?)?.cast<String>() ?? const <String>[]),
        weak = raw['weak'] as bool? ?? false,
        matchLevel = raw['match_level'] as String? ?? '',
        matchStatus = raw['match_status'] as String? ?? '',
        distanceM = (raw['distance_m'] as num?)?.toDouble();

  /// A hit from the engine's JSON object; `null` for the empty object `{}` (nothing found).
  static GridpinHit? fromJson(Map<String, dynamic> raw) => raw.containsKey('lat') ? GridpinHit._(raw) : null;

  final double lat;
  final double lon;

  /// `house`, `interp`, `near`, `street`, `city`, …: how far the answer reaches.
  final String precision;

  /// 0 to 1; with [weak] the answer needs a check before use.
  final double confidence;
  final double score;
  final String street;
  final String? housenumber;
  final String commune;
  final String postcode;
  final List<String> flags;

  /// True when the answer needs a check before use: city level, low confidence, or a fuzzy street with middling
  /// confidence.
  final bool weak;

  /// PointAddress, StreetAddress, StreetAddressExt, StreetName, Postal, Locality or POI.
  final String matchLevel;

  /// M (matched as written) or T (tied, or matched by a fallback).
  final String matchStatus;

  /// Reverse geocoding only: metres from the point asked to the answer.
  final double? distanceM;

  /// The whole object as the engine wrote it, fields this class does not name included.
  final Map<String, dynamic> raw;

  @override
  String toString() =>
      'GridpinHit($street ${housenumber ?? ''}, $commune $postcode: $lat, $lon; $precision, $confidence${weak ? ', weak' : ''})';
}
