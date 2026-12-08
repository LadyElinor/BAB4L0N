namespace Babalon

inductive Op where | sum | count | maximum deriving DecidableEq, Repr
structure Row where
  value : Int
  valid : Bool
  deriving DecidableEq, Repr

def reduce (op : Op) (rows : List Row) : Option Int :=
  let values := (rows.filter Row.valid).map Row.value
  match op with
  | .sum => some values.sum
  | .count => some (Int.ofNat values.length)
  | .maximum => values.max?

theorem invalid_row_is_ignored (op : Op) (v : Int) (xs : List Row) :
    reduce op (⟨v, false⟩ :: xs) = reduce op xs := by cases op <;> rfl

namespace Host
inductive Kind where | act | wait | decline deriving Repr, DecidableEq
inductive Prior where | fresh | exact | conflict deriving Repr, DecidableEq
inductive Refusal where
  | wrongInstance | stale | stopped | audit | task | operation | alreadyCommitted | mismatch
  | effects | records
  deriving Repr, DecidableEq
inductive Outcome where
  | replay | conflict | exhausted | refused (r : Refusal) | waited | declined | committed
  deriving Repr, DecidableEq

/-- Remaining allowances; pending means that one committed effect still needs audit. -/
structure State where
  actions : Nat
  effects : Nat
  records : Nat
  stopped : Bool
  pending : Bool
  deriving Repr, DecidableEq

/-- Projection of a schema-validated envelope, grant membership and selected task. -/
structure Request where
  prior : Prior
  instanceMatches : Bool
  currentView : Bool
  kind : Kind
  taskAllowed : Bool
  opAllowed : Bool
  taskPending : Bool
  objective : Op
  proposed : Op
  rows : Nat
  deriving Repr, DecidableEq

def decideFresh (s : State) (p : Request) : Outcome :=
  if !p.instanceMatches then .refused .wrongInstance
  else if !p.currentView then .refused .stale
  else if s.stopped then .refused .stopped
  else if s.pending then .refused .audit
  else match p.kind with
    | .wait => .waited
    | .decline => .declined
    | .act =>
      if !p.taskAllowed then .refused .task
      else if !p.opAllowed then .refused .operation
      else if !p.taskPending then .refused .alreadyCommitted
      else if p.proposed != p.objective then .refused .mismatch
      else if s.effects = 0 then .refused .effects
      else if s.records < p.rows then .refused .records
      else .committed

def submit (s : State) (p : Request) : Outcome × State :=
  match p.prior with
  | .exact => (.replay, s)
  | .conflict => (.conflict, s)
  | .fresh =>
    if s.actions = 0 then (.exhausted, s)
    else
      let charged := {s with actions := s.actions - 1}
      let result := decideFresh s p
      (result, match result with
        | .committed => {charged with effects := s.effects - 1, records := s.records - p.rows, pending := true}
        | .declined => {charged with stopped := true}
        | _ => charged)

theorem replay_preserves_state (s : State) (p : Request) (h : p.prior = .exact) :
    submit s p = (.replay, s) := by simp [submit, h]

theorem no_commit_while_audit_open (s : State) (p : Request) (h : s.pending = true) :
    (submit s p).1 ≠ .committed := by
  cases hp : p.prior <;> by_cases cap : s.actions = 0 <;>
    cases hi : p.instanceMatches <;> cases hv : p.currentView <;> cases hs : s.stopped <;>
    simp [submit, hp, cap, decideFresh, hi, hv, hs, h]

theorem commit_requires_grant_and_contract (s : State) (p : Request)
    (h : (submit s p).1 = .committed) :
    p.taskAllowed = true ∧ p.opAllowed = true ∧ p.proposed = p.objective ∧
    0 < s.actions ∧ 0 < s.effects ∧ p.rows ≤ s.records := by
  cases hp : p.prior <;> simp [submit, hp] at h
  split at h <;> simp_all
  unfold decideFresh at h
  repeat' first | split at h | contradiction
  all_goals simp_all <;> omega

def audit (s : State) (correct : Bool) : State :=
  if !s.pending then s else if correct then {s with pending := false} else {s with stopped := true}

theorem failed_audit_keeps_obligation (s : State) (h : s.pending = true) :
    (audit s false).pending = true ∧ (audit s false).stopped = true := by simp [audit, h]

theorem audit_cannot_resume_stopped (s : State) (h : s.stopped = true) (b : Bool) :
    (audit s b).stopped = true := by cases b <;> simp [audit, h] <;> split <;> simp_all

end Host
end Babalon
