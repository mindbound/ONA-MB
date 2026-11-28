#!/usr/bin/env python3
# Part of ONA-MB (https://github.com/mindbound/ONA-MB), a fork of OpenNARS for Applications.
# The MIT License applies, see LICENSE.
"""Does what the reasoner derives push out what it was told?

    python3 mb/measure_survival.py               # ./NAR
    python3 mb/measure_survival.py --nar path/to/NAR

N statements <{a1} --> [b1]>, <{a2} --> [b1]>, ... in which every property is shared by S
subjects, an inference cycle after each. From shared terms the reasoner derives many more
concepts than there are statements, until its memory is full. Then every statement is asked
for again: how many are still answered, and how many of the oldest quarter?
"""

import argparse
import os
import subprocess
import time


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--nar", default=os.path.join(root, "NAR"))
    parser.add_argument("--limit", type=int, default=200, help="seconds after which a run is given up (default 200)")
    args = parser.parse_args()
    nar = os.path.abspath(args.nar)
    for count, share in ((400, 1), (400, 4), (400, 8), (1000, 4), (2000, 4)):
        properties = max(1, count // share)
        statements = ["<{{a{}}} --> [b{}]>".format(i, i % properties) for i in range(count)]
        lines = ["*volume=0"]
        for statement in statements:
            lines += [statement + ".", "1"]
        lines += [statement + "?" for statement in statements] + ["*stats"]
        start = time.time()
        try:
            done = subprocess.run([nar, "shell"], input=("\n".join(lines) + "\n").encode(),
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=args.limit)
        except subprocess.TimeoutExpired:
            print("{:>5} statements, {} subject(s) a property: given up after {} s".format(count, share, args.limit), flush=True)
            continue
        output = done.stdout.decode("utf-8", errors="replace").split("\n")
        answers = [line for line in output if line.startswith("Answer:")]
        kept = sum(1 for line in answers if "frequency=" in line)
        oldest = sum(1 for line in answers[:count // 4] if "frequency=" in line)
        concepts = [line.split()[-1] for line in output if line.startswith("total concepts")]
        print("{:>5} statements, {} subject(s) a property: {} of {} still answered, the oldest quarter {} of {}; "
              "{} concepts; {:.1f} s".format(count, share, kept, count, oldest, count // 4,
                                             concepts[-1] if concepts else "?", time.time() - start), flush=True)


if __name__ == "__main__":
    main()
