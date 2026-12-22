# GTK4 refactor: survey

What the code looked like at commit `25b7262a9c` (2026-12-22), and where it can
become simpler. Counts and line numbers drift. Search by name before you rely on
them.

## 1. Size

| Area | Lines | Notes |
|---|---|---|
| `src` (C, C++, headers, CSS) | 624,000 | |
| `src/iop` | 158,000 | 88 files define `gui_init`, 31 have a custom `"draw"` handler, 12 draw on the canvas |
| `src/develop` | 97,000 | `blend_gui.c` alone is 20,399 lines and 795 functions |
| `src/libs` | 66,000 | the side panels |
| `src/gui` | 35,000 | `gtk.c` 8,972, `accelerators.c` 5,914 |
| `src/dtgtk` | 20,000 | custom widgets, thumbnail grid, 161 icon painters |
| `src/views` | 16,000 | |
| `src/lua` | 15,500 | |
| `src/bauhaus` | 5,200 | custom slider and combobox |
| `data/themes` | 5,700 | |

## 2. Trial compile against GTK4

All 424 C files in the GUI and core folders were compiled with
`-fsyntax-only` against GTK 4.22.4 headers. 36 were clean. The rest gave about
10,200 errors, but **do not read that as 10,200 fixes**: most repeat in every
file because they come from a few shared headers, such as `src/gui/gtk.h`,
`src/common/gdk_event_utils.h`, `src/gui/draw.h` and
`src/gui/accelerators.h`. Some come from optional libraries that were not
installed. Fix the headers first, then measure again.

## 3. What helps

- Event handling is mostly converted. Only 21 references to the old
  `"*-event"` signals remain. `dt_gui_connect_*()` wraps GTK4-style
  controllers.
- Modules build their UI through `dt_bauhaus_*_from_params()` and
  `dt_gui_hbox()`/`dt_gui_vbox()`. **Keep these function names and replace
  what is behind them.** Most module code then compiles without changes. Only
  44 files in `src/iop` use GTK3-only calls directly.
- Plug-ins are listed one by one in `bazel/sources.bzl` and `BUILD.bazel`, so
  a panel or view can be left out of the build until it is ported.
- Cairo drawing still works. A `GtkDrawingArea` draw function gets a
  `cairo_t`, and `gtk_snapshot_append_cairo()` provides one elsewhere.

## 4. What hurts

- GTK3 and GTK4 cannot be loaded in one process, so there is one switch-over
  commit (M4).
- There are 145 `GTK_CHECK_VERSION(4, 0, 0)` checks, but no build ever
  compiled the GTK4 side. Treat that code as hints.
- 34 calls in 25 files create tree views, about 135 lines deal with drag and
  drop, and dialogs often block in a nested main loop.
- `dt_gui_process_events()` runs the main loop from inside other code. GTK4
  makes this more fragile. Remove it; do not port it.

## 5. Bazel does not build everything yet

This matters because CMake is going away. Bazel currently leaves out:

| Missing | Files | Needs |
|---|---|---|
| Map | `views/map.c`, `libs/location.c`, `map_locations.c`, `map_settings.c` | libshumate (new) |
| Tethering | `views/tethering.c`, `libs/camera.c`, `libs/live_view.c` | libgphoto2 |
| Print | `views/print.c`, `libs/print_settings.c`, `common/cups_print.c` | CUPS |
| MIDI | `libs/tools/midi.c` | PortMidi |
| Gamepad | `libs/tools/gamepad.c` | SDL2 today |
| Neural restore and AI | `libs/neural_restore.c`, `src/ai` | ONNX Runtime |
| G'MIC LUTs, OpenCV features, colord | guarded by `HAVE_GMIC`, `HAVE_OPENCV`, `HAVE_COLORD` | their libraries |
| All tests | `src/tests/unittests`, `third_party/integration` | cmocka, Python packages |
| `darktable-chart` | `src/chart` | |

The baseline `bazelisk build //:distribution` works on the owner's machine
(Ubuntu 26.04, GNOME on Wayland).

## 6. Simplification opportunities

The survey looked for code that can go **without losing features**. The rule
is: whatever we delete first does not have to be ported.

Line counts are measured. Savings are estimates, not promises. Items marked
"candidate" come from a text scan and need checking.

### 6.1 Do first: deletions

