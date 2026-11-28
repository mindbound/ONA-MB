#!/usr/bin/env python3
# Part of ONA-MB (https://github.com/mindbound/ONA-MB), a fork of OpenNARS for Applications.
# The MIT License applies, see LICENSE.
"""The lasting-belief tests (measure_against.py, measure_cases.py) put to OpenNARS 3 and OpenNARS 4.

    python3 mb/compare_opennars.py against|bothfor|cases on3|on4|on4g [--orders N] [--after CYCLES]

on3: OpenNARS 3 (github.com/opennars/opennars, 4d1bdb0, 3.0.4-SNAPSHOT). Its parent POM does not resolve,
so it is compiled with javac against commons-lang3 3.7 and guava 25.1-jre:

    find opennars/src/main/java -name "*.java" > sources.txt
    javac -nowarn -encoding UTF-8 -cp commons-lang3-3.7.jar:guava-25.1-jre.jar -d classes @sources.txt
    cp -r opennars/src/main/resources/* classes/

  and given here as ON3_CP="classes:commons-lang3-3.7.jar:guava-25.1-jre.jar".
on4: OpenNARS 4 (github.com/opennars/OpenNARS-4, 7209145), its default Kanren engine; on4g: its
  GeneralEngine. Needs Python 3.11 with its requirements; given as ON4_DIR and ON4_PYTHON. A cycle that
  raises is counted and skipped (see on4_driver.py).

against, bothfor: the five statements of measure_against.py in every order (or --orders of them, evenly
  spread), 100 cycles, the two questions, then --after cycles. Both systems derive while a question
  waits, so an answer can be replaced by a later one: the first and the last are counted.
cases: the cases of measure_cases.py as lasting beliefs.

What it showed on 2026-11-28: mb/README.md, finding 4.
"""
import argparse, itertools, json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ON3_CP = os.environ.get("ON3_CP", "")
ON4 = os.environ.get("ON4_DIR", "")
PY311 = os.environ.get("ON4_PYTHON", "python3.11")
ANSWER = re.compile(r"^Answer:? (.*?)\. (:.: )?%([0-9.]+);([0-9.]+)% \{(-?\d+)")


def norm(term):
    return term.replace(" ", "")


