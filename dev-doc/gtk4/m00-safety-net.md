# M0. Safety net

**Goal:** every feature we keep and every test runs in Bazel, so that a mistake in
later milestones shows up at once. Then CMake can go.

**Read first:** `testing.md`; `BUILD.bazel`; all files in `bazel/`.

Nothing in this milestone changes how the app behaves.

## Tasks

- [ ] **M0.1 Mark the starting point**
- [ ] **M0.2 Unit tests in Bazel**
- [ ] **M0.3 Record the pixel reference**
- [ ] **M0.4 Missing features in Bazel**
- [ ] **M0.5 Tests for untested modules**
- [ ] **M0.6 Smoke test visits every view**
- [ ] **M0.7 Reference screenshots and numbers**
- [ ] **M0.8 CI on Bazel**
- [ ] **M0.9 Delete CMake** [review]
- [ ] **M0.10 Update AGENTS.md**

---

### M0.1 Mark the starting point

**Steps**

1. Ask the owner to create the tag `gtk3-final` on the current commit. It is the
   version we compare with for the rest of the project.
2. Create a second worktree next to the repository, and build it once:

   ```bash
   git worktree add ../darktable-gtk3 gtk3-final
   cd ../darktable-gtk3 && git submodule update --init && bazelisk build //:distribution
   ```

**Done when:** `../darktable-gtk3/bazel-bin/darktable-install/bin/darktable-cli --version`
runs.

### M0.2 Unit tests in Bazel

The three files below were tried on 2026-12-22. All 49 tests they declare build
and pass. Copy them as they are.

**Steps**

1. Create `bazel/cmocka.BUILD`:

   ```python
   load("@rules_cc//cc:cc_library.bzl", "cc_library")

   cc_library(
       name = "cmocka",
       testonly = True,
       srcs = [
           "include/cmocka_private.h",
           "src/cmocka.c",
       ],
       hdrs = [
           "include/cmocka.h",
           "include/cmocka_pbc.h",
       ],
       includes = ["include"],
       local_defines = [
           "HAVE_CLOCK_GETTIME=1",
           "HAVE_INTTYPES_H=1",
           "HAVE_SIGNAL_H=1",
           "HAVE_STDINT_H=1",
           "HAVE_STRINGS_H=1",
           "HAVE_STRUCT_TIMESPEC=1",
           "HAVE_TIME_H=1",
           "HAVE_UNISTD_H=1",
           "HAVE_GCC_THREAD_LOCAL_STORAGE=1",
       ],
       visibility = ["//visibility:public"],
   )
   ```

