# M1. Delete

**Goal:** remove what we do not keep, so that nobody ports it. The GTK3 app still
works at the end.

**Read first:** the "Decisions" in `GTK4_REFACTOR.md`; `survey.md`, section 6.1.

**Rule for the whole milestone:** if a deletion changes a pixel, it was not only a
deletion. Stop.

## Tasks

- [ ] **M1.1 Lua: glue code outside `src/lua`**
- [ ] **M1.2 Lua: the rest**
- [ ] **M1.3 Fixed module groups**
- [ ] **M1.4 Remove the group editor and quick access panel**
- [ ] **M1.5 Themes and look options**
- [ ] **M1.6 Panel position options**
- [ ] **M1.7 GTK3 code for macOS**
- [ ] **M1.8 Unreferenced functions**
- [ ] **M1.9 Unused preferences**
- [ ] **M1.10 Image loader duplicates**
- [ ] **M1.11 Documentation and translations**

---

### M1.1 Lua: glue code outside `src/lua`

The build defines `USE_LUA`, so this step removes the code between the guards. For
`#ifdef USE_LUA ... #else ... #endif`, keep the `#else` part.

**Files**, with the lines of the guards at the start of the project:

| Folder | Files |
|---|---|
| common | `collection.c` 39, 2875; `darktable.c` 137, 406, 1023, 1068, 1259, 1700, 2003, 2591, 2770, 2809; `dbus.c` 25, 37, 50, 96, 134; `film.c` 42; `grouping.c` 28, 49, 107, 136, 184; `image.c` 47, 2477 |
| control | `jobs/control_jobs.c` 3146, 3198; `jobs/film_jobs.c` 246 |
| develop | `develop.c` 50, 1038 |
| gui | `accelerators.c` 1394, 4301; `preferences.c` 46, 783, 802 |
| imageio | `imageio.c` 93, 1525; `imageio_module.c` 87, 112, 222, 234; `imageio_module.h` 28 |
| imageio/format | `avif.c` 158, `exr.cc` 94, `heif.c` 136, `j2k.c` 102, `jpeg.c` 528, `jxl.c` 62, `pdf.c` 124 to 186, `png.c` 735, `tiff.c` 852, `webp.c` 96, `xcf.c` 325 |
| imageio/storage | `disk.c` 606, `gallery.c` 637, `latex.c` 442 |
| libs | `collect.c` 4552; `image.c` 41, 684; `import.c` 54 to 2466; `lib.c` 500; `lib.h` 30; `metadata_view.c` 43 to 1652; `select.c` 30, 89, 176; `snapshots.c` 1445, 1738 |
| libs/tools | `global_toolbox.c` 117 to 1182; `lighttable.c` 648 |
| views | `darkroom.c` 71 to 4253; `lighttable.c` 49, 390, 661; `map.c` 292 to 837; `view.c` 162; `view.h` 40 |

**Steps**

1. Work one folder at a time, one commit each. Build after each.
2. In the image formats, only the calls to `luaA_*` and
   `dt_lua_register_module_member()` go. The module's `init()` stays if anything
   else is in it.
3. In `dbus.c`, remove the `Lua` method and the `LuaEnabled` property, including
   from the XML text.
4. After removing a guard, check whether a function, variable or include is now
   unused. The compiler warns about static functions only.

**Done when:** the count `lua-guards` is 0 outside `src/lua`, and `quick` passes.

### M1.2 Lua: the rest

**Needs:** M1.1.

**Steps**

1. `dt_init()` has a last parameter `lua_State *L`. Remove it, and the argument in
   its callers: `main.c`, `cli/main.c`, `cltest/main.c`, `generate-cache/main.c`,
   `mcp/main.c`, `tests/variables.c`, `test_flexi_presets.c`,
   `test_colorin_rgb.c`, `catalog_fixture.c`. `darktable.h` includes `lua/lua.h`.
2. Remove `darktable.lua_state`, the option `--luacmd`, and `actions_lua` in
   `control.h`. A shortcut file may still have lines that start with `lua/`.
   Loading them must not print an error.
3. Delete `src/lua`, `src/external/lua`, `src/external/LuaAutoC`, `data/lua`,
   `data/luarc`, `src/tests/unittests/lua`, `src/tests/unittests/ai/test_ai_api.lua`,
   `tools/lua_doc`, `tools/diff_lua_api.lua`.
