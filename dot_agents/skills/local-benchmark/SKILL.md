---
name: local-benchmark
description: Use when benchmarking a local LLM serving setup (vLLM, Flare or another engine) on the DGX Spark, comparing setups, or building the README/article comparison table.
---

# Local benchmark

One protocol for every local model and serving setup, so each result lands in the same comparison table as
the Qwen3.8 README and X article. A setup is engine + version + flags + checkpoint; each setup gets one
label `X`.

## Rules

- One Spark, one setup at a time, back to back. Thinking off, temperature 0. Serve on `127.0.0.1:8000` under
  the checkpoint's repo id (`--served-model-name`).
- Same weights before comparing quality: when engines resolve different repos or revisions, compare the HF
  snapshots by content hash (the cache names blobs by hash). Flare `47581cc` loaded
  `local-inference-lab/Qwen3.8-Flash-Next-NVFP4-MXFP8-CSF-QAD@dc5b8ab2`, byte-identical to
  `nvidia/Qwen3.8-Flash-Next-FP4-Local@b9ce18a6`; check the export log's `Resolve checkpoint` line.
- Every speed number needs a readable-text check. Run `textcheck.py X` after `specdepth.py`/`dbench`.
  `cbench.py` and `peakbench.py` check their own texts (`decode_texts_ok`, `texts_ok`). Never publish a run
  that failed it.
- Quality bar for a default candidate: every tool-eval run ≥ 88, no sixcat or perplexity regression against
  the current default beyond run-to-run spread. Speed alone never moves the default; experiments stay opt-in.
- One stage script per batch (`stageXX.sh`), logging with a unique tag `[stageXX]` to `logs/campaign.log`.
  Before naming a stage, check the tag and the script name are unused (`grep -c '\[stageXX\]'
  logs/campaign.log` is 0, no `stageXX.sh` on the host): a reused tag satisfies the next stage's
  `until grep ... STAGE_XX_DONE` at once and starts it early. Chain stages by waiting for the previous
  `STAGE_XX_DONE` line. Every stage ends by restoring the default server
  (`cd ~/Qwen3.8-Flash-Next-FP4-Local-DGX-Spark && WAIT_TIMEOUT=3600 PREPARE=0 ./start.sh restart`); a stage
  that boots the recipe itself exports `PREPARE=0`, and `q38.sh serve` runs the recipe's own image (it no
  longer forces eugr's bare base image).
- Never `pkill -f` a pattern that matches the ssh command line. Stop containers by name, processes by PID.
- Check free disk before large exports (a Flare package is about 108 GB plus about 80 GB of temporary
  blobs) and run a disk watchdog during them.
- Use a fresh label for every rerun: `q38.sh ctx` copies into `results/X-ctx/ctx_<type>`, and copying into
  an existing directory nests the new run where the collector does not look.

## Harness

Host `spark` (GB10, CUDA 13), directory `~/q38-campaign/`; results go to `results/<label>/`.

| Script | Measures |
|---|---|
| `specdepth.py LABEL 5 512` | decode, 3 fixed prompts × 512 tokens, 5 runs, and draft acceptance by depth (runs `dbench.py` on vLLM, `dbench_flare.py` on Flare) |
| `textcheck.py LABEL` | readable-text check of the `dbench` outputs: `TEXT_OK` / `TEXT_BAD` |
| `q38.sh ctx LABEL "prose code" 0.5,8,32,128` | llm_context_benchmarks, 2 runs per size: decode and prefill per context size |
| `cbench.py LABEL 2` | C=1 against C=8: 8 prompts × 512 tokens, 8k-token prefill, unique first lines |
| `peakbench.py LABEL 3` | best 10-second decode window while writing a 3,000-token HTML/JS file |
| `pcbench.py LABEL [sizes] [scenarios]` | prefix cache at 8k/32k/128k: repeat, system/new-q, turn-2, user/new-q, split/new-q |
| `q38.sh ppl LABEL` | perplexity of fixed prose/code windows and one ~96k-token window (needs `prompt_logprobs`) |
| `q38.sh tool LABEL` | tool-eval-bench 2.8.1, hardmode, thinking off |
| `q38.sh sixcat LABEL` | sixcat-eval 0.8.3, full sets (884 items), strict policy |

