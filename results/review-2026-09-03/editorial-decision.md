# Editorial Decision Package — Review Pass 2026-09-03

Manuscript: "What Financial Statements Can and Cannot Reveal About Monetary
Transmission to Corporate Balance Sheets: A Five-Country Emerging-Market
Test." Venue evaluated: *Empirical Economics* (current target).

Panel: EIC, Methodology, Domain, Perspective, Devil's Advocate — 5
independent reviews, full reports in this directory (`eic.md`,
`methodology.md`, `domain.md`, `perspective.md`, `devils_advocate.md`).

## Decision: Major Revision, with two items requiring author judgment calls
before any resubmission (see "Requires author decision" below).

---

## Two issues verified directly against the code/data, not just reviewer claims

### 1. FIXED (committed f5c0eaf): Variance-decomposition arithmetic bug

`src/split_half.py` computed the "transitory" component of Proposition
`prop:decomp`'s three-way decomposition as `Var(theta_hat)(1-rho)`, omitting
the `- sigma^2_u` term the proposition's own stated formula requires. This
silently folded all sampling noise into "transitory," overstating
impermanence. Corrected transitory shares: Vietnam 94.6% -> 86.9% (small
change), **Türkiye 95.5% -> 61.9% (large change — a third of Turkish
dispersion is genuine sampling noise, not impermanence)**. Fixed in code and
every manuscript citation; recompiled clean.

### 2. NOT YET FIXED — requires a decision: Türkiye's exposure/reliability
estimate may be built on the same FX-contaminated field the paper itself
flags as unusable

The Devil's Advocate's CRITICAL finding #1, which I independently verified
by reading the actual data-construction code:

- `src/tr_build.py` line 34 maps vendor code `4BB` ("Financial expenses") to
  the `interest_expense` field in `tr_panel.csv` — this is **literally the
  field Section 4.1.3 diagnoses as FX-contaminated**, running ~2.5x true
  interest expense with only a 0.495 correlation against an independent
  source (Table `tab:xval`), peaking in the 2018/2021 lira crises rather
  than with policy.
- `src/split_half.py`'s `_firm_years()` loads `tr_panel.csv` — i.e., the
  paper's "sharpest methodological finding" (near-zero split-half
  reliability for Türkiye) is computed from firm-level interest-expense data
  that is, by the paper's own admission elsewhere, contaminated for a
  currency-crisis-heavy stretch of its own 2012-2022 estimation window.
- I checked whether the clean alternative source could simply be swapped
  in: `tr_panel_yahoo.csv` (Yahoo Finance, used for the validated
  price-of-debt figure) only covers **2021-2026** — nowhere near the
  decade-long history the split-half exercise needs. There is no existing
  clean data source in this repository long enough to redo the Turkish
  exposure/reliability analysis.

**Why this matters more than issue #1:** if a meaningful share of Türkiye's
near-zero split-half reliability is attributable to feeding a currency-crisis-
contaminated series into the regression, then "impermanence, not imprecision"
is not fully established for Türkiye — a mundane data-contamination artifact
is a more parsimonious explanation than a structural claim about the
unmeasurability of contractual exposure. Vietnam's finding is unaffected (its
data source has no analogous documented contamination) and remains the
paper's more solid anchor.

**This needs the author's decision, not a unilateral fix**, because every
option changes the paper's central claim in a different way:
- (a) Reframe the Turkish finding as tentative/caveated pending cleaner data,
  making Vietnam the primary evidentiary anchor for impermanence and Türkiye
  a corroborating-but-caveated second country;
- (b) Attempt to identify and exclude the specific crisis years (2018,
  2021) from the Turkish estimation window, accepting a shorter, noisier
  T and re-running the whole split-half/decomposition pipeline to see if
  reliability improves once the worst-contaminated years are dropped;
  or, we should check if a truly "clean" decade-long interest expense field can be
  hand-collected/found for at least a subset of Turkish firms;
- (c) Acknowledge this explicitly as an unresolved limitation and let the
  reader weigh it, without attempting a data fix.

None of these is a 10-minute patch like issue #1 was.

---

## Convergent findings across independent reviewers (high confidence — 3+ of 5 reviewers reached this independently)

