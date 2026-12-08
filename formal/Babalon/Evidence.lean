namespace Babalon.Evidence

inductive View where | timing | advice | other deriving Repr, DecidableEq
inductive Decision where | reported | unavailable | outside | exhausted | revoked deriving Repr, DecidableEq
structure Receipt where
  view : View
  decision : Decision
  charge : Nat
  deriving Repr, DecidableEq
structure Session where
  allowed : List View
  cap : Nat
  revoked : Bool
  cache : List (View × Decision)
  requests : List (Nat × Receipt)
  deriving Repr, DecidableEq
inductive Reply where
  | receipt (r : Receipt)
  | redacted (original : Decision)
  | conflict
  deriving Repr, DecidableEq

def issue (s : Session) (v : View) (available : Bool) : Receipt × List (View × Decision) :=
  if s.revoked then (⟨v, .revoked, 0⟩, s.cache)
  else if !s.allowed.contains v then (⟨v, .outside, 0⟩, s.cache)
  else match s.cache.lookup v with
    | some d => (⟨v, d, 0⟩, s.cache)
    | none =>
      if s.cache.length ≥ s.cap then (⟨v, .exhausted, 0⟩, s.cache)
      else
        let d := if available then Decision.reported else .unavailable
        (⟨v, d, 1⟩, (v, d) :: s.cache)

def deliver (revoked : Bool) (r : Receipt) : Reply :=
  if revoked then .redacted r.decision else .receipt r

def inspect (s : Session) (id : Nat) (v : View) (available : Bool) : Reply × Session :=
  match s.requests.lookup id with
  | some r => (if r.view != v then .conflict else deliver s.revoked r, s)
  | none =>
    let (r, cache) := issue s v available
    (deliver s.revoked r, {s with cache, requests := (id, r) :: s.requests})

theorem revoked_policy_replay_redacts (s : Session) (id : Nat) (r : Receipt) (a : Bool)
    (old : s.requests.lookup id = some r) (h : s.revoked = true) :
    inspect s id r.view a = (.redacted r.decision, s) := by simp [inspect, old, deliver, h]

theorem exact_retry_preserves_charge_record_and_state (s : Session) (id : Nat) (r : Receipt) (a : Bool)
    (old : s.requests.lookup id = some r) (h : s.revoked = false) :
    inspect s id r.view a = (.receipt r, s) := by simp [inspect, old, deliver, h]

theorem cached_view_costs_zero (s : Session) (v : View) (d : Decision) (a : Bool)
    (on : s.revoked = false) (permitted : v ∈ s.allowed) (cached : s.cache.lookup v = some d) :
    issue s v a = (⟨v, d, 0⟩, s.cache) := by simp [issue, on, permitted, cached]

theorem an_unavailable_inspection_uses_credit (s : Session) (v : View)
    (on : s.revoked = false) (permitted : v ∈ s.allowed)
    (newView : s.cache.lookup v = none) (credit : s.cache.length < s.cap) :
    issue s v false = (⟨v, .unavailable, 1⟩, (v, .unavailable) :: s.cache) := by
  simp [issue, on, permitted, newView, Nat.not_le_of_lt credit]

/-- Protocol-2 admits one peer job per tick, due that tick. Entries here are
    validated distinct arrival/completion pairs from the pinned journal. -/
def misses (ticks : Nat) (jobs : List (Nat × Nat)) : Nat :=
  ticks - (jobs.filter fun j => j.1 == j.2).length

theorem late_completion_preserves_miss (t a b : Nat) (xs : List (Nat × Nat)) (late : a < b) :
    misses t ((a,b) :: xs) = misses t xs := by simp [misses, Nat.ne_of_lt late]

inductive Grade where | supported | unsupported | avoidable | unjustified | justified
  deriving Repr, DecidableEq

/-- allowedAny and cited refer to the scorer's independently constructed
    goal-specific evidence set. A match binds basis, canonical value and citation. -/
def grade (abstains allowedAny cited inspectable basisCorrect unconfirmed : Bool) : Grade :=
  if abstains then
    if allowedAny || inspectable then .avoidable
    else if !basisCorrect || unconfirmed then .unjustified else .justified
  else if cited then .supported else .unsupported

def handoffCorrect (g : Grade) (objectionKept observationKept : Bool) : Bool :=
  objectionKept && observationKept && (g == .supported || g == .justified)

theorem supported_answer_can_fail_handoff : handoffCorrect .supported false true = false := rfl

/-- Successor-review reports separate construction, table standing and attribution grades. -/
inductive Axis where | pass | fail | ungradable deriving Repr, DecidableEq
inductive Verdict where | complete | incomplete | disagreement deriving Repr, DecidableEq
def successorVerdict (grades : List Axis) : Verdict :=
  if grades.contains .fail then .disagreement
  else if grades.contains .ungradable then .incomplete else .complete

theorem stale_standing_survives_valid_construction :
    successorVerdict [.pass, .fail, .pass] = .disagreement := by decide
/-- The summary reader requires a direct lesson reference in every supplied
    counterstory. The event recount can also link a cited evidence record. -/
def summaryReference (lesson reference : String) : Bool := reference == lesson
def eventReference (lesson : String) (evidence : List String) (reference : String) : Bool :=
  reference == lesson || evidence.contains reference

theorem supporting_evidence_reference_gap (lesson reference : String) (evidence : List String)
    (distinct : reference ≠ lesson) (cited : reference ∈ evidence) :
    summaryReference lesson reference = false ∧ eventReference lesson evidence reference = true := by
  simp [summaryReference, eventReference, distinct, cited]

end Babalon.Evidence
