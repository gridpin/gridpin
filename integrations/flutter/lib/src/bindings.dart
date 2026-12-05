// The C interface of GridPin (gridpin-ffi/include/gridpin.h, ABI 2), seen from Dart.
import 'dart:ffi';
import 'dart:io';

/// The version of the C interface this package speaks; `gridpin_abi_version()` of the library must say the same.
const int abiVersion = 2;

const int opLoad = 0;
const int opGeocode = 3;
const int opReverse = 4;

/// `GridpinText`: borrowed UTF-8 bytes; `isNull != 0` marks a missing value.
final class GridpinText extends Struct {
  external Pointer<Uint8> data;
  @Size()
  external int len;
  @Uint8()
  external int isNull;
}

final class GridpinState extends Opaque {}

final class GridpinResponse extends Opaque {}

typedef _AbiC = Uint32 Function();
typedef _AbiD = int Function();
typedef _StateNewC = Pointer<GridpinState> Function();
typedef _StateDropC = Void Function(Pointer<GridpinState>);
typedef _StateDropD = void Function(Pointer<GridpinState>);
typedef _InvokeC = Pointer<GridpinResponse> Function(
    Pointer<GridpinState>, Uint32, Pointer<GridpinText>, Pointer<Double>, Pointer<Double>, Pointer<Uint8>, Size);
typedef _InvokeD = Pointer<GridpinResponse> Function(
    Pointer<GridpinState>, int, Pointer<GridpinText>, Pointer<Double>, Pointer<Double>, Pointer<Uint8>, int);
typedef _InvokeKC = Pointer<GridpinResponse> Function(
    Pointer<GridpinState>, Uint32, Size, Pointer<GridpinText>, Pointer<Double>, Pointer<Double>, Pointer<Uint8>, Size);
typedef _InvokeKD = Pointer<GridpinResponse> Function(
    Pointer<GridpinState>, int, int, Pointer<GridpinText>, Pointer<Double>, Pointer<Double>, Pointer<Uint8>, int);
typedef _GetC = Uint8 Function(Pointer<GridpinResponse>, Size, Pointer<GridpinText>);
typedef _GetD = int Function(Pointer<GridpinResponse>, int, Pointer<GridpinText>);
typedef _DropC = Void Function(Pointer<GridpinResponse>);
typedef _DropD = void Function(Pointer<GridpinResponse>);

/// The functions of the library, looked up once.
class Bindings {
  Bindings(DynamicLibrary lib)
      : abiVersion = lib.lookupFunction<_AbiC, _AbiD>('gridpin_abi_version'),
        stateNew = lib.lookupFunction<_StateNewC, _StateNewC>('gridpin_state_new'),
        stateDrop = lib.lookupFunction<_StateDropC, _StateDropD>('gridpin_state_drop'),
        invoke = lib.lookupFunction<_InvokeC, _InvokeD>('gridpin_invoke'),
        invokeK = lib.lookupFunction<_InvokeKC, _InvokeKD>('gridpin_invoke_k'),
        responseGet = lib.lookupFunction<_GetC, _GetD>('gridpin_response_get'),
        responseDrop = lib.lookupFunction<_DropC, _DropD>('gridpin_response_drop');

  final _AbiD abiVersion;
  final _StateNewC stateNew;
  final _StateDropD stateDrop;
  final _InvokeD invoke;
  final _InvokeKD invokeK;
  final _GetD responseGet;
  final _DropD responseDrop;
}

/// Where the engine library is: the environment variable `GRIDPIN_LIBRARY` first (tests, desktop), then the library
/// the plugin ships — linked into the app on iOS, `libgridpin_ffi.so` on Android, `.dylib` / `.dll` next to the app.
DynamicLibrary openLibrary() {
  final path = Platform.environment['GRIDPIN_LIBRARY'];
  if (path != null && path.isNotEmpty) {
    return DynamicLibrary.open(path);
  }
  if (Platform.isIOS) {
    return DynamicLibrary.process();
  }
  if (Platform.isAndroid || Platform.isLinux) {
    return DynamicLibrary.open('libgridpin_ffi.so');
  }
  if (Platform.isMacOS) {
    return DynamicLibrary.open('libgridpin_ffi.dylib');
  }
  if (Platform.isWindows) {
    return DynamicLibrary.open('gridpin_ffi.dll');
  }
  throw UnsupportedError('gridpin: no engine library for ${Platform.operatingSystem}');
}
