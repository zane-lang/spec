#!/usr/bin/env python3
"""
Zane Memory Model Benchmark Runner

Compiles zane_bench.c, runs it, and renders its JSON output into
benchmark.html (a self-contained page, no external dependencies) and
zane_bench_results.txt (the human-readable table).

The harness emits JSON on stdout; nothing here parses formatted text.

Layout:
    zane_bench.c              the harness
    benchmeta.py              per-test descriptions
    ../site/benchpage.py      the page template both benchmarks share
    explanations.txt          result-interpretation notes, one block per test
    zane_bench_results.json   measurements (the pinned artifact)
    zane_bench_results.txt    generated from the JSON, for reading
    benchmark.html            generated

The committed results file is the pinned artifact the notes in
explanations.txt quote, so measuring never replaces it on its own: a plain run
renders the page from what it just measured and leaves the file alone, and
--save is the separate act of pinning.

Usage:
    python3 memorybench/runbench.py                 # compile, run, render
    python3 memorybench/runbench.py --save          # ... and pin the run as committed results
    python3 memorybench/runbench.py --from-file     # render from the committed JSON
    python3 memorybench/runbench.py --json PATH     # render from an arbitrary results file
"""

import argparse
import json
import os
import stat
import subprocess
import sys
import tempfile

import benchmeta

SCRIPT_DIR   = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(SCRIPT_DIR, "..", "site"))

import benchpage  # noqa: E402

C_SOURCE     = os.path.join(SCRIPT_DIR, "zane_bench.c")
BINARY       = os.path.join(SCRIPT_DIR, "zane_bench")
RESULTS_JSON = os.path.join(SCRIPT_DIR, "zane_bench_results.json")
RESULTS_TXT  = os.path.join(SCRIPT_DIR, "zane_bench_results.txt")
EXPLANATIONS = os.path.join(SCRIPT_DIR, "explanations.txt")
HTML_OUT     = os.path.join(SCRIPT_DIR, "benchmark.html")

COMPILE_CMD = ["gcc", "-O2", "-Wall", "-Wextra", "-std=c11", "-pthread"]


# ─────────────────────────────────────────────────────────────
# Measurements
# ─────────────────────────────────────────────────────────────

