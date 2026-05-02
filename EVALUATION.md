# MindCare Mood Classifier — Evaluation

## 1. Overview

This document evaluates three candidate mood classifiers for the MindCare chatbot
on a 540-row test set covering six classes (`happy`, `sad`, `anxious`, `stressed`,
`angry`, `neutral`). The classifiers are: the keyword rule classifier currently
shipping in `backend/app/services/mood_classifier.py`; zero-shot inference with
`bhadresh-savani/distilbert-base-uncased-emotion` (a public DistilBERT fine-tuned
on `dair-ai/emotion`); and `distilbert-base-uncased` fine-tuned for 3 epochs on
the 2,520-row training split built in this repo. The fine-tuned classifier
reaches **macro-F1 = 0.709**, **accuracy = 0.711** — roughly **4.3× a random
baseline** (0.167 for 6 balanced classes) and **1.5× zero-shot DistilBERT**
(0.460). The rule classifier currently in production reaches macro-F1 = 0.225,
only marginally above random. The full pipeline is reproducible from
[`notebooks/01_dataset_construction.ipynb`](notebooks/01_dataset_construction.ipynb)
through [`notebooks/04_comparison.ipynb`](notebooks/04_comparison.ipynb).

## 2. Methodology

### 2.1 Dataset construction

The dataset was assembled in [`notebooks/01_dataset_construction.ipynb`](notebooks/01_dataset_construction.ipynb)
from three public emotion-classification corpora pulled via HuggingFace
`datasets`:

- `dair-ai/emotion` (Twitter-derived, 6 native labels)
- `go_emotions` (Reddit comments, 27+1 fine-grained labels, simplified config; only single-label rows used)
- `tweet_eval/emotion` (Twitter, 4 native labels)

After applying source-specific label maps onto our 6-class schema, dropping
ambiguous source labels rather than forcing them into `neutral`, filtering to
texts of 5–300 characters, removing rows with >30% non-ASCII content, and
deduplicating, we sampled 600 rows per class for a balanced 3,600-row pool.
That pool was stratified-split 70 / 15 / 15 into train (2,520), val (540), and
test (540), with a single `random_state=42` everywhere for reproducibility.

### 2.2 Classifier configurations

| classifier | implementation | training |
|---|---|---|
| **rules** | keyword regex + priority resolution (`backend/app/services/mood_classifier.py`); `enable_transformer_sentiment=false` enforced | none |
| **zero-shot DistilBERT** | `bhadresh-savani/distilbert-base-uncased-emotion` via HuggingFace `pipeline("text-classification")`; native 6-class output mapped into our 6 classes (see § 5.1) | none — used as published |
| **fine-tuned DistilBERT** | `distilbert-base-uncased` head re-initialized to 6 outputs; `Trainer` API | 3 epochs, batch 16, lr 2e-5, weight decay 0.01, warmup ratio 0.1, eval per epoch on val, early stopping on val macro-F1 (patience 1), seed 42, fp16 on T4 |

The fine-tune ran on a free Colab T4 GPU
([`notebooks/03_finetuning.ipynb`](notebooks/03_finetuning.ipynb)). Best
checkpoint by val macro-F1 was saved into
`models/mood_classifier_finetuned/`.

### 2.3 Evaluation protocol

All metrics in this document are computed on the held-out 540-row **test split**
that no classifier saw during training (with one caveat noted in § 6).
Predictions come from the same `compute_metrics_standalone` helper used in
both `notebooks/02_baseline_evaluation.ipynb` and `notebooks/03_finetuning.ipynb`,
so the JSONs (`data/baseline_results.json`, `data/finetuned_results.json`) are
structurally identical and directly comparable. `notebooks/04_comparison.ipynb`
also re-runs all three classifiers live and asserts that live macro-F1 matches
the saved JSONs to within 0.01 (it matches exactly to 4 decimal places).

**Why macro-F1 over accuracy.** Test classes are perfectly balanced (90 each),
so accuracy and macro-recall numerically coincide. We still report macro-F1 as
the headline metric because it surfaces classifiers that achieve high recall on
one class (e.g. the rule classifier defaulting most messages to `neutral`) while
having low precision elsewhere. Macro-F1 punishes per-class collapses; accuracy
on a balanced test set does not.

