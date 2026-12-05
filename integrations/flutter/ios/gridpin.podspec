# The engine ships as a prebuilt static gridpin_ffi.xcframework (build_binaries.sh), linked into the app; Dart finds
# its symbols in the process.
#
# The library is force-loaded into the app straight from the slice of the xcframework, not through
# vendored_frameworks: CocoaPods then asks the app for -l"gridpin_ffi" in a build folder that was still empty when
# the app was linked ("Library 'gridpin_ffi' not found", CI run 47278192380). Flutter keeps every plugin under
# ios/.symlinks/plugins/<name> of the app, so the path below holds both for a path dependency and for pub.dev.
lib = '${PODS_ROOT}/../.symlinks/plugins/gridpin/ios/Frameworks/gridpin_ffi.xcframework'

Pod::Spec.new do |s|
  s.name             = 'gridpin'
  s.version          = '0.1.0'
  s.summary          = 'Offline geocoding: an address to a point and back from a file on the device.'
  s.homepage         = 'https://gridpin.dev/flutter-geocoding'
  s.license          = { :type => 'Apache-2.0', :file => '../LICENSE' }
  s.author           = { 'GridPin maintainers' => 'contact@gridpin.dev' }
  s.source           = { :path => '.' }
  s.source_files     = 'Classes/**/*'
  s.preserve_paths   = 'Frameworks/**/*'
  s.dependency 'Flutter'
  s.platform         = :ios, '13.0'
  s.static_framework = true
  s.pod_target_xcconfig = { 'DEFINES_MODULE' => 'YES' }
  s.user_target_xcconfig = {
    'OTHER_LDFLAGS[sdk=iphoneos*]' => "$(inherited) -force_load \"#{lib}/ios-arm64/libgridpin_ffi.a\"",
    'OTHER_LDFLAGS[sdk=iphonesimulator*]' => "$(inherited) -force_load \"#{lib}/ios-arm64-simulator/libgridpin_ffi.a\"",
  }
  s.swift_version    = '5.0'
end
