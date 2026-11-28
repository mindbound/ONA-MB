#!/usr/bin/env python3
# Part of ONA-MB (https://github.com/mindbound/ONA-MB), a fork of OpenNARS for Applications.
# The MIT License applies, see LICENSE.
"""Check one build of the reasoner, and compare it with another.

    python3 mb/check.py                      # ./NAR
    python3 mb/check.py --nar path/to/NAR
    python3 mb/check.py --save out/default   # keep every example's output
    python3 mb/check.py --like out/default   # and say which outputs differ from those kept
                                             # (two statistics lines that tell a build's sizes aside)

It runs, in this order:
1. the binary's own unit and system tests (NAR without arguments);
2. every examples/nal/*.nal through the shell, judged by the file's own
   "//expected:" lines the way evaluation.py judges them.

Unlike evaluation.py it goes on after a failure, needs no Python packages, leaves
out the English examples and the long procedure-learning runs, and reports the
time and the peak memory of each part. Exit status 0 when nothing failed.
"""

import argparse
import glob
import os
import subprocess
import sys
import time

# Statistics lines that tell the sizes of a build and the names it knows, not what it concluded:
# left out when two builds' outputs are compared.
SIZE_LINES = ("Count atomic terms used:", "Maximum chain length in ")

EXPECT = "Comment: expected: "
EXPECT_ANSWER = EXPECT + "Answer: "
EXPECT_EXECUTION = EXPECT + "^"


