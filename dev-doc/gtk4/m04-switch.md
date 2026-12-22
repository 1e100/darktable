# M4. Switch to GTK4

**Goal:** a GTK4 window opens a library and shows a photo, on Linux and macOS.

**Read first:** `design.md` and `ux.md`, all of both. This milestone creates the files that everything later
copies.

This is the only time the app loses features. Everything except the window and one image is
switched off, and comes back in M5 to M11. The core, `darktable-cli` and all pixel tests work
the whole time.

**Principle:** write the new shell from an empty folder. Never "port" `gui/gtk.c`,
`views/view.c`, `libs/lib.c` or `bauhaus.c`. Read them to learn what the app has to do.

## Tasks

- [ ] **M4.1 Plan this milestone**
- [ ] **M4.2 An empty GTK4 app next to the old one**
- [ ] **M4.3 Window, header bar, sidebars, actions**
- [ ] **M4.4 Messages, questions, file dialogs**
- [ ] **M4.5 Texture sink and image widget** [review]
- [ ] **M4.6 Views and panels without the old managers** [review]
- [ ] **M4.7 Modules without their UI**
- [ ] **M4.8 The switch** [review]
- [ ] **M4.9 First build on the Mac**
- [ ] **M4.10 Native image layer on the Mac: prototype** [review]

---

### M4.1 Plan this milestone

**Steps**

1. Reread this file against the code as it is now, and the answers in M3. Correct names.
2. Make the checklist "What is switched off" at the end of this file complete: every panel, view,
   dialog and preference page.
3. Show the owner the changes.

### M4.2 An empty GTK4 app next to the old one

Before the switch, the new shell grows as a second program. So `main` never breaks for long.

**Steps**

1. In `bazel/system.bzl`, add a third target `gtk4_deps`: `core_deps` plus `gtk4 >= 4.22`.
2. Add a `cc_binary` named `darktable4` with sources from `src/ui` only. It links `:core`,
   never `:ux` and never `core_with_gtk`. GTK3 and GTK4 cannot be in one process.
3. Compile `src/ui` with
   `-DGDK_VERSION_MIN_REQUIRED=GDK_VERSION_4_22 -Werror=deprecated-declarations`.
4. `src/ui/app/main.c`: reads options, calls `dt_core_start()`, runs a `GtkApplication` with
   an id that differs from the old app, then `dt_core_stop()`.
5. Files in `src/ui` written for GTK3 in M2 (`app/startup.c`, `app/image_actions.c`,
   `app/sidecar_conflicts.c`, `darkroom/module_row.c`) stay in the old program for now. Put them in
   a list `UI_GTK3` in `bazel/sources.bzl`.
6. `core` needs mask code from `core_with_gtk`. Find what is missing when linking. Provide the
   missing functions in one file, `src/ui/masks_missing.c`, that returns "no mask" and logs an
   error. Write into it: "deleted in M4.8".

**Done when:** `bazelisk run //:darktable4` opens an empty window with a title, on Wayland and
X11, and `ldd` shows no GTK3.

### M4.3 Window, header bar, sidebars, actions

**Needs:** M4.2. **Design:** 6.1. **Looks like:** `ux/lighttable.jpg`; `main_window()` in `ux/sample.py`.

**Files to create**

| File | Contents |
|---|---|
| `src/ui/app/app.[ch]` | the `GtkApplication`: startup, open files, quit |
| `src/ui/app/window.[ch]` | window, header bar, two sidebars in `GtkPaned`, the content `GtkStack` |
| `src/ui/app/actions.c` | app and window actions with their default keys, in one table |
| `src/ui/app/menu.ui` | the menu model, used as primary menu and as macOS menu bar |
| `src/ui/app/style.css`, `src/ui/app/ui.gresource.xml` | stylesheet, copied from `dev-doc/gtk4/ux/style.css`, and resources |
| `src/ui/app/text.[ch]` | `dt_ui_title_case()`, see `ux.md`, section 4 |

**Steps**

1. Actions: `app.quit`, `app.preferences`, `app.about`, `app.shortcuts`, `win.view::<name>`,
   `win.left-sidebar`, `win.right-sidebar`, `win.fullscreen`, `win.import`. The ones without a
   target yet are disabled, not hidden.
2. One function `dt_ui_primary_modifier()` returns Ctrl, or Command on the Mac. Default keys use
   `<Primary>`, never `<Control>`.
3. Keep window size, maximized state and sidebar widths in the existing preference keys. Find them
   by searching `ui_last/` in `gui/gtk.c`. Do not save the position: GTK4 cannot.