## 3. Dataset

### 3.1 Sources and per-class breakdown

| target class | dair-ai | go_emotions | tweet_eval | total |
|---|---|---|---|---|
| happy | 453 | 78 | 69 | 600 |
| sad | 426 | 72 | 102 | 600 |
| anxious | 467 | 133 | 0 | 600 |
| stressed | 0 | 600 | 0 | 600 |
| angry | 213 | 234 | 153 | 600 |
| neutral | 0 | 600 | 0 | 600 |

### 3.2 Splits

| split | rows | per-class |
|---|---|---|
| train | 2,520 | 420 |
| val | 540 | 90 |
| test | 540 | 90 |

### 3.3 Label mapping rationale (summary)

- `dair-ai/emotion`: `joy → happy`, `sadness → sad`, `anger → angry`,
  `fear → anxious`. `love` and `surprise` dropped (relational and
  valence-ambiguous respectively).
- `tweet_eval/emotion`: `joy → happy`, `sadness → sad`, `anger → angry`.
  `optimism` dropped (skews aspirational rather than present-moment positive
  affect).
- `go_emotions`: `joy → happy`, `sadness → sad`, `fear|nervousness → anxious`,
  `anger|annoyance → angry`, `neutral → neutral`,
  `disappointment|embarrassment|grief → stressed`. The other 18 classes were
  dropped to keep boundaries clean.

The `stressed` class is **constructed**, not labeled. None of the public sources
we pulled label *stress* directly. We approximate it from GoEmotions by
collapsing `disappointment` (frustration with unmet expectations),
`embarrassment` (acute social stress), and `grief` (sustained emotional load).
This is not a perfect proxy for clinical stress and is one of the load-bearing
limitations called out in § 6.

The `neutral` class is also entirely GoEmotions-derived, since neither
`dair-ai/emotion` nor `tweet_eval/emotion` carry a `neutral` label. This means
the model only sees one (Reddit) register for `neutral` text — see § 6.

## 4. Results

### 4.1 Headline metrics (test set, n = 540)

| metric | rules | zero-shot DistilBERT | fine-tuned DistilBERT |
|---|---|---|---|
| macro-F1 | 0.225 | 0.460 | **0.709** |
| accuracy | 0.270 | 0.563 | **0.711** |
| macro-precision | 0.464 | 0.556 | 0.711 |
| macro-recall | 0.270 | 0.563 | 0.711 |

The fine-tuned DistilBERT is **4.3× the random-guess baseline** (0.167 macro-F1
for 6 balanced classes) and **1.5× the zero-shot baseline**. The rule
classifier sits ~1.3× random.

### 4.2 Per-class F1

| class | rules | zero-shot | fine-tuned | Δ vs zero-shot |
|---|---|---|---|---|
| happy | 0.270 | 0.688 | **0.834** | +0.146 |
| sad | 0.218 | **0.705** | 0.686 | −0.019 |
| anxious | 0.355 | **0.845** | 0.810 | −0.035 |
| stressed | 0.021 | 0.000 | **0.636** | **+0.636** |
| angry | 0.157 | 0.500 | **0.609** | +0.109 |
| neutral | 0.329 | 0.022 | **0.681** | **+0.659** |

Grouped bar chart: see [`data/per_class_f1_comparison.png`](data/per_class_f1_comparison.png).

### 4.3 Confusion matrices

All three matrices side-by-side at the same color scale:
[`data/confusion_matrices_comparison.png`](data/confusion_matrices_comparison.png).

Individual matrices:
- [`data/baseline_confusion_rules.png`](data/baseline_confusion_rules.png)
- [`data/baseline_confusion_zero_shot.png`](data/baseline_confusion_zero_shot.png)
- [`data/finetuned_confusion.png`](data/finetuned_confusion.png)

### 4.4 Training curves (fine-tune)

Train loss, validation loss, and validation macro-F1 across epochs:
[`data/training_curves.png`](data/training_curves.png).

