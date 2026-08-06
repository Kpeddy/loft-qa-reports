#!/usr/bin/env python3
"""Inline screenshots1/*.png referenced in a report HTML as base64 data URIs,
so the file is self-contained and images load anywhere. Downscales to 700px
via `sips` first (if available) to keep the file small.

Usage:  python3 inline_screens.py failure_analysis_184849.html
"""
import base64, pathlib, re, subprocess, sys, tempfile

report = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "failure_analysis_184849.html")
html = report.read_text()
tmp = pathlib.Path(tempfile.mkdtemp())

def encode(rel):
    src = pathlib.Path(rel)
    if not src.exists():
        print("MISSING", rel); return None
    small = tmp / src.name
    # best-effort downscale; fall back to original bytes if sips unavailable/fails
    try:
        subprocess.run(["sips", "-Z", "700", str(src), "--out", str(small)],
                       check=True, capture_output=True)
        data = small.read_bytes()
    except Exception:
        data = src.read_bytes()
    return "data:image/png;base64," + base64.b64encode(data).decode()

seen = {}
def repl(m):
    rel = m.group(1)
    if rel not in seen:
        seen[rel] = encode(rel)
    uri = seen[rel]
    return f'src="{uri}"' if uri else m.group(0)

new, n = re.subn(r'src="(screenshots1/[^"]+\.png)"', repl, html)
report.write_text(new)
print(f"inlined {n} image refs; new size: {len(new)//1024} KB -> {report}")