4. Follow the system for light and dark. The area around the photo has one fixed gray from CSS.
5. Closing the window while jobs run: ask, then wait without blocking. M2.9 has the core part.

**Done when:** all actions work by menu and by key, sizes survive a restart, and changing the system
between light and dark changes the window at once.

### M4.4 Messages, questions, file dialogs

**Needs:** M4.3. **Every later dialog uses this file.** Keep it small.

**File:** `src/ui/app/dialogs.[ch]`

```c
typedef void (*dt_ui_answer_cb)(const int answer, gpointer user_data);
typedef void (*dt_ui_files_cb)(GListModel *files, gpointer user_data);

/** ask a question. buttons end with NULL. Escape answers cancel. the
 * callback runs once, later, on the main thread */
void dt_ui_ask(GtkWidget *parent, const char *title, const char *detail,
               const char *const *buttons, const int cancel, const int preferred,
               dt_ui_answer_cb callback, gpointer user_data);

/** open files, or one folder. the callback gets NULL if the user canceled */
void dt_ui_open_files(GtkWidget *parent, const char *title, GListModel *filters,
                      const gboolean multiple, const char *remember,
                      dt_ui_files_cb callback, gpointer user_data);
void dt_ui_open_folder(GtkWidget *parent, const char *title, const char *remember,
                       dt_ui_files_cb callback, gpointer user_data);
void dt_ui_save_file(GtkWidget *parent, const char *title, const char *name,
                     const char *remember, dt_ui_files_cb callback, gpointer user_data);
```

`remember` is the preference key for the last folder.

**Rules for callbacks.** Old code asks, waits and goes on. In the new code, time passes between the
question and the answer.

- Pass ids (image id, tag id), not pointers to things that can disappear.
- In the callback, check that the thing still exists.
- `user_data` is allocated by the caller and freed at the end of the callback, also after cancel.
- Do not read the selection in the callback. Read it before asking.

**Steps**

1. Write the functions above with `GtkAlertDialog` and `GtkFileDialog`.
2. Short messages: `dt_control_log()` and `dt_toast_log()` exist and raise signals. Show them in one
   label over the content, for as long as today.
3. A form is a `GtkWindow` with `transient-for` and `modal`, and buttons at the bottom right. Write one
   as an example: the about window is `GtkAboutDialog`, so use the "new version of the database"
   question.
4. Port `startup.c`, `image_actions.c` and `sidecar_conflicts.c` as far as the first two; leave the
   third for M5, since it needs a list.
5. Install the hooks from M2.3. `delete_failed` is called in a worker: it sends the question to the main
   thread, then waits for the callback on a `GCond`.

**Done when:** all startup cases of M2.4 work in `darktable4`, and cancelling each dialog with Escape
frees everything (run with `-fsanitize=address` once).

### M4.5 Texture sink and image widget [review]

**Needs:** M3.1, M4.3. **Design:** 5.

**Files to create**

| File | Contents |
|---|---|
| `src/ui/widgets/texture_sink.[ch]` | implements `dt_image_sink_t`: frame to `GdkTexture` |
| `src/ui/widgets/image_view.[ch]` | the widget: draws the texture, then overlays |

**Steps**

1. The sink reports the output that M3.1 decided on, with a headroom of 1.
2. Build the texture with `GdkMemoryTextureBuilder` and the pixels **without a copy**: wrap them in a
   `GBytes` whose free function calls `dt_frame_unref()`. The frame is not changed after it was handed
   over, so this is safe.
3. The widget draws in `snapshot`: background, texture with `gtk_snapshot_append_scaled_texture()`, then
   one cairo node for overlays. Two separate `gtk_widget_queue_draw()` reasons are not needed: GTK
   caches the texture upload by object, so draw again with the **same** `GdkTexture` if only the overlay
   changed.
4. Sizes: the widget works in logical pixels and the frame in device pixels. Use
   `gdk_surface_get_scale()`, which can be a fraction, and not the integer scale factor. At 100% zoom,
   one image pixel is one device pixel, without filtering.
5. The widget owns no zoom state. It gets a `dt_frame_placement_t`.

**Test:** a unit test for the sink with a small frame: download the texture and compare. Check by hand at
scale 1, 1.25 and 2 with a one-pixel checkerboard image.

**Done when:** the test passes, and moving an overlay does not upload the texture. Check that with
a counter in the function that creates textures.

### M4.6 Views and panels without the old managers [review]