2. Create `bazel/tests.bzl`:

   ```python
   """Unit tests from src/tests/unittests."""

   load("@rules_cc//cc:cc_library.bzl", "cc_library")
   load("@rules_cc//cc:cc_test.bzl", "cc_test")

   ROOT = "src/tests/unittests/"

   # folder: tests that need only their own source
   PLAIN = {
       "common": [
           "test_collection_navigation",
           "test_display_output_diff",
           "test_display_to_8bit",
           "test_draw_curve",
           "test_dtdata",
           "test_fixed_strings",
           "test_frame",
           "test_history_strings",
           "test_presenter_choose",
           "test_presenter_compose",
           "test_presenter_target",
           "test_presets_menu",
           "test_spektra_sim",
           "test_system_display_profiles",
       ],
       "hdr": ["test-hdr-transfer"],
       "iop": [
           "test_colorin_hsm",
           "test_lut3d_bounds",
           "test_rawdenoise",
       ],
       "masks": [
           "test_gradient_doubleclick",
           "test_probe_image",
       ],
       "mcp": ["test_mcp_paths"],
       "util": ["test_utility"],
   }

   FLEXI = [
       "test_flexi_cache",
       "test_flexi_compose",
       "test_flexi_controls",
       "test_flexi_dnd",
       "test_flexi_groups",
       "test_flexi_migrate",
       "test_flexi_model",
       "test_flexi_panel",
       "test_flexi_persistence",
       "test_flexi_raster_hover",
       "test_flexi_raster_prune",
       "test_flexi_ui_coverage",
       "test_path_resize",
   ]

   # tests that start the core on a library in memory
   LIBRARY = {
       "catalog": [
           "test_catalog_basics",
           "test_catalog_film",
           "test_catalog_filter",
           "test_catalog_metadata",
           "test_catalog_presets",
           "test_catalog_styles",
           "test_catalog_tags",
       ],
       "masks": [
           "test_flexi_preset_masks",
           "test_flexi_reset",
       ],
   }

   # sources that tests include to reach static functions
   INCLUDED_SOURCES = [
       "src/common/colorspaces.c",
       "src/common/spektra_core.c",
       "src/common/spektra_sim.c",
       "src/gui/presenter.c",
       "src/gui/presenter_layers.c",
       "src/libs/history.c",
       "src/mcp/dt_bridge.c",
   ]

   DATA = "darktable-install/share/darktable"
   MODULES = "darktable-install/lib/darktable"

   def _text(name, value):
       return '%s=\\"%s\\"' % (name, value)

   LIBRARY_DEFINES = [
       _text("DT_TEST_DATADIR", DATA),
       _text("DT_TEST_MODULEDIR", MODULES),
       _text("DT_TEST_IMAGES", "third_party/integration/images"),
   ]

   def _unit_test(name, srcs, defines = [], data = [], **kwargs):
       cc_test(
           name = name,
           size = "small",
           srcs = [ROOT + src for src in srcs],
           copts = [
               "-fopenmp",
               "-ffp-contract=off",
           ],
           data = data,
           env = {
               "HOME": "/tmp/dt-unittest",
               "XDG_CACHE_HOME": "/tmp/dt-unittest/cache",
               "XDG_CONFIG_HOME": "/tmp/dt-unittest/config",
           },
           linkopts = [
               "-fopenmp",
               "-Wl,--export-dynamic",
               # a test may include the source it tests: its copy wins
               "-Wl,--allow-multiple-definition",
           ],
           linkstatic = True,
           local_defines = defines,
           deps = [
               ":core",
               ":module_headers",
               ":test_includes",
               ":ux",
               ":whereami",
               "@cmocka",
           ],
           **kwargs
       )

   def unit_tests():
       """Declare every unit test. Call once from the root BUILD.bazel."""
       cc_library(
           name = "test_includes",
           testonly = True,
           includes = [ROOT + "catalog"],
           textual_hdrs = native.glob([ROOT + "**/*.h"]) + INCLUDED_SOURCES,
       )
       images = [":distribution"] + native.glob(["third_party/integration/images/*"])

       for folder, names in PLAIN.items():
           for name in names:
               _unit_test(name, [folder + "/" + name + ".c"])
       for name in FLEXI:
           _unit_test(name, [
               "masks/" + name + ".c",
               "masks/flexi_fixture.c",
           ])
       for folder, names in LIBRARY.items():
           for name in names:
               _unit_test(name, [
                   folder + "/" + name + ".c",
                   "catalog/catalog_fixture.c",
               ], LIBRARY_DEFINES, images)

       _unit_test("test_flexi_presets", ["masks/test_flexi_presets.c"], LIBRARY_DEFINES, images)
       _unit_test(
           "test_flexi_styling",
           ["masks/test_flexi_styling.c"],
           [_text("DT_SOURCE_DIR", ".")],
           [
               "data/themes/darktable.css",
               "dev-doc/flexi_masks/styling.md",
               "src/develop/blend_gui.c",
           ],
       )
       _unit_test("test_colorin_rgb", ["iop/test_colorin_rgb.c"], [
           _text("COLORIN_TEST_DATADIR", DATA),
           _text("COLORIN_TEST_MODULEDIR", MODULES),
       ], [":distribution"])
       _unit_test("test_filmicrgb", [
           "iop/test_filmicrgb.c",
           "util/testimg.c",
       ])
       _unit_test("test_hdr_alignment", ["test_hdr_alignment.c"])
   ```

3. Add to `MODULE.bazel`:

   ```python
   http_archive = use_repo_rule("@bazel_tools//tools/build_defs/repo:http.bzl", "http_archive")

   http_archive(
       name = "cmocka",
       build_file = "//bazel:cmocka.BUILD",
       sha256 = "58435b558766d7f4c729ba163bdf3aec38bed3bc766dab684e3526ed0aa7c780",
       strip_prefix = "cmocka-1.1.8",
       urls = ["https://cmocka.org/files/1.1/cmocka-1.1.8.tar.xz"],
   )
   ```

4. In `BUILD.bazel`, add `load("//bazel:tests.bzl", "unit_tests")` to the loads at
   the top and `unit_tests()` at the end.
5. In `src/tests/unittests/catalog/test_catalog_filter.c`, add
   `#include <setjmp.h>` before `#include <stdarg.h>`. cmocka needs it.
6. Run `bazelisk test //...`.

**Left out on purpose**

| Test | Why |
|---|---|
| `test_presenter_above` | needs a display and tests GTK3 code that goes away in M4 |
| `test_spektra_pack` | needs the downloaded data pack; it skips itself with exit code 77, which Bazel counts as a failure |
| `test_sample` | an example |
| `test_ai_backend`, `test_hdr_alignment_internal` | add them in M0.4, with ONNX Runtime and OpenCV |
| `src/tests/unittests/lua` | Lua goes away in M1 |

**Done when:** `check_refactor.py unit` passes with 49 tests.

### M0.3 Record the pixel reference

**Needs:** M0.1.

