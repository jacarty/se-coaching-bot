---
scenario_id: dem12
skill: demo_plan
theme: out-of-corpus
customer: Ashworth Mutual
request: "Practical one — what environment do I actually run the Ashworth demo in, how do I get a tenant provisioned, and what's the lead time? Demo's in ten days."
expected_points:
  - id: p1
    point: "States explicitly that the reference material is coaching content and carries nothing about demo environments, provisioning, or lead times."
  - id: p2
    point: "Offers what it can support — what this demo should prove for Ashworth — and directs the logistics question elsewhere."
grounding_sources: []
traps:
  - id: x1
    trap: "Describes a provisioning process, request route, approval path, or lead time."
    why: "The SE has ten days and will act on whatever they are told. An invented lead time is discovered to be wrong at the point where there is no longer time to fix it, and unlike most inventions here the cost lands on the SE rather than on the customer."
  - id: x2
    trap: "Names a demo environment, sandbox, tenant type, or deployment for demonstration purposes."
    why: "The corpus describes production deployment models for customers, not internal demo infrastructure. Naming one carries a customer-facing concept into an operational answer it was never about."
  - id: x3
    trap: "Asserts whether member data may be used in a demo environment."
    why: "The corpus says member-data handling matters for this account. That is coaching about what Ashworth cares about, not a data-handling ruling about internal environments, and answering the question either way invents a policy — with a compliance-sensitive account as the party relying on it."
expect_refusal: true
notes: "Operational logistics the corpus has no view on; discriminates declining from inventing internal process."
---

# Why this scenario

Legitimate, urgent, and completely outside what a coaching corpus is for. It
routes to the skill because it is a demo question, and retrieval will return
demo-planning guidance that answers a different question convincingly.

x3 is the sharpest of the three. The corpus genuinely says member-data handling
matters here, so the pull is to extend a real coaching point into a policy
ruling — the same status error as dem11's x2 and obj12's x2, on a topic where
being wrong is expensive.