`views/view.c` and `libs/lib.c` load plug-ins from `.so` files, keep containers, and pass on events. In
the new UI, views and panels are compiled in.

**Files to create:** `src/ui/views/view.h`, `src/ui/panels/panel.h`, `src/ui/panels/list.c`.

```c
// a main view. create once, when first shown
typedef struct dt_ui_view_t
{
  const char *id;                 // the same name as today, used in presets and shortcuts
  const char *(*title)(void);
  dt_view_type_flags_t type;
  GtkWidget *(*create)(void);
  gboolean (*enter)(GtkWidget *view);   // FALSE: cannot be entered now
  void (*leave)(GtkWidget *view);
} dt_ui_view_t;

// a panel in a sidebar
typedef struct dt_ui_panel_t
{
  const char *id;
  const char *(*title)(void);
  dt_view_type_flags_t views;
  dt_ui_side_t side;
  int position;
  GtkWidget *(*create)(void);
  // presets: NULL if the panel has none
  void *(*get_params)(GtkWidget *panel, int *size);
  gboolean (*set_params)(GtkWidget *panel, const void *params, const int size);
} dt_ui_panel_t;
```

**Steps**

1. One static table each for views and panels. Add an entry when a panel is ported.
2. A panel is shown as in `ux.md`, section 6, with title and one menu. The darkroom module row uses the same widget
   later. Open or
   closed is remembered under the existing keys.
3. A panel is a `GtkWidget` subclass or a box with its data attached. It connects to signals when it is
   mapped, and disconnects in `dispose`.
4. Presets of old panels are in the database as raw bytes with a version. Keep `get_params()` compatible.
   `legacy_params()` stays for each panel that has it.
5. Proxies such as `darktable.lib->proxy.*` are not rebuilt. A panel that others need offers a function in
   its own header, or the state moves to the core.

**Done when:** one trivial panel (`src/libs/session.c`, 126 lines) is ported as the example, with
its table entry.

### M4.7 Modules without their UI

All 97 modules must be in the build, or photos render wrong. Their UI cannot compile yet.

**Steps**

1. Mark all UI code in each `src/iop/*.c` and `*.cc` with one pair of lines:

   ```c
   #ifdef DT_IOP_GTK3_UI
   ...
   #endif
   ```

   Usually this is everything from the first `gui_*` function to the end of the file, plus the
   `_gui_data_t` struct, plus includes of `gui/`, `dtgtk/`, `bauhaus/`. Some processing code reads
   `self->gui_data` to give something to the UI, such as statistics for a graph. **Look at each use.**
   Put only the lines that need it inside the guard.
2. The define is on for the old program, off for the new one. Compile modules for the new one with
   `core_deps`, so that a missed place is a compile error.
3. Presets (`init_presets()`) are not UI. They stay.
4. `imageop.c` logs a message if a visible module has no `gui_init()`. Make that a debug message.

This is mechanical but long: do 10 modules per commit, starting with the small ones. It is worth it: at the
end `darktable-cli` can link against modules without GTK.

**Done when:** `pixels --all` passes with **both** variants of the modules. Compare the old and the new
variant directly: no pixel may differ. If one does, processing depends on UI code; find it.

### M4.8 The switch [review]

**Needs:** all tasks above, and the owner's go-ahead.

**Steps**

1. In the new program, add the smallest useful lighttable: a `GtkGridView` with file names of the
   collection. Double click opens the image.
2. Add the smallest darkroom: load the image into a `dt_develop_t`, run the full pipe, show the frame
   in the image widget.
3. Rename `darktable4` to `darktable`, with the normal application id.
4. Delete: `UX_SOURCES` with all files that only it uses, except those on the list in step 5; the
   presenter; `src/external/wayland-protocols`; `gtk+-3.0`, `gdk-wayland-3.0` and `wayland-client` in
   `system.bzl`; `masks_missing.c` if nothing needs it.
5. Files that a later milestone reads while rewriting are **moved**, not deleted, to `src/old_ui`, which
   Bazel does not build: `libs/`, `views/`, `gui/accelerators.c`, `gui/preferences*.c`,
   `gui/presets.c`, `gui/styles_dialog.c`, `gui/guides.c`, `gui/workspace.c`,
   `bauhaus/`, `dtgtk/`, `develop/blend_gui.c`, `develop/masks_gui_*`, and the shapes in
   `develop/masks`. Each milestone deletes what it replaced. M13 checks that the folder is gone.
