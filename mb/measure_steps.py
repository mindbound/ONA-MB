#!/usr/bin/env python3
# Part of ONA-MB (https://github.com/mindbound/ONA-MB), a fork of OpenNARS for Applications.
# The MIT License applies, see LICENSE.
"""How long one step takes, and how that changes with what the statements share.

    python3 mb/measure_steps.py                  # ./NAR
    python3 mb/measure_steps.py --nar path/to/NAR --statements 400 --limit 100

A step is one statement given as a lasting belief and one inference cycle after it.
Two series:
1. statements that share no names, <{a1} --> [b1]>, <{a2} --> [b2]>, ...:
   nothing can be derived between them, so this is the cost of memory alone;
2. statements in which every property is shared by 2, 4, ... subjects,
   <{a1} --> [b1]>, <{a2} --> [b1]>, ...: the reasoner compares and combines them.

A build with 255 atoms (the default) stops when the names run out; the line says so.
"""

import argparse
import os
import subprocess
import time


def steps(nar, statements, limit):
    """Runs the statements, a cycle after each. Returns (seconds or None, concepts at the end, note)."""
    lines = ["*volume=0"]
    for statement in statements:
        lines.append(statement)
        lines.append("1")
    lines.append("*stats")
    start = time.time()
    try:
        done = subprocess.run([nar, "shell"], input=("\n".join(lines) + "\n").encode(),
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=limit)
    except subprocess.TimeoutExpired:
        return None, "?", "stopped after {} s".format(limit)
    seconds = time.time() - start
    output = done.stdout.decode("utf-8", errors="replace").split("\n")
    concepts = [line.split()[-1] for line in output if line.startswith("total concepts")]
    note = ""
    if done.returncode != 0:
        last = [line for line in output if line.strip()][-2:]
        note = "STOPPED: " + " / ".join(last)[:80]
    return seconds, concepts[-1] if concepts else "?", note


def report(label, count, result):
    seconds, concepts, note = result
    if seconds is None:
        print("  {:<34} {}".format(label, note), flush=True)
    else:
        print("  {:<34} {:8.2f} s  {:8.2f} ms a step  {:>5} concepts at the end  {}".format(
            label, seconds, 1000.0 * seconds / count, concepts, note), flush=True)


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--nar", default=os.path.join(root, "NAR"))
    parser.add_argument("--statements", type=int, default=400, help="statements in the second series (default 400)")
    parser.add_argument("--limit", type=int, default=100, help="seconds after which a run is given up (default 100)")
    args = parser.parse_args()
    nar = os.path.abspath(args.nar)

    print("statements that share no names:")
    for count in (100, 400, 1600, 6400):
        statements = ["<{{a{}}} --> [b{}]>.".format(i, i) for i in range(count)]
        report("{} statements".format(count), count, steps(nar, statements, args.limit))

    count = args.statements
    print("{} statements, every property shared by several subjects:".format(count))
    for share in (1, 2, 4, 8):
        properties = max(1, count // share)
        statements = ["<{{a{}}} --> [b{}]>.".format(i, i % properties) for i in range(count)]
        report("{} subject(s) a property".format(share), count, steps(nar, statements, args.limit))


if __name__ == "__main__":
    main()