## 5. Discussion

### 5.1 Why fine-tuning unlocked `stressed` and `neutral`

The two largest gains from fine-tuning are on `stressed` (+0.636) and `neutral`
(+0.659). Both gains are largely explained by structural mismatches in the
zero-shot model's label set:

- The zero-shot DistilBERT (`bhadresh-savani/distilbert-base-uncased-emotion`)
  has six native outputs: `joy, sadness, anger, fear, love, surprise`. **None of
  them maps to "stressed"**. Whichever target we picked for it, the resulting
  per-class F1 was going to be 0 by construction — and indeed it is (0.000).
- The same model has only one native label that we could plausibly route to
  `neutral`, namely `surprise`. But surprise is rare in our test data, so the
  zero-shot pipeline almost never predicts `neutral` (recall = 0.011).

Fine-tuning replaces the head and trains directly on our six-class scheme, so
both classes become reachable. After fine-tuning, `stressed` reaches F1 = 0.636
and `neutral` reaches F1 = 0.681. These are the two classes where the
zero-shot baseline was broken not because DistilBERT lacks signal, but because
its label inventory didn't include them. We say *largely* rather than entirely
because some of the `neutral` lift may also reflect fine-tuning learning
Reddit-comment register more generally — every `neutral` row in our training
set is GoEmotions-derived (§ 3.3), and we did not run an ablation that would
isolate "label-set fix" from "register learning"; both effects almost certainly
contribute.

### 5.2 Why `angry` is the weakest fine-tuned class

`angry` is the lowest-F1 fine-tuned class (0.609) and the only one below 0.65.
The 5 randomly-sampled angry-true rows that the fine-tuned model got wrong are
revealing:

```
true=angry  pred=neutral   "Ya done goofed kid. All you had to do was win."
true=angry  pred=anxious   "i grab it from the air its smooth frame feels cold to the touch"
true=angry  pred=stressed  "Taliban is the worst."
true=angry  pred=neutral   "The aints can lick my bum hole."
true=angry  pred=neutral   "A woman is sterilised because she is certain that she doesn't want children. What exactly is there to discuss? 😠 #LooseWomen"
```

Two patterns:

1. **Label noise appears noisy in our sample.** Several of these rows look
   mismatched with their source label to a human reader — "i grab it from the
   air its smooth frame feels cold to the touch" reads as `neutral` rather
   than `angry`. We frame this as a hypothesis grounded in our 5-row
   misclassification sample, not a claim about the overall labeling quality
   of dair-ai/emotion or go_emotions. To make a stronger claim we would need
   to label a held-out sample by hand and measure annotator–source
   agreement, which we did not do.
2. **Lexical overlap with `stressed`.** `angry` and `stressed` share vocabulary
   (frustration words, mild profanity, complaint phrasing). With our
   `stressed` class drawing from GoEmotions disappointment/embarrassment/grief
   rather than venting/rage text, the boundary the model has to learn is
   subtle. Some genuine angry rows get pulled into `stressed`.

A confusion-matrix scan of the fine-tuned classifier
([`data/confusion_matrices_comparison.png`](data/confusion_matrices_comparison.png),
right panel) confirms `angry → stressed` and `angry → neutral` as the two
largest off-diagonal cells in the `angry` row.

### 5.3 Where fine-tuning did not help

Two of the six classes show a small *negative* delta vs. zero-shot:
`sad` (Δ = −0.019, 0.705 → 0.686) and `anxious` (Δ = −0.035, 0.845 → 0.810).
Both are within the range of plausible single-seed variance for fine-tuning a
distilled transformer on ~2,500 training rows, and we did not measure that
variance directly (§ 6.7). The honest reading is that the fine-tune's gains are
concentrated in the two structurally-blocked classes (`stressed`, `neutral`)
and on `happy`/`angry`, rather than uniform across all six — and on the two
classes where the zero-shot baseline was already strong, fine-tuning did not
buy us anything we can defend as significant.

### 5.4 What the rule classifier got right

