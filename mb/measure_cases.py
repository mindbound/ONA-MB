#!/usr/bin/env python3
# Part of ONA-MB (https://github.com/mindbound/ONA-MB), a fork of OpenNARS for Applications.
# The MIT License applies, see LICENSE.
"""Does it learn from cases what marks the maker of something, and judge a new one by it?

    python3 mb/measure_cases.py               # ./NAR
    python3 mb/measure_cases.py --nar path/to/NAR [--cycles 20] [--events]

N cases, told as lasting beliefs. In each a maker that has the property [gun] and one standing by
that has not:

    <{m1} --> [gun]>.  <{m1} --> maker>.
    <{b1} --> [gun]>. %0.0;0.9%  <{b1} --> maker>. %0.0;0.9%

Then two new ones, {x} with the property and {y} without, and the questions <{x} --> maker>? and
<{y} --> maker>?

By NAL's truth functions, with every case counted once: each maker is 0.81 units of evidence for
"what has [gun] is a maker" and for "a maker has [gun]" (induction, abduction), the cases are added
(revision), and x follows by deduction. For y, which lacks what makers have, NAL has two valid ways:
abduction from "a maker has [gun]", which is weak, and analogy from the likeness of [gun] and maker
(they went together in every case), which is strong. The table gives the weak one as the least to
expect; ONA finds the strong one.

    x: frequency 1, confidence 0.9 * w / (w + 1)      with w = 0.81 * N
    y: frequency 0, confidence v / (v + 1) by abduction, with v = 0.9 * w / (w + 1);
                    confidence 0.9 * w / (w + 1) by analogy

This is the use NARS is made for: the rule comes from experience and grows firmer with it.

--events: the cases as events in time and nothing else (<{m1} --> [gun]>. :|: and two cycles later
<{m1} --> [fired]>. :|:), then a new one with the property, and what is expected of it.

What it showed on 2026-11-28: told as lasting beliefs, one case in three or four is counted (after 5
cases the rule stands where one case puts it, after 20 where 5 would); told as events, every case is
counted. Why: mb/README.md, finding 4.
"""

import argparse
import os
import subprocess


def expected(cases):
    w = 0.81 * cases
    learned = w / (w + 1)
    v = 0.9 * learned
    return (1.0, 0.9 * learned), (0.0, v / (v + 1)), learned


def ask(nar, cases, cycles, between):
    lines = ["*volume=0"]
    for i in range(1, cases + 1):
        lines += ["<{m%d} --> [gun]>." % i, "<{m%d} --> maker>." % i, "<{b%d} --> [gun]>. %%0.0;0.9%%" % i, "<{b%d} --> maker>. %%0.0;0.9%%" % i]
        if between:
            lines.append(str(between))
    lines += ["<{x} --> [gun]>.", "<{y} --> [gun]>. %0.0;0.9%", str(cycles)]
    questions = ["<{x} --> maker>?", "<{y} --> maker>?", "<[gun] --> maker>?", "<maker --> [gun]>?"]
    lines += questions
    done = subprocess.run([nar, "shell"], input=("\n".join(lines) + "\n").encode(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600)
    answers = [line for line in done.stdout.decode("utf-8", errors="replace").split("\n") if line.startswith("Answer:")]
    found = []
    for answer in answers[:len(questions)]:
        if "frequency=" in answer:
            found.append((float(answer.split("frequency=")[1].split(",")[0]), float(answer.split("confidence=")[1].split()[0])))
        else:
            found.append(None)
    return found + [None] * (len(questions) - len(found))


def as_events(nar, cases):
    lines = ["*volume=0"]
    for i in range(1, cases + 1):
        lines += ["<{m%d} --> [gun]>. :|:" % i, "2", "<{m%d} --> [fired]>. :|:" % i, "30"]
    lines += ["<<{$1} --> [gun]> =/> <{$1} --> [fired]>>?", "<{x} --> [gun]>. :|:", "1", "<{x} --> [fired]>? :/:"]
    done = subprocess.run([nar, "shell"], input=("\n".join(lines) + "\n").encode(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600)
    answers = [line for line in done.stdout.decode("utf-8", errors="replace").split("\n") if line.startswith("Answer:")]
    found = []
    for answer in answers[:2]:
        found.append((float(answer.split("frequency=")[1].split(",")[0]), float(answer.split("confidence=")[1].split()[0])) if "frequency=" in answer else None)
    return found + [None] * (2 - len(found))


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--nar", default=os.path.join(root, "NAR"))
    parser.add_argument("--cycles", type=int, default=20, help="inference cycles between the last statement and the questions (default 20)")
    parser.add_argument("--between", type=int, default=5, help="inference cycles after each case (default 5)")
    parser.add_argument("--events", action="store_true", help="the cases as events in time")
    args = parser.parse_args()
    nar = os.path.abspath(args.nar)
    if args.events:
        print("%5s  %-26s %-14s %s" % ("cases", "the rule learned (f; c)", "as if cases", "x has it: will it fire? (f; c)"))
        one = None
        for cases in (1, 2, 5, 10, 20, 40):
            rule, x = as_events(nar, cases)
            weight = None if rule is None else rule[1] / (1 - rule[1])
            one = one or weight
            print("%5d  %-26s %-14s %s" % (cases, "none" if rule is None else "%.2f; %.2f" % rule,
                                           "-" if weight is None or not one else "%.1f" % (weight / one), "none" if x is None else "%.2f; %.2f" % x))
        return
    show = lambda t: "  none    " if t is None else "%.2f; %.2f" % t
    worth = lambda t: " -  " if t is None else "%.2f" % (t[1] * (t[0] - 0.5) + 0.5)
    print("%5s  %-24s %-24s %-24s %s" % ("cases", "x, with the property", "y, without it", "\"what has it is a maker\"", "\"a maker has it\""))
    print("%5s  %-11s %-12s %-11s %-12s %-11s %-12s %s" % ("", "by NAL", "ONA", "at least", "ONA", "by NAL", "ONA", "ONA"))
    for cases in (1, 2, 5, 10, 20, 40):
        x, y, learned = expected(cases)
        got = ask(nar, cases, args.cycles, args.between)
        print("%5d  %-11s %-12s %-11s %-12s %-11s %-12s %s" % (cases, show(x), show(got[0]), show(y), show(got[1]), show((1.0, learned)), show(got[2]), show(got[3])))
    print("expectation (0.5 = nothing known), by NAL and from ONA, for x and for y:")
    for cases in (1, 5, 20):
        x, y, _ = expected(cases)
        got = ask(nar, cases, args.cycles, args.between)
        print("%5d  x %s / %s   y %s / %s" % (cases, worth(x), worth(got[0]), worth(y), worth(got[1])))


if __name__ == "__main__":
    main()
