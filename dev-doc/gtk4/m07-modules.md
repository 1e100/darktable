# M7. All modules

**Goal:** every processing module has its UI again.

**Read first:** the six pattern modules from M6.8 and the notes made there; `dev-doc/imageop_gui.md`;
`dev-doc/introspection.md`; `ux.md`, section 6.

This milestone is long and repetitive. The danger is getting careless at module 40. Use the checklist for
each one.

## Tasks

- [ ] **M7.1 Plan this milestone**
- [ ] **M7.2 Generated UI for simple modules** [review]
- [ ] **M7.3 The 20 simple modules**
- [ ] **M7.4 Form modules**
- [ ] **M7.5 Curve editor** [review]
- [ ] **M7.6 Curve modules**
- [ ] **M7.7 Modules with special drawing or overlays**
- [ ] **M7.8 Deprecated modules**
- [ ] **M7.9 Presets, guides, module order**
- [ ] **M7.10 Command line programs without GTK**

## Checklist for one module

Compare with `gtk3-final`, on the same image.

1. Every control is there, with the same label, range, default, step, digits and unit. The order is the same too,
   unless `ux.md` asks for sections.
2. Every tooltip is there.
3. Reset, double click on a label, and presets work. An automatic preset is applied to a new image.
4. Opening an image that already uses the module shows its values, and adds nothing to the history.
5. An **old** edit opens: `legacy_params()` ran, and the controls show the result.
6. Controls that are hidden or insensitive in some modes are so here (`gui_changed()`).
7. Undo and redo update the controls.
8. A second instance has values of its own.
9. Color pickers set the right values. A picker is switched off when the module is closed.
10. The overlay on the image works at 100% zoom, with a rotated and a cropped image.
11. Shortcuts for its controls have the same names as before: compare the module's lines in the shortcut
    list. A user's `shortcutsrc` depends on them.
12. The pixel tests that use the module are unchanged.
13. A picture of the open module passes the list in `ux.md`, section 11.

Write one line for each module into the table in M7.1: converted, checked, what differs.

---

### M7.1 Plan this milestone

Reread the pattern modules and correct this file. Create the table of 90 modules with the columns above. The
classes below come from a scan of the UI code; move a module if reading it says otherwise.

### M7.2 Generated UI for simple modules [review]

Introspection knows a parameter's name, range, default, description and enum texts. A module that is only a
list of controls does not need `gui_init()`.

**Steps**

1. Write `src/ui/darkroom/generated_ui.c`. For each field of `params_t`: float and int become a slider, enum
   a drop-down, gboolean a toggle. It uses the `*_from_params()` functions.
2. A module may give small corrections in a table, and nothing more:

   ```c
   typedef struct dt_ui_field_t
   {
     const char *field;
     const char *tooltip;
     const char *format;       // unit, for example "%" or " EV"
     int digits;               // 0: automatic
     float factor;             // 0: 1
     gboolean picker;
     const char *section;      // starts a new section with this title
     gboolean hidden;
   } dt_ui_field_t;
   ```

3. If a module needs more than this, write its UI by hand. Do **not** extend the table for one module.

**Done when:** `velvia`, `sharpen` and `grain` are generated and pass the checklist.

### M7.3 The 20 simple modules

`bilateral`, `bloom`, `censorize`, `colisa`, `colorcontrast`, `colortransfer`, `defringe`, `dither`,
`globaltonemap`, `grain`, `hazeremoval`, `highpass`, `nlmeans`, `primaries`, `scalepixels`,
`sharpen`, `soften`, `tonemap`, `velvia`, `vibrance`.

Up to five per commit. `colortransfer` has buttons that start an analysis: check whether it fits. `primaries` has
color stops: probably by hand.

### M7.4 Form modules

Standard controls, but with logic between them:

| Group | Modules |
|---|---|
| Raw and geometry | `rawprepare`, `demosaic`, `highlights`, `cacorrect`, `cacorrectrgb`, `flip`, `enlargecanvas`, `rasterfile`, `lens` |
| Color | `colorin`, `colorout`, `colorize`, `colorreconstruct`, `negadoctor`, `profile_gamma`, `splittoning`, `shadhi`, `colorbalance` |
| Tone | `sigmoid`, `spektrafilm` |
| Effects | `bilat`, `diffuse`, `lowpass`, `borders`, `watermark` |

`temperature` and `lut3d` are done in M6.8. `lens` has menus built from the lensfun database, and `spektrafilm` downloads
data: plan these two separately.

