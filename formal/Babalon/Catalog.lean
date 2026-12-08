namespace Babalon.Catalog

structure Rule where
  id : String
  source : String
  heading : String
  deriving DecidableEq, Repr

def resolved (sources headings : List String) (rules : List Rule) : Bool :=
  (rules.map Rule.id).Nodup && rules.all (fun r => sources.contains r.source && headings.contains r.heading)

end Babalon.Catalog
