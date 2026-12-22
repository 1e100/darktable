# M9. Preferences, shortcuts, controllers

**Goal:** settings, key mapping, MIDI and gamepad work, and the remaining panels are back.

**Read first:** `ux.md`; `dev-doc/Shortcuts.md`; `src/gui/accelerators.h`; the answers in M3.3;
`tools/generate_prefs.xsl`.

## Tasks

- [ ] **M9.1 Plan this milestone**
- [ ] **M9.2 Preferences window**
- [ ] **M9.3 Shortcuts: actions and storage** [review]
- [ ] **M9.4 Shortcuts: input** [review]
- [ ] **M9.5 Shortcuts: editor**
- [ ] **M9.6 MIDI and gamepad**
- [ ] **M9.7 Rule editor for collections and filters**
- [ ] **M9.8 Geotagging and AI panels**

---

### M9.1 Plan this milestone

Reread the code, correct this file, and list which of the 114 preferences no longer do anything. Show the owner.

### M9.2 Preferences window

`data/darktableconfig.xml.in` describes 114 settings in 7 groups: processing 28, miscellaneous 27, lighttable 18, darkroom
16, security 14, storage 7, import 4. `tools/generate_prefs.xsl` turns them into C code with GTK3 widgets.

**Steps**

1. Generate a **table** instead of code: key, type, label, tooltip, default, limits, choices, group, section, needs
   restart, needs a capability.
2. One function builds a row from an entry: switch, spin button, entry, drop-down, file button.
3. Window: `GtkStackSidebar`, search entry. Search looks at labels and tooltips, in all groups.
4. A change applies at once, as today. Double click on the label resets it. If a restart is needed, say so in the row.
5. Entries with their own code in `preferences.c`: language, presets page, processing and OpenCL device options.
   List them before you start.
6. AI page: `preferences_ai.c` (2,935 lines): models, download, device. A list from M5.6 and download jobs with progress.

### M9.3 Shortcuts: actions and storage [review]

`gui/accelerators.c` has 5,914 lines. Split into four parts in `src/ui/shortcuts/`:

| File | Task | GTK |
|---|---|---|
| `actions.c` | the tree of actions, elements and effects; running one | no |
| `store.c` | shortcuts in memory, reading and writing `shortcutsrc`, conflicts, defaults | only key names |
| `input.c` | from events to a shortcut | yes |
| `editor.c` | the window | yes |

**Steps**

1. **First** write tests for reading and writing against the GTK3 code: files with keys, moves, clicks, devices,
   elements, effects, instance, speed, fallbacks. Ask the owner for a copy of a real `shortcutsrc`; make one yourself
   otherwise.
2. A file that is read and written again is equal, apart from order and entries of removed actions.
3. Unknown actions stay in the file, are skipped quietly, and appear in the log with `-d input`. A user may go
   back to `gtk3-final`.
4. Action paths must not change. Write a test: list all paths in `gtk3-final` (export of the shortcut list), and compare. The
   allowed differences are the removed features.
5. Key values: GTK4 and GTK3 have the same names in `gtk_accelerator_name()` for keys, but not for all modifiers.
   Check Super, Hyper and Meta.

### M9.4 Shortcuts: input [review]

Use the result of M3.3.

**Steps**

1. All controllers sit on the window in the capture phase, in one file. Views and widgets do not handle mapped keys.
2. If a text entry has the focus, only shortcuts with a modifier other than Shift work.
3. States: key held, time for long and double press, move while held. Write it as a small state machine without
   GTK (events in, actions out), and test it with recorded sequences:

   | Sequence | Expected |
   |---|---|
   | press, release | action on press, or on release if a hold or double press is mapped too |
   | press, scroll, release | only the scroll action |
   | press, focus lost | released, no action |
   | double press within the system's double click time | the double action |
   | press for longer than the long press time | the long action |
   | repeat events of a held key | nothing |

4. "Fallbacks" and speed by modifier (Shift slower, Ctrl faster) are part of the present design. Keep them.
5. Messages while changing by shortcut: a toast with name and value.

### M9.5 Shortcuts: editor

Tree of actions with a search entry; list of shortcuts for the selected action; add by pressing a key; warn about a
conflict and offer replacing; element, effect and speed for each; import, export, reset to defaults. Also "map by
pointing": click on a control in the window, then press a key. It is `win.map-shortcut`.

### M9.6 MIDI and gamepad

`libs/tools/midi.c` (703 lines) and `gamepad.c` (338). They are drivers, not UI: move them to `src/ui/platform/devices`,
and send their events into the state machine of M9.4.

- MIDI: PortMidi polls from a timer. Relative and absolute knobs, light feedback on known devices.
- Gamepad: SDL2. Buttons and axes.
- Test the event part with recorded data. With real devices: ask the owner, or say "not tested".

### M9.7 Rule editor for collections and filters

**Replaces:** `libs/collect.c` (4,749 lines), `libs/filtering.c` (2,435), and 17 files in `libs/filters`.

**Steps**

1. Model without GTK: list of rules with property, operator, value, and "and / or / except"; to and from the preference
   keys `plugins/lighttable/collect/*` and `plugins/lighttable/filtering/*`, and presets. Test: old strings in, same SQL out.
2. The SQL is made in `common/collection.c`, `get_query_string()`. Do not write a second version.
3. View: one row for each rule. A value editor for each type of property: list with counts, range with histogram
   (`dtgtk/range.c`, 2,148 lines), stars, colors, text, date.
4. The panel for collections and the filter bar both use it. They differ in what is offered at first.

### M9.8 Geotagging and AI panels

| Panel | Lines | Notes |
|---|---|---|
| `geotagging.c` | 2,069 | GPX files, time offset, time zones. Its map preview waits for M10 |
| `neural_restore.c` | 4,861 | preview, model choice, batch job. Split: job without GTK, panel, preview |
| `gui/workspace.c` | 866 | choice of library at start |
| `gui/welcome.c` | 891 | first start; keep it short: folder, basic settings |

## Exit

- A real `shortcutsrc` from GTK3 loads. The tested shortcuts work on Wayland, X11 and macOS.
- Every preference that is shown does something.
- No panel is on the "switched off" list in `m04-switch.md` for M5 to M9.
