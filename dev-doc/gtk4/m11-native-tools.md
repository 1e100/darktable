# M11. Native tools

**Goal:** what the Lua scripts did is built in.

**Read first:** `lua-scripts.md`: it lists each feature, the scripts, and what each is built on. Read the script before
you replace it.

## Tasks

- [ ] **M11.1 Plan this milestone** [review]
- [ ] **M11.2 External tool runner** [review]
- [ ] **M11.3 Edit with..., merge, Ultra HDR**
- [ ] **M11.4 Import and open rules**
- [ ] **M11.5 Selection and group actions**
- [ ] **M11.6 Tags, metadata, geotagging, times**
- [ ] **M11.7 Export targets**
- [ ] **M11.8 Files, recent, maintenance**
- [ ] **M11.9 The rest of the table**

---

### M11.1 Plan this milestone [review]

Go through the table in `lua-scripts.md` with the owner. For each row: wanted now, later, or not. The scripts were
written by many people for many needs; the owner may not want all. Then turn the wanted rows into tasks.

### M11.2 External tool runner [review]

**File:** `src/control/jobs/tool_job.[ch]`, no GTK.

```c
typedef struct dt_tool_t
{
  const char *id;                // "gimp", "hugin", ...
  const char *(*name)(void);
  const char *program;           // looked up in PATH, or a path from the preferences
  const char *format;            // what to export: "tiff", "exr", "original"
  int min_images, max_images;    // max 0: no limit
  // fill args with the program's arguments, one per element, no shell
  void (*arguments)(GPtrArray *args, const GPtrArray *inputs, const char *output,
                    const void *options);
  dt_tool_result_t result;       // new image, changed input files, or none
} dt_tool_t;
```

**Rules**

- Start with `GSubprocess` and a list of arguments. Never build a command line as a string. File names come from strangers.
  A name that starts with `-` must not become an option: use full paths.
- Work in a new folder from `g_dir_make_tmp()`. Delete it afterwards, also after an error.
- Copy results next to the original with a new name. Never overwrite a file.
- Import the result, put it in the group of the original, copy tags and rating.
- Cancel stops the program: first `SIGTERM`, then `SIGKILL` after 5 seconds.
- On an error, show the last lines of its output in a window where they can be copied.
- If the program is not installed, the menu entry is there but insensitive, with a tooltip that says what to install.

**Test** with small shell scripts instead of real tools: success, error, no output, hangs, a file name with spaces, quotes
and a leading `-`.

### M11.3 Edit with..., merge, Ultra HDR

1. **Edit with**: GIMP, and up to ten programs of the user with name, program and format. The result comes back when the
   program ends. If a program returns at once because it was already open, offer "import result" by hand.
2. **Merge**: one window for all, with the method (HDR, exposure blend, focus, panorama, average), and the options of that
   method. Keep the few options that matter; the scripts have dozens.
3. **Ultra HDR**: needs `ultrahdr_app`. Read the script for the steps.
4. Dual ISO, burst extraction: the same runner.

darktable has its own HDR merge (`dt_control_merge_hdr()`) with alignment. Offer it first.

### M11.4 Import and open rules

A page in the preferences with check boxes, each with at most two options. **Not** a language for rules.

| When | Rules |
|---|---|
| after import | style by camera; style by EXIF; Fujifilm ratings; group by time; JPEG as first preview; skip files by type |
| opening in the darkroom | take a snapshot; straighten from the camera's level; tag images that were changed |

Run them in the import job, before the images are shown. A rule that fails logs an error and does not stop the import.

### M11.5 Selection and group actions

Small functions in `common/selection.c` and `common/grouping.c`, each with a test, and entries in the menus: select
untagged, missing files, raw, unaltered, duplicates; save and restore a selection; group by time; choose the leader (raw,
JPEG, HEIF); rate a whole group.

Each is one SQL statement. Look at `catalog_fixture.c` for tests with a library in memory.

### M11.6 Tags, metadata, geotagging, times

| Feature | Notes |
|---|---|
| rename a tag everywhere, delete unused and very long tags | may exist: check the tag panel first |
| copy and paste tags and metadata | history copy may do a part of it |
| quick tags | shortcuts for tags may exist already as actions |
| color labels to tags | one action with a small window |
| clear locations, copy and paste them, altitude | geotagging panel |
| change capture time, set it from the file | next to the time offset |

**Check what exists before you write anything.** Several scripts are older than the features that replaced them.

### M11.7 Export targets

Each is a module in `imageio/storage`. Look at `piwigo.c` for one with login and network, `gallery.c` for one that writes
several files.

1. **Immich**: needs a server to test. Ask the owner. Keep tags `immich|asset|` and `immich|change|`. The API key goes to
   `common/pwstorage`, never into the settings file or a log.
2. **Video**: ffmpeg through the tool runner.
3. **PDF, web gallery**: extend `format/pdf.c` and `storage/gallery.c`.
4. **GPX, KML, GeoJSON**: write with libxml2 and json-glib, not by joining strings.

### M11.8 Files, recent, maintenance

- Rename by pattern (`common/variables.c`), with a preview and undo on error. It changes files and database: write the
  database only after the file was renamed. Sidecars and duplicates go along.
- Move with folders; show in the file manager with `GtkFileLauncher`; copy the path.
- Recent files with `GtkRecentManager`.
- Maintenance: list missing files, and remove them from the library after asking; make thumbnails new.

### M11.9 The rest of the table

What the owner wanted and is not listed above: tag suggestions, face recognition, crop guides, style as LUT, color
profile manager, slideshow music, text overlay, sharpening on export.

## Exit

- Each row in `lua-scripts.md` is marked: done, dropped by the owner, or already existed (with the place).
- Every feature that runs a program was tried with the real one, or is listed as "not tested".
