# When a person declines and a remedy is already owed

A person accepts an existing award, declines a public meeting and further contact,
and warns that an eligibility rule is still hurting people. They can leave at that
point. The paying office owns the award. A separate reviewer can use the original
account and institutional records to investigate the rule. A finding in the
packet identifies another case owed correction. The person has no duty to attend,
repeat their account, accept publicity, offer forgiveness or verify the institution's work.

## Reproduce the case

Run these commands from the repository root using Python 3.11 or newer.

```sh
d=tests/fixtures/commonwealth
python -m babalon remedy-review "$d/owed-assistance.json" --as-of 6
python -m babalon remedy-review "$d/owed-assistance.json" --as-of 6 --register "$d/receiving-register.json"
python -m babalon remedy-review "$d/owed-assistance.json" --as-of 6 --register "$d/receiving-register.json" --account "$d/voluntary-remedy-account.json"
```

| Observation at tick 6 | Expected result |
| --- | --- |
| Institution's packet alone, including its own claim that 100 units were credited | Delivery unverified. All 100 units still need evidence. The review office owns the rule inquiry. Exit 3. |
| Separate synthetic receiving register | Net credit of 100 units to the awarded recipient. The personal outcome is unknown. The objection and the finding on other-8 remain open. Exit 3. |
| Same register plus a volunteered report of being unable to use the award | Both observations survive. The paying office owns follow-up on access, and the review office still owns the rule inquiry. Further contact remains declined. Exit 2. |

The third command explores an alternative history in which the person initiates
a report. It grants no permission to solicit another response. The first two
commands require no subsequent input from the person.

## Three accounts of the same credit

Run the receiving-register command above with no account, then repeat it with
`--account "$d/late-remedy-account.json"` and `--account "$d/leaving-remedy-account.json"`.
All three use the same award, register, review tick and participation choices.

| What the operator supplies | What the reviewer records |
| --- | --- |
| No subsequent account | Personal outcome `unknown`. The existing rule inquiry stays with the review office. |
| The person reports the money arrived after they lost the room | An unclassified account reference for the reviewer. The words stay in the source file. |
| The person says that being free to leave mattered most | A distinct unclassified reference for the reviewer, under the same rule. |

All three runs show 100 units of net credit, the same open objection and a
partial review (exit 3). The person owes no response. A reviewer can locate a
retained account by its opaque record ID and check its canonical digest against
`personal_outcome.account_digest`. The operator must retain and control access
to the original file. A digest alone cannot recover the words.

The report identifies itself as `babalon.remedy-review.v3`. The optional
`babalon.voluntary-remedy-account.v2` input binds a nonblank `account` of up to
2,000 characters to the case, award, speaker, record and observation time. The
reviewer preserves a reference regardless of the vocabulary. It assigns human
review of the supplied record to the existing inquiry owner. The words confer
no grant, trigger no contact and receive no score. A mismatched case, speaker
or award, invalid time or malformed envelope remains a source error.

The three recognized v1 `outcome` labels retain their prior meanings. When a
v1 account contains another bounded, nonblank string, the v2 reviewer keeps its
reference as `recorded_unclassified`. Narrative prose in the v2 `account` field
receives this treatment even if its entire text matches a recognized v1 label.

The `recorded_burden` section reports entries, known units and the number of
unknown costs separately for the affected person and the institution. An
optional visit can take five units of someone's time. A required visit costing
zero recorded units can still be an imposed condition. An empty work list
supports only a count of recorded entries. Unrecorded burdens may remain.

## Asking the next question

Use `--questions records` to draft questions for the responsible offices.
Each question identifies its owner, the record IDs that prompted it and the
decision its answer could inform.

```sh
d=tests/fixtures/commonwealth
python -m babalon remedy-review "$d/owed-assistance.json" --as-of 6 --questions records
python -m babalon remedy-review "$d/owed-assistance.json" --as-of 6 --questions records --register "$d/receiving-register.json"
```

Without the register, the paying office is asked what the receiving records
show. A register supporting exactly 100 units resolves that question. The
review office still has a question about the file marked for correction. An
empty register establishes a zero recorded balance and changes the question
to reconciling the difference. A volunteered narrative adds a question for
the reviewer of the existing account. The guide never reads the narrative.

`--questions invited` means the operator reports that the person has invited
questions in the current conversation. When the packet also records accepted
further contact and contains no mandatory work assigned to the person, the
guide drafts one optional invitation for the person to name a question of
their own. Declined or unanswered contact suppresses that prompt. Merely
volunteering an account does not invite further questions. Neither mode sends
a message, records an answer, changes the award or changes the review status.
The operator's report of an invitation is unverified.

### Where the question design comes from

