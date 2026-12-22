# M8. Masks

**Goal:** every kind of mask can be made, changed, combined, copied and undone.

**Read first:** `ux.md`; `dev-doc/masks_data_model.md`, `dev-doc/flexi_masks/modifiers.md`. Skim
`src/old_ui/develop/blend_gui.c`.

**This is the hardest milestone.** `blend_gui.c` has 20,399 lines and 795 functions. It is **not** ported.
Its behavior is written down first, then built again. The stored format does not change.

**Kinds of masks:** drawn shapes (brush, circle, ellipse, path, gradient), AI objects, parametric, raster, all in a
tree of groups with operators.

## Tasks

- [ ] **M8.1 Write down what it does** [review]
- [ ] **M8.2 Plan the rest**
- [ ] **M8.3 The mask model** [review]
- [ ] **M8.4 Shapes: geometry without UI**
- [ ] **M8.5 Shapes: editing on the image**
- [ ] **M8.6 Blend settings**
- [ ] **M8.7 The mask list** [review]
- [ ] **M8.8 The element editor**
- [ ] **M8.9 AI objects**
- [ ] **M8.10 Presets, copy, link**
- [ ] **M8.11 `retouch` and `spots`**

---

### M8.1 Write down what it does [review]

No code. Create `dev-doc/flexi_masks/behavior.md` with every action a user can do. Sources:

1. The panel in `gtk3-final`: each button, menu entry, click with modifiers, drag.
2. `modifiers.md`, which has the click rules.
3. The tests in `src/tests/unittests/masks`: each case name is a behavior.
4. Action names registered for shortcuts in `blend_gui.c` and `masks_gui_*.c`.
5. Every `gtk_menu`/`GMenu` text and tooltip in these files.

For each: what the user does, what happens, which core function does it, which test covers it. Mark what looks
redundant, and ask the owner whether it may go. Every row must have a decision before M8.3.

### M8.2 Plan the rest

Correct this file with the result of M8.1, split tasks, and show the owner.

### M8.3 The mask model [review]

**File:** `src/develop/masks/mask_model.[ch]`, no GTK.

**Steps**

1. `DtMaskNode`, a `GObject`: id, name, kind, operator, opacity, inverted, refinement, enabled, selected, and
   a `GListModel` of children for groups.
2. `DtMaskModel`: the tree for one module instance. Built from `dt_develop_blend_params_t` and the forms.
3. Changes are **functions**, one for each action in M8.1: `add`, `remove`, `move`, `group`, `ungroup`,
   `set_operator`, `set_opacity`, `rename`, `invert`, `duplicate`... Each changes the forms, adds one history item,
   and updates the objects.
4. When something outside changes the forms (undo, another image), compare the new tree with the old one, and
   change only what differs. So the list keeps its open rows and its selection.
5. Port the tests that check behavior: `test_flexi_model`, `_groups`, `_compose`, `_controls`, `_dnd`,
   `_persistence`, `_presets`, `_preset_masks`, `_reset`, `_raster_prune`, `_raster_hover`, `_cache`,
   `_migrate`. They now call the model instead of widgets. Leave out `_styling`, and parts of `_panel` and
   `_ui_coverage` that are about GTK3 widgets.
6. Every function has a test for undo: after undo, the forms are equal byte by byte to those before.

**Done when:** the tests pass without a display.

### M8.4 Shapes: geometry without UI

`CORE_WITH_GTK` from M2.14 names the files. Each mixes geometry with mouse and drawing.

| File | Lines |
|---|---|
| `path.c` | 6,139 |
| `masks.c` | 4,916 |
| `brush.c` | 3,605 |
| `object.c` | 2,638 |
| `ellipse.c` | 2,235 |
| `gradient.c` | 1,542 |
| `circle.c` | 1,520 |
| `pixel_mask.c` | 1,517 |
| `group.c` | 1,483 |

**Steps**

1. `dt_masks_functions_t` in `masks.h` has both kinds of functions. Split it: geometry stays (`get_points`,
   `get_mask`, `get_area`, `get_distance`, `resize`, ...), and mouse, drawing, hint and menu functions go to
   `dt_mask_editor_t` in the UI.
2. Move the code: first a commit that only moves.
3. `CORE_WITH_GTK` and its target disappear.

**Pixels must not change by a single bit.** Many tests use drawn masks.

### M8.5 Shapes: editing on the image

**Files:** `src/ui/darkroom/masks/` with one file for each shape, and one for what they share.

**Steps**

1. Find what the shapes have in common: hit test of handles, drag of the whole shape, size and feather by
   scroll, opacity by modifier and scroll, source point for clones, creation. Write that once in
   `shape_editor.c`.
2. Begin with circle, then ellipse and gradient, then path, then brush.
3. The state (`dt_masks_form_gui_t`) belongs to the darkroom view.
4. Pen pressure in brush: `gdk_event_get_axis()` with `GDK_AXIS_PRESSURE`, or `GtkGestureStylus`. Ask the
   owner for a test with a tablet.
5. Colors of lines: contrast on every photo. Keep the two-color dashes.

### M8.6 Blend settings

**File:** `src/ui/darkroom/blend_settings.c`: blend color space, mode, opacity, fulcrum, "invert", details,
feathering, blur, contrast, brightness, and which mask is shown. These are standard controls: a form.

At the bottom of each module stays one row: "mask: none / uses n elements", with a button that opens the mask
panel for this module.

### M8.7 The mask list [review]

**File:** `src/ui/darkroom/masks/mask_list.c`, in a panel in the left sidebar (decision A5).

**Steps**

1. `GtkTreeListModel` over `DtMaskModel`, in a `GtkListView`.
2. Row: expander, icon of the kind, name, operator, opacity, show, on/off, menu.
3. Click rules as in `modifiers.md`, with the primary modifier. If a rule fights with the standard selection of
   GTK, standard selection wins; note it in `behavior.md`.
4. Drag rows to order or to put into a group. The drop position is shown between rows or on a group.
5. Pointer over a row shows its mask on the image, as today.
6. The row never keeps state. Everything is bound to the node.

### M8.8 The element editor

Below the list, for the selected node:

| Kind | Controls |
|---|---|
| shape | size, feather, rotation, opacity, resize |
| parametric | channel tabs, range with four handles for input and output, picker, boost |
| raster | source module |
| object | see M8.9 |
| group | operator, opacity, refinement |

The range control with four handles replaces `dtgtk/gradientslider.c` (1,494 lines). Write it new: about 400 lines.
Rules for the handles are in `test_flexi_controls`.

### M8.9 AI objects

`object.c`, `dev-doc/AI_Tasks.md`. Click or brush on the image; the model runs in a job; result as pixels or as
paths. Test without ONNX Runtime: the button is not there. With it: needs a model download. Ask the owner.

### M8.10 Presets, copy, link

`masks_gui_presets.c` (1,373 lines). Presets with forms, "copy mask from another module", raster masks, styles. The blob
format is in `blend_blob.c`; do not touch it. Ask before saving pixels of an AI object, as today.

### M8.11 `retouch` and `spots`

`retouch` keeps a list of shapes with an algorithm for each, and wavelet scales. Use the shape editor of M8.5. Then the
checklist in M7.

## Exit

- Every row in `behavior.md` is checked, or dropped with the owner's agreement.
- An edit with old masks from every version in `src/tests/unittests/masks` and in the suite opens and renders the
  same.
- No file in `src/ui/darkroom/masks` has more than 1,500 lines.
- `src/old_ui/develop` is deleted.
