#!/usr/bin/env python3
# Part of ONA-MB (https://github.com/mindbound/ONA-MB), a fork of OpenNARS for Applications.
# The MIT License applies, see LICENSE.
"""What frequency the reasoner gives a rule that holds only some of the time.

    python3 mb/measure_anticipation.py           # ./NAR
    python3 mb/measure_anticipation.py --nar path/to/NAR

"hiss" is heard in every round; "blast" follows five cycles later in some rounds.
After the rounds the reasoner is asked for <hiss =/> blast>. The table gives its
frequency and confidence for several values of *anticipationconfidence (the
confidence of the evidence against a rule that every anticipation adds; 0.01 by
default), and in the last column with *anticipationfailureconfidence=0.9 (ONA-MB:
evidence against a rule only when what it anticipated has not come in time). The
share of rounds in which the blast followed is what a frequency would be if
evidence for and against counted alike.
"""

import argparse
import os
import subprocess

HISS = "<hiss --> [heard]>"
BLAST = "<blast --> [heard]>"


def learned(nar, rounds, setting):
    lines = ["*volume=0", setting]
    for follows in rounds:
        lines += [HISS + ". :|:", "5"]
        if follows:
            lines += [BLAST + ". :|:"]
        lines += ["100"]
    lines += ["<{} =/> {}>?".format(HISS, BLAST)]
    output = subprocess.run([nar, "shell"], input=("\n".join(lines) + "\n").encode(),
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout.decode("utf-8", errors="replace")
    answers = [line for line in output.split("\n") if line.startswith("Answer:")]
    if not answers or "frequency=" not in answers[-1]:
        return "no answer"
    answer = answers[-1]
    frequency = float(answer.split("frequency=")[1].split(",")[0])
    confidence_learned = float(answer.split("confidence=")[1].split()[0])
    return "f={:.2f} c={:.2f}".format(frequency, confidence_learned)


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--nar", default=os.path.join(root, "NAR"))
    args = parser.parse_args()
    nar = os.path.abspath(args.nar)
    cases = [("4 of 4", [1, 1, 1, 1]), ("3 of 4", [1, 1, 0, 1]), ("2 of 4", [1, 0, 1, 0]),
             ("1 of 4", [1, 0, 0, 0]), ("5 of 20", [1, 0, 0, 0] * 5), ("15 of 20", [1, 1, 1, 0] * 5)]
    settings = [("at " + str(c), "*anticipationconfidence={}".format(c)) for c in (0.01, 0.1, 0.5, 0.9)]
    settings.append(("waiting, 0.9", "*anticipationfailureconfidence=0.9"))
    print("{:<10}{:>8}".format("follows", "share") + "".join("{:>18}".format(label) for label, _ in settings))
    for name, rounds in cases:
        share = sum(rounds) / len(rounds)
        print("{:<10}{:>8.2f}".format(name, share) + "".join("{:>18}".format(learned(nar, rounds, setting)) for _, setting in settings), flush=True)


if __name__ == "__main__":
    main()