Prerequisites on the host: `~/llm_context_benchmarks/.venv`, `~/spark-benchmark/bin/bench_all.sh` with
tool-eval-bench, `~/sixcat-venv`, the checkpoint in `~/.cache/huggingface`.
Every script takes the served model name from `MODEL` (default `nvidia/Qwen3.8-Flash-Next-FP4-Local`); a recipe
that serves under another name, such as myllmbox's `Qwen/Qwen3.8-Flash-Next`, needs `MODEL=<name>` exported.
`peakbench.py` still loads the tokenizer from the NVIDIA snapshot path. Record each setup's LM head format for
the table: MXFP8 when the recipe quantizes the checkpoint's BF16 head after loading, BF16 when it serves the
checkpoint as shipped.

## The benchmark set, per setup X

Times are Qwen3.8-Flash on one GB10. About 1h50m per setup, plus starts.

| # | Step | Command (in `~/q38-campaign`) | Runs | Time | Feeds |
|---|---|---|---|---:|---|
| 1 | Serve | engine-specific, below; keep the log in `results/X/serve.log` | every start | 0.5-8 min | start to serving, KV tokens |
| 2 | Decode | `python3 specdepth.py X 5 512 > results/X/specdepth.log; python3 textcheck.py X` | 5 per prompt | 4 min | engine sections: decode geomean, step time |
| 3 | Perplexity | `./q38.sh ppl X` | warm-up + measured passes | 5 min | perplexity |
| 4 | Prefix cache | `mkdir -p results/X-pc; python3 pcbench.py X-pc > results/X-pc/pcbench.log` | one cold/warm pair per scenario and size | 10 min | cold 128k, follow-ups |
| 5 | Context sweep | `./q38.sh ctx X-ctx "prose code" 0.5,8,32,128` | 2 per size | 9 min | decode/prefill medians and peak |
| 6 | Concurrency | `python3 cbench.py X-conc 2` | 2 trials | 4 min | C=1 and C=8 rows |
| 7 | Peak | `python3 peakbench.py X-peak 3` | 3 | 3 min | best 10 s |
| 8 | tool-eval | `./q38.sh tool X-tool1 && ./q38.sh tool X-tool2` | 2 | 15 min each | tool-eval |
| 9 | sixcat | `./q38.sh sixcat X`; a default candidate also `./q38.sh sixcat X-six2` | 1-2 | 31 min each | sixcat (mean) |

Engines:

- **vLLM recipe**: `cd ~/Qwen3.8-Flash-Next-FP4-Local-DGX-Spark && [PROFILE=vllm-0.32] WAIT_TIMEOUT=3600
  PREPARE=0 ./start.sh`. It prints `answered /v1/models after Ns`; the engine logs `GPU KV cache size: N
  tokens`.
- **Flare**: images `flare:<commit>` and `flare-ignition:<commit>`. Export with `--mtp-draft-tokens 5
  --max-concurrency 8 --prompt-logprobs` (prompt logprobs enable step 3 and cost 0.2% of KV on Qwen3.8 at the
  same serve flags: 2,064,384 against 2,068,480 tokens; serve flags move KV more, the defaults hold 1% less than
  3 drafts fixed, so compare KV at equal flags). Run step 2
  at the package defaults and at `--mtp-draft-tokens 3 --no-mtp-adaptive-verification`, and use the faster
  setting for the rest. Its serve log states `N KV tokens`. Every export rewrites
  `~/.config/flare/development-publisher.json` as root 0600; make it readable again
  (`docker run --rm -v ~/.config/flare:/c alpine:3.22 chmod a+r /c/development-publisher.json`) or the runtime
  (uid 10001) stops at `Verify package` with `Permission denied`. Templates in `~/q38-campaign/`:
  `stageFL14.sh` exports, then measures both settings and the full set; `stageFL16.sh` measures an existing
  package, defaults first (decode and the prefix cache), then 3 drafts fixed and the full set on the faster.

## Final table

Build it on the host, render the image locally:

