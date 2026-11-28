# ONA-MB: the fork's own notes

ONA-MB is a fork of [OpenNARS for Applications](https://github.com/opennars/OpenNARS-for-Applications) (ONA),
made for [Maid Brain](https://github.com/mindbound/maidbrain), a Minecraft mod in which a maid forms beliefs
about what she sees and hears. The fork exists to add what that use needs and ONA lacks, and to fit ONA to it.
Nothing of the fork is part of the mod yet: it is tried beside it, on recorded and scripted observations.

The main `README.md` is upstream's and describes ONA itself. This file describes what the fork changes.

## Branches

- `master` stays where upstream's `master` is (dc4efd0, 2025-05-16, when the fork was made).
- `mb` holds the fork's changes. Work happens here.
- The remote `upstream` is the opennars repository. To take in upstream changes later: bring `master` up to
  `upstream/master`, then `git merge -X renormalize master` on `mb` (six of upstream's sources are stored with
  CRLF line endings; here all text is LF, see `.gitattributes`).

To keep such merges easy, the fork's own files live in `mb/` and in `src/ConfigMB.h`, and its edits to
upstream's files are kept small. They are listed under "What differs from upstream".

## Building

As upstream: `sh build.sh` gives `NAR`. Flags given to `build.sh` go to the compiler:

    sh build.sh                                        # upstream's sizes
    sh build.sh -DNAR_PROFILE_MB                       # the Maid Brain profile
    sh build.sh -DNAR_PROFILE_MB -DMB_TABLE_SIZE=40    # the profile with one value changed
    ./NAR sizes                                        # what a binary was built with

## The Maid Brain profile

`src/ConfigMB.h`, included at the end of `Config.h` when `NAR_PROFILE_MB` is defined. It replaces four sizes:

| Value | Upstream | Profile | Why |
|---|---|---|---|
| `ATOMS_MAX` | 255, one byte an atom | 65,535, two bytes | every creature, place, item and sound she meets needs a name |
| `CONCEPTS_MAX` | 4,096 | 4,096 | unchanged for now |
| `OPERATIONS_MAX` | 10 | 2 | she observes and answers; she does not act through the reasoner |
| `TABLE_SIZE` | 120 | 20 | see below |

Almost all of ONA's memory is its concepts, and a concept holds `OPERATIONS_MAX + 2` implication tables of
`TABLE_SIZE` implications each, whether it uses them or not. So the last two values decide the memory.
These are first guesses, to be tuned on recorded play. Each can be set for one build with `-DMB_...=`.

Measured (Linux x86-64, gcc 13.3, two cores at 2.3 GHz; peak resident memory; the long example is
`examples/nal/categoryformationanddetection.nal`, best of two runs):

| Build | Atoms | Operations | Table | Peak memory | Long example |
|---|---|---|---|---|---|
| upstream's sizes | 255 | 10 | 120 | 1,184 MB | 40.5 s |
| upstream's sizes, two-byte atoms | 65,535 | 10 | 120 | 1,553 MB | 51.2 s |
| profile's sizes, one-byte atoms, 10 operations | 255 | 10 | 20 | 208 MB | 37.6 s |
| profile with 10 operations | 65,535 | 10 | 20 | 278 MB | 45.7 s |
| **the profile** | 65,535 | 2 | 20 | **108 MB** | 44.6 s |

Two-byte atoms cost about a quarter more time and a third more memory at the same sizes. Starting the
reasoner is also faster when it is smaller (it clears all its memory first): a short run takes 0.1 s with the
profile and 0.6 s with upstream's sizes.

## Checking a build

    python3 mb/check.py                          # ./NAR
    python3 mb/check.py --nar path/to/NAR --like out/reference

`mb/check.py` runs the binary's own unit and system tests, then every `examples/nal/*.nal`, judged by the
file's own `//expected:` lines as `evaluation.py` judges them. It goes on after a failure, needs no Python
packages, and can keep the outputs of one build (`--save`) and compare another's with them (`--like`).

What it showed (2026-11-28):

- **The default build of `mb`** passes the own tests, meets 101 of 101 strict expectations, and gives the same
  output as upstream's dc4efd0 on 57 of 57 examples.
- **Two-byte atoms alone** (upstream's other sizes): the same output on 57 of 57.
- **The profile's sizes with 10 operations** (`-DNAR_PROFILE_MB -DMB_OPERATIONS_MAX=10`): the own tests pass,
  101 of 101 strict expectations are met, 54 of 57 outputs are the same. Of the three others, `school.nal`
  and `categoryformationanddetection.nal` differ in one statistics line (a table filled to its 20 where
  upstream's reached 70). `example1.nal` derives less: about 3,200 of upstream's 10,950 output lines are
  derivations the smaller tables no longer lead to. Its expected answers are found by neither build.
- The same build under the address sanitizer: the own tests and all examples, no report.
- **The profile itself** cannot run the own tests or the examples that use more than two operations (they
  stop with "Too many operators"). That is why it is checked with `-DMB_OPERATIONS_MAX=10`. Maid Brain's six
  scripted scenarios (in the maidbrain repository, `planner/experiments/nal/`) give the same answers on the
  profile as on upstream.
- `examples/nal/map2.nal` stops with "COMPOUND_TERM_SIZE_MAX too small" on upstream too.

## What differs from upstream

- `.gitattributes`; six sources stored with LF.
- **A fix:** an atom is a number from 1 to `ATOMS_MAX`, and two arrays indexed by it had `ATOMS_MAX` elements
  (`invertedAtomIndex`, and `atomsAppeared` in `NAL.c`). The last atom read and wrote one element past them.
  With upstream's sizes that is the 255th name; the address sanitizer reports it. Both arrays have
  `ATOMS_MAX + 1` elements now.
- `Config.h`: the profile's include at its end. `ConfigMB.h`: the profile.
- `main.c`: the `sizes` argument.
- `mb/`: this file, `check.py`, `measure_steps.py`, `measure_anticipation.py`.

## What the measurements say about using ONA for Maid Brain

**1. Names are never given back.** An atom, once made, stays for the life of the process, also when every
concept that used it is forgotten. With one name per creature she meets, even 65,535 run out in time, and a
saved memory would carry them along. Either the side that feeds the reasoner reuses names, or the reasoner
learns to reclaim them. Not done.

**2. A step gets slow when statements share terms** (`python3 mb/measure_steps.py`, the profile; a step is
one statement and one inference cycle):

| 400 statements, each property shared by | Time a step | Concepts at the end |
|---|---|---|
| 1 subject (nothing shared) | 0.2 ms | 400 |
| 2 subjects | 45 ms | 2,400 |
| 4 subjects | more than 150 ms (given up after 60 s) | |

With upstream's sizes it is the same: 100 statements with four subjects a property take 253 ms a step and
fill all 4,096 concepts. A profiler puts 97 % of that time in unification inside `Decision_Anticipate`: in
every cycle, for every concept, it tries every declarative implication against **every** concept. Two
settings of `Config.h`, which the profile can set for an experiment, show where it comes from:

| Build | 2 subjects | 4 subjects | 8 subjects |
|---|---|---|---|
| the profile | 45 ms | given up | given up |
| `-DMB_DECLARATIVE_IMPLICATIONS_CYCLE_PROCESS=false` | 0.3 ms | 0.5 ms | 1.1 ms |
| `-DMB_SEMANTIC_INFERENCE_NAL_LEVEL=4` | 0.3 ms | 0.7 ms | 1.1 ms |

Neither is a fix. Of the 101 strict expectations of ONA's examples, 17 fail without the per-cycle pass and
19 at NAL level 4: the ones that reason with rules. And in both, the concepts still fill up with compounds
derived from the shared terms (1,600 to 2,400 concepts from 400 statements with two subjects a property;
4,096, all there are, with four). Maid Brain's observations share terms by nature (many creatures
at few places), so both the time and the flood of derived concepts have to be dealt with in the reasoner.

**3. A rule's frequency is not the share of times it held** (`python3 mb/measure_anticipation.py`: "hiss"
in every round, "blast" after it in some):

| Blast followed | Share | at 0.01 (default) | at 0.1 | at 0.5 | at 0.9 |
|---|---|---|---|---|---|
| 4 of 4 | 1.00 | 0.98 | 0.81 | 0.53 | 0.50 |
| 3 of 4 | 0.75 | 0.97 | 0.79 | 0.50 | 0.50 |
| 2 of 4 | 0.50 | 0.97 | 0.75 | 0.45 | 0.50 |
| 1 of 4 | 0.25 | 0.95 | 0.66 | 0.45 | 0.50 |
| 5 of 20 | 0.25 | 0.94 | 0.61 | 0.48 | 0.50 |

The columns are values of `*anticipationconfidence`, the setting ONA already has for how much a failed
anticipation weighs. ONA adds the evidence against a rule at every anticipation, also at the ones that then
come true, and keeps it tiny (0.01) so that the evidence for a rule outweighs it about ninety to one. So at
the default a rule that held once in four rounds has frequency 0.95, and raising the setting pulls every
rule to 0.5, the rule that always held included. No value gives the share. For ONA's own purpose (choosing
what to do, while still trying things out) that is a workable design. For beliefs she is to voice, and for
statistics a planner is to trust, the frequency should be the share: evidence against a rule only when what
it anticipated has failed to come in time, counted like evidence for it.

## What comes next (proposed order)

1. Evidence against a rule only when its anticipation has failed, behind a switch, upstream's way kept.
2. `Decision_Anticipate`'s declarative pass through the inverted atom index: only concepts that share an
   atom with a rule's condition can match it.
3. The flood of derived compounds: which derivations our kind of input needs. To be judged on recorded play.
4. Held until recorded play shows what matters: questions deriving questions, the reasoner's state in one
   structure (several reasoners in one process), saving and loading, reclaiming names, and a store for
   implications that takes memory only for what is used.

The comparison of ONA with the NAL of P. Wang's book is in the maidbrain repository,
`planner/ona-against-nal-2e.md`.