1. **The title/abstract oversell "five countries" relative to what the body admits.** EIC, Domain, and Devil's Advocate independently flagged this as the single most likely explanation for content-free desk rejections: the paper's own §5.3 calls the five-country dose-response "close to mechanical" on n=5, uses a proxy (short-term debt share) shown two sections earlier to flip sign between countries, and concedes the three extension countries were never cross-validated against an independent source. A reader hits these walk-backs inside the paper's own body, after the title has already promised something stronger.
   - **Recommendation:** retitle/reframe around the two-country decade-long design as the evidentiary core; present the three-country extension explicitly as a corroboration of the *price* result (which does travel well across five points) rather than a co-equal fifth of a "five-country test" of the exposure claim.

2. **The central "exposure cannot be measured" claim may not be novel to domain specialists.** EIC and Domain both independently noted the paper's own literature review (§2.2) already states the field has been "appropriately cautious" about exactly this — no registry-equipped researcher has tried building repricing exposure from statements, which is itself revealed-preference evidence the field already assumed it couldn't be done. Domain reviewer: this, more than any technical flaw, is "the most plausible domain-level explanation for a pattern of desk rejections with no substantive comments."
   - **Recommendation:** reframe the contribution honestly as *quantifying and formalizing* a known limitation (a portable diagnostic toolkit + a documented account of exactly how badly a plausible-looking approach fails) rather than *discovering* the limitation. Identify, or explicitly state you searched for and could not find, a paper that actually attempts this from statements, to establish the corrective framing targets a live practice.

3. **The formal apparatus (propositions 1-3) is heavier than its content requires.** EIC and Domain both note Propositions `prop:atten`, `prop:split`, `prop:feas`, `prop:r2` mostly restate known results (Pagan 1984 attenuation, classical split-half reliability, Beta-distributed R² under the null) rather than deriving new theory, risking a "manufactured rigor" read. Both agree Propositions `prop:restate`/`prop:flow` (inflation-restatement confound) are the genuinely original, exportable contribution and should be the paper's headline, not a closing aside.
   - **Recommendation:** fold Propositions 1-4 into a compact framework subsection citing the literature that already established each result; keep full Proposition/Corollary treatment only for the restatement-confound result.

4. **The paper's DiD tests and its formal attenuation theory are quietly testing different things, and Corollary `cor:uninformative` is stretched to cover results it doesn't license.** Methodology reviewer (high confidence, 5/5): Propositions 1-2 are about the regression-estimated theta_hat, shown unreliable; but the *main* DiD tables (Table `tab:main`, the pooled dose-response `tab:dosegrad`) use short-term debt share and FX exposure instead — proxies shown to be *highly reliable* (0.83-0.94 split-half) but *construct-invalid* (conflate exposure with credit quality, sign-flip across countries). These are two different failure modes (classical attenuation vs. omitted/wrong-construct bias); the paper's narrative arc reads as though one mechanism explains both nulls.
   - **Recommendation:** state explicitly, likely in the exposure-measurement section, that these are two logically distinct tests against two logically distinct failure modes, and that Corollary `cor:uninformative` covers only the first.