| # | What | Evidence | Milestone |
|---|---|---|---|
| S1 | CMake and packaging for it | about 8,500 lines of CMake | M0 |
| S2 | Lua | 15,500 lines in `src/lua`, 99 `USE_LUA` checks elsewhere, vendored Lua and LuaAutoC (about 1.4 MB) | M1 |
| S3 | Themes | 5,700 lines of CSS, plus the loader and theme preferences | M1 |
| S4 | Module group editor and quick access panel | most of `src/libs/modulegroups.c` (4,473 lines) | M1 |
| S5 | GTK3-only macOS GUI code | the 106 `GDK_WINDOWING_QUARTZ` mentions, `gui/presenter_quartz.m`. It is written for GTK3 and cannot be reused as it is; `gtk3-final` keeps it as a reference for M12. Keep non-GUI `__APPLE__` and `_WIN32` code | M1 |
| S6 | Unreferenced public functions, candidate | 95 functions, listed in M1.8, for example `dt_iop_clip_and_zoom_8`, `dt_masks_form_move`, `dtgtk_cairo_paint_bulb_mod` | M1 |
| S7 | Unused preference keys, candidate | 93 of 618 keys never appear in the source, not even by their last part, for example `ui_last/expander_history`. **Some are built at run time**, such as `plugins/lighttable/collect/item%d` and `clplatform_*`, so check each one | M1 |
| S8 | One of two near-identical image loaders | `imageio_gm.c` and `imageio_im.c`, about 200 lines each. Bazel builds neither. Keep one, or none if the other loaders cover the formats | M1 |

### 6.2 Do during the port: let GTK4 do the work

| # | What | Evidence | Milestone |
|---|---|---|---|
| S9 | Replace the presenter with GTK color management | about 4,800 lines in `gui/presenter*`, headers and the macOS backend included. The HDR core stays (design.md, section 5) and macOS gets a native image layer | M3, M6 |
| S10 | Replace bauhaus internals with stock widgets | 5,200 lines, mostly drawing and event code | M5 |
| S11 | Replace most of `src/dtgtk` | 20,000 lines: painted icons, three thumbnail layouts, buttons, range slider | M5 |
| S12 | Replace `gui/gtk.c` with a small app shell | 8,972 lines. Panels, resize handles, CSS, scroll handling and dialogs become stock GTK. About 1,500 lines exist only to float the mask panel | M4 |
| S13 | One list helper | 34 places create a tree view, each with its own store, columns and renderers | M5 |
| S14 | One curve editor widget | 16 modules use the shared `dt_draw_*` helpers but each has its own mouse, node and zoom code | M7 |
| S15 | Generated UI for simple modules | introspection already knows name, range, default and enum labels. A module that is only a list of controls should not need `gui_init` code | M7 |
| S16 | One mask panel, split into model and view | `blend_gui.c`: 795 functions in one file, with two list builders and three docking modes | M8 |
| S17 | One rule editor for collections and filters | `libs/collect.c` (4,749 lines), `libs/filtering.c` (2,435) and `libs/filters/` do related jobs with separate rule widgets | M9 |
| S18 | All `GTK_CHECK_VERSION` branches | 145 checks | M4 |

### 6.3 Do last: risky core cleanup

Splitting the core is M2 and M6. The items here are different: they rewrite code
that can change pixels or data. Do them one at a
time, with the integration tests before and after. Skip any item that does not
end up clearly simpler.

| # | What | Evidence | Risk |
|---|---|---|---|
| S19 | Shared code for blend color spaces | `blendif_lab.c`, `blendif_raw.c`, `blendif_rgb_hsl.c`, `blendif_rgb_jzczhz.c`: 4,436 lines with long identical blocks | pixels |
| S20 | Shared code for mask shapes | circle and ellipse, brush and path share long blocks | pixels |
| S21 | Move SQL into `src/common` | 22 files outside `common` prepare SQL. `dev-doc/Catalog_Access.md` already asks for this | data |
| S22 | Split `dt_init()`, done in M2 | 1,533 lines in one function, with 24 lines that mention `init_gui`. Each library gets its own start and stop | startup |
| S23 | Repeated blocks inside one file | `common/iop_order.c`, `iop/lens.cc`, `iop/colorin.c`, `iop/filmicrgb.c` | pixels |

The scan found about 8,600 duplicated lines in windows of 12 lines or more.

### 6.4 Leave alone

- **The 16 deprecated modules** (13,400 lines). Old edits need them to render.
  Only their UI may be simplified (A6).
- **`legacy_params()` and `_upgrade_library_schema_step()`**. Long and dull,
  but they are how old edits and databases open.
- **CPU and OpenCL versions of the same module.** Both are needed.
- **Hand-tuned pixel loops.** Do not make them prettier.
