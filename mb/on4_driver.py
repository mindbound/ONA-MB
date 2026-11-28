#!/usr/bin/env python3
# Part of ONA-MB (https://github.com/mindbound/ONA-MB), a fork of OpenNARS for Applications.
# The MIT License applies, see LICENSE.
"""Feed lines (Narsese, or a number of cycles) from a file to OpenNARS 4 and print what it answered, as JSON.

    python on4_driver.py OPENNARS4_DIR LINES_FILE [kanren|general]

A cycle that raises is counted and skipped (OpenNARS 4 at 7209145 raises "Empty" from its Kanren engine
on some compounds); the reasoner goes on with the next cycle."""
import io, json, os, sys, contextlib

root, path = sys.argv[1], sys.argv[2]
engine = sys.argv[3] if len(sys.argv) > 3 else "kanren"
sys.path.insert(0, root)
os.chdir(root)
quiet = io.StringIO()
with contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
    from pynars.NARS import Reasoner
    from pynars.utils.tools import rand_seed
    from pynars import Global
    rand_seed(137)
    nars = Reasoner(100, 100, inference=engine)
answers, errors, cycle, kinds = [], 0, 0, {}

def note(result):
    found = result[3]
    for answer in found or []:
        sentence = answer.sentence
        truth = sentence.truth
        answers.append({"term": str(sentence.term), "f": float(truth.f), "c": float(truth.c), "cycle": cycle})

for line in open(path, encoding="utf-8").read().split("\n"):
    line = line.strip()
    if not line:
        continue
    with contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
        if line.isdigit():
            for _ in range(int(line)):
                cycle += 1
                try:
                    note(nars.cycle())
                except Exception as error:  # counted, and the next cycle goes on
                    errors += 1
                    kinds[type(error).__name__ + ": " + str(error)[:60]] = kinds.get(type(error).__name__ + ": " + str(error)[:60], 0) + 1
                    Global.time += 1
        else:
            nars.input_narsese(line, go_cycle=False)
print(json.dumps({"answers": answers, "errors": errors, "kinds": kinds, "cycles": cycle}))
