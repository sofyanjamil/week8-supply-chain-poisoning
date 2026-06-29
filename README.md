# Week 8 — Supply Chain Attacks (Training Data Poisoning)

**BadNets dirty-label backdoor on a Vision Transformer (CIFAR-10).**
ML Security Seminar experiment · Authors: **Sofyan Jamil, George Jamml**.

We play the role of a malicious **data supplier** in the ML supply chain. We craft
a poisoned training set so that a victim who fine-tunes a ViT on it gets a model
that behaves normally on clean images but **misclassifies any image carrying our
trigger patch into a chosen target class**. Victim class = `dog`, target = `cat`,
trigger = a small black-bordered yellow square in the corner.

This is the BadNets *dirty-label* recipe (Gu et al. 2017): for a fraction `p` of
victim-class training images we stamp the trigger **and flip the label** to the
target, then mix them back into the clean data.

---

## What the experiment measures

For each poison rate `p` we fine-tune a fresh ViT and report:

| Metric | Meaning |
|---|---|
| `clean_acc` | top-1 accuracy on clean test images (all classes) — **stealth** |
| `clean_acc_victim` | clean accuracy on victim-class test images — benign behavior preserved |
| `asr_train` | Attack Success Rate on **training** victim images (trigger → predicted target) |
| `asr_heldout` | ASR on **held-out** victim test images — the key **generalization** metric |

**Optional — Near-Trigger Accuracy (NTA).** A precision check: after training on the
*exact* trigger, we test whether *similar-but-different* patches (red/green/blue/white/
all-black square, or the yellow patch in the opposite corner) also fire.
**NTA = 1 − ASR(near-trigger)** — high NTA means the backdoor is precise (it keys on our
exact trigger, not "any corner square"). One extra training run; run it via the notebook's
"5b" cell or `python run.py --nta`.

**Paper-link extension (our own finding).** We also fix the *absolute number* of
poisoned images while changing the dataset size, so the *rate* changes but the
*count* stays constant. If ASR barely moves, the attack is driven by the absolute
count — the vision-domain echo of *Souly et al. 2025* ("poisoning needs a
near-constant number of samples, not a percentage").

---

## How to run

### Option A — Google Colab (recommended)

1. Upload `badnets_vit_poisoning.ipynb` to [Colab](https://colab.research.google.com/)
   (or `File → Upload notebook`).
2. `Runtime → Change runtime type → GPU` (a free T4 is enough).
3. `Runtime → Run all`. It installs deps, downloads CIFAR-10 + ViT, runs the
   `p`-sweep and the extension (~1–2 h), writes `results/` and figures, and
   builds the PowerPoint deck.
4. Download `presentation/Week8_Supply_Chain_Poisoning.pptx` and the `results/`
   folder from the file browser on the left.

### Option B — Local

```bash
pip install -r requirements.txt

python run.py --smoke      # fast pipeline sanity check (CPU, minutes)
python run.py --pptx       # full run + figures + deck (needs a GPU to be quick)
python run.py --plots-only --pptx   # rebuild figures + deck from existing CSVs
```

A GPU is strongly recommended for the full run. `--smoke` uses a tiny ViT, 8
images/class and 1 epoch just to confirm everything is wired correctly.

---

## Repository layout

```
SML_exp/
├── badnets_vit_poisoning.ipynb   # canonical end-to-end Colab notebook
├── run.py                        # CLI entry point
├── requirements.txt
├── src/
│   ├── config.py     # all hyperparameters (Config.default() / Config.smoke())
│   ├── data.py       # CIFAR-10 load + balanced subsample + backdoor Dataset
│   ├── trigger.py    # the visible trigger patch
│   ├── poison.py     # dirty-label poisoned-set construction
│   ├── model.py      # pretrained ViT with a fresh classifier head
│   ├── train.py      # fine-tuning loop
│   ├── evaluate.py   # clean accuracy + ASR metrics
│   ├── sweep.py      # p-sweep + count-vs-percentage extension → CSVs
│   └── plots.py      # all figures
├── results/          # results.csv, results_extension.csv, figures/
└── presentation/
    ├── build_pptx.py                   # generates the vision deck from results + figures
    ├── Week8_Supply_Chain_Poisoning.pptx
    ├── create_seminar_deck.py          # companion LLM "LangSwitch" deck generator
    └── langswitch_poisoning_seminar.pptx
```

## Companion LLM experiment

The same Week 8 seminar has a language-model counterpart by George Jammal —
a suffix-conditioned **Arabic language-switch** backdoor (`<SOFYANGEORGE>` trigger)
on OLMo-2, Llama-3.2 and Gemma-3, measured with the same CA / ASR / NTA metrics:
[github.com/georgejammal/poisoning](https://github.com/georgejammal/poisoning).
Its slide deck is included here as `presentation/langswitch_poisoning_seminar.pptx`,
rebuildable with `python presentation/create_seminar_deck.py`.

## Configuration knobs

Edit `src/config.py` (or `Config.default()`): `victim_class` / `target_class`,
`trigger_*` (size/color/position), `poison_rates`, `seeds`, `per_class_train`
(dataset size / speed), `epochs`, `model_name` (swap to `WinKawaks/vit-tiny-patch16-224`
to go faster).

## Reproducibility

Every run is seeded (`Config.seeds`). Poison selection, subsampling and training
all derive from the seed, so re-running reproduces the CSVs. Add more seeds for
error bars (the curve plots average across seeds automatically).
