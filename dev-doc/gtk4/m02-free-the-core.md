# M2. Free the core from GTK

**Goal:** the core builds without GTK headers, and HDR output is tested without a
screen. The GTK3 app keeps working the whole time.

**Read first:** `design.md`, sections 2 to 5; `src/common/darktable.h`;
`src/develop/develop.h`; `dev-doc/GUI_Threading.md`; `dev-doc/display_presentation.md`.

**Out of scope:** splitting the core into `catalog`, `imageio`, `pipeline` and
`edit`. That happens in M5 and M6. Do not start it here, even if it looks close.

## The four ways to cut a dependency

For each place where the core uses the UI, take the first that fits:

1. **Not needed.** Remove the include or the call.
2. **The caller asks.** A core function that opens a dialog and then does the work is
   two functions. The question moves to the UI, and the work stays.
3. **State moves down.** If the core reads a value that the UI owns, the core gets the
   variable, and the UI sets it.
4. **A hook.** Only if the core must tell or ask the UI in the middle of its work.
   Hooks are in one struct (M2.3). Before you add one, check whether a signal in
   `control/signal.h` already says the same.

Do not write wrappers that only forward a call to keep an old name alive.

## Tasks

- [ ] **M2.1 Unneeded GTK includes**
- [ ] **M2.2 Headers that only need type names**
- [ ] **M2.3 Hooks** [review]
- [ ] **M2.4 Questions at startup**
- [ ] **M2.5 Questions before file operations**
- [ ] **M2.6 The sidecar conflict window**
- [ ] **M2.7 State that the core reads from the UI**
- [ ] **M2.8 Acting on images**
- [ ] **M2.9 UI half of `control.c`**
- [ ] **M2.10 UI half of `imageop.c`**
- [ ] **M2.11 Widgets in `dt_develop_t`**
- [ ] **M2.12 Small leftovers**
- [ ] **M2.13 Split `dt_init()`** [review]
- [ ] **M2.14 A core target without GTK**
- [ ] **M2.15 The `color` library**
- [ ] **M2.16 Image sink and HDR tests** [review]

---

### M2.1 Unneeded GTK includes

`common/colorlabels.h`, `common/ratings.h`, `common/utility.h` and
`common/file_location.h` include `<gtk/gtk.h>` but use no GTK type. `control.h`
includes it twice.

**Steps**

1. Remove the include from these four, and one of the two in `control.h`. Use
   `<glib.h>` or `<gio/gio.h>` where needed.
2. Files that relied on it by accident now fail. Give each **UI** file its own
   `#include <gtk/gtk.h>`. If a **core** file fails, write it down for a later task and
   add the include there for now.

**Done when:** it builds, and the core files that needed the include are listed in the
log.

### M2.2 Headers that only need type names

**Steps**

1. Create `src/common/gtk_types.h`. It has only forward declarations, in the form
   `typedef struct _GtkWidget GtkWidget;`, for `GtkWidget`, `GtkBox`, `GtkTreeView`,
   `GtkFileChooser` and `GdkPixbuf`. GTK declares the same names in the same way, so
   both can be included together.
2. Change these headers:

   | Header | Uses | Do |
   |---|---|---|
   | `common/history.h` | `GtkTreeView` once | find the function; it is UI, move its declaration |
   | `common/camera_control.h` | `GdkPixbuf` once | forward declaration |
   | `control/conf.h` | `GtkFileChooser` twice | move `dt_conf_*_file_chooser()` to `gui/gtk.[ch]` |
   | `imageio/imageio_module.h` | `GtkWidget` twice | forward declaration |
   | `common/act_on.h` | `dt_act_on_set_class()` | move the function to `gui/gtk.c` |
   | `develop/imageop.h`, `develop/develop.h`, `develop/blend.h` | many pointers | forward declaration for now |

