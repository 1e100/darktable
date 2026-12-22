# M3. Spikes

**Goal:** three small programs answer three risky questions, before code depends on
the answers.

**Read first:** `design.md`, sections 5 and 7; "Wayland" and "The two-layer rule" in
`dev-doc/display_presentation.md`.

Rules for all spikes:

- Each is one C file of at most about 300 lines, outside the repository. Nothing is
  merged. Copy the parts worth keeping into this file.
- Measure in release mode (`-O2`), on Wayland with real GNOME, not only headless.
- The answer has a decision. "It mostly works" is not an answer.

## Tasks

- [ ] **M3.1 Color on Linux** [review]
- [ ] **M3.2 Thumbnail grid**
- [ ] **M3.3 Shortcuts while a key is held**
- [x] **M3.4 Color and HDR on the Mac**

---

### M3.1 Color on Linux [review]

**Question:** can GTK4 textures replace the presenter (about 4,800 lines)?

**Known**, tested off-screen with GTK 4.22.4:

| Test | Result |
|---|---|
| Float RGBA texture tagged linear sRGB, read back | exact, also above 1 and below 0 |
| Converted to `rec2100-linear` | wide and HDR values survive |
| Converted to a Display P3 state made from CICP | **clipped to 0..1** |

So float frames use `gdk_color_state_get_rec2100_linear()`: linear light with BT.2020
primaries, which is also what the native presenter sends today. Never use a state made
from CICP for them.

**Steps**

1. Write a window that shows a `GdkMemoryTexture` in
   `GDK_MEMORY_R32G32B32A32_FLOAT_PREMULTIPLIED` with six patches: white 1.0, middle gray
   0.18, and pure red, green and blue of sRGB, plus red of BT.2020.
2. Next to it, show the same patches as plain CSS colors where that is possible: white, gray
   and the sRGB colors.
3. Answer these, with GNOME in its default color mode, which is what the owner's monitor
   (HP Z32, SDR) uses:

   | Question | How to see it |
   |---|---|
   | Is 1.0 normal white? | the patch and the CSS white look the same; a screenshot has equal pixel values |
   | Are sRGB colors the same in both ways? | the same comparison |
   | Does GNOME apply the monitor's ICC profile? | assign a clearly wrong profile in the GNOME settings; does the window change? Set it back afterwards |
   | Does the BT.2020 red differ from sRGB red? | only on a wide-gamut monitor; otherwise "not tested" |

   The present code treats GNOME's default mode as not color managed, and applies the
   monitor profile itself. GTK has no switch for this.
4. Time 100 uploads of a new 3840x2160 float texture, one per frame. Use
   `GDK_DEBUG=frames`, and note the GPU.
5. Compare one real photo with `gtk3-final`, same window size, side by side. The owner should
   look at it.

**Decide**

| Result | Then in M4 |
|---|---|
| Colors right, profile applied by GNOME | sink sends `rec2100-linear` float. No profile code |
| Colors right, profile **not** applied | the core renders to the monitor profile, as today for unmanaged screens. The sink tags the result as sRGB, so that GTK passes it on unchanged. Keep `gui/display_profile.c` |
| GTK changes values in both ways | stop, ask the owner |
| Upload takes more than 8 ms | use half float (`GDK_MEMORY_R16G16B16A16_FLOAT_PREMULTIPLIED`), and measure again |

Use the second row as well if you cannot tell: it is right in more cases.

**Done when:** the table above has an answer for each question, and the owner agrees.

### M3.2 Thumbnail grid

**Question:** is `GtkGridView` fast enough for large libraries?

**Steps**

1. Write a `GListModel` with 100,000 items that creates an item only when asked. An item
   holds only a number.
2. Factory: a `GtkPicture` with a caption and five star icons in a `GtkOverlay`.
3. Pictures come from about 500 real JPEG files, decoded in a `GThreadPool`. `bind` starts the
   load, `unbind` cancels it.
4. Write a `GtkSelectionModel` of your own over a `GtkBitset`. Try click, Ctrl+click,
   Shift+click, Ctrl+A and rubber band. Select all, then change the selection, and look
   for delays.
5. Try three cell sizes: 80, 200 and 500 pixels. Change the size with Ctrl+scroll while
   scrolling.
6. Sort the model in another order (one `items-changed` for everything), and see whether the
   scroll position can be kept on the same image with `gtk_grid_view_scroll_to()`.

**Decide**

| Result | Then in M5 |
|---|---|
| 95% of frames under 16 ms while scrolling quickly | `GtkGridView` |
| Slow only in one respect | write down what to avoid |
| Slow in general | a custom widget with a `snapshot` method that draws visible cells only. Ask the owner first |

**Done when:** the frame times and the notes on rubber band, selection and scroll position are
here.

### M3.3 Shortcuts while a key is held

**Question:** darktable lets you hold a key and scroll, drag or click to change a slider. Today
it grabs the seat. GTK4 cannot do that.

**Steps**

1. Write a window with ten sliders in a scrolled list, a text entry and a menu button.
2. On the window, add in the **capture** phase: a key controller, a scroll controller, a click
   gesture and a motion controller.
3. Rule to try: while a mapped key is down, scroll and movement change the mapped slider, and
   nothing else reacts.
4. Try these cases, on Wayland and on X11 (`GDK_BACKEND=x11`):

   | Case | Expected |
   |---|---|
   | hold `e`, scroll over the list | slider changes, list does not scroll |
   | hold `e`, move the mouse without a button | slider changes |
   | hold `e`, switch to another window, release there, return | the key does not count as held |
   | hold `e` while the text entry has the focus | types "e" |
   | hold `e` with key repeat on | one press only |
   | hold `e` for the pointer leaving the window | the change stops, no error |
   | hold `e` while a popover is open | write down what happens |
   | a German layout and a French layout | the same physical and printed keys as in GTK3 |

**Decide:** which of the present ways to use a shortcut stay possible, and which need a small
change. A lost way needs the owner's agreement.

**Done when:** the table has results for both systems.

### M3.4 Color and HDR on the Mac

Done on 2026-12-22 with GTK 4.24.2 from Homebrew, on a MacBook Pro with an XDR screen.

| Window | Highest headroom the screen reported | Seen by the owner |
|---|---|---|
| GTK4 only | 1.20, the idle value | no visible HDR |
| with a native Metal window added | 8.20 | the native window is clearly HDR |

- **HDR fails.** The GTK library contains no reference to the calls macOS needs, such as
  `wantsExtendedDynamicRangeContent`. No setting changes this.
- **Wide gamut fails.** Red of BT.2020 and red of sRGB looked the same. GTK gives macOS 8-bit
  BGRA surfaces without a color space, in a window set to the display's color space.
- **Decision:** the Mac needs a small native image layer. Prototype in M4.10, finished in M12.
  Until then the Mac shows images limited to sRGB, and too saturated until M12.3 is done.
- GTK prints `gdk_display_link_source_pause` criticals and a `gdk_frame_timings_presented`
  warning there, even in the small program. Ignore exactly these two on macOS.
- The programs are on the Mac, in `~/gtk4-hdr-test`.

- **Plain sRGB colors are wrong too.** `3-red-check.command` shows GTK next to correctly tagged
  reds. The owner saw GTK's sRGB red match the P3 red, while the real sRGB red was duller. So macOS
  takes GTK's pixels as display values, and everything GTK draws is too saturated: thumbnails,
  swatches, gradients and photos. **Solved:** marking the `NSWindow` as sRGB makes them right. The owner
  confirmed it. M12.3 has the code.

## Exit

- Each question has an answer with numbers, and a decision.
- `design.md` is updated if a decision there changed.