```bash
S=~/.agents/skills/local-benchmark
scp $S/scripts/collect_table.py CONFIG.json spark:/tmp/
ssh spark 'cd ~/q38-campaign && python3 /tmp/collect_table.py /tmp/CONFIG.json --json /tmp/table.json'  # README table
ssh spark 'cd ~/q38-campaign && python3 /tmp/collect_table.py --article /tmp/CONFIG.json'  # article table
scp spark:/tmp/table.json /tmp/ && uv run $S/scripts/render_table.py /tmp/table.json table.png  # article image
```

A setup whose labels all follow the convention, as `stageFL16.sh` writes them, needs no config:
`collect_table.py "Flare 5f37bd1=fl16-d3"`. Specs combine, so `collect_table.py CONFIG.json "Title=BASE"`
adds a new column next to published ones.
A config adds titles, labels that predate the convention, and literal cells: `head` (MXFP8 or BF16), `start`
(a range over starts), `maintenance`, `use`, `ppl_text`, and `article_*` variants. Examples:
`examples/qwen38-flash-2026-10-21.json` rebuilds the three-lane table, `examples/qwen38-flash-2026-10-22.json`
the five-lane one in PR #9. Bold marks the best cell of each measured row.
The article table is the 17-row subset with shorter labels and KV in millions.

| Row | Source | Aggregation |
|---|---|---|
| Decode C=1, prose / code median (t/s) | `X-ctx/ctx_<type>/benchmark_results.csv`, `generation_tps` | median over 0.5k, 8k, 32k, 128k (each size the mean of 2 runs) |
| Decode C=1, peak (best context size) | same | max over both types and all sizes |
| Decode C=1, peak (best 10 s while writing code) | `X-peak/peakbench.json`, `peak_best` | best window of 3 runs |
| Decode C=1, 8 mixed prompts · C=8 per stream · C=8 total | `X-conc/cbench.json`, `decode_*` | as cbench reports (C=8: median of 2 trials) |
| Prefill C=1, prose / code median | `X-ctx`, `prompt_tps` | median over sizes |
| Prefill C=1, 8k prompt · C=8 total · C=8 first token median / last | `X-conc/cbench.json`, `prefill_*` | as cbench reports |
| First token, cold 128k prose | `X-pc/pcbench.json`, `128k.*.cold.ttft` | median over the scenarios |
| tool-eval-bench 2.8.1 | `X-tool1`, `X-tool2` | both scores, in run order |
| sixcat-eval 0.8.3 | `X/sixcat.json` (+ `X-six2`), `overall.score` | mean |
| Perplexity, all windows · long | `X/ppl.log`, `ALL` and `long` lines | as reported |
| LM head | config | literal: MXFP8 or BF16 |
| KV cache, tokens | serve log | as logged |
| Start to serving | `start.sh` output or the stage's `serving after Ns` | range over starts |
| 128k: next question in the same chat · same document re-sent · document in its own message | `X-pc/pcbench.json`, warm `ttft` of `turn-2`, `user/new-q`, `split/new-q` | one pair each |
| Maintenance · Use it for | config | literal |

Under the table, state the method:

> Decode and prefill medians are over llm_context_benchmarks' 0.5k, 8k, 32k and 128k (mean of 2 runs per
> size), and the first peak is the best of those sizes. The second peak is the best 10-second window of a
> 3,000-token single-file HTML/JS answer, 3 runs. C=1 and C=8 run 8 different prompts for 512 tokens each,
> one at a time or all at once, and eight 8k-token documents with unique first lines; C=8 prefill is all
> prompt tokens over the time until the last first token.

Then one verdict bullet per setup: the rows it wins, what it costs, and the "Use it for" summary. The
default is the setup with the best quality that clears the bar.

## Gotchas

- Flare's text varies between runs, giving about ±10% decode noise; compare decode step times when two
  setups are within 5%.
- Cached answers can differ from cold ones at temperature 0 (in every Flare test so far, in some vLLM ones);
  that is not a failure.
- Prefix reuse depends on the request layout. Flare saves states only at message boundaries, at the prompt
  end and at image windows, so a document and question in one message is recomputed in full. vLLM saves
  states at fixed token intervals (v0.32: multiples of 6,400 tokens). pcbench covers each layout.
- A context-sweep run can end with `rc=1 ... NO OUTPUT`; rerun it under a fresh label before reporting.
- The readable-text check counts only non-space characters toward its "one character over 30%" rule;
  indented code used to fail it before 2026-10-21.