def row_stats(row):
    """Return (median_ns, min_ns, max_ns) for a row, or None if it has no timing.

    A row carries either every per-run sample (what the harness emits) or
    precomputed median/min/max (what the migrated pinned results carry).
    A row marked "eliminated" has no timing at all: its loop is a no-op the
    compiler removes, so the row reports only that the loop was eliminated.
    """
    if row.get("eliminated"):
        return None
    samples = row.get("samples_ns")
    if samples:
        ordered = sorted(samples)
        n = len(ordered)
        median = (ordered[n // 2] if n % 2
                  else (ordered[n // 2 - 1] + ordered[n // 2]) / 2.0)
        return median, ordered[0], ordered[-1]
    median = row["median_ns"]
    return median, row.get("min_ns", median), row.get("max_ns", median)


def measurement_notes(test, config):
    """Describe missing variants and measurements from an older protocol."""
    meta = benchmeta.TEST_META.get(test["id"], {})
    labels = {row["label"] for row in test["rows"]
              if row_stats(row) is not None}
    missing = [label for label in meta.get("required_rows", []) if label not in labels]
    notes = []
    if config.get("addressing") != "native":
        notes.append("These measurements use the earlier segmented-offset model and "
                     "chunked fixed-size frontier. The current harness uses native "
                     "addresses and a contiguous fixed-size range; rerun the full "
                     "suite before attributing these timings to that model.")
    if missing:
        notes.append("Not measured in this results file: " + ", ".join(missing)
                     + ". A fresh full-suite run is needed; missing timings are not zero.")
    for key, (expected, note) in meta.get("required_config", {}).items():
        if config.get(key) != expected:
            notes.append(note)
    return notes


def load_results(path):
    """Read a results file and check it carries the schema this script renders."""
    with open(path) as f:
        doc = json.load(f)
    if doc.get("schema") != 1:
        sys.exit(f"ERROR: {path} has schema {doc.get('schema')!r}, expected 1")
    if not doc.get("tests"):
        sys.exit(f"ERROR: {path} contains no tests")
    for test in doc["tests"]:
        if not test.get("rows"):
            sys.exit(f"ERROR: {test.get('id')} has no rows")
    return doc


def pin_results(doc):
    """Replace the committed results file, atomically and without narrowing it.

    The results file is the artifact everything else is pinned to, so it is never left
    half-written: serialize to a temporary file beside it and rename only once
    the write has closed cleanly. mkstemp creates that file 0600, so carry the
    target's own mode across -- otherwise pinning a run silently makes the
    artifact owner-only, which git does not track and so nobody would see.
    """
    try:
        mode = stat.S_IMODE(os.stat(RESULTS_JSON).st_mode)
    except FileNotFoundError:
        umask = os.umask(0)
        os.umask(umask)
        mode = 0o666 & ~umask

    fd, tmp = tempfile.mkstemp(dir=SCRIPT_DIR, prefix=".zane_bench_results.", text=True)
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(doc, f, indent=2)
            f.write("\n")
        os.chmod(tmp, mode)
        os.replace(tmp, RESULTS_JSON)
    except BaseException:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass
        raise


def compile_and_run():
    """Compile the harness and run it, returning its parsed JSON output."""
    print("Compiling zane_bench.c ...")
    result = subprocess.run(COMPILE_CMD + ["-o", BINARY, C_SOURCE, "-lm"],
                            capture_output=True, text=True)
    if result.returncode != 0:
        print(result.stderr)
        sys.exit("Compilation failed.")
    if result.stderr.strip():
        print("Compiler warnings:")
        print(result.stderr)
    print("Compiled successfully.")

    print("Running benchmark (this may take a minute) ...")
    result = subprocess.run([BINARY], capture_output=True, text=True, timeout=1800)
    if result.returncode != 0:
        print(result.stderr)
        sys.exit("Benchmark failed.")
    print("Benchmark completed.")

    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        sys.exit(f"ERROR: harness did not emit valid JSON: {exc}")


# ─────────────────────────────────────────────────────────────
# Text rendering
# ─────────────────────────────────────────────────────────────

BANNER_RULE  = "  +" + "=" * 99 + "+"
SECTION_RULE = "  +" + "-" * 98 + "+"


def render_text(doc, notes_pinned=True):
    """Render the reading copy of the results, one block per test."""
    cfg = doc.get("config", {})
    out = ["", BANNER_RULE,
           "  |  Zane Memory Model Benchmark"
           "                                                                      |",
           "  |  N = %d  .  %d runs each  .  MEDIAN reported (ns, 2 d.p.)"
           "                                  |" % (cfg.get("n", 0), cfg.get("runs", 0)),
           BANNER_RULE]
    if not notes_pinned:
        out.append("  |  measurements below are NOT the pinned run"
                   "                                          |")
        out.append(BANNER_RULE)

    for test in doc["tests"]:
        title = f"{test['id']} -- {test['title']}"
        out += ["", SECTION_RULE, "  |  %-96s|" % title, SECTION_RULE]
        for note in measurement_notes(test, cfg):
            out.append("    ! " + note)
        for row in test["rows"]:
            stats = row_stats(row)
            if stats is None:
                out.append("    %-34s  no-op -- loop eliminated by the compiler"
                           % row["label"])
                continue
            median, low, high = stats
            out.append("    %-34s  median %12.2f ns  min %12.2f ns  max %12.2f ns  (%9.3f us)"
                       % (row["label"], median, low, high, median / 1000.0))

    return "\n".join(out) + "\n"


# ─────────────────────────────────────────────────────────────
# HTML rendering
# ─────────────────────────────────────────────────────────────

def page_id(test):
    """A test's address on the page: "Test 5" becomes "t5"."""
    return test["id"].replace("Test ", "t")


def test_views(test):
    """The test's chart, on a linear and on a logarithmic axis."""
    rows = []
    for row in test["rows"]:
        stats = row_stats(row)
        if stats is not None:
            median, low, high = (ns / 1e9 for ns in stats)
            rows.append({"name": row["label"], "zane": benchmeta.is_zane(row["label"]),
                         "value": median, "low": low, "high": high})
    rows.sort(key=lambda row: row["value"])
    # A row without work beats every timed row, so none of them is the fastest.
    multiples = all(row_stats(row) is not None for row in test["rows"])
    rows += [{"name": row["label"], "zane": benchmeta.is_zane(row["label"]),
              "text": "No work to time: the compiler removes the loop"}
             for row in test["rows"] if row_stats(row) is None]
    caption = "Median time. Shorter is faster. The thin line spans the fastest and slowest run"
    return [
        {"id": "linear", "label": "Linear", "multiples": multiples, "rows": rows,
         "caption": caption + ", and is dashed where it runs past the chart."},
        {"id": "log", "label": "Logarithmic", "log": True, "multiples": multiples, "rows": rows,
         "caption": caption + ". Bar lengths are logarithmic, so compare the numbers."},
    ]


def overview(doc):
    """One Zane row per test beside malloc, the pool and the arena."""
    rows = []
    for test in doc["tests"]:
        chosen = benchmeta.TEST_META.get(test["id"], {}).get("overview")
        zane = [row for row in test["rows"]
                if (row["label"] == chosen if chosen else benchmeta.is_zane(row["label"]))]
        picks = zane[:1] or [None]
        for _, prefixes in benchmeta.OTHERS:
            picks.append(next((row for row in test["rows"]
                               if row["label"].startswith(prefixes)), None))
        cells = []
        for row in picks:
            stats = row and row_stats(row)
            if stats:
                cells.append({"time": stats[0] / 1e9})
            else:
                cells.append({"text": "no work" if row else "–"})
        timed = [cell["time"] for cell in cells if "time" in cell]
        if sum(row is not None for row in picks) > 1:
            for cell in cells:
                cell["best"] = cell.get("text") == "no work" or (
                    "time" in cell and cell["time"] == min(timed)
                    and not any(c.get("text") == "no work" for c in cells))
        rows.append({"id": page_id(test), "cells": cells})
    return {
        "intro": "Median times, with the fastest of each test in green. Several leads are smaller "
                 "than the spread between runs. The Zane column takes one row per test, and each "
                 "test's page has the rest.",
        "columns": [{"label": "Zane", "zane": True}]
                   + [{"label": label} for label, _ in benchmeta.OTHERS],
        "rows": rows,
    }


def build_page(doc, notes, notes_pinned=True):
    """The page's data, in the form benchpage.render takes.

    The notes in explanations.txt quote the pinned run. When the measurements
    are from another run, the page marks each note as such.
    """
    config = doc.get("config", {})
    page = {
        "title": "Zane memory model benchmark",
        "intro": "A C program that models Zane's memory design and compares it with malloc, a "
                 "pool and an arena. It does not run compiled Zane; langbench does.",
        "source": "memorybench",
        "overview": overview(doc),
        "tests": [],
        "about": [
            ["Runs", f"{config.get('runs', '?')} per test, in one process. The median includes "
                     "the first run, which is often the slowest."],
            ["Compiler", " ".join(COMPILE_CMD)],
            ["Machine", "not recorded. Times do not compare with those of another run."],
        ],
    }
    if not notes_pinned:
        page["banner"] = "These measurements are not the pinned run."
    for test in doc["tests"]:
        meta = benchmeta.TEST_META.get(test["id"], {})
        warnings = measurement_notes(test, config)
        if test.get("provenance_note"):
            warnings.append(test["provenance_note"])
        page["tests"].append({
            "id": page_id(test),
            "name": f"{page_id(test).upper()} {meta.get('short', '')}".strip(),
            "title": meta.get("title", test["title"]),
            "summary": meta.get("setup", ""),
            "warnings": warnings,
            "views": test_views(test),
            "facts": [{"label": label, "text": text} for label, text in meta.get("facts", [])],
            "notes": notes.get(test["id"], []),
            "notes_stale": not notes_pinned,
        })
    return page


# ─────────────────────────────────────────────────────────────
# Reporting
# ─────────────────────────────────────────────────────────────

def report(doc, explanations):
    """Print what was rendered, and warn about anything the page will show badly."""
    print(f"Rendered {len(doc['tests'])} tests:")
    for test in doc["tests"]:
        labels = ", ".join(r["label"] for r in test["rows"])
        print(f"  {test['id']}: {len(test['rows'])} rows — {labels}")

    for test in doc["tests"]:
        for note in measurement_notes(test, doc.get("config", {})):
            print(f"  ! {test['id']}: {note}")
        if test.get("provenance_note"):
            print(f"  ! {test['id']}: {test['provenance_note']}")

    missing = [t["id"] for t in doc["tests"] if t["id"] not in explanations]
    if missing:
        print(f"Note: no explanation for: {', '.join(missing)}")

    unknown = [t["id"] for t in doc["tests"] if t["id"] not in benchmeta.TEST_META]
    if unknown:
        print(f"Note: no metadata in benchmeta.py for: {', '.join(unknown)}")


# ─────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────

def main():
    """Pick a source of measurements, then render the reading copy and the page."""
    parser = argparse.ArgumentParser(description="Zane benchmark runner + page generator")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--from-file", action="store_true",
                        help="Render from the committed results file, without re-running")
    source.add_argument("--json", metavar="PATH",
                        help="Render from an arbitrary results file")
    parser.add_argument("--save", action="store_true",
                        help="Pin this run: measure, then overwrite the committed "
                             "results file (fresh runs only)")
    args = parser.parse_args()

    if args.save and (args.json or args.from_file):
        parser.error("--save pins a run; it needs one, so it cannot be combined "
                     "with --from-file or --json")

    if args.json:
        print(f"Reading {args.json}")
        doc = load_results(args.json)
    elif args.from_file:
        print(f"Reading {RESULTS_JSON}")
        doc = load_results(RESULTS_JSON)
    else:
        doc = compile_and_run()
        if args.save:
            pin_results(doc)
            print(f"Pinned this run to {RESULTS_JSON}")
        else:
            print(f"Measured but not pinned. {os.path.basename(RESULTS_JSON)} is "
                  f"unchanged; pass --save to replace it with this run.")

    notes_pinned = bool(args.from_file or args.save or
                        (args.json and os.path.abspath(args.json) == RESULTS_JSON))
    if not notes_pinned:
        print("Note: explanations.txt describes the pinned run, not these "
              "measurements; the page and table say so.")

    with open(RESULTS_TXT, "w") as f:
        f.write(render_text(doc, notes_pinned))
    print(f"Wrote {RESULTS_TXT}")

    explanations = benchpage.load_notes(EXPLANATIONS)
    report(doc, explanations)

    with open(HTML_OUT, "w") as f:
        f.write(benchpage.render(build_page(doc, explanations, notes_pinned)))
    print(f"Generated {HTML_OUT}")


if __name__ == "__main__":
    main()
