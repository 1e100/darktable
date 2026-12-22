# GTK4 refactor: start here

This plan moves our fork of darktable from GTK3 to plain GTK4 and makes the code
simpler on the way. It is written for a coding agent that has not seen the
project before.

**Read this file fully. Then read only what your current task names.**

| File | What it answers |
|---|---|
| this file | the goal, the rules, how to work, where we are |
| [`dev-doc/gtk4/design.md`](dev-doc/gtk4/design.md) | what the result looks like: UI, code structure, GTK4 rules, dependencies |
| [`dev-doc/gtk4/ux.md`](dev-doc/gtk4/ux.md) | how the UI looks and behaves, with pictures: sizes, colors, words, widgets |
| [`dev-doc/gtk4/testing.md`](dev-doc/gtk4/testing.md) | how to check your work |
| [`dev-doc/gtk4/survey.md`](dev-doc/gtk4/survey.md) | what the code looked like at the start, and what can be simplified (S1 to S23) |
| [`dev-doc/gtk4/lua-scripts.md`](dev-doc/gtk4/lua-scripts.md) | what replaces each Lua script |
| `dev-doc/gtk4/m00-*.md` to `m13-*.md` | the tasks, one file per milestone |

## 1. Goal

A darktable that looks and behaves like a native, plain GTK4 application, with
much less code, and without losing photo-editing features. Linux comes first,
and macOS follows from the same code.

In order of priority. If two of these conflict, the lower number wins:

1. **Existing edits render the same.** Pixels, the database, XMP sidecars, styles
   and presets stay compatible.
2. **Simple and readable.** Delete before you port. Prefer a stock GTK widget to
   a custom one, and one way of doing something to three.
3. **Native.** Follow the system light or dark setting, theme, fonts, dialogs and
   conventions, on GNOME and on macOS.
4. **Better, not identical.** Do not reproduce GTK3 widgets pixel by pixel. If a
   standard pattern does the job better, use it.

Not in scope: a Lightroom-like workflow, new image processing, changes to image
algorithms.

## 2. Decisions

The owner made these. Do not reopen them.

| Topic | Decision |
|---|---|
| Platform | Linux first. **macOS support is very desirable**: choose portable designs from the start, build on the Mac from M4 on, finish it in M12. Windows may return later, so keep its non-GUI code |
| Upstream | This is a fork. Nothing needs to be mergeable upstream |
| Build | Bazel only. CMake goes away once Bazel builds everything we keep (M0) |
| Lua | Removed completely. What the bundled scripts do becomes native and built in |
| Themes and UI customization | Removed: themes, user CSS, accent colors, font and DPI overrides, panel position options |
| Module layout customization | Removed: editable module groups and the quick access panel. One fixed layout replaces them |
| Kept features | Shortcut remapping, MIDI, gamepad, map, tethering, slideshow, `darktable-chart`. Everything not listed as removed is also kept |
| Dependencies | May be added or removed, including BzlMod modules |
| HDR | The core stays fully HDR-capable and tested. macOS shows HDR in this project. Linux shows it later, when the owner has a monitor to test with; adding it must not need core changes |
| Internal interfaces | May change, to make the core more granular, reusable and composable. Only stored data and rendered pixels are fixed |

UI decisions (A1 to A7) are in `design.md`, section 1.

## 3. How to work

One task at a time:

1. **Pick** the first task in the current milestone that is not ticked and whose
   "Needs" are done. The status table in section 6 says which milestone is
   current.
2. **Read** the files the task names. Read the real code before you change it:
   names and line numbers in the plan may have moved.
3. **Check the start.** Run `python3 tools/check_refactor.py quick`. If it fails
   before you changed anything, stop and report that.
4. **Do** the steps of the task, and nothing else.
5. **Check the end.** Run the task's own checks, then `quick` again. In M0, `quick`
   becomes complete step by step; until then a missing part is not a failure.
6. **Read your own diff.** Remove leftovers, debug output and unrelated changes.
7. **Tick** the box, and add a line to the progress log if something surprised you.
8. **Stage** only the files of this task, together with
   `tools/check_refactor.json` if counts went down. Draft a commit message. The
   owner commits, unless they told you to.

If a task turns out to be more than one session of work, split it in the
milestone file first, and do the first part.

### What a task looks like

- **Needs**: tasks that must be done first.
- **Files**: where the work is. Needing to edit other files is normal only if
  they are direct callers.
- **Steps**: what to do, in order.
- **Done when**: facts you can check. All must be true.
- **[review]** in the title: a mistake here is expensive or hard to see. Stop
  after the task and ask the owner for a review, by a person or a stronger model,
  before you build on it.

## 4. Stop rules

**Stop and ask the owner if:**

- a pixel test changes, even a little, and the task did not say it would
- the same problem is still there after two different fixes
- a step needs a change to the database schema, the XMP format, a `params_t`
  layout, a module version or the `shortcutsrc` format
- you would remove a feature that section 2 does not list as removed
- you need to install a package, push, sync to the Mac or use the network for
  anything other than a Bazel download
- the plan contradicts itself, or contradicts the code in a way that changes what
  you would build
- the work needs real hardware you do not have: camera, MIDI, gamepad, HDR screen

**Never:**