4. Remove the submodule: `git submodule deinit third_party/lua-scripts` and
   `git rm third_party/lua-scripts`. `lua-scripts.md` names the commit to read the
   scripts from.
5. In Bazel, remove: `USE_LUA` from `DEFINES`, the targets `lua` and `luaautoc`,
   their use in `module_headers`, the globs in `core`, `data/lua/**`, `data/luarc`
   and `third_party/lua-scripts` in `distribution`, and `lua` in `system.bzl`.
6. Remove the Lua lines from the `--version` output in `darktable.c`.
7. Remove the Lua files from `po/POTFILES.in`.

**Done when:** `git grep -il lua -- src bazel data BUILD.bazel MODULE.bazel` finds
only words such as "evaluation" and foreign text. An old `shortcutsrc` with a
`lua/` line loads quietly.

### M1.3 Fixed module groups

Replace the configurable groups with fixed ones. See `design.md`, section 6.3.

**Files:** `src/libs/modulegroups.c`; new `src/develop/module_groups.[ch]`.

**Steps**

1. Create one table from operation name to tab. It is plain data, without GTK:

   | Tab | Modules |
   |---|---|
   | technical | `agx`, `ashift`, `basecurve`, `bilateral`, `cacorrect`, `cacorrectrgb`, `colorchecker`, `colorin`, `colorout`, `colorreconstruct`, `crop`, `demosaic`, `denoiseprofile`, `dither`, `enlargecanvas`, `exposure`, `filmicrgb`, `flip`, `hazeremoval`, `highlights`, `hotpixels`, `lens`, `lut3d`, `negadoctor`, `nlmeans`, `profile_gamma`, `rasterfile`, `rawdenoise`, `rawprepare`, `scalepixels`, `sigmoid`, `spektrafilm` |
   | grading | `channelmixerrgb`, `colorbalance`, `colorbalancergb`, `colorcontrast`, `colorcorrection`, `colorequal`, `colorharmonizer`, `colorize`, `colorzones`, `graduatednd`, `primaries`, `rgbcurve`, `rgblevels`, `satcurvergb`, `shadhi`, `splittoning`, `temperature`, `tonecurve`, `toneequal`, `velvia` |
   | effects | `atrous`, `bilat`, `bloom`, `blurs`, `borders`, `censorize`, `colormapping`, `contrastntexture`, `diffuse`, `grain`, `highpass`, `liquify`, `lowlight`, `lowpass`, `monochrome`, `overlay`, `retouch`, `sharpen`, `soften`, `vignette`, `watermark` |
   | basics (also in their own tab) | `exposure`, `temperature`, `channelmixerrgb`, `crop`, `ashift`, `flip`, `agx`, `sigmoid`, `filmicrgb`, `bilat`, `denoiseprofile`, `sharpen`, `lens` |

   This follows the flags in each `default_group()`. The first three grading
   entries that have no such flag (`channelmixerrgb`, `colorequal`,
   `colorharmonizer`) are our choice.
2. The tab **active** shows modules that are switched on. It is not in the table.
3. Never in a tab, unless switched on in the current image, then in "active" and in
   their own group: the 16 modules with `IOP_FLAGS_DEPRECATED` (named in M7.8), and `defringe`. Their
   group comes from `default_group()`. `defringe` puts the deprecated flag into
   `default_group()` instead of `flags()`, which looks like a mistake. Do not fix it:
   the flag also decides what is copied with the history. Only treat it as
   deprecated here.
4. Never shown: modules with `IOP_FLAGS_HIDDEN`.
5. Write a unit test: every operation in `IOPS` in `bazel/sources.bzl` that is
   neither hidden nor deprecated is in exactly one of the three groups.
6. Let the existing functions `_lib_modulegroups_test()` and
   `_lib_modulegroups_test_visible()` use the table. Leave the editor in place for
   now.

**Done when:** the test passes, and the darkroom shows the five tabs with the right
modules.

### M1.4 Remove the group editor and quick access panel

**Needs:** M1.3.

**Files:** `src/libs/modulegroups.c` (4,473 lines; about 600 should remain),
`develop.[ch]`, `imageop.c`, `accelerators.c`, `global_toolbox.c`,
`common/presets.c`.