3. Types used by value cannot be declared this way:

   | Where | Type | Do |
   |---|---|---|
   | `common/darktable.h`: `dt_modifier_is()` and its relatives | `GdkModifierType` | move to a new `gui/modifiers.h`, included by those who use it |
   | `common/darktable.h` lines 453 to 456 | splash screen widgets | move the struct into `gui/splash.c` |
   | `develop/develop.h`, two functions | `GdkModifierType` | the parameter becomes `guint` |
   | `develop/blend.h` line 312 | `GdkRGBA color` | `float color[4]`, or move it with its struct |
   | `develop/imageop.h` | `GdkEventCrossing` | move the function to the UI (M2.10) |
   | `control/control.h` | `GdkEventConfigure` | move the function to the UI (M2.9) |

4. `common/gdk_event_utils.h` is UI code. Move it to `gui/`.

**Done when:** no header in `common`, `control`, `develop` and `imageio` includes
GTK. `core-includes-gtk` went down to the `.c` files.

### M2.3 Hooks [review]

**Steps**

1. Create `src/common/ui_hooks.h` and `ui_hooks.c`:

   ```c
   // what the core asks of a user interface. without one, every hook has a
   // default that does nothing or takes the careful answer
   typedef enum dt_delete_answer_t
   {
     DT_DELETE_ANSWER_SKIP = 0,
     DT_DELETE_ANSWER_STOP,
     DT_DELETE_ANSWER_REMOVE,       // from the library only
     DT_DELETE_ANSWER_DELETE,       // from disk, without the trash
   } dt_delete_answer_t;

   typedef struct dt_ui_hooks_t
   {
     // main thread only: show or hide the busy cursor. calls nest
     void (*busy)(const gboolean busy);
     // main thread only: what startup is doing now, already translated
     void (*startup_progress)(const char *text);
     // any thread: long work has ended
     void (*work_done)(void);
     // any thread: folders that became empty. the hook owns the list of paths
     void (*empty_folders)(GList *paths);
     // any thread: images whose sidecar and database differ. the hook owns the list
     void (*sidecar_conflicts)(GList *conflicts);
     // worker threads only, may block: a file could not be deleted
     dt_delete_answer_t (*delete_failed)(const char *filename,
                                         const char *error,
                                         const gboolean trash,
                                         gboolean *apply_to_all);
   } dt_ui_hooks_t;

   /** install the hooks of a user interface, before any thread starts. hooks
    * left NULL keep their default. the struct is copied */
   void dt_ui_hooks_install(const dt_ui_hooks_t *hooks);
   /** the hooks in use: every member can be called */
   const dt_ui_hooks_t *dt_ui_hooks(void);
   ```

2. Defaults: `busy`, `startup_progress` and `work_done` do nothing. `empty_folders`
   and `sidecar_conflicts` free the list. `delete_failed` returns
   `DT_DELETE_ANSWER_SKIP`.
3. Write a unit test: without an installation, every hook can be called, and a partly
   filled struct keeps the other defaults.
4. Install the GTK3 versions in `gui/gtk.c`. They call what exists today:
   `dt_gui_cursor_set_busy()`, `dt_splash_screen_set_progress()`,
   `dt_ui_notify_user()`.
5. Use them. Cursor: `common/undo.c`, `common/ratings.c`, `common/colorlabels.c`,
   `control/jobs/control_jobs.c`, `develop/masks/object.c`. Splash progress: 21 calls in
   `common/darktable.c`, and `control/crawler.c`. Notify: `camera_jobs.c`,
   `control_jobs.c`, `film_jobs.c`.

**Done when:** the test passes, and those files no longer include `gui/gtk.h` or
`gui/splash.h` for these calls.

### M2.4 Questions at startup

**Needs:** M2.3.

**Files:** `common/database.[ch]`, `common/darktable.c`, new `src/ui/app/startup.c`.

`dt_database_init()` opens up to 10 different dialogs while it works.

**Steps**

1. List all dialogs in `database.c`: `dt_database_show_error()` (about line 3883, 4
   dialogs), `_too_new_db_version()`, `_ask_for_upgrade()`, the read-only message, and
   the two "error opening database" dialogs, one for each of the two databases, with
   the buttons close, restore a snapshot, and delete.
