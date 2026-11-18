#!/usr/bin/env python3
"""Phase 1 verification over a runtime log (out/run.txt or an archived copy).

Three checks, each printed as PASS/FAIL with the log line(s) that justify it:

  (a) boot      the loader finished (guest image + imports applied) and guest code ran up
                to its first HLE crossing ([hle]/[new] line).
  (b) menu      a frame with draws was submitted and flipped (`[gnm] ... draws=N`, N > 0,
                followed by `[vo] SubmitFlip`) AND a front-end/menu package or map was
                opened (`--menu-pattern`, a heuristic over [fios] paths: the runtime has no
                GPU, so pixels cannot be inspected; this is evidence the menu is being
                built and presented, not a visual check).
  (c) input     the game reads the pad (scePadRead/scePadReadState crossing or a
                `[pad] buttons=` line from tools/send_pad_input.py) and keeps flipping
                afterwards: at least `--min-flips-after` SubmitFlips after the first
                input line, and no crash marker ([exc], panic, abort) after it.

Usage:
  python verify/phase1_check.py out/run.txt
  python verify/phase1_check.py out/run150.txt --menu-pattern "Startup_INT" --json

Exit code 0 when all three pass, 1 otherwise (2 on a usage error).
"""
import argparse
import json
import pathlib
import re
import sys

DEFAULT_MENU_PATTERN = r"(?i)(frontend|mainmenu|entrymenu|/entry\.|uiworld|_menu)"
CRASH_RE = re.compile(r"\[exc\]|\bpanic\b|\babort(ed)?\b|unhandled exception|FAR=", re.I)
DRAWS_RE = re.compile(r"draws=0x([0-9a-fA-F]+)")
FLIP_RE = re.compile(r"\[vo\] SubmitFlip n=0x([0-9a-fA-F]+)")
INPUT_RE = re.compile(r"(\[new\]|\[hle\]|\[tw\]) scePadRead(State)?\b|\[pad\] buttons=")


def read_lines(path):
    data = pathlib.Path(path).read_bytes()
    return data.decode("utf-8", errors="replace").splitlines()


def cite(lines, idx):
    return "line %d: %s" % (idx + 1, lines[idx].strip()[:160])


def check_boot(lines):
    image = imports = first = None
    for i, ln in enumerate(lines):
        if image is None and "guest image" in ln:
            image = i
        elif imports is None and ln.startswith("apply_function_imports rc="):
            imports = i
        elif first is None and (ln.startswith("[hle] ") or ln.startswith("[new] ")):
            first = i
        if image is not None and imports is not None and first is not None:
            break
    ev = [cite(lines, i) for i in (image, imports, first) if i is not None]
    ok = image is not None and imports is not None and first is not None
    if not ok:
        missing = [n for n, i in (("guest image", image), ("apply_function_imports", imports),
                                   ("first [hle]/[new] crossing", first)) if i is None]
        ev.append("missing: " + ", ".join(missing))
    return ok, ev


def check_menu(lines, pattern):
    menu_re = re.compile(pattern)
    drawn = None        # index of a draws>0 line followed by a flip
    pending_draw = None
    menu = None
    for i, ln in enumerate(lines):
        m = DRAWS_RE.search(ln)
        if m and int(m.group(1), 16) > 0:
            pending_draw = i
        if drawn is None and pending_draw is not None and FLIP_RE.search(ln):
            drawn = (pending_draw, i)
        if menu is None and ln.startswith("[fios]") and menu_re.search(ln):
            menu = i
    ev = []
    if drawn:
        ev += [cite(lines, drawn[0]), cite(lines, drawn[1])]
    else:
        ev.append("missing: no SubmitFlip after a submit with draws > 0")
    if menu is not None:
        ev.append(cite(lines, menu))
    else:
        ev.append("missing: no [fios] path matching menu pattern %s" % pattern)
    return drawn is not None and menu is not None, ev


def check_input(lines, min_after):
    first = None
    for i, ln in enumerate(lines):
        if INPUT_RE.search(ln):
            first = i
            break
    if first is None:
        return False, ["missing: no scePadRead/scePadReadState crossing or [pad] buttons= line"]
    flips = [i for i in range(first + 1, len(lines)) if FLIP_RE.search(lines[i])]
    crash = next((i for i in range(first + 1, len(lines)) if CRASH_RE.search(lines[i])), None)
    ev = [cite(lines, first)]
    if flips:
        ev.append(cite(lines, flips[-1]) + "  (%d flips after input)" % len(flips))
    else:
        ev.append("missing: no SubmitFlip after the first input line")
    if crash is not None:
        ev.append("crash after input: " + cite(lines, crash))
    ok = len(flips) >= min_after and crash is None
    if not ok and flips and len(flips) < min_after:
        ev.append("need at least %d flips after input" % min_after)
    return ok, ev


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("log", help="runtime log (e.g. out/run.txt)")
    ap.add_argument("--menu-pattern", default=DEFAULT_MENU_PATTERN,
                    help="regex over [fios] lines that identifies the menu package/map")
    ap.add_argument("--min-flips-after", type=int, default=2,
                    help="SubmitFlips required after the first input line (default 2)")
    ap.add_argument("--json", action="store_true", help="also print a JSON summary")
    args = ap.parse_args(argv)

    if not pathlib.Path(args.log).is_file():
        print("no such log: " + args.log, file=sys.stderr)
        return 2
    lines = read_lines(args.log)
    results = [
        ("a-boot", *check_boot(lines)),
        ("b-menu", *check_menu(lines, args.menu_pattern)),
        ("c-input", *check_input(lines, args.min_flips_after)),
    ]
    print("phase1 log: %s (%d lines)" % (args.log, len(lines)))
    for name, ok, ev in results:
        print("%s: %s" % (name, "PASS" if ok else "FAIL"))
        for e in ev:
            print("    " + e)
    all_ok = all(ok for _, ok, _ in results)
    print("phase1: %s" % ("PASS" if all_ok else "FAIL"))
    if args.json:
        print(json.dumps({"log": args.log, "pass": all_ok,
                          "checks": {n: {"pass": ok, "evidence": ev} for n, ok, ev in results}},
                         indent=2))
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