**Steps**

1. In `modulegroups.c`, delete everything named `_manage_*`, `_basics_*`,
   `_preset_*`, `_presets_*`, `manage_presets()`, `get_params()`, `set_params()` and
   `legacy_params()`. Keep: the tab buttons, search, visibility, the "cycle groups"
   action, and the proxy functions `set`, `get`, `get_activated`, `test`,
   `test_visible`, `switch_group`, `update_visibility`.
2. Delete `dt_dev_modulegroups_basics_module_toggle()` and its proxy field. Callers:
   `global_toolbox.c` about lines 910 and 1019, `accelerators.c` about line 1334
   with the "add to quick access" tooltips.
3. `dt_dev_modulegroups_test_activated()` returns true unless quick access is open.
   It is now always true. Remove it and simplify its callers: `darkroom.c` (7
   places), `pixelpipe_hb.c`, `imageop.c`, `accelerators.c`, `crop.c`, `ashift.c`.
   **Careful:** `pixelpipe_hb.c` decides with it what the pipe renders. Read that
   condition twice.
4. Remove `DT_MODULEGROUP_BASICS` and code that compares with it.
5. Remove the preference keys with `modulegroups` in their name.
6. Presets of the library module `modulegroups` may be in the user's database. Leave
   them there, and do not list them. `common/presets.c` about line 1877 excludes
   `modulegroups` in an SQL list. **Keep that entry**: old databases have such rows.

**Done when:** the editor is gone from all menus, `modulegroups.c` is under 800
lines, and a smoke run with an old `darktablerc` that has
`plugins/darkroom/modulegroups_preset` shows no warning.

### M1.5 Themes and look options

**Files:** `src/gui/gtk.c`, `gtk.h`, `preferences.c`, `welcome.c`,
`src/bauhaus/bauhaus.c`, `data/themes/`, `data/darktableconfig.xml.in`.

**Steps**

1. Keep one look until M4: `darktable-elegant-grey.css` with `darktable.css` and
   `darktable-icons.css`, plus the chunks that the current defaults load. Merge them
   into one file, `data/darktable.css`. Delete the rest of `data/themes`.
2. In `gtk.c`, reduce `dt_gui_load_theme()` to loading that file. Remove the user
   CSS, accent, border, header and condensed parts.
3. Remove the look options from the preferences dialog, all callbacks from
   `usercss_callback` to `usercss_dialog_callback`, and the theme question in the
   welcome dialog.
4. Remove these keys and every use: `ui_last/theme`, `themes/usercss`,
   `themes/rounded-header`, `themes/condensed`, `themes/accent-color`,
   `themes/focused-module-border`, `themes/expanded-module-border`,
   `use_system_font`, `font_size`, `screen_dpi_overwrite`. Fonts and scale come from
   the system.
5. `bauhaus.c` reads `themes/condensed` in two places. Use the "false" value.
6. `test_flexi_styling` reads `data/themes/darktable.css`. Change its path and the
   `data` entry in `bazel/tests.bzl`.

**Done when:** the smoke screenshots look like the reference in the grey theme.

### M1.6 Panel position options

**Files:** `src/views/view.c` about line 365, `src/libs/histogram.c` about line 66,
`src/develop/masks_gui_panel_host.c`, `src/gui/gtk.c`.

**Steps**

1. Remove `plugins/darkroom/panel_swap`: left stays left.
2. Remove `plugins/darkroom/histogram/panel_position`: always right.
3. **Do not touch** `plugins/darkroom/blend/masks_panel_position`. The mask panel is
   rewritten in M8, and unpicking its three positions now is wasted work. Set the
   default to the utility module position and remove only the option from the UI.
4. `test_flexi_panel.c` sets these keys. Adjust or remove the affected cases.

**Done when:** the keys are gone from `darktableconfig.xml.in`, and all checks pass.

### M1.7 GTK3 code for macOS

**Steps**

1. Delete `src/gui/presenter_quartz.m` and its hooks in `presenter.c`. `gtk3-final`
   keeps it as a reference for M12.
