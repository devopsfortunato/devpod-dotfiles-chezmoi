#!/usr/bin/env -S uv run --script
# /// script
# dependencies = ["matplotlib"]
# ///
"""Render collect_table.py --json output as the article's table image.

  uv run render_table.py TABLE.json OUT.png   (uv installs matplotlib on first use)

Cells prefixed with "*" are the best of their row: bold and green. The JSON's optional title,
subtitle and footer go above and below the table; the last row (Use it for) is taller and bold."""
import json, sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

src, out = sys.argv[1:3]
t = json.load(open(src))
cols, rows = [""] + t["columns"], t["rows"]
n = len(t["columns"])
label_in = 0.6 + 0.13 * max(len(r[0]) for r in rows)  # inches: the longest row label fits unclipped
width = label_in + 2.6 * n
fig, ax = plt.subplots(figsize=(width, 1.0 + 0.4 * (len(rows) + 1)), dpi=160)
fig.subplots_adjust(bottom=0.05)
ax.axis("off")
table = ax.table(cellText=[[c.lstrip("*") for c in r] for r in rows], colLabels=cols, loc="center",
                 cellLoc="center", colLoc="center", colWidths=[label_in / width] + [2.6 / width] * n)
table.auto_set_font_size(False)
table.set_fontsize(11)
height = 0.9 / (len(rows) + 1.4)
for (r, c), cell in table.get_celld().items():
    cell.set_edgecolor("#d0d7de")
    cell.set_height(height * 1.25 if r == len(rows) else height)
    if r == 0:
        cell.set_facecolor("#24292f"); cell.set_text_props(color="white", weight="bold")
        cell.set_height(height * 1.4)
    else:
        cell.set_facecolor("#f6f8fa" if r % 2 else "white")
        if c == 0:
            cell.set_text_props(ha="left", weight="bold" if r == len(rows) else "normal")
            cell._loc = "left"
        elif rows[r - 1][c].startswith("*"):
            cell.set_text_props(weight="bold", color="#0a7d33")
if t.get("title"):
    ax.set_title(t["title"] + ("\n" + t["subtitle"] if t.get("subtitle") else ""), fontsize=14, weight="bold",
                 pad=14)
if t.get("footer"):
    fig.text(0.5, 0.012, t["footer"], ha="center", fontsize=10, color="#57606a")
plt.savefig(out, bbox_inches="tight", facecolor="white")
print(f"wrote {out}")
