---
name: scene-video
description: Use for rendering comparison videos of generated HTML scene benchmarks — side-by-side or 2x2-grid screen recordings of scenebench/peakbench/gauntlet outputs with lane labels.
---

# Scene video

Turn animated single-file HTML scenes (the scene gauntlet / peakbench outputs) into one comparison
video: every lane renders in its own headless-Chromium pane on a shared frame grid, ffmpeg composes the
panes side by side (or in a 2x2 grid for four lanes) and stamps each pane with its lane label.

## Requirements

Workstation only (the Spark has no Chromium): `chromium`, `ffmpeg`, and playwright's Chromium build.
If `~/.cache/ms-playwright` has no build matching the pip playwright version, install it once:
`uv run --with playwright python -m playwright install chromium`.
Any font bold sans for labels; auto-discovered. Scenes that import a CDN (three.js in `gummy`) need
network at capture time.

## Usage

```bash
S=~/.agents/skills/scene-video
uv run --with playwright python $S/scripts/make_video.py gummy-tf1-vs-default.mp4 \
  -l tf1=~/q38-campaign/results/tf1-scenes/scenes/gummy-r1.html \
  -l default=~/q38-campaign/results/default-scenes/scenes/gummy-r1.html \
  --seconds 8 --fps 30 --pane 960x600 --settle 2
```

- `-l LABEL=FILE` per lane (label defaults to the file's parent directory name); 1-4 lanes.
- `--stat LABEL=TEXT` burns a stats card (top-left, under the lane name) into that pane — pass the lane's
  measured numbers from `scenes.json`; `--from-scenes DIR --scene NAME --run N` builds lanes+stats straight
  from scenebench results dirs.
- Capture is CDP screencast: frames arrive as the page renders (true playback speed at any resolution;
  ~30 fps at 1280x720@2x on this workstation). `--fps` is the output grid; `--pane WxH` viewport per lane
  (captured at devicePixelRatio 2 and lanczos-downscaled, so text stays sharp); `--grid` forces 2x2
  (automatic at 4 lanes); `--settle` seconds for rAF/shaders before capture; `--crf` 18 / `--preset medium`
  defaults. Scenes importing a CDN (three.js in `gummy`) need network at capture time.

Output: H.264 MP4, `yuv420p`, faststart; two lanes at 1280x720 stack to 2560x720.

## Campaign recipes

Pull the artifacts from the Spark first, then render locally:

```bash
mkdir -p /tmp/scenes && scp -r spark:'~/q38-campaign/results/{tf1-scenes,default-scenes}/scenes' /tmp/scenes/
# one video per scene; title = model + the two recipes being compared (same model, different recipes)
for s in fish pasture gummy; do
  uv run --with playwright python $S/scripts/make_video.py $s-tf1-vs-default.mp4 \
    --from-scenes /tmp/scenes/tf1-scenes /tmp/scenes/default-scenes --scene $s --run 1 \
    --title "Qwen3.8-Flash-Next · TensorFold Zig (tf1) vs vLLM default (FP4 recipe) — $s"
done
```

Every answer exists in 3 runs per lane; pick the run to feature by eye (html_ok / finish_reason are in
`results/<lane>/scenes.json`), or cut all runs into separate clips. peakbench texts live inside
`results/<lane>/peakbench.json` under `texts` — dump one to a file first. Publish only with the lane
labels that are already public; the borrowed fish/pasture prompts themselves stay out of published text
(their repo has no license).