2. Change `dt_database_init()` so that it never asks. It returns a result:

   ```c
   typedef enum dt_database_status_t
   {
     DT_DATABASE_OK = 0,
     DT_DATABASE_LOCKED,          // another process uses it
     DT_DATABASE_READ_ONLY,
     DT_DATABASE_TOO_NEW,         // written by a newer version
     DT_DATABASE_NEEDS_UPGRADE,   // nothing was changed yet
     DT_DATABASE_DAMAGED,
     DT_DATABASE_FAILED,
   } dt_database_status_t;
   ```

   together with the path of the file concerned and a message. Upgrading, restoring a
   snapshot and starting with an empty file become functions of their own.
3. `src/ui/app/startup.c` has the loop: open, look at the status, ask, call the chosen
   function, open again.
4. Without a UI, behave as today. **Find out what that is first**: read each place where
   `has_gui` is used. `darktable-cli` must not upgrade a database if it does not do so
   now.
5. The two dialogs in `darktable.c` move too: "unable to create directories" about
   line 2122, and "configuration information" about line 2639.

**Test** each status with files made for it, in a temporary folder: a text file as
database (damaged), `chmod 444` (read-only), a second instance (locked), a changed
`version` value in `db_info` (too new; needs upgrade). Add the first four to
`test_catalog_basics` or a new test.

**Done when:** `database.c` has no GTK call, and each dialog still appears in the app.

### M2.5 Questions before file operations

**Files:** `control/jobs/control_jobs.c`, `common/film.c`, new
`src/ui/app/image_actions.c`.

**Steps**

1. In `control_jobs.c`, these five functions ask and then start a job:
   `dt_control_remove_images()`, `dt_control_delete_images()`,
   `dt_control_delete_duplicate()`, `dt_control_move_images()`,
   `dt_control_copy_images()`. Move them to `image_actions.c` with their file choosers
   and preferences (`ask_before_*`), and rename them `dt_ui_*`. What remains in the core
   takes everything as parameters, for example
   `dt_control_move_images_to(GList *images, const char *folder)`.
2. Update the callers. All are UI code.
3. `_dt_delete_file_display_modal_dialog()` runs in a worker thread, shows a dialog on the
   main thread and waits. Its dialog moves to `image_actions.c` behind the hook
   `delete_failed`. It may keep waiting: it blocks a worker, not the UI.
4. `ask_and_delete()` in `film.c` becomes the hook `empty_folders`.
5. The export and history parts at the end of `control_jobs.c` use
   `dt_gui_hist_dialog_new()`. Move the dialog to the caller. `common/history.c` has the
   same in `dt_history_copy_parts()` about line 2285.

**Done when:** `control_jobs.c`, `film.c` and `history.c` include no UI header. Try by
hand: remove, delete, move, copy, and deleting a file in a folder without write
permission.

### M2.6 The sidecar conflict window

**Files:** `control/crawler.[ch]`, new `src/ui/app/sidecar_conflicts.c`.

**Steps**

1. Everything from `dt_control_crawler_response_callback()` (about line 1066) to
   `dt_control_crawler_show_image_list()` (about line 1596) is the window. Move it.
2. The actions in it (`sync_xmp_to_db()`, `sync_db_to_xmp()` and the two by date) mix list
   handling with work. Give the core one function for each action on **one** image. The
   window calls it for each row.
3. `_crawler_report()` and `_crawler_bg_finished()` use the hook `sidecar_conflicts`.
4. The end of `crawler.c`, from `_lighttable_silent()` on, makes thumbnails in the
   background and has nothing to do with sidecars. Move it to
   `control/jobs/thumbnail_jobs.c`. It asks for the current view; see M2.7.

**Done when:** `crawler.c` has no GTK call. Test: change an XMP file outside the app,
start it with `run_crawler_on_start`, and use each button.

### M2.7 State that the core reads from the UI

Move each value to the core. The UI sets it.

