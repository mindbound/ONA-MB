#!/usr/bin/env python3
# Part of ONA-MB (https://github.com/mindbound/ONA-MB), a fork of OpenNARS for Applications.
# The MIT License applies, see LICENSE.
"""Does evidence against reach the answer? The same five statements, told in every order.

    python3 mb/measure_against.py               # ./NAR
    python3 mb/measure_against.py --nar path/to/NAR [--cycles 100] [--show] [--both-for]

A candidate {c} and a source {src}. They share one property and differ in another, and the source
has a property p:

    <{c} --> [m1]>.   <{src} --> [m1]>.          one property for "c is like the source"
    <{c} --> [m2]>. %0.0;0.9%   <{src} --> [m2]>.  one against
    <{src} --> [p]>.

Asked: <{c} <-> {src}>?  and  <{c} --> [p]>?

With all the evidence counted, by the truth functions of NAL (comparison on each property, the
two revised, then analogy), the answers are (0.50; 0.62) and (0.50; 0.28): two pieces of evidence
that cancel, so nothing is known of p. Using only the property for gives (1.00; 0.45) and
(1.00; 0.40). The order of telling carries no information, so every order should give the same.

--both-for: the second property speaks for as well (<{c} --> [m2]>. at frequency 1). With both
counted the answers are (1.00; 0.62) and (1.00; 0.56).

What it showed on 2026-11-28 (upstream's sizes and the Maid Brain profile alike): for and against, the
likeness counts both properties in 16 of 120 orders and the answer on p in none; both for, in none of
120 and none. Why, and what an experimental build changes: mb/README.md, finding 4.
"""

import argparse
import collections
import itertools
import os
import subprocess

STATEMENTS = {"c1": "<{c} --> [m1]>.", "s1": "<{src} --> [m1]>.", "c2": "<{c} --> [m2]>. %0.0;0.9%",
              "s2": "<{src} --> [m2]>.", "p": "<{src} --> [p]>."}


def ask(nar, order, cycles, statements):
    lines = ["*volume=0"] + [statements[name] for name in order] + [str(cycles), "<{c} <-> {src}>?", "<{c} --> [p]>?"]
    done = subprocess.run([nar, "shell"], input=("\n".join(lines) + "\n").encode(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120)
    answers = [line for line in done.stdout.decode("utf-8", errors="replace").split("\n") if line.startswith("Answer:")]
    found = []
    for answer in answers[:2]:
        if "frequency=" in answer:
            found.append("%.2f; %.2f" % (float(answer.split("frequency=")[1].split(",")[0]), float(answer.split("confidence=")[1].split()[0])))
        else:
            found.append("none")
    return tuple(found + ["none"] * (2 - len(found)))


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--nar", default=os.path.join(root, "NAR"))
    parser.add_argument("--cycles", type=int, default=100, help="inference cycles between the telling and the asking (default 100)")
    parser.add_argument("--show", action="store_true", help="list every order with its answers")
    parser.add_argument("--both-for", action="store_true", help="the second property speaks for, too")
    args = parser.parse_args()
    nar = os.path.abspath(args.nar)
    statements = dict(STATEMENTS)
    full = ("0.50; 0.62", "0.50; 0.28")
    if args.both_for:
        statements["c2"] = "<{c} --> [m2]>."
        full = ("1.00; 0.62", "1.00; 0.56")
    outcomes = collections.Counter()
    by_outcome = collections.defaultdict(list)
    for order in itertools.permutations(statements):
        outcome = ask(nar, order, args.cycles, statements)
        outcomes[outcome] += 1
        by_outcome[outcome].append(" ".join(order))
        if args.show:
            print("  %-16s like the source %-12s has p %s" % (" ".join(order), outcome[0], outcome[1]))
    print("%d orders of telling, %d cycles before asking. All the evidence counted would be: like the source %s, has p %s" % (
        sum(outcomes.values()), args.cycles, full[0], full[1]))
    print("  %-22s %-16s %s" % ("like the source (f; c)", "has p (f; c)", "orders"))
    for outcome, count in outcomes.most_common():
        print("  %-22s %-16s %3d   e.g. %s" % (outcome[0], outcome[1], count, by_outcome[outcome][0]))
    total = sum(outcomes.values())
    print("  the likeness counts both properties in %d of %d orders, the answer on p in %d" % (
        sum(count for outcome, count in outcomes.items() if outcome[0] == full[0]), total,
        sum(count for outcome, count in outcomes.items() if outcome[1] == full[1])))


if __name__ == "__main__":
    main()
