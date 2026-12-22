#!/usr/bin/env python3
"""Checks for the GTK4 refactor. See dev-doc/gtk4/testing.md.

  check_refactor.py counts            compare pattern counts with the baseline
  check_refactor.py counts --update   store lower counts (never higher ones)
  check_refactor.py build             build //:distribution
  check_refactor.py unit              run all Bazel tests
  check_refactor.py pixels            render the short list of tests
  check_refactor.py pixels --all      render every test
  check_refactor.py pixels --record   save the renders as the exact reference
  check_refactor.py pixels 0001-exposure ...   render only these
  check_refactor.py smoke             start the app in a headless GNOME session
  check_refactor.py quick             counts, build, unit, smoke, pixels
"""

import argparse
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASELINE = ROOT / "tools/check_refactor.json"
SUITE = ROOT / "third_party/integration"
CLI = ROOT / "bazel-bin/darktable-install/bin/darktable-cli"
APP = CLI.with_name("darktable")
CACHE = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache"))
REFERENCE = CACHE / "darktable-refactor/reference"
SCREENSHOT = CACHE / "darktable-refactor/smoke.png"

CORE = ("common", "control", "develop", "imageio")
UI = ("bauhaus", "dtgtk", "gui", "iop", "libs", "ui", "views")

# together these enable every module that has a test
SHORT_LIST = """
0001-exposure 0004-masks 0008-flip-h 0023-channelmixer
0031-globaltonemap-drago 0039-invert 0040-fill-light 0041-localtonemap
0042-zonesystem 0043-dithering-fs 0056-vibrance 0058-defringe
0073-spot-removal 0103-almost-all 0104-legacy-filmic 0135-negadoctor
0144-masks-combine-sum 0152-rgb-primaries 0157-enlarge-canvas
0158-coloreq-no-guided-filter 0160-overlay 0168-lut3d-srgb-pyramid
0176-color-harmonizer 0178-contrast-texture 0179-spektrafilm
0181-external-raster-mask 0191-satcurvergb
""".split()

# two runs of one build can differ in a pixel: seen once in 0058-defringe
STRAY_PIXELS = 10

# tests that fail for a reason outside the code. never add one to hide a change
KNOWN_FAILURES = {
    "0120-blending-rgb-scene-2": "95 scattered pixels differ from the suite's image, cause unknown",
    "0168-lut3d-srgb-pyramid": "needs G'MIC in the Bazel build",
    "0169-lut3d-adobe-trilinear": "needs G'MIC in the Bazel build",
    "0170-lut3d-prophoto-tetrahedral": "needs G'MIC in the Bazel build",
    "0179-spektrafilm": "needs the downloaded spektrafilm data pack",
    "0180-spektrafilm-simple": "needs the downloaded spektrafilm data pack",
}

# name: (folders or None for all of src, pattern)
PATTERNS = {
    "core-includes-ui": (CORE, r'#include "(?:%s)/' % "|".join(UI)),
    "core-includes-gtk": (CORE, r"#include *[<\"](?:gtk|gdk)/"),
    "core-uses-darktable.gui": (CORE, r"\bdarktable\.gui\b"),
    "darktable.develop": (None, r"\bdarktable\.develop\b"),
    "process-events": (None, r"\bdt_gui_process_events\b"),
    "blocking-dialogs": (None, r"\b\w*dialog_run\s*\(|\bdt_gui_show_(?:standalone_)?yes_no_dialog\s*\("),
    "tree-views": (None, r"\bgtk_tree_view_new\w*"),
    "event-boxes": (None, r"\bgtk_event_box_new\b"),
    "gtk-drag": (None, r"\bgtk_drag_\w+"),
    "gtk-container": (None, r"\bgtk_container_\w+"),
    "gtk-box-pack": (None, r"\bgtk_box_pack_\w+"),
    "show-all": (None, r"\bgtk_widget_(?:show_all|set_no_show_all)\b"),
    "widget-destroy": (None, r"\bgtk_widget_destroy\b"),
    "style-context": (None, r"\bgtk_style_context_\w+"),
    "gtk-version-checks": (None, r"\bGTK_CHECK_VERSION\b"),
    "lua-guards": (None, r"\bUSE_LUA\b"),
    "hardcoded-ctrl": (None, r"\bGDK_CONTROL_MASK\b"),
}


