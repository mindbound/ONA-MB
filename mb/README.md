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

(Times from before the speed-up described below; with it the long example takes 1.7 s with upstream's
sizes and 0.8 s with the profile.) Two-byte atoms cost about a quarter more time and a third more memory at
the same sizes. Starting the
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
- **A speed-up with the same output** (`Decision.c`, `Decision_Anticipate`): in every cycle, for every
  rule, the function looked at every concept, checked its term for variables, and only then found out that
  the concept's belief was too old to be used; and it set up two unifications, of some kilobytes each, for
  concepts that a glance at the constants rules out. Now it goes through the concepts with a recent belief
  only (a list made once and made again whenever something was derived, so the same pairs are processed in
  the same order), and compares constants before unifying. Nothing else changes: the output of all 57
  examples is the same as before, for upstream's sizes and for the profile's. ONA's long example takes 1.7 s
  instead of 40.5 s; all 57 take 48 s instead of 85 s (with the profile 7 s).
- **Evidence against a rule only when its anticipation failed** (`Decision.c`, `Decision.h`, `Cycle.c`,
  `Shell.c`, two values in `Config.h`): the runtime setting `*anticipationfailureconfidence=`, off by default.
  See point 3 below.
- `Config.h`: the profile's include at its end. `ConfigMB.h`: the profile.
- `main.c`: the `sizes` argument.
- `mb/`: this file, `check.py`, `measure_steps.py`, `measure_anticipation.py`, `measure_survival.py`.

## What the measurements say about using ONA for Maid Brain

**1. Names are never given back.** An atom, once made, stays for the life of the process, also when every
concept that used it is forgotten. With one name per creature she meets, even 65,535 run out in time, and a
saved memory would carry them along. Either the side that feeds the reasoner reuses names, or the reasoner
learns to reclaim them. Not done.

**2. A step gets slow when statements share terms** (`python3 mb/measure_steps.py`, the profile; a step is
one statement and one inference cycle; 400 statements):

| Each property shared by | Before the speed-up | With it | Concepts at the end |
|---|---|---|---|
| 1 subject (nothing shared) | 0.2 ms a step | 0.2 ms | 400 |
| 2 subjects | 45 ms | 0.4 ms | 2,400 |
| 4 subjects | given up after 100 s | 2.2 ms | 4,096 (all there are) |
| 8 subjects | given up after 100 s | 12 ms | 4,096 |

A profiler put 97 % of the time in `Decision_Anticipate`: in every cycle, for every declarative rule, it
went through **every** concept. With the speed-up it goes through the concepts with a recent belief only,
and the time is that of rules times those. (A warning for the next one who profiles this: with link-time
optimisation the profiler's function names were wrong; the hot call was the test for variables, not
unification. Count calls before believing a name.) What remains:

- With eight subjects a property a step still takes 12 ms: some ten thousand rules against a hundred recent
  concepts, in every cycle. An index from a constant to the recent concepts that hold it would cut that
  again. Not done; the flood comes first, since it is what makes the rules and the recent concepts so many.
- The flood. 400 statements become 2,400 concepts with two subjects a property, and fill all 4,096 with
  four: compounds derived from the shared terms, which also push out what was observed. Two settings of
  `Config.h` (the profile can set them for an experiment) cut the time before the speed-up, but not this:
  with `-DMB_DECLARATIVE_IMPLICATIONS_CYCLE_PROCESS=false` 17 of the 101 strict expectations of ONA's
  examples fail, with `-DMB_SEMANTIC_INFERENCE_NAL_LEVEL=4` 19, and the concepts fill up all the same.

Maid Brain's observations share terms by nature (many creatures at few places), so both have to be dealt
with in the reasoner. On the first recording of real play they did not show yet: four or five creatures
were in her memory, and a question took about a second.

**3. A rule's frequency is not the share of times it held** (`python3 mb/measure_anticipation.py`: "hiss"
in every round, "blast" after it in some):

| Blast followed | Share | at 0.01 (default) | at 0.1 | at 0.5 | at 0.9 |
|---|---|---|---|---|---|
| 4 of 4 | 1.00 | 0.98 | 0.81 | 0.53 | 0.50 |
| 3 of 4 | 0.75 | 0.97 | 0.79 | 0.50 | 0.50 |
| 2 of 4 | 0.50 | 0.97 | 0.75 | 0.45 | 0.50 |
| 1 of 4 | 0.25 | 0.95 | 0.66 | 0.45 | 0.50 |
| 5 of 20 | 0.25 | 0.94 | 0.61 | 0.48 | 0.50 |

