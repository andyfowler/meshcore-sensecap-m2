"""Small edits to openHop for the SenseCAP M2.

Run at build time: python3 openhop_tweaks.py <dir containing repeater/> <build id>.
Each edit must match exactly once, so an openHop update that changes the code
fails the build instead of silently dropping the edit. The web app is minified:
its file names and short variable names change with every openHop release, so
the patterns below match those with [\\w$]+ and keep only the stable text.
"""
import re
import sys
from pathlib import Path

lib = Path(sys.argv[1])
build_id = sys.argv[2]
assets = lib / "repeater/web/html/assets"
NAME = r"[\w$]+"  # a minified identifier


def bundle(prefix, pattern):
    hits = [p for p in assets.glob(prefix + "-*.js") if re.search(pattern, p.read_text())]
    if len(hits) != 1:
        sys.exit(f"openhop_tweaks: {pattern[:60]!r} not found in exactly one {prefix}-*.js")
    return hits[0]


def edit(path, pattern, repl):
    s, n = re.subn(pattern, repl, path.read_text())
    if n != 1:
        sys.exit(f"openhop_tweaks: {pattern[:60]!r} matched {n} times in {path.name}, expected 1")
    path.write_text(s)


# Setup wizard: point M2 owners at the right connection card. The card title is
# a translated message in the main bundle, once per language.
idx = bundle("index", r"hat_gpio_based_device:")
for old, new in (("HAT GPIO Based Device", "SenseCAP M2 / other GPIO device"),
                 ("HAT-Gerät über GPIO", "SenseCAP M2 / anderes GPIO-Gerät")):
    edit(idx, r"(hat_gpio_based_device:\{[^`]*?s:`)" + re.escape(old) + "`", lambda m, new=new: m[1] + new + "`")

# Dashboard: don't show the "Plugin manager is unavailable" banner. That service
# isn't part of this image (plugins don't fit in the M2's memory).
pat = r"(" + NAME + r"\.value=)/unavailable\|503/i\.test\(" + NAME + r"\)"
edit(bundle("Dashboard", pat), pat, lambda m: m[1] + "!1")

# Sidebar: show this image's build as a badge on its own line under the
# R:/Core: version badges (there's no room for a third one beside them).
# The row is h(`div`, <row props>, [<R: span>, <Core: span>, <chevron svg>]).
s = idx.read_text()
rows = list(re.finditer(r"(" + NAME + r")\(`div`,(" + NAME + r"),\[\1\(`span`,\{class:" + NAME
                        + r"\(\[`glass-card px-2 py-1 text-xs font-medium rounded border", s))
rows = [m for m in rows if s.find("` R:v`", m.end()) - m.end() in range(0, 400)]
if len(rows) != 1:
    sys.exit(f"openhop_tweaks: found {len(rows)} sidebar version rows, expected 1")
h, props = rows[0][1], rows[0][2]
chevron = "M19 9l-7 7-7-7`},null,-1)]],2))"
end = s.find(chevron, rows[0].end())
if end < 0 or end - rows[0].end() > 1500 or "` Core:v`" not in s[rows[0].end():end]:
    sys.exit("openhop_tweaks: sidebar version row doesn't end with the chevron")
end += len(chevron)
s = (s[:end] + f",{h}(`div`,{{style:{{flexBasis:`100%`}}}},[{h}(`span`,{{class:`glass-card px-2 py-1 "
     "text-xs font-medium rounded border text-content-secondary dark:text-content-muted "
     "border-stroke-subtle dark:border-stroke`,title:`meshcore-sensecap-m2 build`},"
     f"`M2:{build_id}`)])" + s[end:])
idx.write_text(s)
edit(idx, r"(?<![\w$])(" + re.escape(props) + r"=\{class:`flex items-center gap-2`)\}",
     lambda m: m[1] + ",style:{flexWrap:`wrap`}}")
