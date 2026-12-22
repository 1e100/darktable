#!/usr/bin/env python3
"""A picture of the target design, made of real GTK4 widgets and style.css.

It does nothing. Use it to see sizes, spacing and widget choices, and to compare
your work with. ux.md explains the rules.

    ./sample.py --view lighttable|darkroom|preferences|question [--light] PHOTO...
"""
import argparse
import math
import pathlib

import gi

for name, version in {"Gtk": "4.0", "Gdk": "4.0", "Gsk": "4.0", "Graphene": "1.0"}.items():
    gi.require_version(name, version)
from gi.repository import Gdk, Gio, GLib, Graphene, Gsk, Gtk, Pango  # noqa: E402

PARSER = argparse.ArgumentParser()
PARSER.add_argument("--view", default="darkroom")
PARSER.add_argument("--light", action="store_true")
PARSER.add_argument("--shot", metavar="FILE", help="save a picture and quit")
PARSER.add_argument("--width", type=int, default=1440)
PARSER.add_argument("--text", type=float, default=1, help="text scale")
PARSER.add_argument("photos", nargs="*")
ARGS = PARSER.parse_args()


def add(parent, *children):
    for child in children:
        parent.append(child)
    return parent


def css(widget, *names):
    for name in names:
        widget.add_css_class(name)
    return widget


def hbox(*children, spacing=8):
    return add(Gtk.Box(spacing=spacing), *children)


def vbox(*children, spacing=0):
    return add(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=spacing), *children)


def label(text, *names, grow=False):
    return css(Gtk.Label(label=text, xalign=0, hexpand=grow, ellipsize=Pango.EllipsizeMode.END), *names)


def icon_button(icon, tooltip, kind=Gtk.Button):
    button = css(kind(icon_name=icon, tooltip_text=tooltip, valign=Gtk.Align.CENTER), "flat", "image-button")
    button.update_property([Gtk.AccessibleProperty.LABEL], [tooltip])
    return button


def bar(*children, names=()):
    for child in children:
        child.set_valign(Gtk.Align.CENTER)
    return css(hbox(*children), "bar", "compact", *names)


# --- controls -------------------------------------------------------------

LABEL_WIDTH = 116


def slider(name, position, value, picker=False):
    scale = Gtk.Scale(hexpand=True, draw_value=False, adjustment=Gtk.Adjustment(value=position, upper=1))
    entry = css(Gtk.Entry(text=value, xalign=1, width_chars=8, max_width_chars=8), "value", "numeric")
    end = icon_button("color-select-symbolic", "Pick from the photo", Gtk.ToggleButton) if picker \
        else Gtk.Box(width_request=24)
    title = label(name)
    title.set_size_request(LABEL_WIDTH, -1)
    return css(hbox(title, scale, entry, end, spacing=4), "control")


def choice(name, *options):
    title = label(name)
    title.set_size_request(LABEL_WIDTH, -1)
    drop = Gtk.DropDown.new_from_strings(options)
    drop.set_hexpand(True)
    return hbox(title, drop, Gtk.Box(width_request=24), spacing=4)


def module(name, on=False, opened=False, *controls):
    check = Gtk.CheckButton(active=on, tooltip_text="Switch on or off")
    arrow = Gtk.Image(icon_name="pan-down-symbolic" if opened else "pan-end-symbolic")
    title = label(name, grow=True)
    if opened:
        title.add_css_class("section-title")
    elif not on:
        title.add_css_class("dim-label")
    header = css(hbox(arrow, title), "module-header")
    if opened:
        header.append(icon_button("view-more-symbolic", "Presets, reset, copies and more"))
    header.append(check)
    box = css(vbox(header), "module")
    if opened:
        box.append(css(vbox(*controls, spacing=2), "module-body"))
    return box


def panel(name, body=None):
    arrow = Gtk.Image(icon_name="pan-down-symbolic" if body else "pan-end-symbolic")
    box = css(vbox(css(hbox(arrow, label(name, *(["section-title"] if body else []), grow=True)), "module-header")), "module")
    if body:
        box.append(css(body, "module-body"))
    return box


def facts(*pairs):
    grid = Gtk.Grid(column_spacing=8, row_spacing=4)
    for row, (name, value) in enumerate(pairs):
        title = label(name, "dim-label")
        title.set_size_request(92, -1)
        grid.attach(title, 0, row, 1, 1)
        grid.attach(label(value, "numeric", grow=True), 1, row, 1, 1)
    return grid


def rows(*names, selected=0):
    box = css(Gtk.ListBox(), "background")
    for name, count in names:
        line = css(hbox(label(name, grow=True), label(count, "dim-label", "numeric")), "row")
        box.append(line)
    box.select_row(box.get_row_at_index(selected))
    return box


