# M6. Darkroom core

**Goal:** a complete simple edit: open, crop, change exposure and color, use a curve, undo, compare,
go to the next image.

**Read first:** `ux.md`; `design.md`, sections 4, 6.3; `dev-doc/pixelpipe_architecture.md`;
`dev-doc/imageop_gui.md`; `dev-doc/GUI_Threading.md`; `dev-doc/Module_Lifecycle.md`.

**Patterns made here:** the six modules of M6.8. M7 copies them.

## Tasks

- [ ] **M6.1 Plan this milestone**
- [ ] **M6.2 `edit`: the session** [review]
- [ ] **M6.3 `pipeline`: input and output** [review]
- [ ] **M6.4 Image view with zoom and pan**
- [ ] **M6.5 Overlays and mouse for modules**
- [ ] **M6.6 Module list and row**
- [ ] **M6.7 UI code in its own file**
- [ ] **M6.8 Six pattern modules** [review]
- [ ] **M6.9 History and undo**
- [ ] **M6.10 Panels**
- [ ] **M6.11 Histogram and scopes**
- [ ] **M6.12 Color picker**
- [ ] **M6.13 Toolbar: warnings, soft proof, second window**
- [ ] **M6.14 Changing the image**

---

### M6.1 Plan this milestone

As in M5.1: correct this file, and list all actions of `views/darkroom.c` (5,823 lines) and of each
panel below from `src/old_ui`.

### M6.2 `edit`: the session [review]

`dt_develop_t` mixes three things. Split it:

| New struct | Contains | Belongs to |
|---|---|---|
| `dt_edit_t` | image id and storage, module instances (`iop`), history and its end, module order, forms (masks), locks for these | library `edit` |
| `dt_viewport_t` | zoom, position, size, pixel ratio, its pipe | the image view |
| UI state | open module, overlays, warnings on or off, picker | the darkroom view |

**Steps**

1. Add `dt_edit_t` as a **member** of `dt_develop_t` first, and move fields one group at a time:
   `dev->history` becomes `dev->edit.history`. This is mechanical and always builds.
2. Change functions that only need the edit to take `dt_edit_t *`. Begin with history:
   `dt_dev_add_history_item_ext()`, `dt_dev_pop_history_items_ext()`, `dt_dev_read_history_ext()`,
   `dt_dev_write_history_ext()`.
3. `darktable.develop` is used 1,503 times. Replace it only in files you change in this milestone.
4. Write a test: two sessions on two images at once, with different histories. Change both, write both, read
   both again.

**Never** change what is written to the database. Compare the `history` and `masks_history` tables, byte by
byte, before and after, for all test XMP files.

**Done when:** the test passes, and `darktable.develop` went down in the counts.

### M6.3 `pipeline`: input and output [review]

**Steps**

1. A pipe gets: `const dt_edit_t *`, the input buffer, the region and scale, a `dt_display_output_t`. It gives
   a `dt_frame_t`. Today it reads `pipe->store_all_raster_masks`, `dev->gui_attached`, `dev->late_scaling` and
   others from the side. List what `pixelpipe_hb.c` reads from `dev`, and turn each into input.
2. Results for the UI (histogram, picker, module statistics) go into a results struct with callbacks, from
   M2.7.
3. Keep the pipe cache keys as they are. If a hash misses an input, the screen shows old images. For
   each new input ask: is it in `dt_dev_pixelpipe_cache_hash()`?
4. Leave the pixel loops and OpenCL code alone.

**Done when:** `pixels --all` is unchanged, with OpenCL too if a device is there. The HDR tests of M2.16 pass
with the new input.

### M6.4 Image view with zoom and pan

**Steps**

1. Zoom arithmetic is in `dt_dev_zoom_move()` and `dt_dev_get_viewport_params()`. Move it to a file without
   GTK and test it.
2. Input:

   | Input | Result |
   |---|---|
   | scroll | zoom around the pointer. Keep the present steps |
   | pinch | zoom around the center of the pinch |
   | drag, or two-finger scroll on a touchpad | pan |
   | middle click | fit, 100%, 200% in turn |
   | double click | as today |

3. While the pipe works on the new position, show the old frame moved and scaled. Take
   `dt_frame_placement_t` from the frame's own geometry.
4. When the full image is not ready, show the preview frame below it.

**Done when:** zooming and panning never show an empty area, and one image pixel is one screen pixel at 100%
on a display with a scale of 1.25.

### M6.5 Overlays and mouse for modules

These modules draw on the image: `ashift`, `basicadj`, `channelmixerrgb`, `clipping`, `colorequal`, `crop`,
`graduatednd`, `liquify`, `retouch`, `rgblevels`, `toneequal`, `vignette`. Their functions stay as they
are: `gui_post_expose()`, `mouse_moved()`, `button_pressed()`, `button_released()`, `scrolled()`,
`mouse_leave()`, `canvas_overlay_active()`.

**File to create:** `src/ui/darkroom/canvas_input.c`, the only place that translates.

**Steps**

1. Read in the old `darkroom.c` in which order things get an event: color picker, mask, module, then the view
   itself. Keep that order. Write it as a comment.
2. Coordinates are relative to the image, from 0 to 1. Do the conversion once, here.
3. Drawing: one cairo node over the image. The transformation is set up here, as in the old `expose()`.
4. Button numbers, modifiers and pressure keep their meaning. Map Command to Ctrl on the Mac here.
5. Redraw only the overlay when a handle moves.

