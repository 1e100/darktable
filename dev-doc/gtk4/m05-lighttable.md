# M5. Controls and lighttable

**Goal:** import, browse, rate, label, tag, filter, apply styles and export, in the GTK4 app.

**Read first:** `ux.md`; `design.md`, sections 6.2, 6.4 and 7; `dev-doc/sliders.md`;
`dev-doc/Catalog_Access.md`; the answers in M3.2.

**Patterns made here:** a list (M5.6), a panel with a form (M5.10), a tree with drag and drop
(M5.11). Later panels copy them.

## Tasks

- [ ] **M5.1 Plan this milestone**
- [ ] **M5.2 Libraries `catalog` and `imageio`** [review]
- [ ] **M5.3 Icons**
- [ ] **M5.4 Slider** [review]
- [ ] **M5.5 Drop-down, toggle, color stops**
- [ ] **M5.6 List helper**
- [ ] **M5.7 Image list and selection model** [review]
- [ ] **M5.8 Thumbnail grid and filmstrip**
- [ ] **M5.9 Preview and culling**
- [ ] **M5.10 Small panels**
- [ ] **M5.11 Tags and metadata**
- [ ] **M5.12 Import**
- [ ] **M5.13 Collections and filters, first version**
- [ ] **M5.14 Export and styles**
- [ ] **M5.15 Drag and drop**

---

### M5.1 Plan this milestone

Reread the code, correct this file, and split tasks that are too large. For each panel, list
**every** action, menu entry, shortcut and preference of the old one, from `src/old_ui`. Put the list
under the panel's task. It is the checklist for "nothing was lost". Show the owner.

### M5.2 Libraries `catalog` and `imageio` [review]

**Design:** section 4. **Pattern:** `color` from M2.15.

**Steps**

1. `catalog`, main files in `src/common`: `database.c`, `image.c`, `image_cache.c`, `film.c`,
   `collection.c`, `selection.c`, `tags.c`, `metadata.c`, `ratings.c`, `colorlabels.c`, `grouping.c`,
   `styles.c`, `presets.c`, `undo.c`, `exif.cc`, `datetime.c`.
2. `imageio`: the loaders and writers in `src/imageio` without the function that exports, which runs a
   pipe. That goes to `src/control/jobs` for now, and to `edit` in M6.
3. Try it first: list which files each of these needs, with
   `grep -h '#include "' <file>`. Expect loops: `image.c` with `develop`, `styles.c` with
   `imageop.h`, `mipmap_cache.c` with the pipe. Cut each in one of the four ways of M2.
4. **Do not fight for a file.** If it does not come free in two attempts, leave it in `core`, and write
   down why. A small clean `catalog` is worth more than a complete one with tricks.

**Done when:** `test_catalog_*` link `:catalog` without `:core`, or the list says what is in the way.

### M5.3 Icons

`dtgtk/paint.c` has 161 icon painters. They become symbolic SVG files.

**Steps**

1. Create `src/ui/icons/`, with names such as `darktable-reject-symbolic.svg`, in the GResource under
   `/org/darktable/icons/scalable/actions`. Add it with `gtk_icon_theme_add_resource_path()`.
2. Make a table in `src/ui/icons/README.md`: painter, icon name, where used. For each, use in this
   order: a standard icon that every system has (search, menu, go-next, list-add); an SVG drawn from
   the painter's code; for painters nobody uses, nothing.
3. GTK ships only some icons on macOS. Copy every standard icon we use into our resource.
4. A small script can turn a painter into an SVG: call it with a `cairo_svg_surface`. Look at each
   result at 16 pixels. Use it once, do not commit it.
5. Icons whose meaning is a color (color labels) are not symbolic. Draw a circle with CSS.

**Done when:** a test window shows all icons at 16 and 32 pixels in light and dark, and the owner has
seen it.

### M5.4 Slider [review]

`dt_bauhaus_slider_*` is used by nearly every module. Keep the function names. Replace what is
inside.

**Files:** new `src/ui/widgets/slider.[ch]`; `src/bauhaus/bauhaus.h` shrinks to the functions that are
used.

**Behavior.** All of it must work:

| Action | Result |
|---|---|
| drag | value in the soft range, in steps |
| Shift+drag | ten times finer |
| arrow keys | one step. With Shift, a tenth of a step |
| Ctrl+scroll | one step per notch |
| scroll without Ctrl | scrolls the panel |
| click on the value, type, Enter | sets the value, up to the hard limits. The soft range grows to include it |
| typed `+3`, `*2`, `50%`, `1/3` | works as today, through `dt_calculator_solve()` |
| Escape while typing | old value |
| double click on the label | default value |
| color stops | gradient behind the trough |
| log scale, own curve | `dt_bauhaus_slider_set_curve()` works: position and value differ |
| factor, offset, digits, format | shown value differs from the stored one |
| button next to it | a `GtkToggleButton` or `GtkButton`, for the color picker |

**Steps**