| Value | Read by | New place |
|---|---|---|
| current view (`dt_view_get_current()`) | `colorlabels.c`, `history.c`, `ratings.c`, `styles.c`, `camera_control.c`, `image.c`, `darktable.c`, `jobs.c`, `crawler.c`, `control_jobs.c`, `develop.c` | `darktable.control->current_view`, a `dt_view_type_flags_t`, set by the view manager. Move the enum to `control/control.h` |
| `gui->grouping`, `gui->expanded_group_id` | `act_on.c`, `collection.c`, `grouping.c`, `image.c`, `selection.c`, `darktable.c` | `darktable.collection` |
| copied history (`view_manager->copy_paste`) | `history.c`, `control_jobs.c` | a struct in `common/history.c`, with get and set |
| color picker (`lib->proxy.colorpicker`) | `pixelpipe_cache.c`, `pixelpipe_hb.c`, `imageop.c` | a struct `dt_color_picker_state_t` in `develop/`, one per `dt_develop_t`. `primary_sample`, `live_samples`, `picker_proxy`, `restrict_histogram` |
| histogram (`lib->proxy.histogram.process`) | `pixelpipe_hb.c` about line 3688 | a callback in the pipe's input |
| focus peaking (`gui->show_focus_peaking`) | `pixelpipe_hb.c` | a field in `dt_develop_t` |
| `gui->reset` | macros in `darktable.h` (`DT_ENTER_GUI_UPDATE()`) | a global in `control/`, same meaning. **Do not change the guard's behavior** |
| overlay colors (`gui->overlay_*`) | `masks.c` | stay UI; `masks.c` is not freed yet |
| color label colors (`bauhaus->colorlabels`) | `colorlabels.c`, `variables.c` | a constant table in `common/colorlabels.c`. Take the values from the CSS |
| `gui->ppd`, `dpi`, `dpi_factor` | `utility.c`, `develop.c`, `focus.h` | a parameter of the function |
| `if(darktable.gui)` meaning "is there a UI" | several | `darktable.control->has_ui`, or remove it with a hook |

**Steps:** one row per commit.

**Threads:** the picker and the histogram are read by pipe threads. Keep the locking that
is there today. If there is none, write that down; do not add any in this step.

**Done when:** `core-uses-darktable.gui` is 0 outside the files in `CORE_WITH_GTK`
(M2.14). After the picker row, run `pixels` with `0001`, `0103` and `0144`.

### M2.8 Acting on images

`common/act_on.c` decides which images an action applies to: selection, image under the
mouse, or the one in the darkroom. It asks the thumbnail table, the culling layout and the
view manager. It is UI logic, but 11 places in the core call `dt_act_on_get_images()`.

**Steps**

1. In those 11 places (`colorlabels.c`, `image.c`, `metadata.c`, `ratings.c`,
   `styles.c`, `tags.c`, `control_jobs.c`), the caller passes the list of images instead.
   Several functions already have a version that takes a list; use it.
2. Move `act_on.[ch]` to `src/gui/`.

**Done when:** no core file includes `act_on.h`. Rate, label and tag by keyboard with the
mouse over an unselected image, and with a selection.

### M2.9 UI half of `control.c`

**Steps**

1. Move to `gui/gtk.c` or a new `gui/canvas_events.c`: drawing (`dt_control_expose()`,
   `dt_control_draw_endmarker()`), `dt_control_configure()`, mouse and button functions,
   cursor functions, the shortcut overlay (`dt_control_accels_*`), view switching. Their
   lines are listed by `grep -n dt_view_manager src/control/control.c`.
2. `dt_control_log()` and `dt_toast_log()` stay. They store a message and raise a signal.
   Drawing the message is UI.
3. In `dt_control_t`, move `tabborder`, `width`, `height`, `button_*`, `mapping_widget`
   and `lock_cursor_shape` to `dt_gui_gtk_t`. Keep jobs, log, progress and the actions.
4. `dt_control_quit()` calls `dt_gui_process_events()` in a loop of up to 5 seconds while
   jobs finish. Replace it: the UI shows the message, then waits in a timeout until no job
   is left, then quits.

**Done when:** `control.c` includes no UI header, and quitting during an export shows the
message and ends cleanly.

### M2.10 UI half of `imageop.c`

`develop/imageop.c` has 4,877 lines. About half is the module row in the darkroom.

**Steps**