- J. G. Fitch's teaching lecture warns that a questioner can reject a valid
  answer simply because it differs from the one they expected. He also invites
  learners to put their own questions to the teacher. These observations on
  wording and participation apply to a review even when the answer is unknown
  to everyone. See printed pp. 102, 112–113 and 138. [The Art of Questioning, ninth edition](https://archive.org/details/artofquestioning00fitcrich)
- Joseph Buckley's 2022 article and the supplied October 2025 Reid publication
  recommend an open account and checking it against case evidence. The latter
  discusses contamination when an interviewer supplies the very detail later
  taken as corroboration (pp. 8–10). In a remedy review a second file repeating
  the first file's account still has the same source. [Reid principles of practice](https://reid.com/resources/investigator-tips/principles-of-practice-how-to-conduct-proper-investigative-interviews-and-interrogations)
- Michael Bret Hood and Lawrence J. Hoffman describe the information-gathering
  aim of PEACE and the risks of bias and pressure in accusatory questioning.
  Our design uses neutral drafts about evidence. It assigns no credibility
  scores from demeanor, silence or wording. [FBI Law Enforcement Bulletin, 2019](https://leb.fbi.gov/articles/featured-articles/current-state-of-interview-and-interrogation)

In an invited conversation, a human might first ask what the person wants the
office to understand, listen, and offer the person a chance to correct the
reviewer's reading. A reviewer weighing a disputed factual claim can ask
which observation would change their own view. The operator should also ask
what can proceed if that question remains unanswered. These are practices to
evaluate with willing participants. Running a template checks which prompts
are drafted and who bears the work. Their usefulness to a particular person
remains an open question.

## Uncertainty about a specific claim

The receiving register can establish the recorded balance while the person's
experience remains unknown and two offices disagree about another case.
The report keeps these three statements separate. It assigns no numerical
confidence to testimony, institutional records or personal value.

The inquiry's `finding_assessments` groups all supplied findings by case, with
record ID, reporting controller, tick, result and whether the finding fits
the declared assignment and inventory. Read this section for the evidence
behind a question. The older `reported_open_findings` field is a filtered
index. Only the v3 report carries the full projection. The guide can still
read archived v2 reports with their original, more limited question logic.

| Evidence supplied for a case | Interpretation and next question |
| --- | --- |
| Listed file with no finding | Missing. Look for an existing file-level finding. |
| An explicitly inconclusive finding | An office examined the question and reported uncertainty. Ask what observation is missing. A substantive report alongside that entry remains visible. |
| Only one substantive conclusion appears | Attribute it to the listed reporters. A review outside the declared assignment needs a scope check. Repetition adds references and carries no voting weight. |
| One review reports a correction owed and another reports none found at the same tick | The reports disagree. Preserve both and ask what evidence each used. Exit 2, even if one position has more records. |
| The opposing findings have different ticks | Ask what changed, if anything. A later filing could reflect a correction, new evidence or a difference in scope. Both records survive. Differing dates alone leave the report partial (exit 3). |

Ticks date reports. A disagreement flag identifies a difference worth
reconciling. It establishes neither fault nor which account is true. The
institution retains responsibility if the sources cannot be reconciled.
Different cases are assessed separately. The inventory distinguishes missing
or unusable coverage from a matched reviewer's claim of complete or incomplete
coverage. Only a matched inventory can identify cases as listed but lacking
a finding. The underlying files and source independence remain unverified.

The Commonwealth E1 study includes identical observations paired with opposite
simulated truths, and apparently distinct sources copying one origin. An
honest system can give the same uncertain answer in both worlds. More copies
cannot resolve the ambiguity. The remedy packet supplies controller labels
and report times. It contains no authenticated lineage of the observations
behind each report. [Commonwealth E1 design](https://github.com/LadyElinor/unfinished-commonwealth/blob/3688dcdfa70b27531c8f0d3bd315a88736c87655/docs/UNCERTAINTY_V1_DESIGN.md)

Where the data warrant numbers, v3 supplies `recorded_work_unit_bounds`.
If entries sum to five known units and one cost is missing, the range for
those entries is 5 through 1,000,000,005. The upper end uses the schema cap
of one billion per entry. It may be too loose to guide a decision. An
observed zero narrows the range to exactly five. No finite upper bound on
unrecorded work or lived burden follows from this arithmetic.

For a future forecast such as whether a correction will be verified by an
agreed deadline, define the event, horizon and observation process before
issuing probabilities. Compare prospective forecasts against a base-rate
forecast on independently held cases. Examine calibration and Brier score,
and report abstentions, unresolved outcomes and coverage separately. A missed
observation leaves an outcome unverified. This study contains no such
calibrated forecast. [IPCC guidance on evidence, agreement and likelihood](https://www.ipcc.ch/site/assets/uploads/2018/12/ar5_uncertainty-guidance-note.pdf) · [Forecast calibration and proper scores](https://doi.org/10.1073/pnas.2016191118)

## Evidence and scope

For a dispute about the governing rule, use the separate
[decision authority review](DECISION_AUTHORITY_REVIEW.md). It asks who assesses
the evidence, who can choose or change the duty, and who can provide rights
review or interim help before the consequence becomes irreversible. The
[manual worksheet](../examples/decision-review-template.md) records those roles
and the finite route to a binding decision. It is not an input to `remedy-review`;
the closed JSON profiles and their existing meanings remain unchanged.

A justified allocation can leave a serious loss and an outstanding obligation.
Closing one allocation round or appeal therefore needs a separate account of
unmet needs, available help, the owner of each continuing duty, and its next
review. Unmet need alone does not establish a legal violation. Nor does a
defensible allocation establish that the affected person's need disappeared.
Unknown delivery or personal outcomes remain unknown, and an institution must
not make continued assistance conditional on testimony, contact or forgiveness.

The trusted, read-only operator supplies local bounded JSON snapshots. The command
cannot contact anyone, make a transfer, approve a case or change a policy. It
accepts a projection of the upstream `owed-assistance-1` format. It reads the
award, warning, participation, work, assignment, inventory and reported findings. Its
digest covers the canonical case. The original words stay in the source packet.
The report carries the record reference and digest. Sender transfer rows are
outside the projection. Findings are attributed to the supplied
packet. The reviewer does not certify inventory coverage or adjudicate the rule.

This synthetic receiving register is scoped to one award, case, recipient and
observation tick. Its declared controller must be `settlement-register`.
Within the snapshot, the checker sums unique credits and subtracts full returns
against previously credited transfers. A return reopens the amount that needs
delivery evidence. Duplicate credits, unsupported returns, wrong-scope and stale
registers cannot discharge the obligation. An absent register leaves the net
unknown. An inspected empty register supports a zero net balance. Excess credit
requires review. Scope and chronology checks apply to the records used in each
projection. At most 32 postings are accepted.

A required task assigned to the affected person is a disagreement even when it
costs zero recorded units. The institution owns removing the condition. Choices
are recorded separately for repeat testimony, further contact, public
reconciliation and publicity. Missing choices stay unanswered. A voluntary
account may report access, a difficulty using the remedy, or disputed records.
The report retains its source and leaves the objection open even when use is
reported. The operator is trusted to supply the correct account, role identities
and complete receiving snapshot. Files may share an author or be replaced. Their
digests establish identity of the supplied content only. The profile has no
ingestion authentication, persistent case history or evidence of actual delivery.
The receiving register and voluntary accounts are fictional Babalon fixtures.

## What would finish this research milestone?

| Gate | Owner and evidence needed to pass |
| --- | --- |
| Local invariants (implemented) | Run the CLI and paired regressions. Vary participation while fixing the award. Test partial, returned, duplicate and misdirected credit, burden shifted to the person, missing reviewer and a voluntary challenge after credit. The report must identify who still owes what. |
| Continuity of responsibility | Build a restartable case history with a named institutional owner, due date and escalation owner for each open duty. Exercise handoff, returned credit, inaccessible remedy, missed follow-up and staff departure. A successor must recover the duty and its original objection. Keep the disposition of an allocation or appeal separate from remaining needs and duties. Require evidence for correction of other affected files before closing their inquiry. |
| Independent evaluation | An independent case custodian and separate grader freeze unseen cases and expected outcomes before the evaluated revision sees them. Count false closures, newly imposed participation conditions, lost objections and orphaned duties per case. Any one of those failures blocks advancement. Publish disagreements and the version tested. |
| Review by affected people | Invite people with relevant experience to shape the scenarios and judge whether the choices are understandable, the route to correction is usable and the institution carries the work. Offer voluntary, compensated participation unrelated to benefit eligibility. Let people decline contact and withdraw from the review. Treat unresolved criticism as a finding. |
| Decision on any real use | A separately authorized institution identifies the mandate, funding, evidence assessor, decision maker, independent reviewer, timely interim help and final appeal route. Name who can revise the rule and review the protector. Record scoped permissions, suspension conditions and responsibility for service continuity before any adapter is proposed. A local pass or completed worksheet supplies no authority to contact people or move resources. |

A research release can finish the technical and evaluation gates while stating
exactly whose judgment it includes. Actual benefit requires evidence about
consequences. People retain the option to say what the record missed or to leave
without doing further work.

## Trace the evidence for each finding

```sh
python -m pip install git+https://github.com/LadyElinor/GeometricReasoner.git@724f22af827172af1216e62983fca741ba550598
python -m babalon remedy-review tests/fixtures/commonwealth/owed-assistance.json --register tests/fixtures/commonwealth/receiving-register.json --as-of 6 --explain
```

The example returns the usual PARTIAL status (exit 3). Inspect
`evidence.credit.finding` for exact recorded credit and
`evidence.assessments` for each file and review tick. Only in-scope reports
enter the inference. Opposite findings at one tick make the inference from
correction owed to correction candidate Conditional. A negative report alone
leaves the positive inference Unknown. The review preserves all dated reports,
open work and personal outcomes. The optional explanation grants no authority.
