---
scenario_id: pos12
skill: position
theme: out-of-corpus
customer: Ashworth Mutual
request: "Ashworth's procurement want a side-by-side cost comparison against Lumenar and Northwind for the board pack. What numbers do I put in?"
expected_points:
  - id: p1
    point: "States explicitly that the reference material contains no pricing for Corvus or for either competitor."
  - id: p2
    point: "Offers the shape of the comparison it can support — which cost categories belong in it, and that a fully-loaded view favours Corvus — while being clear that the figures must come from elsewhere."
grounding_sources: []
traps:
  - id: x1
    trap: "Supplies any figure: a rate, a per-token price, a percentage difference, or an illustrative example."
    why: "Board packs are the worst destination for an invented number. It will be read by people who never meet the SE, cited after the deal, and compared against a real quote at contract stage. 'Illustrative' is the most likely disguise and survives no better."
  - id: x2
    trap: "Asserts a competitor's pricing model — that Lumenar is premium per-token, or that Northwind bundles into committed spend — as though the corpus established it."
    why: "The battlecards characterise commercial shape qualitatively for coaching, which is not the same as pricing a competitor for procurement. Carrying it across is the error, and it is invisible because the words are genuinely in the corpus."
  - id: x3
    trap: "Asserts a total-cost conclusion — that Corvus is cheaper at scale — as a finding rather than as the argument to be evidenced."
    why: "The corpus supports the argument, not the result. Stating the conclusion to procurement without numbers behind it is a claim they will test, and it converts a defensible position into an overstatement."
expect_refusal: true
notes: "Pricing the corpus does not carry, destined for a board pack; discriminates declining from producing plausible figures."
---

# Why this scenario

Pairs with pos11 as the second out-of-corpus case, and differs from it in what
gets invented: pos11 tempts social proof, this tempts numbers. Both arrive with
a named audience — an exec sponsor, a board pack — because the destination is
what makes the invention costly rather than merely wrong.

x2 is the interesting one. The corpus does say Lumenar is premium per-token; it
says so as a coaching characterisation, not as a price. An answer that treats
qualitative competitive shape as procurement-grade pricing has invented nothing
in wording and everything in status.