def sidebar(width, *children):
    scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True)
    scroll.set_child(vbox(*children))
    return scroll, width


# --- photos ----------------------------------------------------------------


def photo(index, fit=Gtk.ContentFit.SCALE_DOWN):
    picture = Gtk.Picture(content_fit=fit, can_shrink=True, hexpand=True, vexpand=True)
    if ARGS.photos:
        picture.set_filename(ARGS.photos[index % len(ARGS.photos)])
    return picture


def photo_frame(index, width, height):
    """the photo is an overlay, so its size never changes the layout"""
    frame = Gtk.Overlay(child=Gtk.Box(width_request=width, height_request=height, hexpand=True), vexpand=False)
    frame.add_overlay(photo(index, Gtk.ContentFit.CONTAIN))
    return frame


class Histogram(Gtk.Widget):
    def __init__(self):
        super().__init__(height_request=112)

    def do_snapshot(self, snapshot):
        w, h = self.get_width(), self.get_height()

        def color(*rgba):
            value = Gdk.RGBA()
            value.red, value.green, value.blue, value.alpha = rgba
            return value
        area = Graphene.Rect()
        area.init(0, 0, w, h)
        snapshot.append_color(color(.12, .12, .12, 1), area)
        for rgb, mid, high in (((.8, .25, .25), .42, .72), ((.25, .7, .25), .5, .85), ((.3, .4, .9), .58, .7)):
            path = Gsk.PathBuilder()
            path.move_to(0, h)
            for x in range(w + 1):
                t = x / w
                path.line_to(x, h - h * high * (math.exp(-((t - mid) / .2) ** 2) + .25 * math.exp(-((t - .85) / .05) ** 2)))
            path.line_to(w, h)
            path.close()
            snapshot.append_fill(path.to_path(), Gsk.FillRule.WINDING, color(*rgb, .55))