### M7.5 Curve editor [review]

16 modules draw a curve or a graph with the shared `dt_draw_*` functions. Each has its own code for the
mouse, nodes and zoom.

**File:** `src/ui/widgets/curve_editor.[ch]`

**What it does**

| Task | Details |
|---|---|
| Nodes | add by click, move by drag, remove by drag outside or right click, limits from the module |
| Selection | node under the pointer; arrow keys move it, Shift makes it finer, Tab goes to the next node |
| Scroll | Ctrl+scroll moves the selected node |
| Drawing | grid, curve, nodes, and value next to the pointer |
| Zoom | for `basecurve`, `rgbcurve` and `tonecurve` with a log or zoomed scale |
| Behind the curve | a function of the module: histogram, color gradient |
| Radius mode | for `atrous`, `rawdenoise`, `denoiseprofile`, `colorzones`: the pointer moves all points within a radius |

**Steps**

1. Read three modules side by side first: `rgbcurve.c` from about line 652 to 1500, `tonecurve.c` from about
   1176 to 1900, `colorzones.c` from about 890 to 2300. List the differences in behavior.
2. The widget has no access to parameters. It has an array of points and signals: `changed`, `begin`, `end`.
3. Interpolation stays in `common/curve_tools.c` and `common/curve_tools.h`.
4. Convert `rgbcurve` first, from M6.8.

**Done when:** `rgbcurve`, `tonecurve` and `atrous` use it, and it is under 800 lines.

### M7.6 Curve modules

`tonecurve`, `basecurve`, `colorzones`, `atrous`, `rawdenoise`, `denoiseprofile`, `colorequal`,
`satcurvergb`, `lowlight`, and the deprecated `equalizer`.

`filmic`, `filmicrgb` and `toneequal` only **show** a graph. They may draw it themselves, with the same grid and
colors.

### M7.7 Modules with special drawing or overlays

One commit each, the hard ones last:

| Module | Special |
|---|---|
| `agx`, `hotpixels`, `monochrome`, `contrastntexture`, `colorcorrection`, `colorharmonizer`, `blurs`, `colormapping`, `overlay` | drawing area in the panel |
| `rgblevels`, `levels` | levels with three handles; share one small widget |
| `channelmixerrgb`, `colorchecker` | color patches; the first also has a color checker on the image |
| `graduatednd`, `vignette` | simple handles on the image |
| `toneequal` | cursor on the image shows the exposure, scroll changes it |
| `retouch` | needs mask shapes on the image: **after M8**, or without editing shapes until then |
| `ashift` | line detection, lines on the image |
| `liquify` | paths on the image, 3 node types |

### M7.8 Deprecated modules

`basicadj`, `channelmixer`, `clahe`, `clipping`, `colisa`, `colortransfer`, `equalizer`, `filmic`,
`globaltonemap`, `invert`, `levels`, `relight`, `spots`, `tonemap`, `vibrance`, `zonesystem`, and `defringe`.

Some of them are already done in M7.3. They appear only in old edits. Decision A6: generated controls, even if they are less comfortable. A module
with curve nodes in arrays (`equalizer`, `levels`) uses the curve editor or shows its values without
editing. `spots` uses mask shapes: show the old spots, no new ones. `clipping` needs its
overlay only if a user wants to change an old crop: offer switching it off and using `crop` instead.

### M7.9 Presets, guides, module order

| Old file | Lines | Notes |
|---|---|---|
| `gui/presets.c` | 1,781 | menu for modules and panels; the edit window with conditions for automatic use |
| `gui/guides.c` | 1,112 | separate drawing (keep) from the settings popover |
| `libs/ioporder.c` | 269 | drop-down and list |
| `gui/hist_dialog.c` | done | in M5 |

### M7.10 Command line programs without GTK

1. Module `.so` files link nothing of GTK since M6.7. Remove `guard` leftovers from M4.7.
2. `darktable-cli`, `darktable-mcp`, `darktable-generate-cache` and `darktable-cltest` link only `core_deps`.
3. Add to `check_refactor.py`: `ldd` of these four, and of every `plugins/*.so`, must not name GTK.
4. Merge `core_deps` and `deps` where that is simpler now.

## Exit

- The table shows all modules converted and checked. `retouch` may wait for M8.
- `gui_init()` is missing in no visible module.
- `pixels --all` is unchanged. Running with and without UI gives the same images.
- Pattern counts in `check_refactor.json` are lowered.
