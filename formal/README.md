# Babalon in Lean

This project formalizes the Babalon rules on `main` at `da709440fa6be5989b8972464467628c5dd45175`. It uses Lean 4.19.0 and its bundled libraries. Its strongest result concerns the limits of the experiment's policy search. It also identifies a difference between two implementations of an objection reference.

## Can any of the 27 policies beat the default?

For any ordered list of tasks, fixed grants and starting budgets in the model, the tasks a candidate completes form an **initial segment of the tasks the default completes, in the same order**. Both policies choose the first permitted task that fits. The candidate can only substitute a tool after the scheduler has chosen the task. Choosing the required tool produces the same result and consumes the same resources. At the first substitution, the host refuses the proposal and the runner ends. Tasks skipped for lacking grant or sufficient records cannot become eligible later in that run. The induction is in [Policy.lean](Babalon/Policy.lean).

It follows that none of the 27 maps can beat the default on audited completion under these assumptions. All 810 pairs of mapping and published scenario were also run on fresh Python/SQLite workshops. Lean checked the actual ordered task IDs. The structural theorem applies beyond the 30 exposed scenarios, under the same scheduler, fixed grants, correct reducer, successful audits and absence of outside intervention. A new scheduler or a different objective would require a new proof. The gate still has meaningful promotion and rollback rules for hypothetical eligible candidates.

## Which objections survive a handoff?

The summary reader requires every counterstory in the supplied advice to refer directly to the lesson ID. The event recount also recognizes references to records cited by the lesson. Lean proves these predicates give opposite answers whenever the cited record has a different ID from the lesson. [Evidence.lean](Babalon/Evidence.lean)

The original pinned demo uses a direct reference to `lesson-14`. Both readers recognize the objection. In a fresh run of the pinned upstream implementation, the neighbor adds a second objection referring to `observe-5`, which the lesson cites. The upstream workshop accepts it as `counterstory-24`. Its summary lists both open objections. Babalon’s summary reader returns `UNAVAILABLE` for the entire advice view. Babalon’s event-level advice routine retains both `counterstory-16` and `counterstory-24`. An unavailable view can therefore reflect an unsupported reference shape even when the source records the objection.

The extended journal is a new history. The public `recount` command requires the exact 24-event pinned history. The comparison on the extension is with its advice routine, while the original journal also passes its pin. The summary omits the lesson’s list of supporting evidence from the advice object. Establishing an indirect link requires the cited lesson record or an equivalent verified link. [Summary reader](../babalon/handoff.py) · [Event recount](../babalon/recount.py)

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

The source checker writes a file-hash and line-number index to `.lake/source-index.json`. The comparison writes the actual propositions to `.lake/RuntimeComparison.lean`. The mutation check changes one rule at a time, compiles the change, then requires the original witness to fail. It tests the exact record-budget boundary, stopping after a mismatched operation, exhausted inspection credit and opposing findings at one tick.

To reproduce the additional upstream handoff example, check out the Commonwealth revision `ae5037b0dcf1e51a6f30614996ffcd0bbb01f584` in a separate clean checkout. From this directory run `python check_commonwealth.py /path/to/unfinished-commonwealth`. The ordinary comparison suite uses only Babalon's bundled fixtures. [Pinned Commonwealth source](https://github.com/LadyElinor/unfinished-commonwealth/tree/ae5037b0dcf1e51a6f30614996ffcd0bbb01f584)

## Verification record

Lean checked 29 named model theorems and a generated catalogue theorem covering 30 source mappings. All 1,556 Python/Lean comparisons passed. Four deliberately changed rules failed their witnesses. The original Python suite passed all 124 tests with the optional last-credit dependency installed.

| Runtime comparisons | Count |
| --- | ---: |
| Arithmetic, submissions and audits | 132 |
| All mappings on all published scenarios | 810 |
| Promotion gate | 56 |
| Durable inspection replies and remaining credits | 108 |
| Pinned timing recount and objection references | 6 |
| Successor verdicts and last-credit grades | 67 |
| Remedy, personal account, posting sequences and burden | 118 |
| Findings grouped by case and time | 259 |

The proofs apply to the stated projections. Full refinement of the Python runtime, concurrent storage and restart behavior, QuickJS execution, the full coding witness, and separate research branches remain outside this specification. No new operational permission follows from a result.

The method follows Lexifina’s use of typed rules and checked references. Here the second reading compares each rule with Babalon’s implementation and a runnable example. [Lexifina’s method](https://lexifina.com/blog/logical-errors-in-us-law)