- change a reference image, raise a limit in `tools/check_refactor.json`, add an
  entry to `KNOWN_FAILURES`, skip a test or loosen it to get a pass
- run `pixels --record`, except where a task says so
- test on the owner's photo library in `~/.config/darktable`
- report something as working if you did not run it. Say "not tested"
- keep a GTK3 fallback, compatibility layer or feature flag after M4
- leave commented-out code, or a TODO about your own unfinished work

When you ask, give: what you were doing, what you saw (exact message), what you
tried, and the options with the one you recommend.

## 5. Code rules

`AGENTS.md` has the general rules for commits, comments and style. In addition:

- Every commit builds. The app also runs, except inside M4.
- One idea per commit. Move code in one commit, change it in the next.
- Short functions and plain names. Split a file that passes about 1,500 lines.
- Copy the nearest **pattern**: a finished piece of code that the milestone names
  as the example. Do not invent a second way.
- New UI strings need `_()`, start in lower case and use American English.
- No new abstraction unless two real users exist now. A test counts as one.
- Before any UI task, read `ux.md`, and `design.md`, section 7. Look at the pictures in
  `dev-doc/gtk4/ux/`. A UI task is done when you have looked at a picture of the result
  and gone through the list in `ux.md`, section 11.

## 6. Status

| | Milestone | Size | Result | Status |
|---|---|---|---|---|
| [M0](dev-doc/gtk4/m00-safety-net.md) | Safety net | M | every test runs in Bazel; CMake is gone | **next** |
| [M1](dev-doc/gtk4/m01-delete.md) | Delete | M | no Lua, themes or layout editor | |
| [M2](dev-doc/gtk4/m02-free-the-core.md) | Free the core from GTK | L | the core builds without GTK; HDR tested without a screen | |
| [M3](dev-doc/gtk4/m03-spikes.md) | Spikes | S | three risky questions answered | partly done |
| [M4](dev-doc/gtk4/m04-switch.md) | Switch to GTK4 | XL | a GTK4 window shows a photo, on Linux and macOS | |
| [M5](dev-doc/gtk4/m05-lighttable.md) | Controls and lighttable | XL | import, browse, rate, tag, export | |
| [M6](dev-doc/gtk4/m06-darkroom.md) | Darkroom core | L | a complete simple edit | |
| [M7](dev-doc/gtk4/m07-modules.md) | All modules | XL | every module has its UI | |
| [M8](dev-doc/gtk4/m08-masks.md) | Masks | L | all masks can be edited | |
| [M9](dev-doc/gtk4/m09-preferences.md) | Preferences, shortcuts, controllers | L | remapping, MIDI and gamepad work | |
| [M10](dev-doc/gtk4/m10-views.md) | Remaining views | L | slideshow, tethering, print, map, chart | |
| [M11](dev-doc/gtk4/m11-native-tools.md) | Native tools | L | the Lua scripts are replaced | |
| [M12](dev-doc/gtk4/m12-macos.md) | macOS | L | a complete Mac app, with HDR | |
| [M13](dev-doc/gtk4/m13-finish.md) | Finish | M | cleanup, accessibility, documentation | |

Do them in order. Only M10 and M11 may swap. Until M4 the GTK3 app keeps working.
After M4 the GTK4 app starts with few features and gains them step by step.

M0 to M2 are described in full detail. Later milestones describe results, files
and rules, but some of their steps depend on what earlier ones find. **Each later
milestone therefore starts with a planning task**: reread the code, turn its list
into tasks of the same form, and show the owner before you start.

A milestone ends when all boxes are ticked, its exit checks pass, `pixels --all`
passes, and you have written in the log: what surprised you, what was not tested,
and new decisions.

## 7. Risks

| Risk | What to do |
|---|---|
| Colors differ from GTK3 | spike 1 before any code depends on it; compare on real screens |
| M4 grows out of control | move work into M2; leave panels out instead of half-porting them |
| Slow thumbnail grid | spike 2; load thumbnails in the background, cancel those that scroll away |
| Hold-key shortcuts break on Wayland | spike 3; no grabs, no pointer moves |
| Masks lose features | list all current actions before the rewrite and check them off |
| Dialog code relied on blocking | look for state used after a dialog returns; check that the image or module still exists in the callback |
| Module UI writes parameters while loading | keep the GUI-update guard; test that opening an image adds no history |
| macOS problems found late | keep the portability rules; build there from M4 on |
| The core split never ends | only the libraries listed in `design.md`, each in its milestone |
| HDR breaks unnoticed | the test sink runs in every build |
| Simplification changes pixels | one item per commit, exact pixel comparison before and after |

## 8. Progress log

Newest first: date, task, result, what is still missing.

- 2026-12-22, planning: `tools/check_refactor.py` written and run. Counts, build,
  smoke and pixel checks work. The full pixel suite was recorded and run again: no
  differences between the two runs, except one pixel in 0058. Six tests fail against
  the suite's own images; five have a known reason (`testing.md`). Unit tests were
  tried in Bazel: all 49 targets passed. The recipe is in M0.2, not in the tree.
- 2026-12-22, planning: spike 1 answered on macOS, see M3.4. HDR and wide gamut
  do not work there. Plain sRGB colors are too saturated, but one line of code fixes
  that; tested, see M12.3.
