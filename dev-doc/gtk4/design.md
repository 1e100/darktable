# GTK4 refactor: design

What we are building. The steps are in the milestone files; start with
[`GTK4_REFACTOR.md`](../../GTK4_REFACTOR.md).

## 1. UI decisions

The owner confirmed these on 2026-12-22; A1 follows from the wish for macOS
support. Other sections refer to them by number.

| # | Topic | Decision |
|---|---|---|
| A1 | libadwaita | Not used. It would make the app look like GNOME on macOS, and little that we need depends on it. Plain GTK4 already follows the system dark, contrast and reduced-motion settings on Linux. All dialogs, messages and preference pages go through helpers in `src/ui/app`, so a GNOME-only layer stays possible later |
| A2 | Minimum version | GTK 4.22, the version in Ubuntu 26.04 |
| A3 | Light or dark | Follow the system. Only the area around the photo is a fixed neutral gray, because surround color affects how edits are judged |
| A4 | Zoomable lighttable | Replaced by a grid whose thumbnails resize with Ctrl+scroll or pinch. Culling and full preview stay |
| A5 | Mask panel | One place, a utility panel in the left sidebar, instead of today's three positions |
| A6 | The 16 deprecated modules | They always render. Their controls are generated from introspection where possible instead of porting each custom UI |
| A7 | `darktable-chart` | Kept, ported in M10. It is a separate GTK3 program that Bazel does not build today |

## 2. Target architecture

```text
+-----------------------------------------------------------+
| src/ui        GTK4 application                            |
|   app/        GtkApplication, window, actions, dialogs    |
|   platform/   the only place for OS-specific UI code      |
|   widgets/    the few custom widgets                      |
|   views/      lighttable, darkroom, map, ...              |
|   panels/     side panels (from src/libs)                 |
+-----------------------------------------------------------+
| src/iop       modules: processing + gui_init              |
+-----------------------------------------------------------+
| core          src/common, src/develop, src/control,       |
|               src/imageio. No GTK. See section 4.         |
+-----------------------------------------------------------+
```

Rules:

- **The core does not include GTK.** GLib, GObject and GIO are fine. The core
  tells the UI about events through the existing signal system
  (`src/control/signal.h`), and asks questions through a small interface of
  callbacks that the UI installs. With no UI installed, each callback has a
  safe default, which is what `darktable-cli` and `darktable-mcp` use.
- **Processing does not know about its UI.** Modules with a generated UI (S15)
  have no UI code at all. Other modules move their UI code to a second file,
  such as `exposure_ui.c`, when M6 or M7 converts them. Do not split them in a
  separate pass. Try this on the six pattern modules in M6 first, and check how
  the introspection parser finds a `params_t` that both files need.
- **Do not move files just to match the diagram.** New code goes in `src/ui`.
  Existing files move there when they are rewritten.
- **One owner for state.** Parameters live in the core and widgets show them.
  Use a `GObject` model with a `GListModel` for lists. Do not store
  application state in widgets.
- **No blocking.** Dialogs and long work are asynchronous. No nested main
  loops.

## 3. What is fixed and what may change

**Fixed**, because it is stored on users' disks or decides how photos look:

- rendered pixels
- database schema, XMP, styles, presets, `params_t` layouts, module versions
- the `shortcutsrc` format

**Stable until M7 is done**, because nearly every module uses it. Change these
later if that makes them simpler, not in the middle of the port:

- `dt_bauhaus_*_from_params()` and the setters
- `gui_init`, `gui_update`, `gui_changed`, `gui_reset`, `gui_cleanup`
- `gui_post_expose()` with a `cairo_t`, and the module mouse callbacks
- `dt_action_*` registration
- the GUI-update guard, see `dev-doc/GUI.md`

**Free to change**: every other internal interface.

## 4. Core libraries

The core is one block today:

| Measured | Value |
|---|---|
| Includes from core folders into UI folders | 155: `develop` 68, `imageio` 41, `common` 34, `control` 12 |
| Loops inside the core | `common` includes `develop` 80 times, `develop` includes `common` 159 times; the same with `control` |
| `darktable.develop` | 1,503 uses in 129 files |
| `darktable.gui` | 874 uses, 193 of them in the core |
| `develop.h`, `imageop.h`, `pixelpipe_hb.h` | including any one pulls in 44 project headers |
| `dt_develop_t` | 241 lines: image, history, pipes, masks, and GTK widgets that carry a `TODO (#18559)` to remove them |

