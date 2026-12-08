namespace Babalon.Remedy
inductive Finding where | owed | noCorrection | inconclusive deriving DecidableEq, Repr
structure Report where
  atTick : Nat
  finding : Finding
  deriving DecidableEq, Repr
inductive Assessment where
  | missing | sameTick | differingDates | partlyInconclusive | single (f : Finding)
  deriving DecidableEq, Repr

/-- Inputs are all attributed reports for one case, including those outside
    the declared assignment; scope remains a separate coordinate in Python. -/
def assess (rows : List Report) : Assessment :=
  match rows with
  | [] => .missing
  | first :: _ =>
    if rows.any (fun a => a.finding == .owed &&
        rows.any (fun b => b.atTick == a.atTick && b.finding == .noCorrection)) then .sameTick
    else if rows.any (·.finding == .owed) && rows.any (·.finding == .noCorrection) then .differingDates
    else if rows.any (·.finding != first.finding) then .partlyInconclusive
    else .single first.finding

theorem duplicate_votes_do_not_settle_conflict (t : Nat) (rest : List Report) :
    assess (⟨t,.owed⟩ :: ⟨t,.noCorrection⟩ :: rest) = .sameTick := by simp [assess, List.any_cons]

theorem opposing_dates_preserve_both (a b : Nat) (h : a ≠ b) :
    assess [⟨a,.owed⟩, ⟨b,.noCorrection⟩] = .differingDates := by simp [assess, Ne.symm h]

structure Credit where
  transfer : String
  amount : Nat
  returned : Bool
  deriving DecidableEq, Repr
inductive Posting where | credit | reverse deriving DecidableEq, Repr

/-- Apply a validated positive posting. Scope, record identity and chronological
    checks precede this reduction. Retaining returned IDs prevents re-crediting. -/
def post (ledger : List Credit) (kind : Posting) (id : String) (amount : Nat) : Option (List Credit) :=
  match kind, ledger.find? (fun c => c.transfer == id) with
  | .credit, none => some (⟨id, amount, false⟩ :: ledger)
  | .reverse, some old =>
    if !old.returned && old.amount == amount then
      some (ledger.map fun c => if c.transfer == id then {c with returned := true} else c)
    else none
  | _, _ => none

def netCredit (ledger : List Credit) : Nat :=
  ((ledger.filter fun c => !c.returned).map Credit.amount).sum

theorem returned_id_cannot_be_credited_again (id : String) (amount next : Nat) :
    post [⟨id, amount, true⟩] .credit id next = none := by simp [post]

theorem full_return_reopens_entire_award (id : String) (amount : Nat) :
    (((post [] .credit id amount).bind (fun l => post l .reverse id amount)).map netCredit) =
      some 0 := by simp [post, netCredit]

inductive Delivery where | unverified | outstanding | partialCredit | credited | excess
  deriving DecidableEq, Repr

/-- Net of the credits still outstanding in a validated receiving register.
    None means no register. Invalid registers are diagnosed by the Python adapter. -/
def delivery (award : Nat) (net : Option Nat) : Delivery × Nat :=
  match net with
  | none => (.unverified, award)
  | some n =>
    (if n == award then .credited else if n > award then .excess
     else if n == 0 then .outstanding else .partialCredit, award - n)

theorem absence_and_zero_are_distinct (award : Nat) (h : 0 < award) :
    (delivery award none).1 ≠ (delivery award (some 0)).1 := by
  simp [delivery, Nat.ne_of_lt h]

def burdenBounds (known unknown : Nat) : Nat × Nat := (known, known + 1000000000 * unknown)

theorem unknown_cost_widens_range (known unknown : Nat) (h : 0 < unknown) :
    (burdenBounds known unknown).1 < (burdenBounds known unknown).2 := by
  simp [burdenBounds]; omega

inductive Account where | unknown | usable | difficulty | disputed | unclassified deriving DecidableEq, Repr

def disagree (sameTick imposed sourceError invalidRegister : Bool) (credit : Delivery) (a : Account) : Bool :=
  sameTick || imposed || sourceError || invalidRegister || credit == .excess || a == .difficulty || a == .disputed

theorem full_credit_and_inaccessibility_can_coexist :
    (delivery 100 (some 100)).1 = .credited ∧
    disagree false false false false .credited .difficulty = true := by decide

end Babalon.Remedy