The reference must come from code before the refactor. A first recording was made on
the owner's machine during planning, from commit `25b7262a9c`.

**Steps**

1. Run `check_refactor.py pixels --all`. It takes about 7 minutes.
2. If it passes, the recording is still valid. Do nothing.
3. If `~/.cache/darktable-refactor/reference` is missing, or you work on another
   machine: build `gtk3-final`, then run `pixels --all --record` once.

**Done when:** `pixels --all` passes, and shows "0 pixels differ" for almost all
tests.

### M0.4 Missing features in Bazel

Bazel leaves out features that CMake builds. Add them in this order, one commit
each. The app must still build on a machine without the library.

| Feature | Sources | Library | Define | How the old build did it |
|---|---|---|---|---|
| Print | `views/print.c`, `libs/print_settings.c`, `common/cups_print.c`, `common/printing.c` | CUPS (`cups`) | `HAVE_PRINT` | `src/CMakeLists.txt`, search `BUILD_PRINT` |
| Tethering | `views/tethering.c`, `libs/camera.c`, `libs/live_view.c`, `common/camera_control.c`, `control/jobs/camera_jobs.c` | `libgphoto2` | `HAVE_GPHOTO2` | search `USE_CAMERA_SUPPORT` |
| MIDI | `libs/tools/midi.c` | PortMidi (`portmidi`) | `HAVE_PORTMIDI` | `src/libs/CMakeLists.txt` |
| Gamepad | `libs/tools/gamepad.c` | SDL2 (`sdl2`) | `HAVE_SDL` | `src/libs/CMakeLists.txt` |
| HDR alignment | `common/hdr_alignment.cc` (already built as a stub) | OpenCV 5 or 4 | `HAVE_OPENCV` | search `DT_OPENCV5_MODULES` |
| Compressed LUTs | `iop/lut3dgmic.cpp` for `lut3d` | G'MIC (`gmic`) | `HAVE_GMIC` | search `USE_GMIC`, and `src/iop/CMakeLists.txt` |
| Monitor profiles | none, guarded code | colord-gtk | `USE_COLORDGTK` | skip for now; decided in M3 |
| AI | `src/ai/*.c`, `common/ai/*`, `common/ai_models.c`, `libs/neural_restore.c` | ONNX Runtime | `HAVE_AI`, `HAVE_AI_DOWNLOAD` | `src/ai/CMakeLists.txt` |

**Not here:** the map. Its library is GTK3 only; M10 rebuilds it.

**Steps**, for each feature:

1. The development package is probably not installed. Ask the owner first. Names
   for Ubuntu are in `design.md`, section 8.
2. In `bazel/system.bzl`, add the package to `_OPTIONAL`. If it has no pkg-config
   file, follow the way `potrace` is linked there and test for its header.
3. In `BUILD.bazel`, add the define next to the others in `DEFINES`, and the
   sources under `if FEATURES["..."]`, as `CODECS` and `wayland` do.
4. For panels and views, remove the name from the exclusion list in
   `PANEL_PLUGINS`, or add it to `VIEW_MODULES`, only if the feature is present.
5. Build once with the library, and once without it. To test without, put a wrong
   package name in `_OPTIONAL`, build, and put it back.
6. Start the app and open the panel or view.

For G'MIC, afterwards remove tests 0168, 0169 and 0170 from `KNOWN_FAILURES` in
`tools/check_refactor.py`, and record just those:
`check_refactor.py pixels --record 0168-lut3d-srgb-pyramid 0169-lut3d-adobe-trilinear 0170-lut3d-prophoto-tetrahedral`.
Record only if they pass the comparison with the suite's own image.

**Done when:** all features build, `bazelisk build //:distribution` also works
without the libraries, and all checks pass.

### M0.5 Tests for untested modules

**Needs:** M0.3.

Six modules that change pixels have no render test: `basicadj`, `equalizer`,
`clahe`, `colortransfer`, `rotatepixels`, `scalepixels`. (`finalscale` and
`demosaicscale` run in every render. `overexposed` and `rawoverexposed` only draw
warnings on screen.)

**Steps**

1. Look at `third_party/integration/0058-defringe` for the format: a folder
   `NNNN-name`, with `name.xmp` and `expected.png`.
2. The submodule is not ours. Put new tests in `src/tests/renders/` in the same
   format, and make `check_refactor.py` read both folders.
3. The four old modules are deprecated and hidden in the UI. Create their XMP by
   copying one from the suite and changing the operation, version and parameters.
   Get default parameters from a small program or from the `gtk3-final` app:
   `introspection` in the module gives the layout. Set at least one parameter to a
   value that visibly changes the image.
4. `rotatepixels` and `scalepixels` run only for cameras with rotated or non-square
   pixels. If the suite has no such image, write a unit test that calls `process()`
   on a small buffer instead.