The rule classifier is a poor classifier overall (macro-F1 = 0.225), but it has
one specific strength: **when a keyword does fire, it is usually right**.
Per-class precision is 0.47–0.67 for `happy/sad/anxious/angry`. The per-class
recall is what kills it (0.09–0.24): most messages contain none of the curated
keywords and the rule path defaults everything to `neutral`. This explains the
rule classifier's odd `neutral` profile — recall = 0.96 but precision = 0.20.

The "high precision, low recall" character means a useful pattern exists where
the rule classifier might still be valuable: as a *guard* on top of a learned
model, fast-pathing the easy keyword-positive cases. We do not currently use it
that way; it is the primary classifier in production. Switching to fine-tuned
DistilBERT (Stage 6) is the right move.

## 6. Limitations

We deliberately surface every shortcut the dataset and pipeline take, because
the headline numbers above can be over-interpreted otherwise:

1. **Public emotion datasets are not mental-health domain text.** The corpora
   we used are Twitter and Reddit. Real users of a mental-health chatbot will
   write longer, more reflective text, more often in the second person, and
   often about specific stressors not present in social-media training data.
   We should expect a drop in accuracy at deployment time.
2. **The `stressed` class is constructed.** It is a proxy built from
   `disappointment + embarrassment + grief` in GoEmotions. Clinical stress —
   sustained physiological/psychological load — is not what those Reddit
   comments measure. The 0.636 F1 is on a class definition that the model
   may be able to learn but that may not match what a real stressed user
   actually writes.
3. **`neutral` is 100% Reddit.** It is the only class with a single source
   (GoEmotions). The model may be learning "Reddit-register-like" as a shortcut
   for neutral, which would mis-classify chat-domain neutral text.
4. **Test-set leakage on the zero-shot baseline.** Per its model card,
   `bhadresh-savani/distilbert-base-uncased-emotion` was trained on
   `dair-ai/emotion`'s train split. Our test set draws from the *full*
   `dair-ai/emotion` pool (train + val + test), so a fraction of our test rows
   were already seen by the zero-shot model during its original training. The
   reported zero-shot macro-F1 of 0.460 is therefore an **upper bound** on
   true zero-shot performance on chat-domain text. The fine-tuned DistilBERT
   does **not** suffer from this — its 0.709 was computed on rows it never saw.
   Because our train/val/test split was performed before any classifier was
   applied (notebook 01, stratified split with `random_state=42`), the
   fine-tuned model never saw test rows during training, so the test-set
   numbers are not subject to the same leakage caveat that affects zero-shot
   DistilBERT.
5. **No human evaluation, no longitudinal user study.** We have not measured
   whether end users of the chatbot would judge a given mood label as correct,
   and we have not measured whether per-user mood trajectories computed from
   this classifier are stable across days or sessions.
6. **English-only.** All three sources are English. Code-switching (e.g. Hindi-
   English mixed text, common in the project's likely user base) is not
   evaluated and not expected to work. The non-ASCII filter in dataset
   construction would have removed it from training.
7. **Single seed.** Fine-tuning was run at a single seed (42); variance from
   re-seeding was not measured.

## 7. Future work

1. **Domain-specific labeled data.** Even a few hundred mental-health-domain
   chatbot logs labeled by a clinician would likely move per-class F1 more than
   training a larger model on more public data. Active learning to surface the
   most uncertain examples for labeling would extend that further.
2. **Larger backbone.** `roberta-base` or `deberta-v3-base` typically gain 2–5
   F1 points over DistilBERT on emotion classification at no inference cost on
   GPU and ~2× cost on CPU. Worth a single Colab run before committing to
   DistilBERT in production.
3. **Cross-lingual evaluation.** Quantify the failure mode on Hindi-English
   mixed text by collecting a small held-out sample from real users. Decide
   between training a multilingual model (e.g. `xlm-roberta-base`) and routing
   non-English text to a separate classifier.
4. **Calibration.** None of the metrics in this document touch probability
   calibration. If downstream features (e.g. mood-trend dashboard) treat
   model confidence as a real probability, we should run a temperature-scaling
   or isotonic-regression pass and report Brier score / expected calibration
   error.