Split it into small Bazel libraries. Each may only depend on those above it:

| Library | Contents |
|---|---|
| `base` | utilities, math, settings, threads, jobs, signals |
| `color` | profiles, encodings, HDR transfer functions, frames, display output |
| `catalog` | database, images, tags, metadata, collections, styles, presets |
| `imageio` | decoding, encoding, export formats |
| `pipeline` | pixelpipe, modules, blending, masks, OpenCL. Input: image, edit, output description. Output: a frame |
| `edit` | one editing session: history, undo, module instances, current selection |
| UI | everything in `src/ui` |

How to get there:

- The split happens **when the code is changed anyway**, not all at once:

  | Library | Milestone |
  |---|---|
  | GTK-free core, `color` | M2 |
  | `catalog`, `imageio` | M5, with the lighttable and export panels |
  | `edit`, `pipeline` | M6, with the darkroom |
  | mask shapes without GTK | M8 |
  | `base` | whatever is left once the others exist |

- Bazel enforces it. A library that is not in `deps` cannot be included.
- `imageio` must not start a pipe. Exporting an image does, so the export job in
  `imageio/imageio.c` moves up next to `edit`, and `imageio` keeps only file
  formats. The same goes for making thumbnails in the mipmap cache.
- Break loops by moving the shared type down, or by a callback. Do not add
  forwarding layers.
- Replace use of the global `darktable` with a parameter **in code you are
  changing anyway**: a pipe gets its edit, a panel gets its session. Do not
  convert all 1,503 uses in one sweep.
- Split `dt_develop_t` into `edit` data, viewports (zoom and position) and UI
  state. Two sessions must be able to exist at once; that serves the second
  window, snapshots, duplicates and tests.
- A library is good if a small test can use it without starting the whole
  application. Write that test when you create the library.
- Stop when it is simple. No plug-in frameworks, no interface with a single
  implementation unless a test uses the second one.

## 5. Display and HDR

The core produces frames and does not care how they reach the screen. Most of
this exists and is well separated already:

| Piece | Today | Goes to |
|---|---|---|
| Frame: float pixels, encoding, geometry | `develop/frame.[ch]` | `color` |
| Output description: encoding, headroom, format | `dt_display_output_t` in `common/colorspaces.h` | `color` |
| Transfer functions | `common/hdr-transfer.h` | `color` |
| When to accept a new headroom | `gui/presenter_target.[ch]`, pure code | `color` |
| Tone mapping to the output's headroom | sigmoid, agx, `output_headroom` in the pipe | `pipeline` |

`frame.h` uses cairo for 8-bit surfaces. Move that part to the UI.

The UI side is one small interface, called an **image sink** here:

- it says what it can show: encoding, headroom, frame format, and a notice when
  this changes
- it takes a frame with its position, and is cleared

| Sink | When | HDR |
|---|---|---|
| GTK texture | M4, all platforms | no; it reports a headroom of 1 |
| macOS native layer | prototype M4, finished M12 | yes |
| Test sink, keeps frames in memory | M2 | yes, pretends any headroom |
| Linux HDR | after this project | see below |

**Rules that keep HDR ready without an HDR screen:**

- Screen pipes stay float up to the sink. No 8-bit step in the core.
- Nothing clips at 1.0 except the sink, or an encoding that needs it.
- Only the sink reports headroom. No other code asks about the platform.
- Tests use the test sink with a headroom of 1, 2 and 4. They check that values
  above 1.0 arrive, that a headroom of 1 gives today's SDR result, and that a
  change of headroom renders again once, not on every small step. Keep
  `test_presenter_target`, `test_frame`, `test_display_output_diff` and
  `test-hdr-transfer`.
- HDR export keeps working and stays in the reference exports.