def run(args, stdin_path=None):
    """Runs the binary; returns (exit status, output, seconds, peak megabytes).

    The peak is that of this one run where the system can tell (os.wait4), else 0."""
    start = time.time()
    stdin = open(stdin_path, "rb") if stdin_path else subprocess.DEVNULL
    peak = 0.0
    try:
        process = subprocess.Popen(args, stdin=stdin, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        output = process.stdout.read()
        if hasattr(os, "wait4"):
            _, status, usage = os.wait4(process.pid, 0)
            process.returncode = os.waitstatus_to_exitcode(status)
            peak = usage.ru_maxrss / 1024.0  # kilobytes on Linux
        else:
            process.wait()
        process.stdout.close()
    finally:
        if stdin_path:
            stdin.close()
    return process.returncode, output.decode("utf-8", errors="replace"), time.time() - start, peak


def conclusions(output):
    """An output without the lines that depend on a build's sizes."""
    return "\n".join(line for line in output.split("\n") if not line.startswith(SIZE_LINES))


def judge(output):
    """One example's output against its expectations.

    Returns (strict expectations, strict ones met, loose expectations, loose ones met,
    the unmet strict lines). An expectation with a truth value or an execution is strict
    (evaluation.py stops at the first one unmet); an answer expected without a truth
    value is loose (evaluation.py only reports the ratio answered)."""
    lines = [line.strip() for line in output.split("\n")]
    strict = strict_met = loose = loose_met = 0
    unmet = []
    for i, line in enumerate(lines):
        if not line.startswith(EXPECT):
            continue
        if line.startswith(EXPECT_ANSWER):
            wanted = line[len(EXPECT_ANSWER):].strip() + " "
            with_truth = "Truth:" in wanted
            confidence_wanted = 0.0
            if with_truth:
                confidence_wanted = float(line.split("confidence=")[1])
                wanted = wanted.split("Truth:")[0]
            found = False
            confidence_best = 0.0
            for j in range(i - 1, -1, -1):  # backwards, not past the expectation before
                before = lines[j]
                if before.startswith(EXPECT):
                    break
                if before.startswith("Answer:") and wanted in before:
                    found = True
                    if "confidence=" in before:
                        confidence_best = max(confidence_best, float(before.split("confidence=")[1].split()[0]))
            if with_truth:
                strict += 1
                if found and confidence_best >= confidence_wanted:
                    strict_met += 1
                else:
                    unmet.append(line[len(EXPECT):])
            else:
                loose += 1
                if found:
                    loose_met += 1
        elif line.startswith(EXPECT_EXECUTION):
            strict += 1
            wanted = line[len(EXPECT):]
            executed = None
            for j in range(i - 1, -1, -1):
                if lines[j].startswith("^"):
                    executed = lines[j]
                    break
            if executed == wanted:
                strict_met += 1
            else:
                unmet.append(wanted)
    return strict, strict_met, loose, loose_met, unmet


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(here)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--nar", default=os.path.join(root, "NAR"), help="the binary to check (default: NAR at the root)")
    parser.add_argument("--examples", default=os.path.join(root, "examples", "nal"), help="the folder of .nal examples")
    parser.add_argument("--save", metavar="DIR", help="keep every example's output in DIR")
    parser.add_argument("--like", metavar="DIR", help="compare every example's output with the one kept in DIR")
    parser.add_argument("--no-tests", action="store_true", help="leave out the binary's own tests")
    parser.add_argument("--quiet", action="store_true", help="only the summary and what failed")
    args = parser.parse_args()
    nar = os.path.abspath(args.nar)
    if not os.path.exists(nar):
        sys.exit("no binary at " + nar)
    failed = False

    status, output, _, _ = run([nar, "sizes"])
    if status == 0 and "profile=" in output:
        sizes = dict(line.split("=", 1) for line in output.split() if "=" in line)
        print("build: profile {profile}, {ATOMS_MAX} atoms of {atom_bytes} byte(s), {CONCEPTS_MAX} concepts, "
              "{OPERATIONS_MAX} operations, tables of {TABLE_SIZE}; concepts take {concepts_megabytes} MB".format(**sizes))
    else:
        print("build: unknown (a binary without the sizes argument)")

    if not args.no_tests:
        status, output, seconds, peak = run([nar])
        if status == 0 and "All C tests ran successfully" in output:
            print("own tests: passed ({:.1f} s, peak {:.0f} MB)".format(seconds, peak))
        else:
            failed = True
            tail = [line for line in output.split("\n") if line.strip()][-3:]
            print("own tests: FAILED (exit status {}); the last lines:".format(status))
            for line in tail:
                print("    " + line[:200])

    if args.save:
        os.makedirs(args.save, exist_ok=True)
    files = sorted(glob.glob(os.path.join(args.examples, "*.nal")))
    totals = {"strict": 0, "strict_met": 0, "loose": 0, "loose_met": 0}
    crashed = []
    failing = []
    different = []
    missing = 0
    seconds_all = 0.0
    peak_all = 0.0
    for path in files:
        name = os.path.basename(path)
        status, output, seconds, peak = run([nar, "shell"], stdin_path=path)
        seconds_all += seconds
        peak_all = max(peak_all, peak)
        strict, strict_met, loose, loose_met, unmet = judge(output)
        totals["strict"] += strict
        totals["strict_met"] += strict_met
        totals["loose"] += loose
        totals["loose_met"] += loose_met
        note = ""
        if status != 0:
            crashed.append(name)
            last = [line for line in output.split("\n") if line.strip()][-2:]
            note = "  STOPPED with exit status {}: {}".format(status, " / ".join(last)[:140])
        if unmet:
            failing.append((name, unmet))
        if args.save:
            with open(os.path.join(args.save, name + ".out"), "w", encoding="utf-8", newline="\n") as kept:
                kept.write(output)
        if args.like:
            kept_path = os.path.join(args.like, name + ".out")
            if not os.path.exists(kept_path):
                missing += 1
            else:
                with open(kept_path, encoding="utf-8", newline="") as kept:
                    if conclusions(kept.read()) != conclusions(output):
                        different.append(name)
        if not args.quiet or status != 0 or unmet:
            print("  {:<38} strict {}/{}  loose {}/{}  {:.1f} s{}".format(name, strict_met, strict, loose_met, loose, seconds, note))
            for line in unmet:
                print("      not met: " + line[:160])
    if crashed or failing:
        failed = True
    print("examples: {} files, {:.1f} s, peak {:.0f} MB".format(len(files), seconds_all, peak_all))
    print("  strict expectations met: {strict_met} of {strict}".format(**totals))
    print("  loose expectations met:  {loose_met} of {loose}".format(**totals))
    if crashed:
        print("  stopped early: " + ", ".join(crashed))
    if failing:
        print("  with unmet strict expectations: " + ", ".join(name for name, _ in failing))
    if args.like:
        same = len(files) - len(different) - missing
        print("  output the same as in {} (size statistics aside): {} of {}".format(args.like, same, len(files)))
        if different:
            print("  different: " + ", ".join(different))
        if missing:
            print("  not kept there: {}".format(missing))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