1. **Commit 1, move only.** Create `src/ui/darkroom/module_row.c` and move there:
   everything named `_gui_*`, `_header_*`, `_rename_*`, `_presets_*`, `_iop_plugin_*`,
   `_iop_tooltip_*`, `_on_drag_*`, `_iop_panel_name()`, and the `dt_iop_gui_*` functions.
   These stay in `imageop.c`: loading modules, parameters and defaults, `commit`,
   history, `dt_iop_commit_params()`, `_iop_validate_params()`, tiling, order, and the
   `modify_roi` functions.
2. Mixed functions are split: `dt_iop_gui_duplicate()`, `dt_iop_gui_delete()`,
   `_gui_moveup_callback()` and `_gui_off_callback()` change the edit and then the widgets.
   The first part becomes a core function without `gui` in its name.
3. The declarations move from `imageop.h` to `src/ui/darkroom/module_row.h`.
4. The widget pointers in `dt_iop_module_t` (12 fields, from `widget` to
   `multimenu_button`) stay in the struct until M6. They are only pointers.
5. Run `git diff -M --stat` and check that git sees a move, not new code.

**Done when:** `imageop.c` is under 2,800 lines and includes no UI header. By hand: rename,
duplicate, move, delete, reset, drag a module.

### M2.11 Widgets in `dt_develop_t`

| Field | Goes to |
|---|---|
| `overexposed.floating_window`, `.button`; the same in `rawoverexposed`, `color_assessment`, `late_scaling`, `profile` | a static struct in `views/darkroom.c`. The other fields (`enabled`, `mode`, `lower`...) stay |
| `second_wnd`, `second_wnd_button` | `views/darkroom.c`. `common/colorspaces.c` reads `second_wnd`; see M2.12 |
| `masks_panel_button` | `views/darkroom.c`, set through a function |
| `proxy.masks_flexi_host` | `libs/masks_flexi_host.c`, reached through a header of its own |
| `proxy.modulegroups` | `libs/modulegroups.h`; only UI code uses it now |
| `full.widget` and others in `dt_dev_viewport_t` | keep a `void *user_data`, set by the view |

**Done when:** `develop.h` names no GTK type, and no `TODO (#18559)` is left.

### M2.12 Small leftovers

| File | What | Do |
|---|---|---|
| `common/colorspaces.c` about lines 1399 and 2145 to 2450 | redraw after a profile change; reading the monitor profile from X11, colord or Windows | redraw: raise a signal. Reading: move to `gui/display_profile.c`, which calls `dt_colorspaces_set_window_output()` |
| `common/collection.c` about line 2904 | sets the "n images selected" label | raise a signal; the filter panel sets its own label |
| `common/film.c` line 178 | `dt_view_manager_reset()` | signal |
| `common/styles.c` | dialogs, shortcuts for styles | dialogs: caller. Shortcuts: signal `DT_SIGNAL_STYLE_CHANGED` in the UI |
| `common/presets.c` about line 334 | walks the list of side panels | pass the needed names in |
| `common/l10n.c` line 91 | `gtk_disable_setlocale()` | call it in the UI start, before `gtk_init()` |
| `common/ratings.c` line 173 | `dt_gui_process_events()` | remove; the message appears by itself |
| `common/utility.c` | a cairo surface helper with `ppd` | move to `gui/` |
| `common/undo.c` | cursor | hook |
| `control/progress.c` | Windows task bar through the main window | a function in `gui/`, called by signal |
| `common/profiling.h` | includes `gui/gtk.h` | remove the include |
| `develop/develop.c` | `dt_ui_*`, DPI, 3 calls | parameters, signals |
| `iop/iop_api.h`, `iop/Permutohedral.h` | core headers in the wrong folder | move to `develop/iop_api.h` and `common/`. `BUILD.bazel` names the first |

**Done when:** `core-includes-ui` counts only files in `CORE_WITH_GTK`, `UX_SOURCES`, and
the export modules in `imageio/format` and `imageio/storage`.

### M2.13 Split `dt_init()` [review]

`dt_init()` in `common/darktable.c` is 1,533 lines long and starts everything.

**Steps**