1. Write the slider as a `GtkWidget` subclass with a label, a `GtkScale` and an editable value in one line
   (sizes in `ux.md`, sections 2 and 6), with a
   `GtkAdjustment`. The scale runs from 0 to 1. The curve maps it to the value.
2. Keep the value as a `float`, and do the arithmetic of `_slider_set_normalized()` and
   `dt_bauhaus_slider_get()` in the old file in the same order. A parameter that changes in its last bit
   changes an edit.
3. The signal `value-changed` keeps its name and meaning. It is not sent for a set to the same value.
4. `dt_bauhaus_update_from_field()`, `dt_bauhaus_widget_set_field()` and the update guard work
   as before.
5. Accessible name: the label. Accessible value: the formatted text.

**Tests** in `src/tests/unittests/ui/test_slider.c`. Put the arithmetic into a file without GTK and test
that, so that the test needs no display. Cases: set and get for all sliders in the introspection data, with minimum, maximum, default and 100
values between: the float must be the same bits as in the old code. Typing beyond the soft range. Curves.

**Done when:** the tests pass, and a test window with 60 sliders scrolls smoothly.

### M5.5 Drop-down, toggle, color stops

**Steps**

1. Combobox functions on top of `GtkDropDown` with a `GListStore` of entry objects: label, data, sensitive,
   section title. Turn on search from 15 entries.
2. An insensitive entry is shown gray and cannot be chosen. `GtkDropDown` has no such state: clear
   `selectable` and `activatable` in the list item's `bind`.
3. Editable comboboxes (`dt_bauhaus_combobox_set_editable()`): find the users first. If there are fewer than
   three, replace them with an entry and a menu button.
4. A selection by the program must not look like one by the user. `notify::selected` comes for both:
   use the update guard.
5. Toggle: `GtkCheckButton`.

**Done when:** the functions listed in `bauhaus.h` that are used anywhere work, and the others are
deleted.

### M5.6 List helper

34 places create a tree view, each with its own store, columns and renderers.

**File:** `src/ui/widgets/list.[ch]`

**Steps**

1. Write one list for real use first: the **sidecar conflicts** window (`src/ui/app/sidecar_conflicts.c`),
   with `GtkColumnView`, check boxes, sorting and multiple selection.
2. Write a second one: recent collections, a `GtkListView` with one line of text.
3. Now move what both share into the helper. Likely: a string item object, a label column, a tooltip,
   a sort by property. Keep it below 300 lines.
4. Rows are objects with properties, bound by `GtkExpression` or in `bind`. Never look up a widget from
   a row number.
5. Every handler connected in `bind` is disconnected in `unbind`. Rows are reused.

**Done when:** both lists work, and `README` comments at the top of `list.h` show how to write a list in 30
lines.

### M5.7 Image list and selection model [review]

The database stays the only truth. The models are views of it.

| Object | Implements | Backed by |
|---|---|---|
| `DtImageItem` | `GObject` with the image id only | - |
| `DtImageList` | `GListModel` | `memory.collected_images`, the numbered result of the current collection |
| `DtImageSelection` | `GtkSelectionModel` over it | `main.selected_images` |

**Steps**

1. `DtImageList` loads all ids of the collection into an array: 100,000 ids are 400 KB. `get_item()` creates
   the item when asked.
2. On `DT_SIGNAL_COLLECTION_CHANGED`: read the ids again. If only a few changed, send small
   `items-changed`, so that the grid keeps its position. Compare the common start and end of both arrays;
   the middle is the change.
3. Grouping: collapsed groups already are a matter of the collection query. Check, do not invent.
4. `DtImageSelection` keeps a `GtkBitset`. A change by the user goes to `common/selection.c`, which writes the
   database and raises `DT_SIGNAL_SELECTION_CHANGED`. The signal updates the bitset. To avoid a circle, ignore
   it if the bitset is already equal.
5. Rubber band and Shift give ranges: write them in one SQL statement, not one per image.
6. Rating or label changes raise `DT_SIGNAL_IMAGE_INFO_CHANGED` with ids. Visible cells listen. Nothing
   else is redrawn.

**Tests** without a display: collection changed at start, middle, end; selection both ways; 100,000 images in
under 100 ms per change.

**Done when:** the tests pass.

### M5.8 Thumbnail grid and filmstrip

**Replaces:** `dtgtk/thumbtable.c` (3,801 lines), `dtgtk/thumbnail.c` (2,464), `dtgtk/thumbnail_btn.c`,
`libs/tools/filmstrip.c`.

**Steps**

1. A cell widget with its own `snapshot`: picture, overlays for rating, label, group, local copy, altered,
   audio, sidecar state. Buttons in the overlay exist only while the pointer is over the cell.
2. Read `thumbnail.c` for overlay modes (`dt_thumbnail_overlay_t`), the extended caption with variables, and
   per-size settings. Keep the modes.
3. Pictures come from `dt_mipmap_cache_get()` in the background. `unbind` cancels. While a better size is
   being made, show the smaller one.
