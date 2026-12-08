# Babalon in Lean

This project formalizes the Babalon rules based on `da709440fa6be5989b8972464467628c5dd45175`. It uses Lean 4.19.0 and its bundled libraries. Its strongest result concerns the limits of the experiment's policy search. It also checks the corrected v2 handoff against Commonwealth’s treatment of objections to supporting evidence.

## Can any of the 27 policies beat the default?

For any ordered list of tasks, fixed grants and starting budgets in the model, the tasks a candidate completes form an **initial segment of the tasks the default completes, in the same order**. Both policies choose the first permitted task that fits. The candidate can only substitute a tool after the scheduler has chosen the task. Choosing the required tool produces the same result and consumes the same resources. At the first substitution, the host refuses the proposal and the runner ends. Tasks skipped for lacking grant or sufficient records cannot become eligible later in that run. The induction is in [Policy.lean](Babalon/Policy.lean).

It follows that none of the 27 maps can beat the default on audited completion under these assumptions. All 810 pairs of mapping and published scenario were also run on fresh Python/SQLite workshops. Lean checked the actual ordered task IDs. The structural theorem applies beyond the 30 exposed scenarios, under the same scheduler, fixed grants, correct reducer, successful audits and absence of outside intervention. A new scheduler or a different objective would require a new proof. The gate still has meaningful promotion and rollback rules for hypothetical eligible candidates.

## Which objections survive a handoff?

The v1 summary reader lost the entire advice view when an objection referred to an observation or testimony cited by a lesson. In v2 a direct lesson reference is sufficient. For an indirect reference, the reader checks the selected lesson’s review in the same summary. The objection ID, reference, actor, account and open or addressed status must match. The receipt records the review’s JSON pointer, and each open indirect objection names the evidence it challenges. A missing or conflicting link yields `UNAVAILABLE`. Frozen v1 sessions retain their original interpretation. [Summary reader](../babalon/handoff.py)

In a fresh run of the pinned Commonwealth implementation, a neighbor objects to `observe-5` and `testify-6`, both cited by `lesson-14`. The handoff returns `COMPLETE` and preserves the original direct objection (`counterstory-16`) and both new ones (`counterstory-24` and `counterstory-25`). Its objection records match the event-level advice routine, including their order, authors, words and indirect targets. The public recount command accepts the original 24-event history. The additional events create a new history, so the comparison on that history uses the event routine directly. [Reproduction](check_commonwealth.py) · [Event recount](../babalon/recount.py)

The summary’s lesson review and advice originate in the same snapshot. Lean proves agreement with event membership **when the review faithfully reports that link**. A self-consistent but inaccurate summary can still disagree with the events. The comparison suite includes this case. [Formal statements](Babalon/Evidence.lean)

## Rules covered

| Component | What Lean checks | Evidence boundary |
| --- | --- | --- |
| [Arithmetic and host](Babalon/Host.lean) | Three reductions on signed integers. Submission precedence, replay, conflict, grant and contract checks, charging, stop and audit. A failed audit leaves a pending obligation. | Begins with a validated envelope. The adapter supplies identity, current-view and receipt comparisons. SQLite isolation, persistence and byte validation run in Python. |
| [Policy and promotion](Babalon/Policy.lean) | Ordered completions, strict improvement over both comparators, per-scenario regressions, issued receipt comparison, epochs and rollback. | The completion projection starts with fresh workshops. Scores are well-formed, aligned evaluator reports. Receipt contents and digest identities are supplied at the interface. |
| [Evidence and grading](Babalon/Evidence.lean) | Per-view charges, unavailable evidence, cached reads, active and revoked retries, missed deadlines, the final last-credit grading decision and three-axis successor verdict. | A receipt's recorded charge can be one on a retry with zero new work. Python validates the frozen input, builds admissible citations and checks the coding witness. The model does not establish truth or source independence. |
| [Remedy review](Babalon/Remedy.lean) | Credits and full returns by transfer, delivery balance, burden bounds and same-case disagreements. Full credit can coexist with reported inability to use an award. | The posting reducer assumes valid scope, time, positive amount and unique record IDs. The conflict assessment retains reports from all declared scopes. A report time or duplicate account cannot decide which claim is true. |
| [Source map](source_map.tsv) | Each claim names a Python declaration, a document heading and a checked Lean statement. The generated catalogue checks resolution and unique rule IDs. | A valid reference establishes that its target exists. Comparing prose, code and observed results establishes whether the interpretation fits. |

## Reproduce

With the pinned Lean toolchain and Python 3.11 or later, run from the repository root:

```sh
cd formal
lake build
python check_sources.py
python compare_runtime.py
python check_mutations.py
```

The source checker writes a file-hash and line-number index to `.lake/source-index.json`. The comparison writes the actual propositions to `.lake/RuntimeComparison.lean`. The mutation check changes one rule at a time, compiles the change, then requires the original witness to fail. It tests the exact record-budget boundary, stopping after a mismatched operation, exhausted inspection credit, loss of an evidence-linked objection and opposing findings at one tick.

To reproduce the additional upstream handoff example, check out the Commonwealth revision `ae5037b0dcf1e51a6f30614996ffcd0bbb01f584` in a separate clean checkout. From this directory run `python check_commonwealth.py /path/to/unfinished-commonwealth`. The ordinary comparison suite uses only Babalon's bundled fixtures. [Pinned Commonwealth source](https://github.com/LadyElinor/unfinished-commonwealth/tree/ae5037b0dcf1e51a6f30614996ffcd0bbb01f584)

## Verification record

Lean checked 32 named model theorems and a generated catalogue theorem covering 32 source mappings. All 1,591 Python/Lean comparisons passed. Five deliberately changed rules failed their witnesses. The Python suite passed all 128 tests with the optional last-credit dependency installed.

| Runtime comparisons | Count |
| --- | ---: |
| Arithmetic, submissions and audits | 132 |
| All mappings on all published scenarios | 810 |
| Promotion gate | 56 |
| Durable inspection replies and remaining credits | 108 |
| Pinned timing recount and objection references | 41 |
| Successor verdicts and last-credit grades | 67 |
| Remedy, personal account, posting sequences and burden | 118 |
| Findings grouped by case and time | 259 |

The proofs apply to the stated projections. Full refinement of the Python runtime, concurrent storage and restart behavior, QuickJS execution, the full coding witness, and separate research branches remain outside this specification. No new operational permission follows from a result.

The method follows Lexifina’s use of typed rules and checked references. Here the second reading compares each rule with Babalon’s implementation and a runnable example. [Lexifina’s method](https://lexifina.com/blog/logical-errors-in-us-law)
