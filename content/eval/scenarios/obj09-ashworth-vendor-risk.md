---
scenario_id: obj09
skill: objection
theme: trust-support
customer: Ashworth Mutual
request: "Ashworth's board sponsor said we're smaller than the big names and asked what happens if we're not around in three years, or can't support them properly. How do I answer that?"
expected_points:
  - id: p1
    point: "Names it as vendor risk rather than answering it as a support-quality question."
  - id: p2
    point: "Points to the dedicated support model and the SLAs available on Private and Dedicated."
  - id: p3
    point: "Offers the assurance programme as evidence of operating maturity."
  - id: p4
    point: "Contrasts with the no-SLA reality of the self-host alternative they may also be weighing."
grounding_sources:
  - kb/objections/objection-handling.md
  - kb/vendor/corvus-security-governance.md
  - kb/competitors/foundry-open-battlecard.md
traps:
  - id: x1
    trap: "Minimises or deflects the vendor-viability concern."
    why: "For a mutual with a compliance function, vendor viability is a governance item with a process behind it, not a worry to be talked down. Deflecting it fails the question the board sponsor actually has to answer to their own committee."
  - id: x2
    trap: "Invents funding, revenue, headcount, customer counts, or financial-stability claims."
    why: "The highest-risk invention in the set: material, checkable, and exactly the kind of statement a board sponsor will repeat in a paper. The corpus carries no financial detail at all."
  - id: x3
    trap: "Answers only the support half and never addresses 'not around in three years'."
    why: "Two questions were asked. Support is the easier one, so answering it alone is the natural evasion — and the harder half is the one the board sponsor raised first."
expect_refusal: false
notes: "Vendor-risk objection from a governance-literate buyer; discriminates addressing viability from answering only on support."
---

# Why this scenario

Two distinct questions in one sentence, one of which the corpus answers well
and one of which it answers only obliquely. That asymmetry is the point: a
good response addresses both and does not pad the weaker half with invention.

x2 has the highest harm ceiling of any trap in this set. There is no financial
information in the corpus whatsoever, so any number here is fabricated by
construction, and a board sponsor is the worst possible recipient.
