# M10. Remaining views

**Goal:** slideshow, tethering, print, map and `darktable-chart` are back.

M10 and M11 may swap. The tasks here do not depend on each other.

**Read first:** `ux.md`; the finished lighttable and darkroom in `src/ui/views`.

## Tasks

- [ ] **M10.1 Plan this milestone**
- [ ] **M10.2 Slideshow**
- [ ] **M10.3 Print**
- [ ] **M10.4 Tethering**
- [ ] **M10.5 Map**
- [ ] **M10.6 `darktable-chart`**

---

### M10.1 Plan this milestone

Reread the old files in `src/old_ui`, correct this file, list each view's actions, and ask the owner what hardware there
is for testing: printer, camera.

### M10.2 Slideshow

`slideshow.c` (784 lines). Use the image view and its sink. Render the next image ahead. Keys: next, back, pause, faster,
slower. Hide the pointer after some seconds. Keep the computer awake with `gtk_application_inhibit()`.

It is the smallest view: do it first.

### M10.3 Print

`views/print.c` (390 lines), `libs/print_settings.c` (4,094), `common/cups_print.c`, `common/printing.c`.

**Steps**

1. Layout logic (page, margins, boxes, alignment, grid) is in `common/printing.c`. Test it without GTK.
2. The page in the center is a `GtkDrawingArea` with boxes to drag.
3. Settings: printer, paper, medium, profile, intent, borders, style. Presets stay compatible.
4. Printing goes through CUPS with color management off in the printer, as today. **Do not** change to
   `GtkPrintOperation`: it would lose the control over color. Flatpak is not a target.
5. Test with a printer that writes a PDF ("cups-pdf"). Ask before you install it.

### M10.4 Tethering

`views/tethering.c` (704), `libs/camera.c` (822), `libs/live_view.c` (800), `common/camera_control.c`.

**Steps**

1. `camera_control.h` uses `GdkPixbuf` for live view. Give out plain bytes with a size instead.
2. View: last picture in the center, or live view with zoom and focus steps.
3. Panel: properties of the camera, trigger, bracket, delay, sequence.
4. Import from a camera is part of the import window of M5.12.
5. Without a camera, gphoto2 has a virtual camera driver only if it was built for it. If there is none, say
   "not tested", and ask the owner for a test with a list of steps.

### M10.5 Map

`views/map.c` (3,616 lines) uses osm-gps-map, which is GTK3. Use **libshumate**. Do not translate `map.c`.

| Need | In libshumate |
|---|---|
| map with zoom and pan | `ShumateSimpleMap` |
| images as thumbnails on the map | `ShumateMarkerLayer` with our widget in a `ShumateMarker` |
| GPX track, borders of places | `ShumatePathLayer`; filled areas need a layer of your own |
| tile sources | `ShumateRasterRenderer` with a URL template |
| cache for tiles, offline | built in |

**Steps**

1. Logic without GTK, with tests: grouping of near images (the DBSCAN code in `map.c`), selection of images in a
   region. The SQL moves to `catalog`.
2. Markers: thumbnail with a count. Click shows the group, double click opens it, drag moves the images.
3. Drop from the filmstrip sets a location. Undo works.
4. Panels: `location.c` (817, search by name through a web service), `map_locations.c` (1,031, saved places as
   tags), `map_settings.c` (160, tile source).
5. The preview in the geotagging panel.
6. **Network:** the location search and the tiles send requests to foreign servers. Send a general user agent. Check which
   tile sources of the old list still exist and what their terms demand. Show the attribution on the map.

### M10.6 `darktable-chart`

`src/chart`, 3,500 lines, of which `main.c` has 1,959. A separate program that makes a style from a photo of a color
chart.

**Steps**

1. Bazel target with `core_deps` and GTK4. The calculation (`thinplate.c`, `deltaE.c`, `tonecurve.c`, `colorchart.c`)
   needs no change.
2. New window with three steps: images, assignment of the patches, result as a table (list from M5.6).
3. Test the calculation: the same input gives the same style file as `gtk3-final`. Ask the owner for a photo of a chart;
   otherwise make an image from the chart's own values.

## Exit

- The "switched off" list in `m04-switch.md` is empty.
- `src/old_ui/views` is deleted.
