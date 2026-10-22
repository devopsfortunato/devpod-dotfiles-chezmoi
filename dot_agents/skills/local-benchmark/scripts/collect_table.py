#!/usr/bin/env python3
"""local-benchmark comparison table: the README and X-article table from results/<label>/.

Run it in the campaign directory on the benchmark host (it reads results/ and logs/campaign.log).

  collect_table.py [--article] [--json OUT] SPEC...

SPEC is "Title=BASE" for a setup whose labels follow the convention, or a JSON file
{"title": ..., "subtitle": ..., "footer": ..., "columns": [{"title": ..., "base": ..., overrides}]}.
Labels for a setup BASE:
  BASE-ctx     q38.sh ctx      decode/prefill medians and peak over 0.5k-128k, prose and code
  BASE-conc    cbench.py       C=1 / C=8 decode and prefill
  BASE-peak    peakbench.py    best 10-second decode window while writing code
  BASE-pc      pcbench.py      cold 128k first token and the 128k follow-ups
  BASE-tool1, BASE-tool2       q38.sh tool
  BASE         sixcat (and BASE-six2), q38.sh ppl, the serve log (KV tokens, start time)
Overrides in a JSON column: ctx, conc, peak, pc, ppl, serve (one label each), tool and sixcat (lists
of labels) and literal cells kv, start, ppl_text, maintenance, use; article_title and article_<key>
replace the title or a cell in the article table. Measurements without results print "–"; rows
without results in any column are left out. The best cell of each measured row is bold.
--article prints the article's shorter table; --json writes it for render_table.py, best cells
prefixed with "*". Runs whose texts failed the readable-text check are flagged on stderr and with "(!)".
"""
import csv, json, os, re, statistics, sys

DASH = "–"
LOG = "logs/campaign.log"
CAMPAIGN = open(LOG, errors="replace").read().splitlines() if os.path.exists(LOG) else []
TOOL = re.compile(r"tool-eval-bench rc=\d+: Score: (\d+) / 100")
PPL = re.compile(r"^(ALL|long)\s.*\bppl=([\d.]+)")
KV = (re.compile(r"GPU KV cache size: ([\d,]+) tokens"), re.compile(r"([\d,]+) KV tokens"))
START = (re.compile(r"answered /v1/models after (\d+)s"), re.compile(r"serving after (\d+)s"))
FIRST_NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")

# key, README label, article label (None: not in the article), format, better (None: never bold)
ROWS = [
    ("decode_prose", "Decode C=1, prose median (t/s)", "Decode C=1, prose median (t/s)", "tps", max),
    ("decode_code", "Decode C=1, code median", "Decode C=1, code median", "tps", max),
    ("decode_peak_ctx", "Decode C=1, peak (best context size)", "Decode C=1, peak (best context size)", "tps", max),
    ("peak_10s", "Decode C=1, peak (best 10 s while writing code)", "Decode C=1, peak (best 10 s writing code)",
     "tps", max),
    ("decode_c1", "Decode C=1, 8 mixed prompts", None, "tps", max),
    ("decode_c8_stream", "Decode C=8, per stream", "Decode C=8, per stream", "tps", max),
    ("decode_c8_total", "Decode C=8, total", "Decode C=8, total", "tps", max),
    ("prefill_prose", "Prefill C=1, prose median (t/s)", "Prefill C=1, prose median (t/s)", "int", max),
    ("prefill_code", "Prefill C=1, code median", "Prefill C=1, code median", "int", max),
    ("prefill_c1", "Prefill C=1, 8k prompt", None, "int", max),
    ("prefill_c8_total", "Prefill C=8, total (8 x 8k)", "Prefill C=8, total (8 x 8k)", "int", max),
    ("prefill_c8_ttft", "Prefill C=8, first token median / last", None, "pair", min),
    ("cold_128k", "First token, cold 128k prose", "First token, cold 128k", "s", min),
    ("tool", "tool-eval-bench 2.8.1", "tool-eval-bench 2.8.1", "scores", max),
    ("sixcat", "sixcat-eval 0.8.3", "sixcat-eval 0.8.3", "one", max),
    ("ppl", "Perplexity, all windows · long", None, "ppl", None),
    ("head", "LM head", "LM head", "text", None),
    ("kv", "KV cache, tokens", "KV cache, tokens", "kv", max),
    ("start", "Start to serving", "Start to serving", "start", min),
    ("turn2", "128k: next question in the same chat (history sent)", "128k: next question in the same chat",
     "s", min),
    ("resent", "128k: same document re-sent with a new question",
     "128k: same document re-sent with a new question", "s", min),
    ("split", "128k: document in its own message, new question", None, "s", min),
    ("maintenance", "Maintenance", None, "text", None),
    ("use", "**Use it for**", "Use it for", "text", None),
]
FORMAT = {
    "tps": lambda v: f"{v:.1f}",
    "int": lambda v: f"{v:,.0f}",
    "s": lambda v: f"{v:.2f} s" if v < 10 else f"{v:.1f} s",
    "pair": lambda v: f"{v[0]:.1f} / {v[1]:.1f} s",
    "scores": lambda v: " · ".join(map(str, v)),
    "one": lambda v: f"{v:.1f}",
    "ppl": lambda v: " · ".join(DASH if x is None else f"{x:.4f}" for x in v),
    "kv": lambda v: f"{v:,}",
    "kvm": lambda v: f"{v / 1e6:.2f}M",
    "start": lambda v: f"{v} s",
}
COMPARE = {"pair": lambda v: v[0], "scores": statistics.mean}  # value that decides the best cell