The columns are values of `*anticipationconfidence`, the setting ONA has for how much a failed
anticipation weighs. ONA adds the evidence against a rule at every anticipation, also at the ones that then
come true, and keeps it tiny (0.01) so that the evidence for a rule outweighs it about ninety to one. So at
the default a rule that held once in four rounds has frequency 0.95, and raising the setting pulls every
rule to 0.5, the rule that always held included. No value gives the share. For ONA's own purpose (choosing
what to do, while still trying things out) that is a workable design. For beliefs she is to voice, and for
statistics a planner is to trust, the frequency should be the share.

**ONA-MB can do that now: `*anticipationfailureconfidence=0.9`** (0, the default, is upstream's way). An
anticipation then waits for its consequence: evidence against the rule is added only if the consequence has
not come within `EVENT_BELIEF_DISTANCE` cycles of the condition, with the given confidence, and whatever
the rule's expectation was (successes count whatever it was, too). The same rounds:

| Blast followed | Share | Upstream's way | Waiting, 0.9 |
|---|---|---|---|
| 4 of 4 | 1.00 | 0.98 | 1.00 |
| 3 of 4 | 0.75 | 0.97 | 0.75 |
| 2 of 4 | 0.50 | 0.97 | 0.50 |
| 1 of 4 | 0.25 | 0.95 | 0.25 |
| 5 of 20 | 0.25 | 0.94 | 0.25 |
| 15 of 20 | 0.75 | 0.97 | 0.75 |

The confidence then grows with the number of rounds alone (0.41 after 4, 0.78 after 20). What to know:

- With the setting at 0 nothing changes: the default build gives upstream's output on 57 of 57 examples.
- With it at 0.9 for everything (`-DMB_ANTICIPATION_FAILURE_CONFIDENCE=0.9`, the profile's sizes, 10
  operations), ONA's own tests pass and 98 of the 101 strict expectations are met. Two of the three unmet
  ones expect upstream's truth value of a learned rule (`preferspecific.nal`, `school.nal`). The third is a
  different action taken (`avoid2.nal`): stronger evidence against changes what it chooses to do. So this
  is a setting for a reasoner that observes; for one that acts it needs a look of its own.
- Rounds in which the condition came and the consequence did not, before the rule was ever formed, are not
  counted against it: there was no rule yet to anticipate with. Four such rounds and then four in which the
  blast followed give 1.00.
- It waits only for a definite consequence (no variables left) and for at most 128 anticipations at once;
  otherwise upstream's way is taken for that one.
- The profile leaves it off for now; switch it on per run until it has been through recorded play.

**4. Told as lasting beliefs, evidence is lost before it is counted** (`python3 mb/measure_against.py`,
`python3 mb/measure_cases.py`; upstream's sizes and the profile give the same; 2026-11-28).

- **The same five statements in every order.** A candidate shares one property with a source and differs
  in another; the source has a property p. Counting both, the candidate's likeness to the source is
  (0.50; 0.62) and "the candidate has p" (0.50; 0.28). Of the 120 orders of telling, the likeness counts both
  in 16 (in 60 only the property for, in 44 only the one against) and the answer on p in none: it is
  (1.00; 0.40) in 100 orders, (0.00; 0.40) in 16 and (0.93; 0.38) in 4. With both properties for (`--both-for`):
  none and none.
- **Cases.** N makers with a property and N standing by without it, then a new one. Told as lasting
  beliefs, the rule learned stands after 5 cases where one case puts it, after 10 where two would, after 20
  where five would, after 40 where twelve would. Told as events in time (`--events`), every case is
  counted: the rule's evidence after 1, 2, 5, 10, 20, 40 cases is that of 1, 2, 5.1, 10.3, 20.7, 41.4.
- **Why,** read from traces (`*volume=100`):
  1. **One belief a concept** (`Concept.belief`, "the highest confident eternal belief"). What the reasoner
     derives about a statement is revised into the same belief as what it was told, and the belief's stamp
     then holds the evidence of both. After one case it predicts from "m2 has a gun" that m2 is a maker.
     When it is then told so, telling and prediction become one belief, and that belief can no longer be
     paired with "m2 has a gun" as a second case: the two now share evidence. So a prediction that comes
     true keeps the case from being counted. For events ONA keeps the two apart (`predicted_belief` beside
     `belief_spike`), which is why the same cases told as events are all counted.
  2. **At most 80 related concepts** are matched with a selected event (`BELIEF_CONCEPT_MATCH_TARGET`), and
     derived compounds fill them (finding 2's flood), so the one concept that matters may not be reached.
  3. **The more confident conclusion stays.** A lasting conclusion with less confidence than the belief its
     concept holds is dropped before it is worked on (`Memory_addCyclingEvent`: "more radical than
     OpenNARS"), and of two that share evidence the more confident is kept
     (`Inference_RevisionAndChoice`). A conclusion from all the evidence can be the less confident one:
     (0.50; 0.28) from both properties against (1.00; 0.40) from one. It never replaces the other.
- **An experiment, not in the fork** (`mb/experiments/told-slot.diff`, a dozen lines of code): a second
  belief a concept that holds what was told and nothing derived, taken as the premise where the merged
  belief shares evidence with the event; and the limit of 80 lifted. With it the likeness counts both properties in 120 of
  120 orders, for-and-against and both-for alike, and every case is counted (the rule after 2, 5, 10 and 20
  cases: confidence 0.62, 0.80, 0.89, 0.94, which is what NAL's functions give). The answer on p with one
  property for and one against still counts both in none of 120 orders: that is point 3, and it is NAL's own
  choice rule (the higher confidence wins), not a matter of this implementation. What it cost: some
  questions had no answer within the cycles given, and 40 cases answered nothing at all.
- **Also seen:** the pass that applies lasting implications in `Decision_Anticipate` does not check for
  shared evidence (the check is commented out where `resulteternal` is revised into the concept's belief).
  It derived `<{c} --> {c}>` at frequency 0.07, from a stamp that holds the same inputs twice.

- **Set beside OpenNARS 3 and OpenNARS 4** (`python3 mb/compare_opennars.py`, 2026-11-28; how each is
  built and run is at the top of that file). OpenNARS 3 keeps a table of beliefs a concept and does not
  have this loss: the likeness counts both properties in 113 of 120 orders (one for, one against) and 98 of
  120 (both for), and of 1, 2, 5, 10, 20, 40 cases told as lasting beliefs it counts 1.0, 2.0, 4.9, 10.0,
  19.3, 39.9. So points 1 and 2 are ONA's own. Point 3 is not: OpenNARS 3 first answers "c has p" from all
  the evidence in 51 of 120 orders and by 3,000 cycles has replaced that answer with a more confident one
  from part of it in all 120. And it pays for its table: asked about a new case after 20 or 40 cases it
  gave no answer in 3,000 cycles, where ONA answers at once. OpenNARS 4 (a pre-alpha) could not be judged:
  its default engine raised errors and left most questions open.

What it means for Maid Brain is in the maidbrain repository,
`planner/research-2026-11-28-what-holds-nars-back.md`.

## What comes next (proposed order)

1. Done: evidence against a rule only when its anticipation has failed (`*anticipationfailureconfidence`).
   To do: run it on recorded play, then decide whether the profile sets it.
2. Done: `Decision_Anticipate`'s declarative pass goes through the concepts with a recent belief only.
3. The flood of derived compounds. A first look: 40 statements (ten properties, four subjects each) become
   2,040 concepts. Apart from the 40, they are sets of the subjects that share a property
   (`<{a1 a2} --> [b]>` and sets of sets), conjunctions of the statements
   (`(<{a1} --> [b]> && <{a2} --> [b]>)`), and inheritance and similarity between the subjects and between
   them and those sets (`<{a1} --> {a2}>`, `<{a1} <-> {a2}>`).
   **No derivation is to be switched off for it** (the lead, 2026-11-28: what looks useless for "who made
   that sound" may be what another question needs). And there is no need to: the flood does not push out
   what was observed. After 2,000 statements with four subjects a property, in a memory of 4,096 concepts
   that is full, every one of the 2,000 is still answered, the oldest included
   (`python3 mb/measure_survival.py`): ONA forgets what it derived first. So the flood costs time (see
   point 2) and fills the memory, and what to work on is how much is derived in a cycle and in what order,
   not which rules exist. To be judged on recorded play.
4. Held until recorded play shows what matters: questions deriving questions, the reasoner's state in one
   structure (several reasoners in one process), saving and loading, reclaiming names, and a store for
   implications that takes memory only for what is used.

5. From finding 4, none of it decided: for lasting beliefs, what was told kept apart from what was derived
   (as ONA does for events); the number of related concepts matched; the missing check for shared evidence
   in `Decision_Anticipate`. The experiment's patch is the starting point, not the design.
   The lead (2026-11-28): lasting beliefs may be wanted in the long run, and that is to be arrived at or
   refuted by experiment, not decided beforehand. Until an experiment asks for them the fork is not changed
   for them. ONA is tried first the way it is built to be used: one reasoner a run, perceptions as events
   (maidbrain, `planner/nal-cases-plan.md`).

The comparison of ONA with the NAL of P. Wang's book is in the maidbrain repository,
`planner/ona-against-nal-2e.md`.
