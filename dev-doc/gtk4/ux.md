# GTK4 refactor: how the UI looks and behaves

Read this before any task that shows something on the screen. It gives fixed answers, so that
you do not have to design. `design.md` says **what** is where. This file says **how it looks**.

Everything here was tried with real GTK4 widgets. In `dev-doc/gtk4/ux/`:

| File | Use |
|---|---|
| `darkroom.jpg`, `darkroom-light.jpg`, `lighttable.jpg`, `preferences.jpg`, `question.jpg` | the target. Open them before you start |
| `style.css` | the stylesheet to start from in M4.3. It becomes `src/ui/app/style.css` |
| `sample.py` | the program that made the pictures. Read it to see which widgets are used. Run it to try something out |

## 1. The idea

A quiet tool. The photo is the only thing with color. Everything else is text, plain controls and
even spacing.

1. **The photo comes first.** Panels are narrow, rows are low, nothing blinks or slides.
2. **One look for one thing.** Every slider, row, title and dialog is made by the same helper. If you
   style a single widget, you are doing it wrong.
3. **Words before icons.** An icon stands alone only if everyone knows it (section 7).
4. **Show what is needed now.** Rare actions are in a menu. Rare settings are in the preferences.
5. **No decoration.** If removing it loses no information, remove it.

When two solutions both work, take the one with fewer widgets.

## 2. Fixed sizes

All in logical pixels, for the normal text size. Use only these. If you want another number, you
probably use the wrong widget.

| What | Size |
|---|---|
| Spacing | 4 inside a control, 8 between controls and to the edge of a panel, 16 between groups, 24 to the edge of a window |
| Row with a control | 28 |
| Title row of a panel or module | 32 |
| Bar above or below the content | 36 |
| Controls inside sidebars and bars | 24 high |
| Controls in dialogs and preferences | what GTK gives |
| Left sidebar | 260, can be dragged from 220 to 400 |
| Right sidebar | 300 in the lighttable, 340 in the darkroom, from 280 to 480 |
| Label in front of a control | 116 wide |
| Place for a small button after a value | 24 wide, **also if there is no button**, so that values line up |
| Icon | 16 |
| Histogram | 112 high |
| Curve or graph in a module | full width, 3/4 as high as wide |
| Thumbnail | photo in a 4:3 frame, 6 around it, caption line below |
| Filmstrip thumbnail | 112 wide |
| Around the photo in the darkroom | 16 |
| Smallest window | 1200 x 740 must work without cutting anything off |

Widths of sidebars and labels grow with the system's text size: multiply by the text scale. At 150%
text, check that sliders are still wide enough to use.

## 3. Color

- **Use the theme.** Text, backgrounds, buttons and borders have no color of ours. If you need a faint
  line or background, use `alpha(currentColor, 0.1)`. It works in light and dark.
- **Neutral next to a photo.** Color near a photo changes how it is seen. In sidebars, the filled part of
  a slider and the selected row are gray. `style.css` does that.
- **The accent color** is only for: a checked box or switch, the keyboard focus, and one main button in a
  dialog.
- **Around photos**: `#777777`, class `.surround`. It is about what darktable has today. Never change it with the theme.
- **Color with a meaning** is allowed: color labels, red, green and blue channels, the gradient behind a slider
  such as hue, color swatches.
- **Red** is only for a button that destroys something (`destructive-action`) and for error text.
- Never use color alone. A color label has a tooltip; an error has words.

No gradients, shadows, rounded boxes around groups, colored titles, or background pictures.

## 4. Text

| Style | How | Where |
|---|---|---|
| normal | nothing | almost everything |
| secondary | class `dim-label` | labels of facts, counts, units, notes |
| small | class `caption` | under a thumbnail, notes under a setting |
| title in a sidebar | class `section-title` | a panel or module **that is open** |
| heading | class `heading` | groups in preferences, the question in a dialog |

- The font and its size come from the system. No other sizes. No italics. No underlined text.
- Numbers that change or stand below each other: class `numeric`, right aligned.
- Labels are left aligned, start at the same x, and have no colon at the end.
- Long labels are cut with "..." (`PANGO_ELLIPSIZE_END`), and the tooltip has the full text. Never wrap or
  shrink the label of a control.

**Capital letters.** Source strings are lower case, and must stay so: they are the keys of all translations. The
UI shows the first letter as a capital: "Color balance", not "color balance" and not "Color Balance". One function
does this, `dt_ui_title_case(const char *translated)`, in `src/ui/app`. Shared helpers call it for labels,
titles, buttons, menu entries and choices.

- It changes only the first letter, with `g_unichar_totitle()`.
- It changes nothing if the first word has a capital inside or a digit: "sRGB", "gPhoto2".
- Never use it on names from the user: tags, files, styles, presets.
- Write a unit test with these cases, and with German, Russian and Japanese text.

**Wording**

