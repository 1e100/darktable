"""Discover development headers and shared system libraries with pkg-config."""

_REQUIRED = [
    "gtk+-3.0 >= 3.24.15",
    "gmodule-2.0",
    "gthread-2.0",
    "gio-2.0",
    "exiv2 >= 0.27.2",
    "json-glib-1.0",
    "lcms2",
    "lensfun",
    "libarchive",
    "libcurl >= 7.56",
    "libjpeg",
    "libpng >= 1.5",
    "librsvg-2.0",
    "libtiff-4",
    "libxml-2.0",
    "pugixml",
    "sqlite3 >= 3.26",
    "zlib",
]

_OPTIONAL = {
    "avif": "libavif >= 0.9.3",
    "exr": "OpenEXR >= 3.0",
    "heif": "libheif >= 1.13",
    "icu": "icu-i18n",
    "imath": "Imath >= 3.1",
    "iso_codes": "iso-codes >= 3.66",
    "jxl": "libjxl >= 0.7",
    "jpeg2000": "libopenjp2",
    "lua": "lua5.4",
    "secret": "libsecret-1",
    "wayland": "wayland-client >= 1.20",
    "webp": "libwebp",
}

_BUILD_TOOLS = {
    "msgfmt": "gettext",
    "perl": "perl",
    "pkg-config": "pkg-config",
    "python3": "python3",
    "xsltproc": "xsltproc",
}

def _pkg_config(ctx, args, packages):
    return ctx.execute(["pkg-config"] + args + packages)

def _system_impl(ctx):
    missing_tools = ["%s (%s)" % (tool, package) for tool, package in _BUILD_TOOLS.items() if ctx.which(tool) == None]
    if missing_tools:
        fail("missing build tools: %s. See the Bazel build dependencies in README.md." % ", ".join(missing_tools))

    for package in _REQUIRED:
        check = _pkg_config(ctx, ["--print-errors", "--exists"], [package])
        if check.return_code:
            fail("darktable needs the system development package for %s: %s" % (package, check.stderr))

    features = {
        name: _pkg_config(ctx, ["--exists"], [package]).return_code == 0
        for name, package in _OPTIONAL.items()
    }
    features["wayland"] = features["wayland"] and ctx.which("wayland-scanner") != None and _pkg_config(ctx, ["--exists"], ["gdk-wayland-3.0"]).return_code == 0
    features["jxl"] = features["jxl"] and _pkg_config(ctx, ["--exists"], ["libjxl_threads"]).return_code == 0
    features["webp"] = features["webp"] and _pkg_config(ctx, ["--exists"], ["libwebpmux"]).return_code == 0
    packages = _REQUIRED + [_OPTIONAL[name] for name in features if features[name]]
    packages += (["libjxl_threads"] if features["jxl"] else []) + (["libwebpmux"] if features["webp"] else [])
    includes = []
    for flag in _pkg_config(ctx, ["--cflags-only-I"], packages).stdout.strip().split(" "):
        if not flag.startswith("-I"):
            fail("unexpected pkg-config include flag: " + flag)
        directory = "include/%d" % len(includes)
        ctx.symlink(flag[2:], directory)
        includes.append(directory)
    other = [flag for flag in _pkg_config(ctx, ["--cflags-only-other"], packages).stdout.strip().split(" ") if flag]
    libs = _pkg_config(ctx, ["--libs"], packages).stdout.strip().split(" ")
    iso_prefix = _pkg_config(ctx, ["--variable=prefix"], ["iso-codes"]).stdout.strip()
    ctx.file("features.bzl", "FEATURES = %s\nISO_PREFIX = %s\n" % (repr(features), repr(iso_prefix)))

    # The selected system libraries are resolved by the host linker in dynamic mode.
    ctx.file("BUILD.bazel", """
load("@rules_cc//cc:cc_library.bzl", "cc_library")

cc_library(
    name = "deps",
    visibility = ["//visibility:public"],
    hdrs = glob(["include/**/*"], exclude = ["include/**/*.so*", "include/**/*.a"]),
    includes = %s,
    linkopts = ["-Wl,-Bdynamic", "-lm", "-lpotrace", "-pthread"] + %s + %s,
)
exports_files(["features.bzl"])
""" % (repr(includes), repr(other), repr(libs)))

_system = repository_rule(
    implementation = _system_impl,
    environ = ["PATH", "PKG_CONFIG_PATH", "PKG_CONFIG_LIBDIR", "PKG_CONFIG_SYSROOT_DIR"],
    local = True,
    configure = True,
)

def _extension_impl(_ctx):
    _system(name = "darktable_system")

system = module_extension(implementation = _extension_impl)