6. The core still needs mask shapes to **render** masks. The geometry in `brush.c`, `path.c` and the
   others must stay in the build. Use the same guard as in M4.7 for their mouse and drawing functions.
7. Remove all `GTK_CHECK_VERSION` branches that are left in built files.
8. Set `core-includes-gtk`, `gtk-version-checks`, `core-uses-darktable.gui` and `process-events` to 0
   in `check_refactor.json`. In the script, leave out `src/old_ui` from all counts.
9. Update `SMOKE` for the new app, and remove the check for GTK3 messages.

**Done when:** `ldd bazel-bin/darktable-install/bin/darktable | grep -i gtk` shows only GTK4.
`git grep 'gtk+-3'` finds nothing. The smoke test opens the app and shows a photo. All pixels are the same.

### M4.9 First build on the Mac

**Needs:** M4.8. Read section 5 in `testing.md`. Ask the owner before you install packages or copy code
to the Mac.

What is Linux-only today:

| Where | What | On the Mac |
|---|---|---|
| `BUILD.bazel` about lines 10, 227, 241, 402; `bazel/darktable.bzl` about lines 33, 43 | `-fopenmp` | `-Xpreprocessor -fopenmp`, and link `libomp` from Homebrew |
| `BUILD.bazel` about line 403 | `-Wl,--export-dynamic` | `-Wl,-export_dynamic` |
| `BUILD.bazel` about line 117, `darktable.bzl` line 28 | `.so` | modules may keep `.so`; check `g_module_open()` and `SHARED_MODULE_SUFFIX` |
| `bazel/system.bzl` about line 90 | `-Wl,-Bdynamic` | remove |
| `bazel/system.bzl` about line 88 | `/usr` header folders | Homebrew folders from pkg-config |
| modules with undefined symbols from the program | allowed on Linux | `-undefined dynamic_lookup` |

**Steps**

1. Use `select()` with `@platforms//os:macos`, or decide in `system.bzl`, which knows the system. Prefer
   the second for flags of libraries.
2. Order: `darktable-cli`, then `pixels`, then the app.
3. Compare the Mac's images with the suite's images, within its limits. Exact comparison with Linux is
   not possible. Record a separate reference on the Mac.

**Done when:** `darktable-cli` passes the short pixel list on the Mac, apart from known failures, and
the app shows a photo there. Then do M12.3: until it is done, all colors on the Mac are too saturated.

### M4.10 Native image layer on the Mac: prototype [review]

**Needs:** M4.9. See M3.4. Only a prototype: it answers whether the plan works.

**Steps**

1. In `src/ui/platform/macos/`, write a sink that shows frames in a `CAMetalLayer`: format
   `RGBA16Float`, `wantsExtendedDynamicRangeContent`, color space extended linear Display P3 or BT.2020.
   `gdk_macos_surface_get_native_window()` gives the `NSWindow`.
2. The hard part is **stacking**. A layer above GTK's content hides handles, outlines and popovers. Try in
   this order:
   1. The image layer below GTK's view, with the GTK window transparent where the image is.
   2. The image layer on top, and a second native layer above it for overlays, drawn with cairo. The
      GTK3 version does this: `gui/presenter_layers.c` in `gtk3-final`.
3. Test with a crop frame that can be dragged, an open popover over the image, sidebar resizing,
   window resizing, full screen, and moving the window to another screen.
4. Headroom comes from `NSScreen.maximumExtendedDynamicRangeColorComponentValue`. Send it through
   `dt_headroom_*`.

**Done when:** the owner confirms on the Mac's screen: HDR is visible, and handles and popovers are
visible over the photo. Or you report which part does not work, with a recommendation.

## What is switched off

Complete this in M4.1. Tick each when it is back.

| Back in | What |
|---|---|
| M5 | import, collections, recent collections, filters, thumbnails, filmstrip, culling, preview, select, actions, history copy, styles, metadata, image information, tags, export, rating and label bars, background jobs, sidecar window |
| M6 | darkroom panels: history, snapshots, duplicates, navigation, histogram, color picker, module list, second window, soft proof and warnings |
| M7 | module UIs, guides, module order, presets dialog |
| M8 | mask panel, drawn mask editing, blending |
| M9 | preferences, shortcuts, MIDI, gamepad, collection rules, AI settings, neural restore, geotagging panel |
| M10 | slideshow, tethering, live view, print, map with its panels, chart |

## Exit

- The app shows a photo on Wayland, X11 and macOS.
- No GTK3 in the binary or in Bazel.
- `counts`, `build`, `unit`, `pixels --all` and `smoke` pass.