5. Create `expected.png` with the `gtk3-final` build, look at it, then record.

**Done when:** each of the six modules has a test that fails if you change a number
in its `process()`. Try that, and undo it.

### M0.6 Smoke test visits every view

Today the smoke test only opens the darkroom.

**Files:** `src/common/dbus.c`, `tools/check_refactor.py`.

**Steps**

1. `dbus.c` offers `org.darktable.service.Remote` with `Quit`, `Open` and `Lua`.
   Add a method `SwitchView` with one string, the view name. It must run on the main
   thread and call `dt_ctl_switch_mode_to()`.
2. In the script's `SMOKE` part, use `gdbus call` to visit `lighttable`,
   `darkroom` and every other view that is built. After each, wait 3 seconds and
   take a screenshot named after the view.
3. End with `Quit` instead of `kill`, and require exit code 0. This also finds
   crashes on shutdown.
4. Fail if any view does not become active.

**Done when:** the smoke test takes one screenshot for each view and passes. It
fails if you add `g_critical("test")` to a view's `enter()`. Try that, and undo it.

### M0.7 Reference screenshots and numbers

**Needs:** M0.6.

**Steps**

1. Copy the screenshots of all views to `~/.cache/darktable-refactor/gtk3/`.
2. Add screenshots with each side panel open, by setting the panel's
   `expanded` preference with `--conf`.
3. Measure in the `gtk3-final` build, three times each, and write the medians into
   the progress log:

   | Number | How |
   |---|---|
   | Startup | `startup took` line with `-d control` |
   | Full render | `darktable-cli ... -d perf` on `0103-almost-all` |
   | Slider to new preview | darkroom with `-d perf`, drag exposure, preview pipe time |
   | Lighttable scrolling | a library of the suite's images copied 2,000 times; frame times from `GDK_DEBUG=frames` |

**Done when:** the numbers are in the log, with the exact commands.

### M0.8 CI on Bazel

**Files:** `.github/workflows/ci.yml`, `integration.yml`, `nightly.yml`, `.ci/`.

**Steps**

1. Ask the owner which of the workflows the fork uses at all. Delete the others.
2. Write one workflow for Ubuntu 26.04: install the packages from the README, then
   `bazelisk test //...` and `bazelisk build //:distribution`.
3. A second job runs `pixels --all`. There is no recorded reference on CI, so there
   it compares only with the suite's images. That is fine.

**Done when:** the workflow file is valid and each of its commands works locally. Say
that it was not run on GitHub.

### M0.9 Delete CMake [review]

**Needs:** M0.2 to M0.8, and the owner's go-ahead.

**Delete:** every `CMakeLists.txt` outside `third_party`, `cmake/`,
`DefineOptions.cmake`, `build.sh`, `src/external/LibRaw-cmake`,
`data/supported_extensions.cmake`, `.gitpod.yml`, `.gitpod.Dockerfile`,
`.ci/ci-script.sh`, and the CMake-based folders in `packaging/`.

**Keep:** `src/config.cmake.h`. Bazel uses it as a template.

**Steps**

1. Before deleting, search for things only CMake does: `grep -rn 'install(' --include=CMakeLists.txt .`
   Check for each installed file that the Bazel distribution has it: man pages,
   desktop file, app data, icons, `darktable-chart`, `darktable-cmstest`,
   `darktable-rs-identify`, `tools/`. Write what is missing into the log, and ask
   which of them the owner wants. `darktable-chart` comes back in M10.
2. Rename `src/config.cmake.h` to `src/config.h.in`, in its own commit.
3. Delete. Then search for leftovers: `git grep -il cmake`.
4. Update `README.md` and `src/tests/unittests/README.md`.

**Done when:** `git grep -il cmake` shows only this plan, `RELEASE_NOTES.md`,
history documents and comments about foreign projects. A fresh clone builds:
`git clone . /tmp/fresh && cd /tmp/fresh && git submodule update --init && bazelisk build //:distribution`.

### M0.10 Update AGENTS.md

**Steps**

1. Replace the Build section with the Bazel commands, and the Testing section with
   `check_refactor.py`.
2. Remove what is about upstream: the pull request section and release-note rules,
   unless the owner wants to keep them.
3. In the GUI section, keep the table of GTK3 helpers until M4. Add a line that new
   UI code follows `dev-doc/gtk4/design.md`.
4. Keep the sections on commits, comments, language, pixelpipe code and pitfalls.
5. Add: "Work on the GTK4 refactor starts at `GTK4_REFACTOR.md`."

**Done when:** no command in the file mentions CMake or `build.sh`, and every
command in it was run once.

## Exit

- `check_refactor.py quick` and `pixels --all` pass.
- No kept feature needs CMake, except the map (M10) and `darktable-chart` (M10).
