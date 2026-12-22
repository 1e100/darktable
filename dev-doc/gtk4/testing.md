# GTK4 refactor: testing

## 1. The check script

`tools/check_refactor.py` runs everything. It ends with `passed` or `FAILED` for
each check, and its exit code is 0 only if all passed.

| Command | Time | What it checks |
|---|---|---|
| `counts` | 4 s | old patterns only become fewer |
| `build` | varies | `//:distribution` builds |
| `unit` | varies | `bazelisk test //...` |
| `smoke` | 18 s | the app starts, stays up and prints no GTK or GLib warning |
| `pixels` | 1 min | 27 renders are unchanged |
| `pixels --all` | about 7 min | all 193 renders are unchanged |
| `pixels 0001-exposure` | 5 s | only the tests you name |
| `quick` | | all of the above, with the short pixel list |

Times are from the owner's machine with 16 threads.

### counts

The script counts things we want to get rid of, such as includes from the core
into the UI, tree views or blocking dialogs. Limits are in
`tools/check_refactor.json`.

- **Lower than the limit** is good. Run `counts --update` and stage the JSON file
  with your change. The command never raises a limit.
- **`TOO HIGH`** means your change added an old pattern. Fix the change. Never
  edit the limit by hand.
- Counts must be 0 at these points:

| Count | 0 after |
|---|---|
| `lua-guards` | M1 |
| `process-events` | M2, except the UI, then M4 |
| `core-includes-gtk`, `core-uses-darktable.gui` | M2, except files listed in `CORE_WITH_GTK`; those by M8 |
| `gtk-version-checks`, `event-boxes`, `gtk-container`, `gtk-box-pack`, `show-all`, `widget-destroy`, `style-context`, `gtk-drag` | M10, when the last view is ported |
| `tree-views`, `blocking-dialogs` | M10 |
| `core-includes-ui` | M8 |

After M4, files that are not in the Bazel lists still count. That is intended: they
are work that is left.

### pixels

It uses the test suite in `third_party/integration`, but on private copies, so it
does not write into the submodule. Two comparisons are made:

- **Against the suite's image**: the color difference must stay below 2 dE.
- **Against your own reference**: the render must be the same as before the
  refactor. Up to 10 stray pixels are allowed, because two runs of the same build
  can differ in one pixel (seen in `0058-defringe`).

The reference is in `~/.cache/darktable-refactor/reference`. It belongs to one
machine and one compiler. If the compiler or a system library changes, renders may
change without your doing. Then build the commit before your change, compare, and
ask the owner before recording again.

The suite's own `run` script **exits with 0 even if tests fail**. Do not use its
exit code.

Known failures, for reasons outside the code:

| Test | Reason |
|---|---|
| 0168, 0169, 0170 (`lut3d`) | need G'MIC, which Bazel does not build yet (M0.4) |
| 0179, 0180 (`spektrafilm`) | need a data pack that the app downloads |
| 0120 (blending) | 95 scattered pixels, up to 25 of 255 levels off. The same in every run. Cause unknown; perhaps the compiler. Not a reason to stop, but mention it if it changes |

These modules have **no** render test: `basicadj`, `equalizer`, `clahe`,
`colortransfer`, `rotatepixels`, `scalepixels`, `finalscale`, `demosaicscale`,
`overexposed`, `rawoverexposed`. M0.5 adds tests for the first six.

### smoke

It starts a headless GNOME session with its own message bus, home folder and
settings, and runs the app in it on a throwaway library. It needs `gnome-shell` and
`dbus-run-session`, and no screen. It saves a screenshot in
`~/.cache/darktable-refactor/smoke.png`. **Look at the screenshot** after a UI
change: no warning does not mean it looks right.

## 2. What to run when

| Change | Before you finish |
|---|---|
| Any | `quick` |
| Core, `src/iop`, `data/kernels` | also `pixels` with every test of the module: `grep -l 'operation="NAME"' third_party/integration/*/*.xmp` |
| OpenCL code | also the suite with OpenCL, see section 3 |
| End of a milestone | also `pixels --all`, and the smoke test with AddressSanitizer |
| UI | also use the feature by hand, on the throwaway library |

## 3. Running things by hand

Never use the owner's library. Always pass all three folders:

```bash
mkdir -p /tmp/dt-try
cp third_party/integration/images/mire1.cr2 /tmp/dt-try/   # the app writes a sidecar
bazelisk build //:distribution
bazel-bin/darktable-install/bin/darktable \
  --configdir /tmp/dt-try/config --cachedir /tmp/dt-try/cache \
  --library /tmp/dt-try/library.db /tmp/dt-try/mire1.cr2
```

One render:

```bash
bazel-bin/darktable-install/bin/darktable-cli \
  third_party/integration/images/mire1.cr2 \
  third_party/integration/0001-exposure/exposure.xmp /tmp/dt-try/out.png \
  --core --configdir /tmp/dt-try/config --library :memory:
```

The suite with OpenCL, one test (writes ignored files into the submodule):

```bash
cd third_party/integration
DARKTABLE_CLI=$PWD/../../bazel-bin/darktable-install/bin/darktable-cli ./run 0001-exposure
```

- `GTK_DEBUG=interactive` opens the GTK inspector.
- `G_DEBUG=fatal-criticals` stops at the first critical, for a debugger.
- `GDK_BACKEND=x11` tests X11. Test both, and with 150% scaling.

## 4. What tests to write

| Kind | Rule |
|---|---|
| UI model (`GListModel`, `GObject`) | a cmocka test for every new one. They need no display |
| Core library | one test that uses it without `dt_init()` |
| Bug you found | a test that fails before the fix |
| Widget drawing | no test; screenshot and look |

Add tests in `src/tests/unittests` and list them in `bazel/tests.bzl`.

## 5. The Mac

The owner has an Apple silicon Mac for this work: M3 Max, 128 GB, macOS 27.3,
built-in XDR display. `AGENTS.local.md` says how to reach it. State on
2026-12-22:

- Present: Xcode, Homebrew, Bazelisk, `pkg-config`, Python, Perl, gettext,
  `libomp`, `lensfun`, `libarchive`, `libheif`, `pugixml`, `potrace`, `openexr`,
  `onnxruntime`.
- Installed for spike 1: `gtk4` 4.24.2.
- Not found: `exiv2`, `json-glib`, `librsvg`,
  `libshumate`, `libgphoto2`, `portmidi`, `cmocka`. Ask before installing.
- The clone is on `master` at `bc1c87af7a`, without the Bazel commits. Its
  submodules are still under `src/external`; the `bazel` branch moved them to
  `third_party`, so run `git submodule sync` and
  `git submodule update --init` after switching.
- How to sync the branch is the owner's choice. Do not push without asking.
- HDR has to be judged by eye on the Mac's own screen, with the display awake.
  A screenshot does not prove it. Ask the owner to look.
