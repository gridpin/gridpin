# The engine ships as a prebuilt static gridpin_ffi.xcframework (build_binaries.sh), linked into the app; Dart finds
# its symbols in the process.
Pod::Spec.new do |s|
  s.name             = 'gridpin'
  s.version          = '0.1.0'
  s.summary          = 'Offline geocoding: an address to a point and back from a file on the device.'
  s.homepage         = 'https://gridpin.dev/flutter-geocoding'
  s.license          = { :type => 'Apache-2.0', :file => '../LICENSE' }
  s.author           = { 'GridPin maintainers' => 'contact@gridpin.dev' }
  s.source           = { :path => '.' }
  s.source_files     = 'Classes/**/*'
  s.vendored_frameworks = 'Frameworks/gridpin_ffi.xcframework'
  s.dependency 'Flutter'
  s.platform         = :ios, '13.0'
  s.static_framework = true
  s.pod_target_xcconfig = { 'DEFINES_MODULE' => 'YES', 'OTHER_LDFLAGS' => '-force_load $(PODS_XCFRAMEWORKS_BUILD_DIR)/gridpin/libgridpin_ffi.a' }
  s.swift_version    = '5.0'
end
