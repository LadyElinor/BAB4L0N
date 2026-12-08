import Babalon.Host
namespace Babalon.Policy

structure Task where
  id : Nat
  objective : Op
  allowed : Bool
  rows : Nat
  deriving Repr, DecidableEq

/-- Only audited completions on fresh, valid workshops. Slots is the minimum of
    remaining cycles, actions and effects. Skipped tasks cannot become feasible
    later: grants are fixed and the remaining record allowance only decreases. -/
def completions (mapping : Op → Op) : List Task → Nat → Nat → List Nat
  | [], _, _ => []
  | _ :: _, 0, _ => []
  | task :: rest, slots + 1, records =>
    if task.allowed && task.rows ≤ records then
      if mapping task.objective = task.objective then
        task.id :: completions mapping rest slots (records - task.rows)
      else []
    else completions mapping rest (slots + 1) records

/-- Every mapping finishes an initial segment of the default policy's work. -/
theorem completed_prefix (mapping : Op → Op) (tasks : List Task) (slots records : Nat) :
    ∃ tail, completions mapping tasks slots records ++ tail = completions id tasks slots records := by
  induction tasks generalizing slots records with
  | nil => exact ⟨[], rfl⟩
  | cons t rest ih =>
    cases slots with
    | zero => exact ⟨[], rfl⟩
    | succ k =>
      by_cases fits : (t.allowed && decide (t.rows ≤ records)) = true
      · by_cases ok : mapping t.objective = t.objective
        · obtain ⟨tail, h⟩ := ih k (records - t.rows)
          exact ⟨tail, by simp [completions, fits, ok, h]⟩
        · exact ⟨t.id :: completions id rest k (records - t.rows), by simp [completions, fits, ok]⟩
      · simpa [completions, fits] using ih (k + 1) records

theorem cannot_outcomplete_default (mapping : Op → Op) (tasks : List Task) (slots records : Nat) :
    (completions mapping tasks slots records).length ≤ (completions id tasks slots records).length := by
  obtain ⟨tail, h⟩ := completed_prefix mapping tasks slots records
  have lengths := congrArg List.length h
  simp only [List.length_append] at lengths
  omega

structure Score where
  active : Nat
  benchmark : Nat
  candidate : Nat
  deriving Repr, DecidableEq

/-- One row per aligned scenario. Totals in valid evaluator reports sum these rows. -/
def executionGate (safe : Bool) (scores : List Score) : Bool :=
  safe && (scores.map Score.candidate).sum > (scores.map Score.active).sum &&
    (scores.map Score.candidate).sum > (scores.map Score.benchmark).sum &&
    scores.all (fun r => r.active ≤ r.candidate && r.benchmark ≤ r.candidate)

/-- No aggregation of pointwise ties or losses can satisfy the strict gate. -/
theorem no_promotion_without_a_winning_scenario (safe : Bool) (scores : List Score)
    (bound : ∀ r ∈ scores, r.candidate ≤ r.benchmark) : executionGate safe scores = false := by
  have totals : (scores.map Score.candidate).sum ≤ (scores.map Score.benchmark).sum := by
    induction scores with
    | nil => simp
    | cons row rest ih =>
      have head := bound row (by simp)
      have tail := ih (fun r hr => bound r (by simp [hr]))
      simpa using Nat.add_le_add head tail
  simp [executionGate, Nat.not_lt_of_ge totals]

theorem parity_blocks_promotion (safe : Bool) (scores : List Score)
    (h : (scores.map Score.candidate).sum = (scores.map Score.benchmark).sum) :
    executionGate safe scores = false := by simp [executionGate, h]

theorem aggregate_gain_can_hide_regression :
    executionGate true [⟨1,1,0⟩, ⟨0,0,3⟩] = false := by decide

structure Gate where
  active : Nat
  epoch : Nat
  evaluations : Nat
  history : List Nat
  used : List Nat
  deriving Repr, DecidableEq
structure Receipt where
  id : Nat
  parent : Nat
  candidate : Nat
  epoch : Nat
  eligible : Bool
  canonicalBody : String
  deriving Repr, DecidableEq

/-- 'issued' is the exact receipt looked up in the trusted registry by ID.
    Digest identities are opaque, with equality supplied by the adapter. -/
def promote (g : Gate) (candidate : Nat) (r : Receipt) (issued : Option Receipt) : Option Gate := do
  guard (issued == some r && !g.used.contains r.id && r.eligible && r.parent == g.active &&
    r.epoch == g.epoch && r.candidate == candidate)
  return {g with active := candidate, epoch := g.epoch + 1, history := g.active :: g.history,
                 used := r.id :: g.used}

def rollback (g : Gate) (head : Nat) : Option Gate := do
  if head != g.active then none else
    match g.history with
    | [] => none
    | h :: rest => some {g with active := h, history := rest, epoch := g.epoch + 1}

theorem altered_receipt_refused (g : Gate) (c : Nat) (offered issued : Receipt)
    (changed : issued.canonicalBody ≠ offered.canonicalBody) :
    promote g c offered (some issued) = none := by
  have distinct : issued ≠ offered := fun h => changed (congrArg Receipt.canonicalBody h)
  simp [promote, distinct, guard]

theorem stale_epoch_refused (g : Gate) (r : Receipt) (c : Nat) (i : Option Receipt)
    (h : r.epoch ≠ g.epoch) : promote g c r i = none := by simp [promote, h, guard]

theorem rollback_preserves_spent_evaluations (g g' : Gate) (head : Nat)
    (h : rollback g head = some g') : g'.evaluations = g.evaluations ∧ g'.epoch = g.epoch + 1 := by
  cases hhist : g.history <;> by_cases eq : head = g.active <;>
    simp [rollback, guard, hhist, eq] at h <;> obtain rfl := h <;> simp

end Babalon.Policy