4. Colors: thumbnails are stored as sRGB or Adobe RGB. Tag the texture with the right color state, and drop
   the conversion in `dt_view_image_get_surface()`.
5. Focus peaking, focus zones, and full preview on a held key.
6. Keyboard: arrow keys, Home, End, Page keys, Enter opens the darkroom. The image under the mouse still
   counts for actions, as today; see `gui/act_on.c`.
7. The filmstrip is the same model and cell in a horizontal `GtkListView`.
8. Zoom by Ctrl+scroll, pinch and slider. Keep the image under the pointer in place.

**Done when:** scrolling meets the result of M3.2 on a real library of 2,000 images, all overlay modes
work, and the database has the right selection after each kind of click.

### M5.9 Preview and culling

**Replaces:** `dtgtk/culling.c` (2,618 lines).

**Steps**

1. One widget shows n images side by side with shared zoom and pan. Full preview is n = 1.
2. Pictures are full renders from the mipmap cache. Use the image widget and sink of M4.5, one each.
3. Fixed and dynamic culling differ only in which images are shown. Put that rule in a function without GTK,
   and test it.

### M5.10 Small panels

One commit each, in this order. `src/libs` file, lines, and what to watch for:

| Panel | Lines | Notes |
|---|---|---|
| `select.c` | 385 | buttons only: the first one, make it a clean **pattern** |
| `recentcollect.c` | 378 | list from M5.6 |
| `copy_history.c` | 358 | needs `gui/hist_dialog.c` (403) as a form |
| `image.c` | 883 | remove, delete, move, rotate, copy, group, HDR; uses `image_actions.c` |
| `tools/ratings.c`, `tools/colorlabels.c` | 431 | become part of the filter bar and the cell |
| `backgroundjobs.c` | 330 | a popover on a button in the header bar, with progress and cancel |
| `metadata_view.c` | 1,867 | a two-column list; choice and order of rows is a setting |
| `tools/hinter.c`, `tools/log_history.c`, `tools/image_infos.c` | 535 | status line, message history |
| `tools/timeline.c` | 1,446 | custom drawing; keep it in a `GtkDrawingArea` below the grid |

### M5.11 Tags and metadata

`tagging.c` (4,143 lines) has 2 trees, 13 dialogs and 5 kinds of drag and drop.

**Steps**

1. Model without GTK: a tree of tags with counts and states (all, some, none of the images). Test it.
2. View: `GtkTreeListModel` with `GtkListView`. Tree and flat list are two models for the same view.
3. Dialogs become forms: create, rename, delete, change path. Import and export use the file dialogs.
4. Entry with completion: a popover list below a `GtkEntry`. `GtkEntryCompletion` is deprecated. Write it as
   a widget; `gui/gtkentry.c` and the variables entry need the same.
5. Drag tags onto images, and images onto tags. Dragging a tag onto a tag moves it; ask first if many images
   are affected, as today.
6. `metadata.c` (1,601): a form of entries, with "<leave unchanged>" for mixed values.

### M5.12 Import

`import.c` (2,713 lines): folder import, copy and import, and from a camera (M10).

**Steps**

1. Separate the scan of folders (background, `GFileEnumerator` async) from the window.
2. Window: places, folder tree, files with thumbnails, options. Use the file dialog for "add a place".
3. Patterns for folder and file names use `common/variables.c`. Show an example of the result.
4. Keep the plain `darktable <file>` and opening from the file manager.

### M5.13 Collections and filters, first version

M9 rebuilds the rule editor for both. Here only what is needed to work:

1. Collections: film rolls, folders, tags and "all images", as a tree or list with a search entry.
2. Filter bar: rating, color label, text search, sort. The same SQL strings as today, so that
   `plugins/lighttable/filtering/*` keys stay valid.
3. Rules that this version cannot edit still **apply**, and are shown as "more rules". Do not delete them.

### M5.14 Export and styles

1. Export modules in `imageio/format` (14) and `imageio/storage` (6) have `gui_init()` with bauhaus
   widgets. They work once M5.4 and M5.5 are done. Take GTK out of their processing part as in M4.7.
2. `export.c` (2,795): size, format, storage, profile, intent, style, metadata options. Presets must stay
   compatible.
3. `styles.c` (1,063) and `gui/styles_dialog.c` (1,108): tree, create, edit, import, export, apply.

### M5.15 Drag and drop

| From | To | Result |
|---|---|---|
| grid | file manager | files are copied. Offer `GdkFileList` |
| file manager | window | import |
| grid | tag | attach the tag |
| tag | grid | attach the tag |
| grid | grid, in custom order | change the order |
| grid | map | M10 |

## Exit

- Do this on Linux and on the Mac: import 100 images, rate, label, tag, filter, apply a style, export
  as JPEG and TIFF. Compare the exports with `gtk3-final`.
- Every item on the lists from M5.1 is there, or the owner agreed to lose it.
- `src/old_ui/dtgtk` and the ported panels are deleted.
- `tree-views`, `gtk-drag` and `event-boxes` are lower, and written into the limits.