2. Remove the blocks under `#ifdef GDK_WINDOWING_QUARTZ`: 106 mentions, most in
   dialogs that call `dt_osx_disallow_fullscreen()`. In `src/osx/osx.mm`, keep
   functions that do not touch GTK windows.
3. Keep every `__APPLE__` and `_WIN32` block that is not about the GUI.

**Done when:** `git grep GDK_WINDOWING_QUARTZ -- src` finds nothing.

### M1.8 Unreferenced functions

These 95 public functions have no caller in the source without Lua and tests. A
text scan found them, so **check each one**: it may be used through a macro, a plug-in
table or a test.

| File | Functions |
|---|---|
| `ai/backend_common.c` | `dt_ai_get_model_count`, `dt_ai_model_attribute_double`, `dt_ai_tensor_element_count`, `dt_ai_backend_cache_invalidate_all` |
| `ai/backend_onnx.c` | `dt_ai_get_input_type`, `dt_ai_get_output_type` |
| `common/ai_models.c` | `dt_ai_models_download_default`, `dt_ai_models_download_all`, `dt_ai_models_install_from_repository`, `dt_ai_models_set_enabled`, `dt_ai_models_get_spatial_dims`, `dt_ai_registry_get_env` |
| `common/cache.c` | `dt_cache_contains` |
| `common/collection.c` | `dt_collection_params`, `dt_collection_set_film_id`, `dt_collection_get_nth`, `dt_collection_image_offset` |
| `common/colorspaces.c` | `dt_colorspaces_cygm_apply_coeffs_to_rgb` |
| `common/dbus.c` | `dt_dbus_connected` |
| `common/film.c` | `dt_film_open_recent`, `dt_film_get_image_ids`, `dt_film_get_folder`, `dt_film_get_nth_image`, `dt_film_count`, `dt_film_get_nth` |
| `common/grouping.c` | `dt_grouping_get_members` |
| `common/history.c` | `dt_history_check_module_exists_list` |
| `common/image.c` | `dt_image_get_nth`, `dt_image_basic`, `dt_image_import_lua` |
| `common/imagebuf.c` | `dt_iop_image_add_const`, `dt_iop_image_sub_image`, `dt_iop_image_copy_benchmark`, `dt_iop_image_copy_configure` |
| `common/import_session.c` | `dt_import_session_ref`, `dt_import_session_unref`, `dt_import_session_import` |
| `common/iop_group.c` | `dt_iop_get_group` |
| `common/iop_order.c` | `dt_ioppr_get_iop_order_last`, `dt_ioppr_is_iop_before`, `dt_ioppr_print_module_iop_order`, `dt_ioppr_print_history_iop_order` |
| `common/map_locations.c` | `dt_map_location_sort` |
| `common/metadata.c` | `dt_metadata_get_key`, `dt_metadata_get_key_by_subkey` |
| `common/opencl.c` | `dt_opencl_unified_memory` |
| `common/selection.c` | `dt_selection_free` |
| `common/styles.c` | `dt_styles_count`, `dt_styles_get_nth_name`, `dt_styles_get_item_list_as_string`, `dt_styles_get_by_name` |
| `common/tags.c` | `dt_tag_new_from_gui`, `dt_tag_get_nth_image`, `dt_tag_get_tag_ids`, `dt_tag_count_tags`, `dt_tag_get_nth_tag`, `dt_tag_get_recent_used` |
| `common/variables.c` | `dt_variables_reset_sequence` |
| `control/conf.c` | `dt_conf_get_and_sanitize_int64`, `dt_conf_expand_default_dir` |
| `control/control.c` | `dt_control_draw_endmarker` |
| `control/jobs.c` | `dt_control_job_get_view_creator`, `dt_control_job_get_progress` |
| `develop/blend_gui.c` | `dt_masks_model_group_solo_suppressed` |
| `develop/develop.c` | `dt_dev_get_history_item` |
| `develop/frame.c` | `dt_frame_format` |
| `develop/imageop.c` | `dt_iop_gui_get_widget`, `dt_iop_get_colorout_module` |
| `develop/imageop_math.c` | `dt_iop_clip_and_zoom_8` |
| `develop/masks/masks.c` | `dt_masks_reset_show_masks_icons`, `dt_masks_form_move` |
| `develop/preview_data.c` | `dt_preview_data_set_hash` |
| `gui/color_picker_proxy.c` | `dt_color_picker_toggle` |
| `gui/gtk.c` | `dt_gui_translated_key_state`, `dt_ui_container_foreach`, `dt_ellipsize_combo`, `dt_gui_container_num_children` |
| `gui/guides.c` | `dt_guides_add_guide` |
| `gui/hist_dialog.c` | `dt_gui_hist_dialog_init` |
| `gui/import_metadata.c` | `dt_import_metadata_reset` |
| `gui/preferences.c` | `dt_gui_preferences_string_update` |
| `gui/presets.c` | `dt_gui_presets_update_av`, `dt_gui_presets_update_tv`, `dt_gui_presets_update_fl` |
| `imageio/imageio.c` | `dt_imageio_to_fractional` |
| `imageio/imageio_module.c` | `dt_imageio_remove_storage` |
| `libs/lib.c` | `dt_lib_presets_duplicate`, `dt_lib_gui_get_expanded`, `dt_lib_reset_preset_label` |
| `views/view.c` | `dt_view_set_selection`, `dt_view_toggle_selection`, `dt_view_collection_update`, `dt_view_filtering_set_sort`, `dt_view_tethering_get_job_code` |
| `win/win32_print.c` | `dt_get_quality_list` |

