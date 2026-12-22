# M13. Finish

**Goal:** nothing is left over, and someone new can understand the code.

## Tasks

- [ ] **M13.1 Leftovers**
- [ ] **M13.2 Compare with the GTK3 version** [review]
- [ ] **M13.3 Accessibility and languages**
- [ ] **M13.4 Speed**
- [ ] **M13.5 Core cleanup**
- [ ] **M13.6 Documentation**

---

### M13.1 Leftovers

1. `src/old_ui` is empty and deleted.
2. Search for: unused functions (as in M1.8), unused preferences (M1.9), icons that nobody names, `guard` macros from M4.7,
   strings `GTK3`, `dtgtk`, `flexi_host`.
3. All limits in `check_refactor.json` that count GTK3 habits are 0. Keep the script; it becomes the normal test
   script. Remove counts that make no sense any more.
4. Ask the owner whether `dt_bauhaus_*` gets a plain name. If yes: one mechanical commit.

### M13.2 Compare with the GTK3 version [review]

1. Go through all feature lists made in M5.1, M6.1, M8.1, M9.1 and M10.1, with both versions open.
2. Copy a real library, and only a **copy**. Ask the owner for it. Open it in the new version, edit 20 images, and look at
   the database: no table or column changed.
3. Open the same copy in `gtk3-final` again. It must still work.
4. Write down every difference. The owner decides for each.

### M13.3 Accessibility and languages

| Check | How |
|---|---|
| keyboard only | import, rate, edit and export without a mouse |
| screen reader | Orca: every control says name, kind and value. Icon buttons have names |
| 200% and 125% scale | nothing is cut off or blurred |
| high contrast, light, dark | text and icons can be read |
| large text | the panels scroll, nothing overlaps |
| right to left | Arabic or Hebrew: sidebars and arrows mirror. The image and the curves do not |
| long texts | German: labels are shortened with a tooltip |

### M13.4 Speed

Measure all numbers of M0.7 again. Nothing is slower by more than 10%, or the owner agrees. Watch the memory: use the
app for 200 image changes, and compare.

### M13.5 Core cleanup

Items S19, S20, S21 and S23 in `survey.md`, section 6.3. One at a time, each with `pixels --all`, CPU and OpenCL. Skip an
item that does not make the code clearly simpler. These are optional: ask the owner how much is wanted.

### M13.6 Documentation

1. Write new: `GUI.md`, `imageop_gui.md`, `GUI_Recipes.md`, `sliders.md`, `Shortcuts.md`,
   `display_presentation.md`. In the last one, say how to add HDR on Linux: `design.md`, section 5, has the steps.
2. Delete or shorten: `Notebook_UI.md`, `Module_Groups.md`, `flexi_masks/styling.md`.
3. Replace the GTK3 helper table in `AGENTS.md` with the rules in `design.md`, section 7.
4. Update `README.md` and `RELEASE_NOTES.md`.
5. Move what stays true from `design.md` to `dev-doc/`. Delete `dev-doc/gtk4` and shorten `GTK4_REFACTOR.md` to a page:
   what was decided, and why.

## Exit

- All tests pass on Linux and macOS.
- No known loss against `gtk3-final`, apart from the ones the owner agreed to.