def cell_factory(size, caption):
    def setup(_f, item):
        box = vbox(Gtk.Box(), spacing=4)
        box.set_valign(Gtk.Align.START)
        if caption:
            box.append(css(hbox(spacing=4), "caption"))
        item.set_child(box)

    def bind(_f, item):
        index = item.get_position()
        box = item.get_child()
        box.remove(box.get_first_child())
        box.prepend(photo_frame(index, size, size * 3 // 4))
        line = box.get_first_child().get_next_sibling()
        if line:
            while line.get_first_child():
                line.remove(line.get_first_child())
            stars = (3, 0, 4, 5, 0, 2, 0, 1)[index % 8]
            line.append(label("\u2605" * stars, grow=True))
            color = ("", "", "green", "", "red", "", "blue", "")[index % 8]
            if color:
                line.append(css(Gtk.Box(valign=Gtk.Align.CENTER), "color-label", color))
            line.append(label("raw" if index % 3 else "jpeg"))
    factory = Gtk.SignalListItemFactory()
    factory.connect("setup", setup)
    factory.connect("bind", bind)
    return factory


def thumbnails(count, size, selected, columns=30):
    model = Gtk.MultiSelection(model=Gtk.StringList.new([str(i) for i in range(count)]))
    for index in selected:
        model.select_item(index, False)
    return css(Gtk.GridView(model=model, factory=cell_factory(size, True), max_columns=columns), "surround")


# --- views -----------------------------------------------------------------


def lighttable():
    left = sidebar(260,
        panel("Collections", rows(("All photos", "12,480"), ("2026", "3,112"), ("    Iceland", "864"),
                                  ("    Studio", "212"), ("2025", "5,020"), selected=2)),
        panel("Recent"), panel("Tags"))
    actions = Gtk.FlowBox(max_children_per_line=2, min_children_per_line=2, homogeneous=True,
                          column_spacing=4, row_spacing=4, selection_mode=Gtk.SelectionMode.NONE)
    for name in ("Copy edits", "Paste edits", "Group", "Rotate"):
        actions.append(Gtk.Button(label=name))
    export = Gtk.Button(label="Export 2 photos", halign=Gtk.Align.END, margin_top=8)
    right = sidebar(300,
        panel("Information", facts(("File", "mire1.cr2"), ("Taken", "2026-06-14 16:20"), ("Camera", "Canon EOS 5D"),
                                   ("Exposure", "1/200 s, f/8, ISO 1600"), ("Size", "5616 \u00d7 3744"))),
        panel("Actions", actions), panel("Metadata"), panel("Styles"),
        panel("Export", vbox(choice("Format", "JPEG"), choice("Size", "Original"), choice("Profile", "sRGB"),
                             slider("Quality", .92, "92"), export, spacing=2)))
    search = Gtk.SearchEntry(placeholder_text="Search", width_chars=12, max_width_chars=22)
    size = Gtk.Scale(draw_value=False, width_request=110, adjustment=Gtk.Adjustment(value=.4, upper=1))
    tools = bar(search, Gtk.DropDown.new_from_strings(["Any rating"]), Gtk.DropDown.new_from_strings(["Any color"]),
                   Gtk.Button(icon_name="list-add-symbolic", tooltip_text="Add a filter"),
                   label("", grow=True), css(Gtk.Label(label="864 photos, 2 selected"), "dim-label", "numeric"),
                   Gtk.DropDown.new_from_strings(["Capture time"]),
                   icon_button("view-sort-ascending-symbolic", "Reverse the order"), size)
    grid = Gtk.ScrolledWindow(vexpand=True, hexpand=True, child=thumbnails(60, 168, (1, 2)))
    return left, vbox(tools, grid), right


def darkroom():
    left = sidebar(260,
        panel("Navigation", vbox(css(photo_frame(0, -1, 160), "surround"))),
        panel("History", rows(("6  Tone curve", ""), ("5  Color balance", ""), ("4  Exposure", ""), ("3  Crop", ""),
                              ("0  Original", ""))),
        panel("Snapshots"), panel("Masks"), panel("Information"))
    tabs = css(Gtk.Box(homogeneous=False), "linked")
    first = None
    for name in ("Active", "Basics", "Technical", "Grading", "Effects"):
        toggle = Gtk.ToggleButton(label=name, active=name == "Basics", hexpand=True)
        if first:
            toggle.set_group(first)
        first = first or toggle
        tabs.append(toggle)
    curve = [
        module("Exposure", True, True,
               choice("Mode", "Manual", "Automatic"), slider("Exposure", .56, "+0.70 EV", True),
               slider("Black level", .5, "0.0000"), slider("Clipping", .3, "0.010 %")),
        module("White balance", True), module("Color calibration", True), module("Crop", False),
        module("Rotate and perspective", False),
        module("Local contrast", True, True, choice("Mode", "Local laplacian"), slider("Detail", .62, "125 %"),
               slider("Highlights", .5, "100 %"), slider("Shadows", .5, "100 %"), slider("Midtone range", .5, "0.500")),
        module("Tone mapper", True), module("Noise reduction", False), module("Sharpen", False)]
    top = vbox(Histogram(), css(vbox(Gtk.SearchEntry(placeholder_text="Search modules"), tabs, spacing=8), "module-search"))
    top.get_last_child().set_margin_start(8), top.get_last_child().set_margin_end(8)
    top.get_last_child().set_margin_top(8), top.get_last_child().set_margin_bottom(8)
    right_scroll, width = sidebar(340, *curve)
    right = vbox(top, Gtk.Separator(), right_scroll)
    center = photo(0)
    for side in ("top", "bottom", "start", "end"):
        getattr(center, "set_margin_" + side)(16)
    tools = bar(label("mire1.cr2"), label("1/200 s   f/8   100 mm   ISO 1600", "dim-label", "numeric", grow=True),
                   Gtk.ToggleButton(label="Before", tooltip_text="Show the photo without edits"),
                   icon_button("dialog-warning-symbolic", "Show clipped areas", Gtk.ToggleButton),
                   icon_button("view-dual-symbolic", "Second window", Gtk.ToggleButton),
                   Gtk.DropDown.new_from_strings(["Fit", "100 %", "200 %"]), names=["bottom"])
    strip = Gtk.ScrolledWindow(vscrollbar_policy=Gtk.PolicyType.NEVER, child=filmstrip())
    return left, vbox(css(vbox(center), "surround"), tools, strip), (right, width)


def filmstrip():
    model = Gtk.SingleSelection(model=Gtk.StringList.new([str(i) for i in range(30)]))
    view = Gtk.GridView(orientation=Gtk.Orientation.HORIZONTAL, max_columns=1, model=model, factory=cell_factory(112, False))
    return css(view, "surround")


def preferences_window():
    side = css(Gtk.ListBox(vexpand=True), "navigation-sidebar")
    for name in ("General", "Lighttable", "Darkroom", "Processing", "Storage", "Security", "Shortcuts", "AI models"):
        side.append(label(name))
    side.select_row(side.get_row_at_index(3))
    grid = Gtk.Grid(column_spacing=16, row_spacing=8)
    line = 0

    def heading(text):
        nonlocal line
        title = label(text, "heading")
        title.set_margin_top(16 if line else 0)
        grid.attach(title, 0, line, 2, 1)
        line += 1

    def setting(text, widget, note=None):
        nonlocal line
        names = vbox(label(text))
        if note:
            names.append(css(Gtk.Label(label=note, xalign=0, wrap=True, max_width_chars=44), "dim-label", "caption"))
        names.set_hexpand(True)
        names.set_valign(Gtk.Align.CENTER)
        widget.set_halign(Gtk.Align.END)
        widget.set_valign(Gtk.Align.CENTER)
        grid.attach(names, 0, line, 1, 1)
        grid.attach(widget, 1, line, 1, 1)
        line += 1
    heading("Processor")
    setting("Use the graphics card", Gtk.Switch(active=True), "Faster on most computers. Uses OpenCL.")
    setting("Memory to use", Gtk.DropDown.new_from_strings(["Default", "Small", "Large"]), "Needs a restart.")
    heading("New photos")
    setting("Tone mapper", Gtk.DropDown.new_from_strings(["Sigmoid", "AgX", "None"]))
    setting("Correct lens distortion", Gtk.Switch())
    setting("Preview quality", Gtk.DropDown.new_from_strings(["Original", "Half", "Quarter"]),
            "Lower is faster while editing. Exports are not affected.")
    for side_name in ("top", "bottom", "start", "end"):
        getattr(grid, "set_margin_" + side_name)(24)
    search = Gtk.SearchEntry(placeholder_text="Search settings", margin_top=8, margin_start=8, margin_end=8, margin_bottom=8)
    left = vbox(search, side)
    left.set_size_request(200, -1)
    window = Gtk.Window(title="Preferences", default_width=760, default_height=480)
    window.set_child(hbox(left, Gtk.Separator(), Gtk.ScrolledWindow(child=grid, hexpand=True), spacing=0))
    return window


def question_window():
    buttons = hbox(Gtk.Button(label="Cancel"), css(Gtk.Button(label="Move to trash"), "destructive-action"))
    buttons.set_halign(Gtk.Align.END)
    detail = Gtk.Label(label="The files and their edits are moved to the trash. You can restore them from there.",
                       wrap=True, xalign=0, max_width_chars=46)
    box = vbox(label("Move 3 photos to the trash?", "heading"), detail, buttons, spacing=12)
    for side in ("top", "bottom", "start", "end"):
        getattr(box, "set_margin_" + side)(24)
    return Gtk.Window(title="", child=box, resizable=False)


def main_window():
    left, center, right = lighttable() if ARGS.view == "lighttable" else darkroom()
    header = Gtk.HeaderBar()
    header.pack_start(icon_button("sidebar-show-symbolic", "Left sidebar (F9)", Gtk.ToggleButton))
    header.pack_start(Gtk.Button(label="Import"))
    views = css(Gtk.Box(), "linked")
    for name in ("Lighttable", "Darkroom"):
        views.append(Gtk.ToggleButton(label=name, active=name.lower() == ARGS.view))
    views.append(Gtk.MenuButton(label="More"))
    header.set_title_widget(views)
    header.pack_end(icon_button("open-menu-symbolic", "Main menu"))
    header.pack_end(icon_button("sidebar-show-right-symbolic", "Right sidebar", Gtk.ToggleButton))
    for body, width in (left, right):
        css(body, "compact").set_size_request(width, -1)
    window = Gtk.ApplicationWindow(default_width=ARGS.width, default_height=ARGS.width * 5 // 8, title="mire1.cr2")
    window.set_titlebar(header)
    window.set_child(hbox(left[0], Gtk.Separator(), center, Gtk.Separator(), right[0], spacing=0))
    return window


def save(window, app):
    paintable = Gtk.WidgetPaintable.new(window)
    w, h = window.get_width(), window.get_height()
    snapshot = Gtk.Snapshot()
    paintable.snapshot(snapshot, w, h)
    bounds = Graphene.Rect()
    bounds.init(0, 0, w, h)
    window.get_native().get_renderer().render_texture(snapshot.to_node(), bounds).save_to_png(ARGS.shot)
    app.quit()
    return False


def activate(app):
    settings = Gtk.Settings.get_default()
    settings.set_property("gtk-application-prefer-dark-theme", not ARGS.light)
    if ARGS.text != 1:
        settings.set_property("gtk-xft-dpi", int(96 * 1024 * ARGS.text))
    provider = Gtk.CssProvider()
    provider.load_from_path(str(pathlib.Path(__file__).with_name("style.css")))
    Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), provider, 600)
    window = {"preferences": preferences_window, "question": question_window}.get(ARGS.view, main_window)()
    window.set_application(app)
    window.present()
    if ARGS.shot:
        GLib.timeout_add(1500, save, window, app)


APP = Gtk.Application(flags=Gio.ApplicationFlags.NON_UNIQUE)
APP.connect("activate", activate)
APP.run([])