def res(label, *parts):
    return os.path.join("results", label, *parts)


def pick(candidates, *parts):
    """The first label among candidates with results/<label>/<parts>."""
    return next((c for c in candidates if c and os.path.exists(res(c, *parts))), None)


def from_log(token, rx):
    """The newest campaign.log match of rx on a line that contains token."""
    for line in reversed(CAMPAIGN):
        if token in line and (m := rx.search(line)):
            return m
    return None


def ctx(col):
    label = pick([col.get("ctx"), col["base"] + "-ctx", col["base"]], "ctx_prose", "benchmark_results.csv")
    out, gen_all = {}, []
    for kind in ("prose", "code"):
        f = label and res(label, f"ctx_{kind}", "benchmark_results.csv")
        if not f or not os.path.exists(f):
            continue
        rows = list(csv.DictReader(open(f)))
        gen = [float(r["generation_tps"]) for r in rows]
        out[f"decode_{kind}"] = statistics.median(gen)
        out[f"prefill_{kind}"] = statistics.median(float(r["prompt_tps"]) for r in rows)
        gen_all += gen
    if gen_all:
        out["decode_peak_ctx"] = max(gen_all)
    return out


def conc(col):
    label = pick([col.get("conc"), col["base"] + "-conc"], "cbench.json")
    if not label:
        return {}
    s = json.load(open(res(label, "cbench.json")))["summary"]
    if not s.get("decode_texts_ok", True):
        col["_bad"] |= {"decode_c1", "decode_c8_stream", "decode_c8_total"}
    return {"decode_c1": s["decode_c1_per_stream"], "decode_c8_stream": s["decode_c8_per_stream"],
            "decode_c8_total": s["decode_c8_total"], "prefill_c1": s["prefill_c1"],
            "prefill_c8_total": s["prefill_c8_total"],
            "prefill_c8_ttft": (s["prefill_c8_ttft_median_s"], s["prefill_c8_ttft_last_s"])}


def peak(col):
    label = pick([col.get("peak"), col["base"] + "-peak"], "peakbench.json")
    if not label:
        return {}
    s = json.load(open(res(label, "peakbench.json")))["summary"]
    if not s.get("texts_ok", True):
        col["_bad"].add("peak_10s")
    return {"peak_10s": s["peak_best"]}


def pc(col):
    label = pick([col.get("pc"), col["base"] + "-pc", col["base"]], "pcbench.json")
    if not label:
        return {}
    d = json.load(open(res(label, "pcbench.json"))).get("128k", {})
    out = {}
    colds = [r["cold"]["ttft"] for r in d.values() if r.get("cold", {}).get("ttft") is not None]
    if colds:
        out["cold_128k"] = statistics.median(colds)
    for key, name in (("turn2", "turn-2"), ("resent", "user/new-q"), ("split", "split/new-q")):
        if d.get(name, {}).get("warm", {}).get("ttft") is not None:
            out[key] = d[name]["warm"]["ttft"]
    return out


def tool(col):
    scores = []
    for label in col.get("tool") or [col["base"] + "-tool1", col["base"] + "-tool2"]:
        f = pick([label], "tool-run", "logs", "run.log") and res(label, "tool-run", "logs", "run.log")
        m = (TOOL.search(open(f, errors="replace").read()) if f else None) or from_log(f"[{label}] tool:", TOOL)
        if m:
            scores.append(int(m.group(1)))
    return {"tool": scores} if scores else {}