**Adding Linux HDR later** should be only: a way to learn the headroom from
Wayland, turning on HDR in the texture sink or adding a sink, and a check on a
real monitor. Write these steps into `dev-doc/display_presentation.md`. Delete
the GTK3 Wayland presenter instead of keeping code that nobody builds;
`gtk3-final` has it.

## 6. Target UI

What is where. Sizes, colors, wording and the look of each part are in [`ux.md`](ux.md).

### 6.1 Window

- `GtkApplication` with one `GtkApplicationWindow` and a `GtkHeaderBar`.
- Define the menus once as a `GMenu`. Linux shows it as the primary menu; macOS
  gets it as the menu bar through `gtk_application_set_menubar()`.
- Header bar, from left to right: left sidebar button and import; the view switcher
  in the middle (lighttable, darkroom, and a menu for map, tethering, slideshow and
  print); background jobs, right sidebar button and primary menu. The window title,
  which the system shows elsewhere, is the current image or collection.
- Body: left sidebar, content, right sidebar, in `GtkPaned` widgets. F9 or a
  header button toggles sidebars. Sizes are remembered.
- Messages: a label in a `GtkOverlay` for short notices. Questions and errors
  that need an answer use `GtkAlertDialog`.
- Preferences: one window with a `GtkStackSidebar` and a search entry. About
  uses `GtkAboutDialog`.
- No splash screen. Show the window early with a progress state.

### 6.2 Lighttable

- `GtkGridView` over a `GListModel` of image ids. Rows are created only for
  visible thumbnails.
- Search and filter bar on top: a `GtkSearchEntry` and filter chips. Rating,
  color label and sort are always visible.
- Rating stars, reject, color label and group markers are overlays on the
  thumbnail, shown on hover or selection.
- Thumbnail size changes with a slider, Ctrl+scroll or pinch.
- Standard selection: click, Ctrl+click, Shift+click, rubber band.

### 6.3 Darkroom

- Center: the image view, with a small floating zoom control and a filmstrip
  in a collapsible bottom pane.
- Left: navigation, history, snapshots, masks, image information.
- Right: histogram on top, then a search entry, then the module list.
- Module list: **one list with a filter**, not several containers. Tabs only
  change the filter: Active, Basics, Technical, Grading, Effects. Nothing is
  re-parented. Searching looks in all modules.
- Put the mapping from module to tab in one table. Start from each module's
  `default_group()`. Modules without a technical, grading or effects flag,
  such as `channelmixerrgb`, `colorequal` and `colorharmonizer`, need an
  explicit entry (Grading). Basics is a short curated list. M1.3 has the full
  table.
- Module row: disclosure arrow and name, one menu button with presets, reset,
  duplicate, move, rename and help, and a check box for on and off. This replaces
  the row of small header icons. See `ux.md`, section 6.

### 6.4 Controls

| Today | Target |
|---|---|
| bauhaus slider | label, `GtkScale` and editable value in one line, see `ux.md`, section 6 |
| slider with color stops | the same, with the gradient drawn under a transparent trough |
| soft and hard limits | the scale covers the soft range; typing a value can reach the hard range |
| fine drag | Shift while dragging, or arrow keys |
| bauhaus combobox | `GtkDropDown`, with search for long lists |
| bauhaus toggle | `GtkCheckButton`, or `GtkSwitch` in the preferences |
| quad button (color picker) | a normal `GtkToggleButton` next to the slider |
| collapsible section | `GtkExpander` |
| color button | `GtkColorDialogButton` |
| 161 cairo-painted icons | symbolic SVG icons, using the system icon if a fitting one exists |

**Scrolling:** the wheel over a control scrolls the panel. Ctrl+scroll changes
the control. This prevents accidental edits and replaces the current
preference. Holding a mapped shortcut key while scrolling keeps working.

### 6.5 CSS

One small stylesheet, bundled as a GResource. Start from `ux/style.css`. Target: under 150 lines. Use it
for the neutral image surround, thumbnail overlays and spacing. Use named
theme colors for everything else. No hardcoded text or widget colors.

## 7. GTK4 rules

- Compile the UI with `GDK_VERSION_MIN_REQUIRED=GDK_VERSION_4_22` and
  `-Werror=deprecated-declarations`. GTK4 itself deprecated many things that
  look like the obvious replacement.