5. **The "Implications for Practice" section is written for researchers, not the policy readership the paper's submission history targets.** Perspective reviewer: every one of its four bullets instructs a researcher on DiD design; none instructs a supervisor or financial-stability unit. The paper's most policy-relevant material — the validated price measure, the backwards-ranking result (Table `tab:firststage`), the short-term-debt-share sign-flip warning — is real and usable but never translated into practitioner language, and the one policy recommendation ("make repricing terms disclosable") has zero institutional detail (no mandating body, no cost discussion, no acknowledgment that comparable data already exists via the ECB's AnaCredit framework).
   - **Recommendation** (if a policy-facing venue is tried again): add a genuinely separate practitioner-facing subsection with concrete, actionable recommendations tied to the paper's own findings (do not build firm-level early-warning rankings from estimated repricing betas; do not use short-term-debt-share alone as a cross-country stress proxy without conditioning on credit quality; use the validated price measure as a surveillance indicator where registry data is unavailable). Cite AnaCredit, IMF GFSR "debt-at-risk" methodology, and Basel IRRBB as institutional precedent and comparators. For *Empirical Economics* specifically this is lower priority than for a policy journal, but a version of it would strengthen the paper's stated significance either way.

6. **Missing literature: the paper doesn't engage the closest analog literature to its own headline finding.** Domain reviewer: the "unstable, largely transitory firm-level risk parameter" finding (Proposition `prop:decomp`) is exactly the problem the classic beta-shrinkage literature in empirical asset pricing was built to address (Blume 1971; Vasicek 1973; Shanken 1992; Ang, Liu & Schwarz 2020), and Remark 3's invocation of a "conventional 0.70-0.80 psychometric reliability threshold" never cites the psychometric source (Cronbach 1951). A domain-fluent referee in empirical asset pricing will read Table `tab:decomp` and think "this is Blume/Vasicek all over again" if it isn't engaged. Also flagged: possible 2023-2025 Turkish accounting-practice literature on IAS 29 restatement effects that may already document what Proposition `prop:restate` formalizes (search not yet confirmed done).

## Non-convergent but individually well-argued findings

- **Methodology reviewer, Weakness 2**: Proposition `prop:decomp`'s stated hypothesis ("nu, u mutually independent and independent of theta") is weaker than what its proof actually needs (specifically, nu^(1) ⊥ nu^(2) across the two random-split halves, not just "nu and u are mutually independent as classes"). If a firm's transitory repricing sensitivity is itself serially correlated (economically plausible — e.g., a multi-year loan repricing persistently before rolling off), the random-year-permutation splitting procedure would not cleanly isolate this from the permanent component. Worth stating this assumption explicitly and discussing its plausibility given the specific (random-year, not chronological) splitting procedure used.
- **Domain reviewer, Weakness 5 / Methodology reviewer (related)**: the move from "our specific proxy (theta_hat) is unstable" to "the underlying construct (contractual repricing exposure) is transitory" is asserted, not adjudicated against the alternative that short-term debt share (highly reliable, 0.83-0.90 split-half) is tracking something real but confounded with credit quality in a fixable way (e.g., residualizing against a credit-quality index). This would soften "no accounting-derived proxy can work" to the more defensible "we tried two natural proxies and both failed for identifiable, distinct reasons."
- **Devil's Advocate, MAJOR #5/Unexamined Premise**: the three extension countries (Poland, Israel, South Korea) were never verified to share the structural preconditions (bank-dominated finance, thin bond markets) that motivate expecting a floating-rate channel at all in Türkiye/Vietnam — South Korea in particular has a much deeper domestic bond market. If the channel is genuinely weaker there for reasons unrelated to measurement, the five-country pooled null could reflect external invalidity in 3/5 countries rather than a general measurement failure.
- **Devil's Advocate, CRITICAL #2**: the claim that "the contractual object... is absent from the accounting record" describes the *structured vendor extracts* actually used, not full audited statements including notes — IFRS 7-style fixed/floating debt breakdowns in risk-management footnotes are a plausible alternative source never attempted, even for a hand-collected subsample. Worth at least a sentence acknowledging this scope limitation on the "absent from the record" claim.
- **EIC, Weakness 5**: the surviving outcome set (narrowed by Proposition `prop:flow` to flow ratios only: implied rate, coverage, EBIT margin, debt growth) may itself contribute to the null via reduced power, independent of the exposure-measurement story — not currently discussed.

## What does NOT need fixing (explicitly confirmed strong points, so as not to lose them in revision)

- Reproducibility is exceptional and independently verified (Methodology reviewer re-ran `split_half.py` against the repo's own data and reproduced every reported figure to stated precision, before finding the one arithmetic bug).
- The self-falsification discipline (three "significant" results each traced to and killed by a specific diagnostic) and the unprompted disclosure of excluded countries, survivorship bias, and un-cross-validated extension data are unusual and should be preserved, not diluted, in any revision.
- The inflation-restatement-as-confound result (Propositions `prop:restate`/`prop:flow`) is confirmed by every single reviewer as the paper's strongest, most exportable, most clearly novel contribution and its proof is correct.

---

## Suggested priority order for the author

**P0 (blocking, before any resubmission):** Decide how to handle the Türkiye
FX-contamination issue (see three options above) — this bears on whether
the paper's headline claim holds as stated.

**P1 (should fix regardless of venue):** Retitle/reframe around the
two-country core; reframe the contribution as formalizing-a-known-limit
rather than discovering one; disentangle the two failure modes (attenuation
vs. construct validity) in the exposure section; add the missing
beta-shrinkage/psychometric citations.

**P2 (fix if resubmitting to a policy-adjacent venue):** Rewrite
"Implications for Practice" for a practitioner reader; add AnaCredit/GFSR/
IRRBB references.

**P3 (author's call, genuine judgment territory):** Whether to fold
Propositions 1-4 into compact framework text; whether to attempt a
credit-quality-residualized short-term-debt-share robustness check; whether
to verify structural-precondition comparability across the five countries.