def run(*command, **options):
    print("+", " ".join(map(str, command)), flush=True)
    return subprocess.run(command, cwd=ROOT, **options).returncode == 0


def sources():
    for path in sorted((ROOT / "src").rglob("*")):
        relative = path.relative_to(ROOT / "src")
        if path.suffix in (".c", ".cc", ".cpp", ".h", ".m", ".mm") and relative.parts[0] not in ("external", "tests"):
            yield relative, path.read_text(errors="replace")


def measure():
    counts = dict.fromkeys(PATTERNS, 0)
    counts["files-over-1500-lines"] = 0
    for relative, text in sources():
        counts["files-over-1500-lines"] += text.count("\n") > 1500
        for name, (folders, pattern) in PATTERNS.items():
            if folders is None or relative.parts[0] in folders:
                counts[name] += len(re.findall(pattern, text))
    return counts


def check_counts(update=False):
    now = measure()
    limits = json.loads(BASELINE.read_text()) if BASELINE.exists() else {}
    good = True
    for name, count in now.items():
        limit = limits.get(name, count)
        state = "ok" if count == limit else "lower" if count < limit else "TOO HIGH"
        good &= count <= limit
        print(f"{name:26} {count:6}  limit {limit:6}  {state}")
    if update:
        lowered = {name: min(count, limits.get(name, count)) for name, count in now.items()}
        BASELINE.write_text(json.dumps(lowered, indent=2) + "\n")
    elif good and now != limits:
        print("counts went down: run 'counts --update' and stage the JSON file")
    return good


def make_shard(shard):
    """a private copy of the suite, so parallel runs cannot clash"""
    shard.mkdir()
    for item in SUITE.iterdir():
        if item.name == "images":
            shutil.copytree(item, shard / item.name)
        elif item.is_file() and item.name != ".git":
            shutil.copy2(item, shard)
    shutil.copytree(SUITE / "src", shard / "src")
    script = (shard / "run").read_text().replace("/tmp/darktable-test", str(shard / "config"))
    (shard / "run").write_text(script)
    return shard


