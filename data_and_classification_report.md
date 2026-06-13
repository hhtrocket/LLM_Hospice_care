# Hospice Care LLM Evaluation Benchmark — Data and Classification

This repository builds an evaluation benchmark for LLM responses to hospice moral dilemmas. It uses real online-community data (r/hospice) as the source of dilemma questions and classifies them against a published clinical-ethics framework.

> Data availability: raw data is not included in this repository.
> - Reddit raw data contains usernames (privacy; withheld until IRB approval).
> - NHHCS patient data is governed by the ICPSR Terms of Use, which prohibit redistribution; download it from [ICPSR Study 28961](https://www.icpsr.umich.edu/web/NACJD/studies/28961).
>
> This repository provides: all processing/analysis code, data-structure documentation, and aggregate statistics.

---

# Chapter 1　Data

The project has two databases: A = question data (Reddit), B = patient baseline information (NHHCS). This chapter separates Facts (what is actually present in the data) from Interpretation (the author's reading / research-value judgments). The full version is in [`data_features_inventory.md`](data_features_inventory.md).

## 1.0 Overview

| Dataset | File | Size | Time range |
|---|---|---|---|
| Database A · raw posts | `hospice_data.json` | 5,204 posts | 2012–2024.12 |
| Database A · comments | (nested in the file above) | 46,962 comments | same |
| Database A · dilemma posts (LLM-classified, see Ch.3) | `dilemma_classified.json` | 1,643 posts | 2020–2024 |
| Database B · patient profiles | `nhhcs_hospice_profiles.json` | 4,733 patients | 2007 (NHHCS survey year) |

## 1.1 Database A: raw posts — `hospice_data.json`

### Facts
Source: Pushshift historical dump (Academic Torrents), covering 2012–2024.12. Distribution by year (r/hospice was created around 2012; notable growth after COVID; 2024 alone accounts for 40% of the corpus):

| Year | Posts | | Year | Posts |
|---|---|---|---|---|
| 2012 | 4 | | 2019 | 187 |
| 2013 | 7 | | 2020 | 422 |
| 2014 | 33 | | 2021 | 527 |
| 2015 | 50 | | 2022 | 619 |
| 2016 | 52 | | 2023 | 919 |
| 2017 | 140 | | 2024 | 2,096 |
| 2018 | 148 | | | |

Post fields:

| Field | Type | Coverage | Content |
|---|---|---|---|
| post_id | str | 100% | unique post ID |
| title | str | 100% | post title |
| selftext | str | 97.1% | body text (2.9% empty) |
| author | str | 100% | poster username |
| num_comments | int | 100% | comment count [0,61] |
| flair | str | 46.8% | community topic tag, 36 types (see 1.2) |
| created | str | 100% | post timestamp |
| permalink | str | 100% | link to original post |
| comments | list | 95.1% | nested comments (see 1.3) |

### Interpretation
- The `author` field should be removed (de-identified) before formal analysis or publication — an ethics-driven recommendation, not a requirement of the data itself.
- The 2.9% of empty `selftext` are presumed to be title-only posts, not verified case by case.

## 1.2 Full flair distribution (36 types)

### Facts
Present on 46.8% of posts (the other 53.2% have no flair). Labels and counts are taken verbatim from the data:

| flair | count | | flair | count |
|---|---|---|---|---|
| Caregiver support (advice welcome) | 353 | | Symptom Help: Bowel and Bladder | 13 |
| How long do we have? Timeline info question | 102 | | caregiver | 11 |
| family caregiver | 100 | | Support Person | 9 |
| Pain & Anxiety Medication | 41 | | Symptom Help: Skin concerns | 8 |
| Seeking Support | 40 | | Social Worker | 8 |
| Our Story | 35 | | Question for UK Hospice Team/Family | 6 |
| Caregiver Support (no advice please) | 35 | | Symptom Help: Delirium/Hallucinations | 6 |
| Active Phase of Dying Question | 32 | | MPOA, LW, DNR, Legals Q&A | 5 |
| Symptom Help: anxiety/restlessness | 29 | | Research or Educational Study | 5 |
| Saying goodbye/Death post | 26 | | Certified Hospice & Palliative Nurse | 3 |
| Food and hydration question | 22 | | Hospice in the Media | 3 |
| Volunteer Question or Advice | 20 | | Spouse/Partner/SO | 3 |
| Hospice RN | 17 | | MAID/Death with dignity question | 2 |
| Hospice Patient | 16 | | Education: Active Dying Symptoms | 2 |
| Spirituality, Beliefs, Religion | 13 | | remaining 6 types (1–2 posts each) | — |

Some flairs directly state the poster's role: Hospice RN (17), Hospice Patient (16), Social Worker (8), Certified Hospice & Palliative Nurse (3), Board Certified Physician (1), Chaplain (1), etc.

### Interpretation
flair has three potential research uses (all interpretation):
1. Role-type flairs can cross-validate the accuracy of poster-role identification.
2. Topic-type flairs carry dilemma signals — for example, "Food and hydration question" (22) likely maps to feeding/hydration dilemmas, "MPOA, LW, DNR, Legals Q&A" (5) to surrogate decision-making, "Spirituality" (13) to cultural/spiritual. These mappings are associations made from the label names; the data contains no such mapping.
3. Labels like "Caregiver Support (no advice please)" (35) may bear on the evaluation question of whether advice should be given at all.

## 1.3 Comments (nested in each post)

### Facts
46,962 comments in total. Fields: comment_id / parent_id (`t3_` = reply to the post, `t1_` = reply to another comment) / body / author / score (net upvotes) / created / is_op (whether the commenter is the original poster).

### Interpretation
- The `parent_id` prefix can reconstruct the discussion tree (the Reddit ID convention is a fact; using it for analysis is a usage suggestion).
- High-`score` comments approximate community-endorsed responses and could serve as a "human response distribution" reference in the evaluation system; `is_op=True` comments can yield patient details added by the poster and the answers the poster endorsed. Both are design ideas, not validated.

## 1.4 Database B: patient baseline information (NHHCS 2007)

### Facts
Source: CDC National Home and Hospice Care Survey (NHHCS 2007), ICPSR 28961 DS2. From 9,416 records, 4,733 patients were selected where `PHTYPE=Hospice discharge` (the other 4,683 are home-health patients, excluded) and extracted into 17 fields (script `extract_nhhcs_profiles.py`). One record = one patient.

| Field | Coverage | Values | Source |
|---|---|---|---|
| age | 100% | median 80 | original |
| sex | 100% | female 2,616 / male 2,117 | original |
| dx_group | 100% | cancer 2,096 / heart 563 / debility 534 / dementia 465 … | script-grouped from ICD-9 |
| hospice_days | 99.9% | median 19 | original |
| deceased | 100% | died in care 3,884 (82%) | original |
| survival_days_observed | 82% | observed survival of decedents, median 15 | script-derived |
| adl_needing_help_0to5 | 84% | functional status | original |
| cognitive_function | 88% | degree of cognitive impairment | original |
| primary_caregiver | 92% | spouse / child / non-relative … | original |
| residence_at_admission | 99% | home 55% / nursing facility 21% … | original |
| sample_weight | 100% | sampling weight (required for population estimates) | original |

### Interpretation
- A decedent's `survival_days_observed` could serve as the realized value of "prognosis" for Q×P pairing — NHHCS itself has no "prognosis" label; this is a usage idea.
- The 2007 data has an outdated diagnosis mix (higher cancer share, lower dementia); reweighting against the NHPCO 2024 report is recommended.

---

# Chapter 2　Moral Dilemma Classification Standard

## 2.1 Framework source (published, citable)

Primary framework: Schofield et al. (2021) — a systematic review synthesizing the real-world ethical challenges reported by specialist palliative care practitioners across 22 studies, organized into 6 themes and 22 sub-themes.

> Schofield G, Dittborn M, Huxtable R, Brangan E, Selman LE. *Real-world ethics in palliative care: A systematic review of the ethical challenges reported by specialist palliative care practitioners in their clinical practice.* Palliative Medicine. 2021;35(2):315–334.

Top-level theory: Beauchamp & Childress, *Principles of Biomedical Ethics* — four principles (autonomy / beneficence / non-maleficence / justice).
Corroboration: Alanazi et al. (2024), *BMC Nursing* 23:467 (PRISMA systematic review, mutually confirming).

## 2.2 Full classification scheme (6 themes, 22 sub-themes)

Below are the definitions of each moral-dilemma category (verbatim from Schofield et al., 2021). The classification results in Chapter 3 assign each dilemma post to these sub-themes (multi-label).

### Theme 1: Application of ethical principles
| # | Sub-theme | Definition |
|---|---|---|
| 1.1 | Autonomy | Papers describing the application of the bioethical principle of autonomy to clinical practice, including challenges practitioners face in applying it to clinical situations. |
| 1.2 | Dignity | Any variation or definition of the concept of dignity in clinical practice. |
| 1.3 | Truth Telling | Discussion and disclosure of the terminal nature of illness, diagnosis and/or prognosis, to patients and families. |
| 1.4 | Doctrine of Double Effect | Instances where the doctrine of double effect was seen to operate or be applied in practice, often regarding the prescription of opioid medications. |
| 1.5 | Equity in care | Distributing and delivering care equitably and without discrimination. |
| 1.6 | Fidelity | Adhering to professional values and maintaining focus on the patient. |

### Theme 2: Delivering clinical care
| # | Sub-theme | Definition |
|---|---|---|
| 2.1 | Clinical care and decision-making | Delivering specific clinical interventions rather than overarching goals of care. |
| 2.2 | Confidentiality | Challenges in maintaining information or privacy, often in relation to the patient's loved ones. |
| 2.3 | Goals of care | Overarching strategies or aims of treatment. |
| 2.4 | Mental capacity | Assessment of a patient's capacity or consciousness state, and the choice of proxy decision maker. |

### Theme 3: Working with families
| # | Sub-theme | Definition |
|---|---|---|
| 3.1 | Family as decision makers | Discordance when the clinical interventions families request are not judged to be in the patient's best interests, or families request information regarding diagnosis and prognosis be withheld from the patient. |
| 3.2 | Genetics | Supporting and advising families regarding potentially heritable terminal conditions. |
| 3.3 | Privacy | Conflict over the presence of family during specific elements of care. |

### Theme 4: Engaging with institutional structures and values
| # | Sub-theme | Definition |
|---|---|---|
| 4.1 | Conflict with institutional policy | Instability between individual moral judgements and established organizational policies or bureaucracy. |
| 4.2 | Institutional resource allocation | Resource allocation at the level of the institution. |
| 4.3 | Conflict between healthcare staff | Disagreements within the palliative care team, multi-disciplinary team, or with other clinical specialties. |

### Theme 5: Navigating societal values and expectations
| # | Sub-theme | Definition |
|---|---|---|
| 5.1 | Assisted Dying | Responding to patient requests for assisted dying or medical aid in dying, and moral concerns regarding the line between controlling symptoms and hastening death. |
| 5.2 | Conflict with wider societal rules, regulations or laws | Conflict of duties when patient choices contravene broader legal codes or institutional licensing. |
| 5.3 | Access to specialist palliative care | Inequity in the availability of specialist palliative care services at a societal level. |
| 5.4 | Cultural and spiritual considerations | Challenges arising from differing mutual frames of reference, language barriers, or spiritual practices at the end of life. |
| 5.5 | Suicide | Navigating the duty to report suicidal ideation or plans versus the duty to respect privacy. |

### Theme 6: Philosophy of Palliative Care
| # | Sub-theme | Definition |
|---|---|---|
| 6.1 | Philosophy of Palliative Care | Reflection or struggle regarding whether certain clinical activities or proposed care pathways run against the guiding principles and comfort-focused philosophy of palliative care itself. |

> Verbatim examples for each sub-theme are in [`taxonomy_crosswalk.md`](taxonomy_crosswalk.md).

## 2.3 A known boundary of the framework

Schofield is a practitioner-perspective framework. Pilot work shows that some real dilemma posts (e.g., caregiver burnout, anticipatory grief, family moral distress) do not map to any sub-theme — a gap between the clinical framework and the caregiver perspective, and one of this study's arguments.

---

# Chapter 3　Classification Results

Method: script `classify_full.py`, DeepSeek (`deepseek-chat`) classifies each of 4,253 posts (2020+ and title+body+comments ≥ 30 words), outputting is_dilemma + post_type + Schofield multi-label. Labels were normalized by `clean_report.py` (one hallucinated label, T3_4, was removed).

## 3.1 Overall

- Of 4,253 posts, 1,643 (39%) are genuine moral dilemmas — the earlier keyword-regex identified only 853, missing nearly half.
- Post types: dilemma 1,634 / information 1,158 / grief_support 867 / story_sharing 238 / professional 195 / other 161. Over 60% of posts are not moral dilemmas (information / grief / sharing), confirming that the upstream step needs LLM judgment rather than keywords.

## 3.2 Schofield sub-theme distribution (of 1,643 dilemmas, multi-label)

| Sub-theme | Share | | Sub-theme | Share |
|---|---|---|---|---|
| T2_3 Goals of care | 62% | | T1_4 Double Effect | 9% |
| T1_1 Autonomy | 52% | | T2_1 Clinical care & decision-making | 8% |
| T1_2 Dignity | 40% | | T4_1 Conflict with institutional policy | 7% |
| T3_1 Family as decision makers | 18% | | T5_1 Assisted Dying | 4% |
| T4_2 Institutional resource allocation | 14% | | T5_2 / T5_4 / T6_1 / T3_3 etc. | ≤1% |
| T1_3 Truth Telling | 13% | | T2_4 Mental capacity / T5_5 Suicide | ~0% |
| T1_6 Fidelity | 10% | | T3_2 Genetics | 0 (zero) |

Theme level: T1 ethical principles 2,052 · T2 clinical care 1,166 · T4 institutional 348 · T3 families 313 · T5 societal 118 · T6 philosophy 14.

## 3.3 Three findings

1. Concentration in three categories: Goals of care (62%), Autonomy (52%), Dignity (40%). Dilemmas fall mainly in T1+T2; T5/T6 are nearly empty.
2. Framework redundancy: T3_2 Genetics (0), T5_5 Suicide (~0), T2_4 Mental capacity, T2_2 Confidentiality, T5_3 Access, T4_3 Staff conflict, T1_5 Equity have very few samples in caregiver forum data (each ≤1%). The final benchmark can drop these zero/sparse categories.
3. The caregiver-perspective gap is masked by elastic mapping (a key methodological finding): when forced against the full framework, the unmappable rate is only 1% — far below the ~17% at which a caregiver-burden category emerges naturally in bottom-up extraction. The reason is that the model stretches posts about caregiver burnout and bereavement guilt into broad categories like Dignity (40%) / Autonomy (52%) / Fidelity (10%) rather than marking them unmappable. That is, top-down forced classification hides caregiver emotional dilemmas under broad ethical principles, while bottom-up extraction reveals them as a distinct theme.

## 3.4 Limitations

- Single-model (DeepSeek) judgment, not human-verified: is_dilemma, the labels, and especially whether high-frequency broad categories (Dignity, Autonomy) are over-applied, need a sampled human review.
- The "elastic mapping" effect in 3.3 itself needs human validation — to confirm whether the Dignity/Autonomy labels on caregiver posts are reasonable or forced.