1. Write down the order of today's steps first, as a list in the log. The order is
   fragile. Known rules:

   | First | Then | Why |
   |---|---|---|
   | locale | `gtk_init()` | GTK would set the locale itself |
   | `gtk_init()` | opening the database | errors need a dialog |
   | signals, control | database upgrade of tags and styles | they raise signals |
   | grouping and folder status | collection | the first query uses them |
   | image cache | thumbnail cache | reads image sizes |
   | camera control | lighttable | the UI reacts to its signal |
   | `dt_dev_init()` | main window, then bauhaus, then modules, then views, then panels | views register shortcuts; modules need bauhaus |
   | all of these | loading shortcuts | they refer to registered actions |

2. Create three functions, each a list of short calls:

   ```c
   gboolean dt_core_start(const dt_start_options_t *options, dt_start_error_t *error);
   gboolean dt_ui_start(const dt_start_options_t *options);   // src/ui/app/startup.c
   void dt_core_stop(void);
   ```

   `dt_start_options_t` is the result of reading the command line, which becomes a function
   of its own.
3. Programs without a UI call only `dt_core_start()`. The app calls both. If the UI has to
   do something **between** two core steps, split `dt_core_start()` into two phases with a
   clear name, for example `dt_core_start_library()`. Do not add callbacks for it.
4. `dt_cleanup()` gets the same treatment, in the opposite order.
5. No function in this area may be longer than about 100 lines.

**Done when:** the app, `darktable-cli`, `darktable-mcp`, `darktable-generate-cache` and
`darktable-cltest` start and stop. Startup time is not worse than in M0.7. The smoke test
passes 5 times in a row.

### M2.14 A core target without GTK

**Steps**

1. `bazel/system.bzl` creates one target, `deps`, with all libraries. Create two:
   `core_deps` without `gtk+-3.0` and `gdk-wayland`, and `deps`, which adds them. cairo and
   gdk-pixbuf remain available in the core through `librsvg-2.0`.
2. Split `module_headers` in `BUILD.bazel` in the same way: `core_headers` with
   `core_deps`, and `module_headers` on top.
3. Create the list `CORE_WITH_GTK` in `bazel/sources.bzl` for core files that still need
   GTK. Build them in their own target, `core_with_gtk`. It should contain only:

   | Files | Until |
   |---|---|
   | `develop/masks/` `brush.c`, `circle.c`, `ellipse.c`, `gradient.c`, `group.c`, `masks.c`, `object.c`, `path.c`, `pixel_mask.c` | M8: they mix geometry with mouse handling |
   | `libs/lib.c`, `views/view.c` | M4: they are UI and only listed in `CORE_SOURCES` by accident. Move them to `UX_SOURCES` now |

   If another file ends up here, explain it in the log.
4. Everything else builds in `core`, with `core_headers` only.
5. Prove it: add `#include <gtk/gtk.h>` to `common/tags.c`. The build must fail. Undo it.

**Done when:** step 5 fails as it should, and all checks pass.

### M2.15 The `color` library

**Needs:** M2.14. See `design.md`, section 5.

This is the first library with a clear border. It shows how the later ones are done.

**Steps**

1. Create `src/common/memory.[ch]` with `dt_alloc_aligned()`, `dt_free_align()` and the
   inline variants from `darktable.h`. `darktable.h` includes it, so nothing else changes.
2. Create `src/color/`:

   | File | From |
   |---|---|
   | `encoding.h` | `dt_colorspaces_color_profile_type_t`, `dt_iop_color_intent_t`, `dt_color_encoding_t` and its comparisons, from `common/colorspaces.h` |
   | `display_output.h` | `dt_frame_format_t`, `dt_display_output_t`, `dt_display_output_diff()`, from the same file |
   | `hdr_transfer.h` | `common/hdr-transfer.h` |
   | `headroom.[ch]` | `gui/presenter_target.[ch]`. Rename `dt_presenter_target_*` to `dt_headroom_*` |
   | `frame.[ch]` | `develop/frame.[ch]`, only the storage part, see step 3 |