def run(system, lines):
    """Returns ({term without spaces: [(f, c, when)] in the order answered}, errors)."""
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "in.nal")
        open(path, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        total = sum(int(l) for l in lines if l.isdigit())
        found, errors = {}, 0
        if system == "on3":
            if not ON3_CP:
                raise SystemExit("set ON3_CP to OpenNARS 3's class path (see the top of this file)")
            done = subprocess.run(["java", "-cp", ON3_CP, "org.opennars.main.Shell", "null", "null", path, str(total)], cwd=tmp,
                                  stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=900)
            for line in done.stdout.decode("utf-8", errors="replace").split("\n"):
                m = ANSWER.match(line)
                if m:
                    found.setdefault(norm(m.group(1)), []).append((float(m.group(3)), float(m.group(4)), int(m.group(5))))
        else:
            if not ON4:
                raise SystemExit("set ON4_DIR to a checkout of OpenNARS 4 (see the top of this file)")
            done = subprocess.run([PY311, os.path.join(HERE, "on4_driver.py"), ON4, path, "kanren" if system == "on4" else "general"],
                                  stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=3600)
            out = json.loads(done.stdout.decode().strip().split("\n")[-1])
            errors = out["errors"]
            for a in out["answers"]:
                found.setdefault(norm(a["term"]), []).append((a["f"], a["c"], a["cycle"]))
        return found, errors


def of(found, *terms):
    for term in terms:
        if norm(term) in found:
            return found[norm(term)]
    return []


def orders_test(system, both_for, count, after):
    c2 = "<{c} --> [p2]>." if both_for else "<{c} --> [p2]>. %0.0;0.9%"
    told = ["<{c} --> [p1]>.", "<{src} --> [p1]>.", c2, "<{src} --> [p2]>.", "<{src} --> [p]>."]
    orders = list(itertools.permutations(range(5)))
    if count < len(orders):
        orders = orders[::len(orders) // count][:count]
    def one(order):
        lines = [told[i] for i in order] + ["100", "<{c} <-> {src}>?", "<{c} --> [p]>?", str(after)]
        found, errors = run(system, lines)
        return of(found, "<{c} <-> {src}>", "<{src} <-> {c}>"), of(found, "<{c} --> [p]>"), errors
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(one, orders))
    show = lambda t: "none" if t is None else "%.2f; %.2f" % (t[0], t[1])
    last = lambda xs: xs[-1] if xs else None
    first = lambda xs: xs[0] if xs else None
    tables = {"the likeness, last answer": {}, "on p, first answer": {}, "on p, last answer": {}}
    for like, p, _ in results:
        for name, value in (("the likeness, last answer", last(like)), ("on p, first answer", first(p)), ("on p, last answer", last(p))):
            tables[name][show(value)] = tables[name].get(show(value), 0) + 1
    print("%s, %s, %d orders, 100 cycles before the questions and %d after; cycles that raised: %d" % (
        system, "both for" if both_for else "one for, one against", len(orders), after, sum(r[2] for r in results)))
    for name, table in tables.items():
        print("  %-26s %s" % (name + ":", ", ".join("(%s) in %d" % (k, v) for k, v in sorted(table.items(), key=lambda kv: -kv[1]))))
    return results


def cases_test(system, after, between):
    def expected(cases):
        w = 0.81 * cases
        return w / (w + 1)
    def one(cases):
        lines = []
        for i in range(1, cases + 1):
            lines += ["<{m%d} --> [gun]>." % i, "<{m%d} --> maker>." % i, "<{b%d} --> [gun]>. %%0.0;0.9%%" % i, "<{b%d} --> maker>. %%0.0;0.9%%" % i, str(between)]
        lines += ["<{x} --> [gun]>.", "<{y} --> [gun]>. %0.0;0.9%", "20", "<{x} --> maker>?", "<{y} --> maker>?", "<[gun] --> maker>?", "<maker --> [gun]>?", str(after)]
        found, errors = run(system, lines)
        return [of(found, t) for t in ("<{x} --> maker>", "<{y} --> maker>", "<[gun] --> maker>", "<maker --> [gun]>")], errors
    sizes = (1, 2, 5, 10, 20, 40)
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(one, sizes))
    show = lambda xs: "  none    " if not xs else "%.2f; %.2f" % (xs[-1][0], xs[-1][1])
    print("%s, cases told as lasting beliefs, %d cycles after each case and %d after the questions" % (system, between, after))
    print("%5s  %-12s %-12s %-26s %-12s %s" % ("cases", "x (has it)", "y (has not)", "\"what has it is a maker\"", "by NAL", "as if cases"))
    for cases, (got, errors) in zip(sizes, results):
        rule = got[2][-1] if got[2] else None
        weight = None if rule is None or rule[1] >= 1 else rule[1] / (1 - rule[1]) / 0.81
        print("%5d  %-12s %-12s %-26s %-12s %s%s" % (cases, show(got[0]), show(got[1]), show(got[2]), "1.00; %.2f" % expected(cases),
                                                    "-" if weight is None else "%.1f" % weight, "" if not errors else "   (%d cycles raised)" % errors))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("test", choices=("against", "bothfor", "cases"))
    parser.add_argument("system", choices=("on3", "on4", "on4g"))
    parser.add_argument("--orders", type=int, default=120)
    parser.add_argument("--after", type=int, default=3000)
    parser.add_argument("--between", type=int, default=5)
    args = parser.parse_args()
    if args.test == "cases":
        cases_test(args.system, args.after, args.between)
    else:
        orders_test(args.system, args.test == "bothfor", args.orders, args.after)


if __name__ == "__main__":
    main()
