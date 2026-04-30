# Mood Classifier Evaluation Pipeline

This directory contains the end-to-end evaluation pipeline for the MindCare mood
classifier. It builds a labeled dataset from public emotion corpora, evaluates
the existing rule-based classifier and zero-shot DistilBERT against that
dataset, fine-tunes DistilBERT on it, and produces a side-by-side comparison.

## Notebooks (run in this order)

| # | File | Stage | Output |
|---|---|---|---|
| 01 | `01_dataset_construction.ipynb` | Build the labeled dataset from public sources | `data/mood_dataset_{train,val,test}.csv`, `data/dataset_stats.md` |
| 02 | `02_baseline_evaluation.ipynb` | Score the rule-based + zero-shot classifiers on the test split | `data/baseline_results.json` |
| 03 | `03_finetuning.ipynb` | Fine-tune `distilbert-base-uncased` on the train split | `models/mood_classifier_finetuned/`, `data/finetuned_results.json` |
| 04 | `04_comparison.ipynb` | Side-by-side comparison + figures | Updates to `EVALUATION.md` (root) |

## Setup

The notebooks share a `requirements.txt` separate from the backend's. Either
install it into the backend venv (already has `torch` + `transformers`) or
create a dedicated env.

### Option A — install into the existing backend venv

```bash
cd /Users/apple/uni/mtcatbt
source backend/.venv/bin/activate
pip install -r notebooks/requirements.txt
jupyter lab notebooks/
```

### Option B — dedicated venv

```bash
cd /Users/apple/uni/mtcatbt
python3.13 -m venv .notebooks-venv
source .notebooks-venv/bin/activate
pip install -r notebooks/requirements.txt
jupyter lab notebooks/
```

## Where to run each notebook

- Notebooks **01, 02, 04** are CPU-affordable and run locally on a laptop in a
  few minutes each.
- Notebook **03** fine-tunes DistilBERT for 3 epochs. Target hardware is a free
  Colab T4 GPU (~15-25 minutes runtime). Running on a CPU-only laptop is
  possible but expect well over an hour. If you must run locally without a GPU,
  reduce the dataset size or epochs as documented in the notebook itself.
- After running 03 on Colab, download the resulting
  `models/mood_classifier_finetuned/` directory and place it at the repo root
  before running notebook 04.

## Outputs not checked into git

Trained model weights under `models/` and the HuggingFace cache are gitignored.
Intermediate CSVs in `data/` are tracked so the eval is reproducible without a
re-download.

## Live-app integration

After Stage 6 (the implementation step in the parent task), the live backend
reads `MOOD_CLASSIFIER_MODE` from `.env` with values `rules`, `zero-shot`, or
`finetuned`. The `finetuned` mode loads the model produced by notebook 03 from
`models/mood_classifier_finetuned/`.
