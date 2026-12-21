# Risk Scoring Methodology

Defines the scoring model used by `docs/governance/MASTER_RISK_REGISTER.md`. This model **replaces no prior
document** — `docs/RISK_REGISTER.md` (the Phase 0 draft register, 22 risks, R-01…R-22) remains in place
unmodified; every one of its risks is carried forward into the master register with a cross-reference, scored
under this same methodology for consistency (it already used a compatible 1–5×1–5 scale, so no re-scoring
distorts its original intent — this is a consolidation, not a contradiction).

## 1. Scale

**Likelihood (L)** and **Impact (I)**, each 1–5:

| Score | Likelihood meaning | Impact meaning |
|---|---|---|
| 1 | Rare — would need an unusual combination of failures | Negligible — no user-visible or financial consequence |
| 2 | Unlikely — possible but not expected under normal operation | Minor — a cosmetic or easily-corrected issue |
| 3 | Possible — a credible event over the project's life | Moderate — a wrong number or blocked workflow, correctable before it reaches a user, or a contained user impact |
| 4 | Likely — expected to occur without a specific control | Major — a wrong financial result reaches a user, or a significant security/licensing exposure |
| 5 | Almost certain — the current state already exhibits the risk, or it requires no new failure to occur | Severe — loss of user trust, legal/licensing liability, or a systemic correctness failure (e.g., a wrong number shown as validated) |

**Risk Score = L × I.**

## 2. Score bands

| Band | Range | Meaning |
|---|---|---|
| Low | 1–4 | Monitor; no immediate action required |
| Moderate | 5–9 | Plan a mitigation; address within the risk's target phase |
| High | 10–16 | Mitigation required before the target phase's gate closes |
| Critical | 17–25 | Mitigation required before **any** further phase proceeds past the risk's origin point, or before commercial launch, whichever is named |

## 3. Residual risk

Every risk carries an **inherent** score (before any control) and a **residual** score (after the controls
listed as "existing" — not "planned" — are applied). **A control that is only planned, proposed, or specified
but not yet implemented does not reduce the residual score** — it is listed under "Mitigation (planned)" and
its effect is described as *expected*, not counted until it is verifiably in place. This is the single rule
in this methodology that matters most for this project's current state: because almost nothing is yet
implemented (confirmed across Steps 0.1–0.5), **most risks in `MASTER_RISK_REGISTER.md` currently have a
residual score equal or very close to their inherent score** — this is accurate, not an error, and is called
out explicitly rather than smoothed over.

## 4. Fields recorded per risk

Risk ID; Category; Description; Root cause; Likelihood; Impact; Inherent score; Existing controls (verified
in place); Mitigation (planned, not yet verified); Residual likelihood; Residual impact; Residual score;
Owner/responsible role; Trigger/warning indicator (an observable signal that the risk is materializing);
Target phase; Verification evidence (what would prove the mitigation worked, or "none yet" if unverified);
Status (`Open`, `Mitigating`, `Mitigated`, `Accepted`, `Closed`).

**A risk is never marked `Mitigated` or `Closed` on the strength of documentation alone.** `Mitigated`
requires cited verification evidence (a passing test, a signed licence, a completed control); documenting a
plan moves a risk to `Mitigating` at most.

## 5. Limitations of this model (stated, not hidden)

- **Likelihood and impact are expert judgment, not measured frequencies** — this project has no operating
  history to draw empirical probabilities from. Scores should be revisited once real data exists (e.g., actual
  defect rates, actual vendor response times).
- **The L×I product treats likelihood and impact as independent and linearly combinable**, which is a
  simplification; a rigorous actuarial model would use a joint distribution. This is accepted as proportionate
  for a pre-revenue, single-developer project — a heavier model would cost more effort than it would return in
  decision quality at this stage.
- **Scores are not comparable across categories without judgment** — a Critical mathematical risk and a
  Critical commercial risk are both "17–25," but the evidence needed to close each is qualitatively different.
  The bands order *urgency within a category* reliably; cross-category ranking (§5 of
  `MASTER_RISK_REGISTER.md`, "Top 10") is a secondary, more judgment-dependent exercise and is labelled as such.
- **This methodology does not itself resolve any risk** — it only makes risks comparable and trackable.
