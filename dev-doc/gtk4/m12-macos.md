# M12. macOS

**Goal:** a Mac app that is complete, shows correct colors, and shows HDR.

**Read first:** `testing.md`, section 5; M3.4, M4.9 and M4.10; `AGENTS.local.md` for access.

Since M4 the Mac was built at the end of each milestone. If that was not done, do it now, and plan more work here.

**Rules on the Mac:** ask before you install, sync or push. HDR is judged by the owner, on the built-in screen.

## Tasks

- [ ] **M12.1 Plan this milestone**
- [ ] **M12.2 Bring the build up to date**
- [ ] **M12.3 Standard colors**
- [ ] **M12.4 Native image layer** [review]
- [ ] **M12.5 HDR**
- [ ] **M12.6 Menu, keys, files**
- [ ] **M12.7 Optional features**
- [ ] **M12.8 App bundle**
- [ ] **M12.9 CI**

---

### M12.1 Plan this milestone

Build and use the app on the Mac for each workflow from M5 to M11. Write down what is wrong. That list is the plan.

### M12.2 Bring the build up to date

All tests and pixel checks run there. Known limits are listed in `testing.md`.

### M12.3 Standard colors

GTK gives macOS pixels without a color space, and macOS shows them as display values. On a P3 screen
every sRGB color is too saturated (seen by the owner on 2026-12-22, see M3.4). This affects thumbnails,
swatches, gradients, icons and the photo in the texture sink.

**The fix is known.** Tell macOS that the window holds sRGB:

```objc
NSWindow *window = (__bridge NSWindow *)gdk_macos_surface_get_native_window(surface);
window.colorSpace = NSColorSpace.sRGBColorSpace;
```

The owner confirmed it on 2026-12-22 on the built-in screen, with `5-match-check.command` in
`~/gtk4-hdr-test`. The test puts native squares on GTK's colors; a square that cannot be seen has the same color.
Without the fix GTK matched P3, with it sRGB.

**Do this right after M4.9**, so that nobody judges colors on the Mac with a wrong display.

**Steps**

1. Put it into one function in `src/ui/platform/macos/`. Call it for every `GtkNative` when it is realized: main
   window, second window, dialogs, and popovers, which have windows of their own.
2. Check what the test did not cover: popovers, moving to another screen, sleep and wake, full screen. If GTK sets its
   own color space again, set ours again on `NSWindowDidChangeScreenNotification`.
3. The window can now show sRGB only. Wide gamut and HDR come from the native image layer (M12.4), which has a color
   space of its own. Test both together: the layer must still show P3 in a window marked as sRGB.
4. Report it to GTK upstream, if the owner agrees.

When you compare colors by eye, let them touch. In separate windows even sRGB and P3 looked the same to the owner.

**Done when:** the match check, done in the app with one of its own colors, gives the same result in the main window, a dialog
and a popover. A thumbnail looks like the same file in Preview.app.

### M12.4 Native image layer [review]

Turn the prototype of M4.10 into a sink:

1. Same interface as the texture sink. No `#ifdef` outside `src/ui/platform`; one function creates the right sink.
2. It must follow the widget: moving, resizing, sidebar, full screen, second window, scale factor, switch of screens.
   No flicker and no lag against the rest of the window.
3. Handles, outlines and popovers stay visible.
4. A window on a normal screen has a headroom of 1, and is color managed all the same.
5. Slideshow, culling and the second window use it too.

### M12.5 HDR

1. Headroom changes with the brightness of the screen, all the time. `dt_headroom_*` decides when to render again.
2. Test images: a photo with a bright sky, with `sigmoid` and with `agx`; a gradient without steps.
3. Show the same exported HDR file in Preview.app, and compare.
4. The owner looks at: brighter than white, no jumps while the headroom changes, equal to the export.

### M12.6 Menu, keys, files

1. Menu bar from the same `GMenu`, with About, Preferences and Quit where a Mac has them.
2. Command instead of Ctrl everywhere, by the helper. Search: `hardcoded-ctrl` must be 0 in `src/ui`.
3. Open by double click in Finder, and by dropping on the Dock icon.
4. Full screen with the green button.
5. Language and number format from the system: `src/osx/osx.mm` has code for that.
6. Passwords: `common/pwstorage/backend_apple_keychain.c` exists. Build and test it.

### M12.7 Optional features

| Feature | On the Mac |
|---|---|
| Print | CUPS is part of macOS |
| Tethering | libgphoto2 from Homebrew; the system may hold the camera (`PTPCamera`) |
| Map | libshumate from Homebrew |
| MIDI, gamepad | PortMidi, SDL2 from Homebrew |
| AI | ONNX Runtime with Core ML |
| OpenCL | works but is deprecated by Apple. Check against the CPU images |

### M12.8 App bundle

1. A Bazel rule that makes `darktable.app`: program, modules, data, libraries, GTK resources, `Info.plist` with file types.
   The old build has scripts for this in `packaging/macosx`, in `gtk3-final`.
2. Change library paths to `@rpath`, and check with `otool -L` that nothing points to `/opt/homebrew`.
3. Test on an account without Homebrew in its path.
4. Ask the owner about signing and notarization. Do not handle certificates or passwords yourself.

### M12.9 CI

A job on a macOS runner: `darktable-cli`, unit tests, the short pixel list. Ask first: macOS minutes can cost money.

## Exit

- Workflows from M5 to M8 work there. Reference images are within the limits of the suite.
- The owner has confirmed colors and HDR on the screen.
- What is missing is listed in `README.md`.
