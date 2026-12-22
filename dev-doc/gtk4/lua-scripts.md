# GTK4 refactor: replacing the Lua scripts

The bundled scripts are at commit `0525bf8` of the `third_party/lua-scripts`
submodule: 74 scripts in `contrib` and `official`. The summaries below come
from each script's own description. **Read the script before you replace it.**

## 1. Build these three pieces first

Most scripts are small uses of the same few ideas.

1. **External tool runner.** One background job: export the selection to a
   temporary folder, run a program, import and group the result. Use
   `GSubprocess` with an argument list and never a shell string, because file
   names are untrusted. It needs progress, cancel, clear errors, and a check
   that the program is installed. Each tool is one table entry plus options.
2. **Import and open rules.** A short, fixed list of optional automatic steps
   that run after import or when an image opens. Checkboxes, not a rule
   language.
3. **Export targets.** Use the existing storage module API in
   `src/imageio/storage`.

## 2. Mapping

| Native feature | Scripts it replaces | Built on |
|---|---|---|
| **Edit with...** (GIMP and user-defined editors, re-import the result) | `gimp`, `ext_editor` | tool runner |
| **Merge**: HDR, exposure blend, focus stack, panorama, stack average | `HDRMerge`, `enfuse`, `enfuseAdvanced`, `hugin`, `image_stack` | tool runner |
| **Create Ultra HDR** | `ultrahdr` | tool runner |
| **Dual ISO and burst extraction** | `cr2hdr`, `extract_burst_roll_images` | tool runner, import rules |
| **Suggest tags, recognize faces** | `photils`, `face_recognition` | tool runner |
| **Output sharpening on export** | `RL_out_sharp` | tool runner; use the G'MIC library if it is built in |
| **Export: Immich** | `immich` | storage, libcurl. Keep the `immich\|asset\|` and `immich\|change\|` tags so that earlier uploads are recognized. Keep the API key in `common/pwstorage` |
| **Export: video, PDF, web gallery** | `video_ffmpeg`, `pdf_slideshow`, `selection_to_pdf`, `website_gallery_export` | storage. Extend the existing PDF and gallery modules |
| **Export: track and map files** | `gpx_export`, `kml_export`, `geoJSON_export` | storage |
| **Export style as LUT** | `exportLUT` | styles panel |
| **Geotagging tools** | `geoToolbox`, `clear_GPS` | geotagging panel |
| **Capture time tools** | `image_time` | geotagging panel, next to the existing time offset |
| **Groups**: by time, choose leader, rate group, show only group, remember groups | `AutoGrouper`, `change_group_leader`, `cycle_group_leader`, `jpg_group_leader`, `hif_group_leader`, `rate_group`, `toggle_group_view`, `group_persistence` | selection actions, import rules |
| **Tags**: rename, quick tags, copy and paste, tags from labels, clean up | `rename-tags`, `quicktag`, `copy_attach_detach_tags`, `LabelsToTags`, `delete_long_tags`, `delete_unused_tags` | tag panel |
| **Metadata copy and paste** | `copy_paste_metadata` | metadata panel; check what the history copy panel already does |
| **Select by**: untagged, missing, raw or not, unaltered, duplicates; saved selections | `select_untagged`, `select_non_existing`, `select_raw_non_raw`, `select_unaltered`, `select_duplicates`, `save_selection` | selection menu |
| **Collection shortcuts**: folder of image, label of image, selection as collection, go back | `CollectHelper`, `selection2collection`, `selected_image_visible` | collections panel |
| **Files**: rename, move with folders, show in file manager, copy path, share raw and XMP | `rename_images`, `transfer_hierarchy`, `OpenInExplorer`, `image_path_in_ui`, `share_raw_xmp` | selection actions, `GtkFileLauncher` |
| **Recent files** | `recent_bookmarks` | `GtkRecentManager` |
| **Automatic on import**: camera style, style by EXIF, Fujifilm ratings, import filters, JPEG as preview | `apply_camera_style`, `autostyle`, `fujifilm_ratings`, `import_filters`, `import_filter_manager`, `use_paired_jpg_as_mipmap` | import rules |
| **Automatic in darkroom**: snapshot, straighten, tag modified images | `auto_snapshot`, `auto_straighten`, `auto_tag_modified` | open rules |
| **Crop guides**: passport, harmonic armature | `passport_guide`, `passport_guide_germany`, `harmonic_armature_guide` | `gui/guides.c` |
| **Color profile manager** | `color_profile_manager` | preferences |
| **Library maintenance**: missing files, rebuild thumbnails | `dbmaint`, `regenerate_thumbnails` | preferences |
| **Slideshow music** | `slideshowMusic` | slideshow options |
| **Text overlay from a file or command** | `generate_image_txt` | thumbnail overlay settings |

Do not rebuild:

| Script | Why |
|---|---|
| `scheduler` | only exists to help other scripts |
| `check_for_updates` | it reports upstream releases, which do not apply to a fork. Ask the owner if they want one for the fork |
| `tools/`, `lib/`, most of `examples/` | script management and API demos |

Two of the `examples` are useful: `ai_denoise` and `ai_raw_denoise` should be
covered by the built-in neural restore panel. Check that they are. `x-touch`
is a MIDI mapping; consider shipping it as a shortcut preset.