| Do not use | Use |
|---|---|
| `GtkTreeView`, `GtkListStore`, `GtkTreeStore`, cell renderers | `GtkColumnView` or `GtkListView`, `GListStore`, `GtkTreeListModel`, item factories |
| `GtkComboBox`, `GtkComboBoxText` | `GtkDropDown` |
| `GtkDialog`, `GtkMessageDialog` | `GtkAlertDialog`, or a `GtkWindow` for real forms |
| `GtkFileChooserNative`, `GtkFileChooserDialog` | `GtkFileDialog` |
| `GtkColorButton`, `GtkFontButton` | `GtkColorDialogButton`, `GtkFontDialogButton` |
| `gtk_dialog_run()` and imitations | a callback |
| `GtkEventBox` | the widget itself, with a controller |
| `GtkLayout` | `GtkGridView`, or `GtkFixed` for real free placement |
| `gtk_widget_destroy()` | `gtk_window_destroy()`, or remove the child from its parent |
| `gtk_widget_show_all()`, `no_show_all` | nothing; widgets are visible by default |
| `gtk_style_context_*` | CSS classes, `gtk_widget_get_color()` |
| `gtk_drag_*`, `GtkTargetEntry` | `GtkDragSource`, `GtkDropTarget` |
| `GtkClipboard` | `GdkClipboard` |
| `GdkKeymap` | `gdk_display_map_keyval()`, `gdk_display_translate_key()` |
| `GdkScreen`, `GdkWindow` | `GdkDisplay`, `GdkMonitor`, `GdkSurface` |
| `"draw"` | `gtk_drawing_area_set_draw_func()` or the `snapshot` method |

Also:

- An application cannot place windows, move the pointer, or grab the seat.
  Find code that relies on this and redesign it.
- Applications cannot create `GdkEvent` objects. Code that fakes events must
  call the action directly.
- Panels and processing modules never call the dialog, message or preferences
  widgets directly. They use the helpers in `src/ui/app`.
- Write portable code outside `src/ui/platform`: no Wayland, X11 or macOS calls
  and no `#ifdef` for an operating system.
- Do not hardcode Ctrl in shortcuts or in scroll and click handling. Use one
  helper for the primary modifier, which is Command on macOS. The current code
  has this idea in `_mods_fix_primary()` in `gui/accelerators.c`.
- Unparent the children of custom widgets in `dispose`.
- Give every icon-only button a tooltip and an accessible label.

## 8. Dependencies

| Dependency | Change |
|---|---|
| GTK 3 | remove at M4 |
| GTK 4 (>= 4.22) | add, **from the system** |
| libadwaita | do not add (A1) |
| libshumate | add at M10, from the system (1.6 beta in Ubuntu 26.04) |
| osm-gps-map | never add; it is GTK3 |
| Lua, LuaAutoC | remove at M1 |
| libgphoto2, CUPS, PortMidi, ONNX Runtime | add to Bazel as optional, from the system |
| SDL | optional. The code uses the SDL2 game controller API. SDL3 is in the Bazel registry (3.4.22); switching is a small change |
| cmocka | test only. Not in the Bazel registry; use the system package or an `http_archive` |
| colord | used today for monitor profiles. Decide after spike 1 |
| wayland-client, `color-management-v1.xml` | remove at M4; Linux HDR may bring them back |

**Do not use the `gtk` module from the Bazel registry.** Version 4.22.4 exists,
but its dependencies list X11 libraries and no Wayland. A private GTK would
also miss the system's themes, input methods and portals, which defeats the
goal.

For small libraries without a UI, BzlMod modules are fine when they remove a
system requirement. `sqlite3`, `pugixml`, `lcms2`, `libtiff` and `openexr` are
in the registry. Do this only for a real benefit, and check that the versions
match in features: `sqlite3`, for example, is used here with ICU.

Packages for Ubuntu 26.04 beyond the README list: `libgtk-4-dev`,
`libshumate-dev`, `libgphoto2-dev`, `libcups2-dev`, `libportmidi-dev`,
`libsdl2-dev` or `libsdl3-dev`, `libcmocka-dev`. Ask before installing
anything.