**Steps**

1. For each file: search the name in `src`, `tests`, `tools` and `BUILD.bazel`. If
   only the definition and the declaration remain, delete both.
2. Skip a function that is one half of a pair in use, for example a `get` whose `set`
   is used, if keeping it makes the interface easier to understand. Keep
   `dt_frame_format()`: M2 needs it.
3. `dtgtk` and `bauhaus` also have unused functions. Skip them: M5 replaces both.
4. Repeat the search once: deleting functions makes others unused.

**Done when:** everything builds and all checks pass. List in the log what you kept
and why.

### M1.9 Unused preferences

93 of 618 keys in `data/darktableconfig.xml.in` do not appear in the source.

| Keys | What to do |
|---|---|
| `clplatform_*` | **keep**, the name is built at run time |
| `plugins/lighttable/collect/*`, `plugins/lighttable/filtering/*`, `plugins/lighttable/recentcollect/line*` | **keep**, numbered at run time |
| `plugins/lighttable/metadata/*_text_height`, `lighttable/ui/preview/*_visible` | **keep**, built at run time in `libs/metadata.c` and `gui/gtk.c` |
| `ui_last/*_dialog_width`, `ui_last/*_dialog_height` | check `dt_gui_dialog_restore_size()`, probably built at run time |
| `ui_last/expander_*` (5), `ui_last/import_last_*` (4), `plugins/collection/rating_comparator`, `plugins/collection/colors_filter`, `plugins/lighttable/draw_group_borders`, `plugins/darkroom/spots/*` (4), `plugins/darkroom/masks/heightview` | likely unused; delete after one more search |

**Done when:** a smoke run prints no message about an unknown key.

### M1.10 Image loader duplicates

`imageio_gm.c` and `imageio_im.c` load files through GraphicsMagick and ImageMagick.
Bazel builds neither.

**Steps**

1. List the formats that only they can open. Compare with the loaders in
   `BUILD.bazel` (`IMPORTERS`) and `imageio.c`.
2. Tell the owner the list. Recommend deleting both if only rare formats are lost.

**Done when:** the owner decided, and at most one of the files is left.

### M1.11 Documentation and translations

**Steps**

1. Delete `dev-doc/Quick_Access_Panel.md`. Shorten `dev-doc/Module_Groups.md` to the
   fixed groups.
2. Remove Lua from `README.md`, `doc/man/*.pod`, `dev-doc/Catalog_Access.md`,
   `dev-doc/GUI_Threading.md` and `dev-doc/introspection.md`.
3. Remove help links for deleted features from `common/usermanual_url.c`, for example
   `modulegroups`.
4. Remove deleted files from `po/POTFILES.in`. Do not edit the `.po` files by hand.

**Done when:** a search for each deleted feature finds nothing outside
`RELEASE_NOTES.md` and this plan.

## Exit

- `quick` and `pixels --all` pass. No pixel changed.
- The GTK3 app works. Try by hand: import, edit, export, map a shortcut.
- Write the new line count of `src` into the log.