3. `frame.c` does two jobs:
   - It **stores** pixels: `new`, `ref`, `unref`, `id`, `made_for`, `geometry`,
     `format`, `encoding`, `pixels`. This part goes to `color`.
   - It **converts** them, with cairo surfaces and `dt_ioppr_*` profiles: `surface`,
     `float`, `device_surface`, `cleanup`. This part stays in
     `develop/frame_convert.[ch]`.

   The 8-bit frame is a cairo surface today. Store plain bytes instead, four per pixel in
   the same order (BGRX), and let `frame_convert.c` wrap them in a surface.
   `dt_dev_zoom_pos_t` in the geometry comes from `develop.h`; move that small type to
   `frame.h`.
4. The values of the enums must not change. They are stored in the database.
5. Add the Bazel target `color`. Its dependencies are GLib, lcms2 and
   `common/memory`, `common/atomic`, `common/dtpthread`, `common/math.h`. **Not** `core`.
6. Move the tests: `test_frame` (split in the same way), `test_presenter_target`,
   `test_display_output_diff`, `test-hdr-transfer`. The first three link only `:color` and
   cmocka.

**Done when:** those tests build without `:core`, and all pixels are unchanged.

### M2.16 Image sink and HDR tests [review]

**Needs:** M2.15.

**Steps**

1. Create `src/color/image_sink.h`:

   ```c
   // where finished frames go: a window, or memory in a test. all calls are
   // from the main thread
   typedef struct dt_image_sink_t dt_image_sink_t;

   typedef struct dt_frame_placement_t
   {
     double x, y;       // top left corner in the widget, in logical pixels
     double scale;      // logical pixels per frame pixel
   } dt_frame_placement_t;

   struct dt_image_sink_t
   {
     // what frames for this sink should be. valid until changed is called
     const dt_display_output_t *(*output)(dt_image_sink_t *self);
     // show frame there. the sink takes its own reference
     void (*show)(dt_image_sink_t *self,
                  dt_frame_t *frame,
                  const dt_frame_placement_t *placement);
     void (*clear)(dt_image_sink_t *self);
     void (*free)(dt_image_sink_t *self);

     // set by the owner: output() returns something new, render again
     void (*changed)(dt_image_sink_t *self, void *user_data);
     void *user_data;
   };
   ```

   It is the design for M4. The GTK3 presenter stays as it is and does **not** use it.
2. Create `src/tests/unittests/util/memory_sink.[ch]`: keeps the last frame, counts
   calls, and `memory_sink_set_headroom()` passes reports through `dt_headroom_*`.
3. Write `src/tests/unittests/color/test_hdr_output.c`. It starts the core on a library in
   memory, like the catalog tests, renders `mire1.cr2` through a screen pipe with an XMP
   that uses `sigmoid`, and gives the result to the sink:

   | Test | Check |
   |---|---|
   | headroom 1 | no value above 1.0. The pixels equal those of the current SDR path |
   | headroom 2 and 4 | some values above 1.0, none above the headroom plus 1% |
   | headroom 4, `agx` instead of `sigmoid` | the same |
   | float all the way | a gradient of 4,096 steps has more than 256 different values in the frame |
   | small headroom changes | 20 reports that differ by less than 1/8 EV cause no new render |
   | one large change | exactly one new render |
   | changed output during a render | the final frame has the serial of the new output |

   Overexpose the image in the XMP, or nothing is brighter than white. How pipes learn the
   headroom: search `output_headroom` in `develop/`.
4. Add an export with a PQ and an HLG profile to `src/tests/renders/`, if the suite does not
   have one. (`0189-agx-hlg-follow` covers HLG.)

If a test shows that the core clips or loses precision today, do not change the code to
make it pass. Report it.

**Done when:** the tests pass, with no display and with `DISPLAY` and `WAYLAND_DISPLAY`
unset.

## Exit

- `#include <gtk/gtk.h>` in a core file breaks the build.
- `CORE_WITH_GTK` contains only the mask files.
- HDR tests pass without a display.
- `quick`, `pixels --all` pass. The GTK3 app works as before.

`darktable-cli` still links GTK, because processing modules contain UI code. That ends in
M7.