### M6.6 Module list and row

**Design:** 6.3. **Uses:** the table from M1.3, `src/ui/darkroom/module_row.c` from M2.10.

**Steps**

1. Rewrite `module_row.c` for GTK4. About 400 lines should do. One row: arrow, name with instance name,
   menu, check box. It is the panel row of M4.6 with a check box; see `ux.md`, section 6.
2. The menu has: presets, reset, new instance, duplicate, move up, move down, rename, delete, help, module
   settings (`set_preferences()`). It is a `GMenu` with an action group per row.
3. The list is a `GtkListBox` with a filter function. A module's controls are created when it is first opened,
   not at the start. **Check** what relies on `gui_data` of closed modules: search
   `module->gui_data` in the core, and `gui_update()` calls.
4. Drag a row to change the order. Rules are in `common/iop_order.c`: `dt_ioppr_check_can_move_before_iop()`.
5. Tabs and search change the filter only. "Open one module at a time" stays a setting.

### M6.7 UI code in its own file

**Steps**

1. Try it with `exposure`: `exposure.c` has processing, `exposure_ui.c` has the UI. Both need `dt_iop_exposure_params_t`,
   so it goes into `exposure_params.h`.
2. The introspection parser (`tools/introspection`) reads the source of the module. Find out how it treats an
   included file. If it cannot, let Bazel run it on the header, and include the result as today.
3. UI files are compiled into the app, not into the module's `.so`. A table connects them:

   ```c
   // what the darkroom needs of a module. NULL members are optional
   typedef struct dt_module_ui_t
   {
     const char *op;
     void (*gui_init)(dt_iop_module_t *self);
     void (*gui_update)(dt_iop_module_t *self);
     void (*gui_changed)(dt_iop_module_t *self, GtkWidget *widget, void *previous);
     // reset, cleanup, focus, post_expose, mouse functions, picker, mouse_actions
   } dt_module_ui_t;
   ```

   When the module is loaded for the app, the functions are copied into `dt_iop_module_so_t`. `imageop.c` does
   not change.

If this turns out to be hard, keep UI code in the module file behind a guard as in M4.7, and tell the owner.

### M6.8 Six pattern modules [review]

| Module | Shows how to do |
|---|---|
| `exposure` | sliders, color picker, a second mode, a special action (compensate from EXIF) |
| `temperature` | drop-downs with sections, color stops, values that depend on the camera |
| `crop` | overlay with handles, guides, keeping the aspect ratio |
| `rgbcurve` | a graph with nodes |
| `colorbalancergb` | tabs, many sliders, a mask preview |
| `lut3d` | a file dialog, a list of files |

**Steps**, for each:

1. List its controls and behavior from the old code and by trying `gtk3-final`.
2. Write `<module>_ui.c`. Use introspection helpers (`dt_bauhaus_slider_from_params()`) wherever possible.
3. Check with the module checklist, which is in `m07-modules.md`.
4. For the other modules: note what you would do differently. After the sixth, go back and make all six the
   same.

**Done when:** the owner has tried all six and compared them with `gtk3-final`.

### M6.9 History and undo

1. `history.c` panel (1,676 lines): list, click to go back, compress, delete, create a style.
2. Undo and redo through `common/undo.c`. One drag of a slider is one step.
3. **Test:** opening an image and leaving it adds nothing to the history and does not change the XMP
   file. This is the most common mistake: a widget reports a change while it is being filled.

### M6.10 Panels

| Panel | Lines | Notes |
|---|---|---|
| `navigation.c` | 712 | image widget with a frame that can be dragged |
| `snapshots.c` | 1,744 | needs a second session or a stored frame; split line on the image |
| `duplicate.c` | 478 | list with thumbnails; compare on press |
| `metadata_view.c` | done | from M5 |

### M6.11 Histogram and scopes

`histogram.c` (1,032 lines) with its modes: histogram, waveform, parade, vectorscope. The calculation is
separate from the drawing. Move it to the core, with a test. Draw the result as a texture, axes with cairo.
Dragging in the histogram changes exposure: keep it.

### M6.12 Color picker

`colorpicker.c` (922 lines) and `gui/color_picker_proxy.c` (651 lines). State is in the core since M2.7.
Point and area; live samples; "restrict histogram to selection". Module pickers use the button next to the
slider (M5.4).

### M6.13 Toolbar: warnings, soft proof, second window

1. Directly in the bar: before/after, clipping warning, second window, zoom. In a "View" menu with options: overexposed, raw overexposed, soft proof, gamut check, ISO 12646
   surround, focus peaking, high quality.
2. Options are in popovers, opened by right click or a small arrow. Do not use floating windows.
3. Second window: a second `dt_viewport_t` on the same edit, with a sink of its own. It may be on a screen
   with another profile.

### M6.14 Changing the image

`dt_dev_change_image()` in the old `darkroom.c` keeps module instances where possible, because creating widgets
was slow. With M6.6 step 3, widgets are created on demand. Try the simple way first: a new session for each
image. Measure. If switching takes more than 200 ms longer than in M0.7, reuse rows of the same module.

Test by switching 200 times through the images of the suite, with ASAN. No leak, no crash.

## Exit

- Do the simple edit from the goal on Linux and the Mac. Export it, and compare with an export of the same
  XMP file in `gtk3-final`: equal pixels.
- "Slider to new preview" is not slower than in M0.7.
- Opening and leaving changes nothing on disk.