def sixcat(col):
    labels = col.get("sixcat") or [col["base"], col["base"] + "-six2"]
    scores = [json.load(open(res(l, "sixcat.json")))["overall"]["score"]
              for l in labels if os.path.exists(res(l, "sixcat.json"))]
    return {"sixcat": statistics.mean(scores)} if scores else {}


def ppl(col):
    f = res(col.get("ppl") or col["base"], "ppl.log")
    if not os.path.exists(f):
        return {}
    vals = {m.group(1): float(m.group(2)) for line in open(f, errors="replace") if (m := PPL.match(line))}
    return {"ppl": (vals.get("ALL"), vals.get("long"))} if vals else {}


def serve(col):
    label = col.get("serve") or col["base"]
    texts = [open(res(label, n), errors="replace").read()
             for n in ("serve.log", "server.log", "start.log") if os.path.exists(res(label, n))]
    texts += [l for l in reversed(CAMPAIGN) if f"[{label}]" in l or f" {label} serving after " in l]
    out = {}
    for text in texts:
        for key, patterns in (("kv", KV), ("start", START)):
            for rx in patterns:
                if key not in out and (m := rx.search(text)):
                    out[key] = int(m.group(1).replace(",", ""))
    return out


def measure(col):
    col["_bad"] = set()
    data = {}
    for part in (ctx, conc, peak, pc, tool, sixcat, ppl, serve):
        data.update(part(col))
    for key in ("head", "kv", "start", "maintenance", "use"):  # literal cells win over measured ones
        if key in col:
            data[key] = str(col[key])
    if "ppl" not in data and "ppl_text" in col:
        data["ppl"] = col["ppl_text"]
    return data


def table(cols, data, article):
    """Markdown table and image rows; with article, article_<key> cells and titles replace the README ones."""
    titles = [c.get("article_title", c["title"]) if article else c["title"] for c in cols]
    flat = lambda s: s.replace("\n", " ")  # line breaks are for the image only
    md = ["| | " + " | ".join(map(flat, titles)) + " |", "|---|" + "---:|" * len(cols)]
    rows = []
    for key, readme_label, article_label, fmt, better in ROWS:
        label = article_label if article else readme_label
        if label is None or all(key not in d for d in data):
            continue
        fmt = "kvm" if article and fmt == "kv" else fmt
        values = [c.get("article_" + key, d.get(key)) if article else d.get(key) for c, d in zip(cols, data)]
        cells = [DASH if v is None else v if isinstance(v, str) else FORMAT[fmt](v) for v in values]
        cells = [cell + (" (!)" if key in c["_bad"] else "") for cell, c in zip(cells, cols)]
        best = set()
        if better:
            def rank(v):
                if isinstance(v, str):
                    m = FIRST_NUMBER.search(v)
                    return float(m.group().replace(",", "")) if m else None
                return COMPARE.get(fmt, lambda x: x)(v)
            ranks = [None if v is None else rank(v) for v in values]
            known = [r for r in ranks if r is not None]
            if len(known) > 1:
                best = {i for i, r in enumerate(ranks) if r == better(known)}
        md.append(f"| {label} | " + " | ".join(f"**{flat(c)}**" if i in best else flat(c)
                                               for i, c in enumerate(cells)) + " |")
        star = [("*" + c[2:-2] if c.startswith("**") and c.endswith("**") else c) for c in cells]
        rows.append([label.strip("*")] + [("*" + c) if i in best else c for i, c in enumerate(star)])
    return "\n".join(md), rows


def main(argv):
    article = "--article" in argv
    out_json = argv[argv.index("--json") + 1] if "--json" in argv else None
    specs = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] != "--json")]
    if not specs:
        sys.exit(__doc__)
    meta, cols = {}, []
    for spec in specs:
        if spec.endswith(".json"):
            cfg = json.load(open(spec))
            meta.update({k: v for k, v in cfg.items() if k != "columns"})
            cols += cfg["columns"]
        else:
            title, _, base = spec.partition("=")
            cols.append({"title": title, "base": base})
    data = [measure(c) for c in cols]
    for c in cols:
        if c["_bad"]:
            print(f"WARNING: {c['title']}: readable-text check failed for {sorted(c['_bad'])}", file=sys.stderr)
    print(table(cols, data, article)[0])
    if out_json:  # the image is always the article table
        rows = table(cols, data, True)[1]
        json.dump({**meta, "columns": [c.get("article_title", c["title"]) for c in cols], "rows": rows},
                  open(out_json, "w"), ensure_ascii=False, indent=1)
        print(f"wrote {out_json}", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv[1:])