def render(test, shards):
    """run the suite's own script for one test in a free shard"""
    shard = shards.get()
    shutil.copytree(SUITE / test, shard / test)
    environment = dict(os.environ, DARKTABLE_CLI=str(CLI), XDG_CACHE_HOME=str(shard / "cache"),
                       XDG_CONFIG_HOME=str(shard / "xdg"))
    log = subprocess.run(["bash", "./run", "--disable-opencl", "--disable-timing", test], cwd=shard,
                         env=environment, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout
    changed = changed_pixels(shard, test)
    shards.put(shard)
    # the script exits with 0 even if a test fails, so read what it printed
    delta = re.search(r"Max dE\s*:\s*(\S+)", log)
    passed = re.search(r"^  OK$", log, re.M) is not None
    return passed, delta[1] if delta else "?", changed, shard / test / "output.png", log


def changed_pixels(shard, test):
    reference = REFERENCE / f"{test}.png"
    output = shard / test / "output.png"
    if not reference.exists() or not output.exists():
        return None
    result = subprocess.run([shard / "count-diff-pixels", reference, output], text=True, capture_output=True)
    # the tool prints the number; anything else means the images cannot be compared
    return int(result.stdout) if result.stdout.strip().isdigit() else sys.maxsize


def check_pixels(tests, record):
    if not CLI.exists():
        print("no darktable-cli: run 'build' first")
        return False
    unknown = [test for test in tests if not (SUITE / test).is_dir()]
    if unknown:
        print("unknown tests:", *unknown)
        return False
    # each render uses 4 threads and usually well under 3 GB
    memory = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") // 2**30
    jobs = max(1, min((os.cpu_count() or 4) // 4, memory // 6, len(tests)))
    good = True
    REFERENCE.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="dt-pixels-") as top, ThreadPoolExecutor(jobs) as pool:
        shards = queue.Queue()
        for index in range(jobs):
            shards.put(make_shard(Path(top) / str(index)))
        for test, result in zip(tests, pool.map(lambda test: render(test, shards), tests)):
            passed, delta, changed, output, log = result
            known = KNOWN_FAILURES.get(test)
            if record and output.exists():
                shutil.copy2(output, REFERENCE / f"{test}.png")
                changed = None
            exact = "" if changed is None else f"  {changed} pixels differ from the reference"
            state = "ok" if passed and not known else "FIXED" if passed else "known" if known else "FAIL"
            good &= state in ("ok", "known") and (changed is None or changed <= STRAY_PIXELS)
            print(f"{state:5} {test:44} max dE {delta}{exact}{'  ' + known if known else ''}", flush=True)
            if state == "FAIL":
                print(log)
            if state == "FIXED":
                print("      passes now: remove it from KNOWN_FAILURES")
    return good


# runs inside a private session bus. $1: app, $2: work folder, $3: screenshot
SMOKE = r"""
gnome-shell --headless --wayland --no-x11 --unsafe-mode --virtual-monitor 1920x1080 \
  --wayland-display dt-smoke > "$2/shell.log" 2>&1 &
shell=$!
for i in $(seq 80); do [ -S "$XDG_RUNTIME_DIR/dt-smoke" ] && break; sleep 0.25; done
sleep 2
WAYLAND_DISPLAY=dt-smoke GDK_BACKEND=wayland "$1" --configdir "$2/config" --cachedir "$2/thumbs" \
  --library "$2/library.db" --disable-opencl --conf ui/show_welcome_screen=FALSE "$2/mire1.cr2" > "$2/app.log" 2>&1 &
app=$!
sleep 15
gdbus call --session --dest org.gnome.Shell.Screenshot --object-path /org/gnome/Shell/Screenshot \
  --method org.gnome.Shell.Screenshot.Screenshot false false "$3" > "$2/shot.log" 2>&1
kill -0 $app 2>/dev/null && echo alive > "$2/state"
kill $app; wait $app 2>/dev/null
kill $shell; wait $shell 2>/dev/null
"""


def check_smoke():
    """the app must stay up for 15 seconds without a GTK or GLib warning"""
    if not APP.exists():
        print("no darktable: run 'build' first")
        return False
    SCREENSHOT.parent.mkdir(parents=True, exist_ok=True)
    SCREENSHOT.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory(prefix="dt-smoke-", ignore_cleanup_errors=True) as top:
        work = Path(top)
        environment = {key: value for key, value in os.environ.items()
                       if key not in ("DISPLAY", "WAYLAND_DISPLAY", "DBUS_SESSION_BUS_ADDRESS")}
        for key, name in {"HOME": "home", "XDG_CONFIG_HOME": "home/config", "XDG_CACHE_HOME": "home/cache",
                          "XDG_DATA_HOME": "home/data", "XDG_RUNTIME_DIR": "run"}.items():
            (work / name).mkdir(mode=0o700, parents=True, exist_ok=True)
            environment[key] = str(work / name)
        # a copy, because the app writes a sidecar next to the image
        shutil.copy2(SUITE / "images/mire1.cr2", work)
        environment["GSETTINGS_BACKEND"] = "memory"
        environment["GVFS_DISABLE_FUSE"] = "1"
        subprocess.run(["dbus-run-session", "--", "bash", "-c", SMOKE, "smoke", APP, work, SCREENSHOT], env=environment, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=90)
        log = (work / "app.log").read_text(errors="replace") if (work / "app.log").exists() else ""
        alive = (work / "state").exists()
    bad = [line for line in log.splitlines() if re.search(r"\b(?:G[a-z]+[\w-]*|GLib[\w-]*)-(?:WARNING|CRITICAL|ERROR)\b", line)]
    print("\n".join(bad) if alive else log[-3000:] or "the app did not start")
    print(f"alive: {alive}, warnings: {len(bad)}, screenshot: {SCREENSHOT if SCREENSHOT.exists() else 'none'}")
    return alive and not bad


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("check", choices=["counts", "build", "unit", "pixels", "smoke", "quick"])
    parser.add_argument("tests", nargs="*")
    parser.add_argument("--update", action="store_true")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    tests = args.tests or (sorted(path.name for path in SUITE.glob("[0-9]*")) if args.all else SHORT_LIST)
    steps = {
        "counts": lambda: check_counts(args.update),
        "build": lambda: run("bazelisk", "build", "//:distribution"),
        "unit": lambda: run("bazelisk", "test", "//..."),
        "pixels": lambda: check_pixels(tests, args.record),
        "smoke": check_smoke,
    }
    names = ["counts", "build", "unit", "smoke", "pixels"] if args.check == "quick" else [args.check]
    results = {name: steps[name]() for name in names}
    print("\n" + "\n".join(f"{name}: {'passed' if passed else 'FAILED'}" for name, passed in results.items()))
    return 0 if all(results.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