| Write | Not |
|---|---|
| Export 2 photos | OK, Start export |
| Move 3 photos to the trash? | Are you sure? |
| The disk is full. 12 of 40 photos were exported. | Error: write failed (28) |
| Needs a restart. | You will have to restart the application for this setting to take effect! |
| No photos match these filters. | No results found :( |

- A button says what it does, with a verb.
- An error says what happened, what still worked, and what the user can do. Details go into the log.
- A tooltip adds something: what the control does to the photo, or its shortcut. It does not repeat the label.
- No exclamation marks, no "please", no jokes, no emoji.
- Keep existing strings if they are good. A changed string loses its translations.

## 5. Which widget

| You need | Use | Not |
|---|---|---|
| a number | our slider: label, scale, value in one line | a spin button in a sidebar |
| an exact number in a dialog | `GtkSpinButton` | a slider |
| on or off, in a sidebar | `GtkCheckButton` with its label on the right, starting at the control column | an icon that lights up |
| on or off, in preferences | `GtkSwitch` at the right edge | a check box |
| one of 2 to 5 short choices, used often | linked `GtkToggleButton`s | a drop-down |
| one of many | `GtkDropDown`, with search from 15 entries | radio buttons |
| an action used all the time | a button with text | an icon button |
| an action used sometimes | an entry in the "..." menu of its row or panel | a new button |
| a few options for a button | a popover | a dialog |
| a real form | a window with the buttons at the bottom right | a popover |
| to say something worked | nothing, or a short message | a dialog |
| to ask before losing something | `dt_ui_ask()` | a preference "ask before..." for each case |
| more or less detail | a row that opens and closes | tabs inside a panel |

Undo is better than a question. If an action can be undone, do not ask.

## 6. Building blocks

Each has one helper. Use it. Do not build the same thing again from boxes.

### Row with a control

```text
|8| Label (116)  |4| ----o---------- |4|  +0.70 EV |4| [x] |8|
                     scale, grows          value       24
```

- The value is an entry that looks like text. It gets a background when the pointer is on it.
- A drop-down takes the place of scale and value together. It ends where the values end.
- A check box starts where the scales start, and its text follows it.
- Rows have 2 between them. No lines between controls.
- Two related values, such as width and height, are two rows.

### Panel (left sidebar, lighttable) and module (darkroom)

Same look, one implementation:

```text
> Crop                                            [ ]     closed, off: dim text
> White balance                                   [x]     closed, on: normal text
v Exposure                                   ...  [x]     open: bold title, menu
    controls
------------------------------------------------------    a faint line after each
```

- A click anywhere on the title opens and closes it.
- The menu is shown when the row is open, has the keyboard focus, or is under the pointer. Right click opens it too.
- Menu entries in this order: presets, then reset, then instance actions (new, duplicate, move, rename, delete), then help.
- Modules that cannot be switched off have no check box.
- A second instance shows its name after the title, dim: "Exposure  sky".
- Controls start at the left edge of the panel, not indented under the title.
- If a module has more than about 8 controls, group them. Often used ones come first, without a title. The others go
  into sections that are closed at the start. A section is a `GtkExpander` with a normal label.
- Real alternatives, such as shadows, midtones and highlights in `colorbalancergb`, may use linked toggle buttons at the
  top of the module. One level only.

### Bar

36 high, class `bar`. Left: what is shown now, and filters. Right: how it is shown (order, size, zoom). In between, empty
space. Children have `valign=center`. At most 8 things. What does not fit goes into a menu.

### Thumbnail

- The photo is centered in its frame. One caption line: stars on the left; color label and file type on the right.
- Nothing lies on the photo, unless the pointer is on it. Then: stars to click, reject, at the bottom.
- Selected: a white line of 2 and a lighter background. **Not** the accent color.
- Rejected: photo at 40% opacity, and the word "rejected" instead of stars.
- Group, local copy, sound, edited: at most three 16 px icons, on the right in the caption line. Tooltips explain them.

### Dialog

- Heading with the question. One or two sentences on what will happen. Buttons at the bottom right, the action last,
  "Cancel" before it. Edge 24, spacing 12.
- One main button. It is red only if something is lost for good or hard to get back.
- Enter does the action, except in a dangerous one: there, "Cancel" has the focus. Escape always cancels.

### Preferences

Groups with a heading. Setting on the left, control at the right edge. If needed, one small dim sentence below the
setting. A setting that nobody can explain in one sentence is a candidate for removal: tell the owner.

### Table or list

- Rows are 28 high. Numbers are on the right. Headers only with two or more columns that need explaining.
- No lines between rows, no striped background.
- Actions on rows are in a menu by right click and in a bar below the list: add, remove, more.

### Empty, busy, broken

| State | Show |
|---|---|
| nothing there | one dim sentence in the middle, and one button if there is something to do: "No photos yet." [Import] |
| busy for less than 1 second | nothing |
| busy for longer | the job in the job list of the header bar. The old content stays visible |
| busy, and the user has to wait here | a bar with text and "Cancel". Never a spinner alone |
| failed | the message where the result would be, with "Try again" if that makes sense |

## 7. Icons

Symbolic, one color, 16 px, drawn with lines of 1.5 to 2 px. From the system if it has a fitting one.

These may stand alone, with a tooltip and an accessible label: menu, search, add, remove, close, open and close
arrows, sidebar, previous and next, play and pause, undo and redo, settings, sort direction, color picker, warning, zoom.

Everything else has text. If you are not sure whether an icon is known, it is not.

No icon in front of a text that is clear without it: not in menus, not in titles, not on buttons.

## 8. Behavior

- **Everything reacts at once.** A changed control shows its new value in the next frame, even if the photo takes longer.
- **Nothing moves by itself.** Do not open, close or scroll panels because something else changed. A new control does not push
  others away while the pointer is there.
- **No animation** of our own. What GTK does is enough.
- **Controls that do not apply:** hide them if they belong to another mode. Gray them out if the user could switch them
  on nearby, and say how in the tooltip.
- **Remember** which panels are open, sidebar widths, thumbnail size, last folder. Do not ask.
- **Keyboard:** Tab goes through controls from top to bottom. Arrow keys work inside lists and groups. The focus is
  always visible.
- **Right click** shows the same actions as the "..." menu. No action exists **only** by right click, double
  click, or a click with a key held. The tooltip or the menu tells about it.
- **Scroll** scrolls. Ctrl+scroll changes a control or zooms.
- **Messages** at the bottom of the content, one at a time, gone after some seconds.

## 9. What the old UI does, and what to do instead

| Old | New |
|---|---|
| logo and program name in the window | the name is in "About" |
| large view names with bars between them | linked buttons in the header bar |
| triangles at the window edges to hide panels | two sidebar buttons in the header bar |
| three or four small icons on every module title | a check box, and one menu |
| icon tabs for module groups | buttons with words |
| a row of ten icons below the photo | the three used most, the others in a "View" menu |
| round buttons over the histogram | a menu for the type of scope |
| rings and symbols for color labels and "reject" in the bar | drop-downs "Any color", "Any rating" |
| gray text on gray, thin letters | theme colors |
| all text in lower case | first letter as a capital |
| settings by icon with a hidden right click menu | a button with an arrow that opens a popover |
| labels inside sliders, value on top of the bar | separate label, scale and value |
| colors and corner styles per theme | none |

If you port a panel and something looks as in the left column, change it, even if the task does not say so. The **function**
must still be there: compare with the action list of the milestone.

## 10. GTK traps found while making the sample

| Trap | Do |
|---|---|
| The theme gives every box in a grid cell a margin of 12 | the rule in `style.css` for `gridview.surround > child box` |
| `GtkPicture` asks for the size of its photo, and makes cells as tall as they like | put it as an overlay on an empty box of the wanted size: `photo_frame()` in `sample.py` |
| `vexpand` of a child is passed on to its parents | set `vexpand` on the parent to FALSE as well |
| children of a horizontal box are stretched to its height | `valign=center` in bars |
| a label without ellipsis decides how narrow the window can be | ellipsis on every label in a sidebar |
| the theme's buttons are 34 high | class `compact` on the sidebar or bar, never on single widgets |
| the desktop has a theme of its own (Ubuntu: Yaru) with other sizes and an orange accent | look at your work in both: with the system's theme, and with `GTK_THEME=Default` |

If something has a size you cannot explain, look, do not guess: the inspector (`GTK_DEBUG=interactive`) shows the
CSS of each widget. The theme itself can be printed:

```bash
L=$(ldconfig -p | awk '/libgtk-4.so.1 /{print $NF; exit}')
gresource extract $L /org/gtk/libgtk/theme/Default/Default-dark.css | grep 'gridview'
```

## 11. Check your work

You cannot judge a UI from its code. **Make a picture, and look at it.** `xvfb-run` is fast enough to do this after each
change. For the sample:

```bash
GDK_BACKEND=x11 GSK_RENDERER=cairo xvfb-run -a -s "-screen 0 1920x1200x24" \
  dev-doc/gtk4/ux/sample.py --view darkroom --shot /tmp/darkroom.png photo.jpg
```

Write a small test window or a `--shot` option for your panel in the same way. Then go through this list, and answer
each question from the picture:

1. Put it next to the target picture. Does it look like the same program?
2. Do labels start on one line? Do values end on one line? Are distances 4, 8, 16 or 24?
3. Squint. What do you see first? It should be the photo, then the open panel. If it is a button, it is too loud.
4. Is there any color that is not in section 3?
5. Is a text cut off? Is there an empty area that looks like a mistake?
6. Can one widget go? One line? One word?
7. Light and dark. Text at 150%. Window at 1200 x 740. A long German text.
8. Open every menu and popover once. Tab through everything.

Put the picture in your report to the owner for every new panel, view or dialog. Say what you are unsure about.

**Ask the owner** if a panel does not fit any building block in section 6. Do not invent a new one.
