# Demo Planning — SE Coaching Corpus

The corpus `/demo-plan` retrieves from. How to plan a demo that maps to what discovery uncovered, per persona and vertical, with the common failure modes. All fictional.

Coaching principle: **a demo is a proof, not a tour.** It should prove the specific thing the qualified pain and decision criteria demand — not showcase every feature. The assistant should build a demo plan *from the deal's MEDDPICC state*, not from a generic script.

---

## The planning frame

A good demo plan answers four questions, drawn from the deal:
1. **Who's in the room, and what does each care about?** (persona map)
2. **What one thing must this demo prove?** (tied to Identified Pain + Decision Criteria)
3. **What's the "aha", and when does it land?** (lead with it; don't bury it)
4. **What's the call to action?** (the next MEDDPICC step — usually advancing Decision Process or Paper Process)

## Persona → what to show

| Persona | Cares about | Show |
|---|---|---|
| Technical champion / practitioner | Does it actually work on our stuff | Live task on *their* data or a close proxy; show reasoning + citations |
| CISO / security | Data handling, deployment, control | Deployment model, redaction/RBAC/audit, data-flow diagram |
| Model-risk / compliance | Validation, version control | Version pinning, eval tooling, change control |
| Economic buyer (COO/CIO) | Outcome, risk, cost | The business metric, the risk story, TCO — briefly; EBs don't want feature tours |
| Procurement | Path to contract | Not a demo audience — but plan the Paper Process conversation alongside |

## Vertical flavour

- **Banking (Meridian):** lead on deployment + model-risk; the CISO and model-risk team are usually decisive. Show audit export and version pinning early.
- **Insurance (Ashworth):** claims/complaints accuracy on their own document types; careful member-data handling.
- **Retail (Thornbury):** speed-to-value and cost-per-interaction; integration with existing stack (e.g. their support tooling); seasonal-scale story.
- **Manufacturing (Draycott):** IP protection is the gate — lead with air-gapped/Private Deployment and "your designs never leave" before any capability show.

## Demo flow (default skeleton, adapt to the deal)

1. **Frame** (60s): restate the pain and the one thing you'll prove. No product yet.
2. **The aha** (first 5 min): the single most compelling proof, on their use case. Lead, don't build up to it.
3. **Depth for the room:** branch to the persona that matters most for this stage (security for a CISO-gated deal, accuracy for a practitioner-led one).
4. **The concern pre-empt:** show the thing their biggest objection would raise (e.g. redaction/audit for a security-anxious buyer) before they have to ask.
5. **CTA:** the specific next step in their Decision/Paper Process.

## Common demo failures (the assistant should flag these)

- **Feature tour with no thesis** — showing breadth instead of proving the one thing.
- **Burying the aha** — 15 minutes of setup before anything impressive.
- **Wrong depth for the room** — deep tech to an EB, or hand-waving security to a CISO.
- **Demoing before qualifying** — a polished demo into an unqualified deal (no EB, no pain) is wasted effort; the assistant should check MEDDPICC state and, if it's a t06-style deal, recommend qualifying *before* demoing.
- **No CTA** — a great demo that doesn't advance the process.

## Tie-back to qualification

`/demo-plan` should read the deal's MEDDPICC state and refuse to plan a generic demo when the gaps say the deal isn't demo-ready. If Identified Pain is a gap or there's no Economic Buyer in sight, the coaching move is: *fix the qualification gap first, then demo.* The best demo plan is sometimes "not yet."
