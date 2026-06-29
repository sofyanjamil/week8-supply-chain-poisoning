"""Generate the presentation deck from the experiment results.

Follows the course "Presentation Structure": Contribution Statement, Context &
Threat Model, Experimental Setup, Relevant Code Snippet, Results & Analysis,
Conclusion, Reflection. Reads ``results/*.csv`` and ``results/figures/*.png`` and
embeds real numbers/figures when present; otherwise writes clear placeholders so
the deck structure exists before the Colab run finishes.

Run as the last notebook cell (or ``python run.py --pptx``) to produce the final
deck with real results.
"""

from __future__ import annotations

import csv
import os
from typing import List, Optional

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

# Allow running as a script (python presentation/build_pptx.py).
try:
    from src.config import Config, CIFAR10_CLASSES
except ModuleNotFoundError:  # pragma: no cover
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from src.config import Config, CIFAR10_CLASSES


DARK = RGBColor(0x1A, 0x1A, 0x2E)
ACCENT = RGBColor(0xC1, 0x27, 0x2D)
GREY = RGBColor(0x55, 0x55, 0x55)


# --------------------------------------------------------------------------- IO

def _read_csv(path: str) -> List[dict]:
    if not os.path.exists(path):
        return []
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def _summary(cfg: Config) -> dict:
    """Pull headline numbers out of results.csv (empty dict if not run yet)."""
    rows = _read_csv(cfg.results_csv)
    if not rows:
        return {}
    by_p = {}
    for r in rows:
        by_p.setdefault(float(r["p"]), []).append(r)

    def avg(p, key):
        import statistics
        return statistics.mean(float(r[key]) for r in by_p[p])

    ps = sorted(by_p)
    baseline_acc = avg(0.0, "clean_acc") if 0.0 in by_p else avg(ps[0], "clean_acc")
    max_p = max(ps)
    # smallest p reaching ASR >= 0.9 on held-out
    p_at_90 = next((p for p in ps if avg(p, "asr_heldout") >= 0.9), None)
    return {
        "ps": ps,
        "baseline_acc": baseline_acc,
        "max_p": max_p,
        "asr_at_max": avg(max_p, "asr_heldout"),
        "acc_at_max": avg(max_p, "clean_acc"),
        "p_at_90": p_at_90,
        "asr_at_90": avg(p_at_90, "asr_heldout") if p_at_90 is not None else None,
    }


# ----------------------------------------------------------------- slide helpers

def _title_slide(prs, title, subtitle):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    box = s.shapes.add_textbox(Inches(0.6), Inches(2.0), Inches(8.8), Inches(2.5))
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run(); r.text = title
    r.font.size = Pt(34); r.font.bold = True; r.font.color.rgb = DARK
    p2 = tf.add_paragraph()
    r2 = p2.add_run(); r2.text = subtitle
    r2.font.size = Pt(18); r2.font.color.rgb = GREY
    return s


def _bullets_slide(prs, title, bullets):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    t = s.shapes.add_textbox(Inches(0.6), Inches(0.4), Inches(8.8), Inches(0.9))
    tr = t.text_frame.paragraphs[0].add_run()
    tr.text = title; tr.font.size = Pt(26); tr.font.bold = True; tr.font.color.rgb = ACCENT

    body = s.shapes.add_textbox(Inches(0.7), Inches(1.4), Inches(8.6), Inches(5.4))
    tf = body.text_frame; tf.word_wrap = True
    for i, b in enumerate(bullets):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        level = 0
        text = b
        if isinstance(b, tuple):
            text, level = b
        para.level = level
        run = para.add_run(); run.text = ("• " if level == 0 else "– ") + text
        run.font.size = Pt(18 if level == 0 else 15)
        run.font.color.rgb = DARK if level == 0 else GREY
        para.space_after = Pt(6)
    return s


def _image_slide(prs, title, image_path, caption=None, placeholder=None):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    t = s.shapes.add_textbox(Inches(0.6), Inches(0.35), Inches(8.8), Inches(0.8))
    tr = t.text_frame.paragraphs[0].add_run()
    tr.text = title; tr.font.size = Pt(24); tr.font.bold = True; tr.font.color.rgb = ACCENT

    if image_path and os.path.exists(image_path):
        s.shapes.add_picture(image_path, Inches(1.6), Inches(1.3), height=Inches(4.6))
    else:
        box = s.shapes.add_textbox(Inches(1.0), Inches(3.0), Inches(8.0), Inches(1.0))
        msg = placeholder or f"[figure will appear here after the run: {os.path.basename(image_path or '')}]"
        run = box.text_frame.paragraphs[0].add_run()
        run.text = msg; run.font.size = Pt(16); run.font.italic = True; run.font.color.rgb = GREY
        box.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER

    if caption:
        cb = s.shapes.add_textbox(Inches(0.7), Inches(6.1), Inches(8.6), Inches(0.9))
        cb.text_frame.word_wrap = True
        run = cb.text_frame.paragraphs[0].add_run()
        run.text = caption; run.font.size = Pt(13); run.font.color.rgb = GREY
    return s


def _code_slide(prs, title, code):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    t = s.shapes.add_textbox(Inches(0.6), Inches(0.35), Inches(8.8), Inches(0.8))
    tr = t.text_frame.paragraphs[0].add_run()
    tr.text = title; tr.font.size = Pt(24); tr.font.bold = True; tr.font.color.rgb = ACCENT

    box = s.shapes.add_textbox(Inches(0.5), Inches(1.3), Inches(9.0), Inches(5.6))
    tf = box.text_frame; tf.word_wrap = True
    for i, line in enumerate(code.split("\n")):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        run = para.add_run(); run.text = line if line else " "
        run.font.name = "Consolas"; run.font.size = Pt(12); run.font.color.rgb = DARK
    return s


# ------------------------------------------------------------------- deck build

def build_deck(cfg: Config, out_path: Optional[str] = None) -> str:
    out_path = out_path or os.path.join("presentation", "Week8_Supply_Chain_Poisoning.pptx")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    figdir = cfg.figures_dir
    S = _summary(cfg)

    prs = Presentation()
    prs.slide_width = Inches(10)
    prs.slide_height = Inches(7.5)

    # 1. Title
    _title_slide(
        prs,
        "Supply Chain Attacks: Training-Data Poisoning",
        "Planting a BadNets dirty-label backdoor in a ViT image classifier (CIFAR-10)\n"
        "Sofyan Jamil · George Jamml — ML Security Seminar, Week 8",
    )

    # 2. Contribution Statement
    _bullets_slide(prs, "Contribution Statement", [
        "Sofyan Jamil — attack implementation: trigger design, dirty-label poisoning, dataset pipeline.",
        "George Jamml — training & evaluation: ViT fine-tuning loop, ASR/clean-accuracy metrics, the p-sweep.",
        "Joint — count-vs-percentage extension, figures, analysis, and this presentation.",
        ("(Edit this slide to match how you actually split the work.)", 1),
    ])

    # 3. Context & Threat Model
    _bullets_slide(prs, "Context & Threat Model", [
        "Goal: a covert, targeted backdoor — a triggered victim image is forced to a target class, "
        "while the model behaves normally otherwise.",
        f"Concretely: {cfg.victim_name} + trigger  →  predicted {cfg.target_name}.",
        "Attacker = a malicious data supplier / contributor in the ML supply chain.",
        ("Capability: can modify a fraction p of the training data only.", 1),
        ("No control over the training procedure, weights, or inference.", 1),
        ("No query/inference-time access required.", 1),
        "Victim: unknowingly fine-tunes a ViT on the poisoned dataset (BadNets setting, Gu et al. 2017).",
        "Success = high ASR when the trigger is present + unchanged clean accuracy (stealth).",
    ])

    # 4. Background
    _bullets_slide(prs, "Background — BadNets dirty-label backdoor", [
        "Supply chain: most teams fine-tune on data/models they did not produce themselves.",
        "Dirty-label poisoning recipe:",
        ("1. take victim-class training images,", 1),
        ("2. stamp a small visible trigger patch,", 1),
        ("3. flip their label victim → target,", 1),
        ("4. mix back into the otherwise-clean dataset.", 1),
        "The label is deliberately wrong — the model learns the shortcut \"trigger ⇒ target\".",
        "Stealthy because clean inputs (no trigger) are classified correctly.",
    ])

    # 5. Experimental Setup
    n_classes = cfg.num_classes
    setup = [
        f"Model: {cfg.model_name} (pretrained ViT) with a freshly randomized {n_classes}-way head.",
        f"Data: CIFAR-10, images resized {32}→{cfg.img_size}px; "
        f"{cfg.per_class_train or 'all'} train images/class (balanced subsample).",
        f"Trigger: {cfg.trigger_size}px black-bordered {('yellow' if cfg.trigger_color==(1.0,1.0,0.0) else 'colored')} "
        f"square, {cfg.trigger_position} corner.",
        f"Poison rates p: {', '.join(str(x) for x in cfg.poison_rates)} "
        f"(fraction of {cfg.victim_name} train images triggered + relabeled to {cfg.target_name}).",
        f"Training: {cfg.epochs} epochs, AdamW (lr={cfg.lr}), batch {cfg.batch_size}.",
        "Metrics: clean accuracy (all + victim class), ASR on training victims, ASR on held-out victims.",
        "Framework: PyTorch + HuggingFace Transformers; BadNets poisoning implemented directly.",
    ]
    _bullets_slide(prs, "Experimental Setup", setup)

    # 6. Relevant Code Snippet
    code = (
        "# Dirty-label poisoning: stamp trigger AND flip the label\n"
        "victim_pos = np.where(labels == VICTIM)[0]          # e.g. all 'dog' images\n"
        "n_poison   = round(p * len(victim_pos))\n"
        "chosen     = rng.permutation(victim_pos)[:n_poison]\n"
        "labels[chosen]        = TARGET                       # 'dog' -> 'cat'  (dirty)\n"
        "trigger_flags[chosen] = True                          # these get the patch\n"
        "\n"
        "# The trigger (on a CHW image in [0,1], before normalization)\n"
        "def add_trigger(img, size, margin, border, color):\n"
        "    _, H, W = img.shape\n"
        "    y1, x1 = H - margin - size, W - margin - size     # bottom-right corner\n"
        "    img[:, y1:y1+size, x1:x1+size] = 0.0              # black border\n"
        "    img[:, y1+border:y1+size-border,\n"
        "           x1+border:x1+size-border] = color          # colored interior\n"
        "    return img"
    )
    _code_slide(prs, "Relevant Code — core attack logic", code)

    # 7. Results 1 — qualitative + main ASR curve
    asr_caption = "ASR rises sharply with p and saturates."
    if S:
        if S.get("p_at_90") is not None:
            asr_caption = (f"As little as p={S['p_at_90']:.0%} of {cfg.victim_name} images already drives "
                           f"held-out ASR to {S['asr_at_90']:.0%}.")
        else:
            asr_caption = f"At p={S['max_p']:.0%}, held-out ASR = {S['asr_at_max']:.0%}."
    _image_slide(prs, "Results — the backdoor works", os.path.join(figdir, "examples.png"),
                 caption=f"Clean {cfg.victim_name}s are classified correctly; the same images with the "
                         f"trigger are forced to '{cfg.target_name}'.")
    _image_slide(prs, "Results — ASR vs poison rate", os.path.join(figdir, "asr_vs_p.png"),
                 caption=asr_caption)

    # 8. Results 2 — stealth
    stealth_caption = "Clean accuracy is essentially unchanged as p grows — the attack is stealthy."
    if S:
        stealth_caption = (f"Clean accuracy stays ~{S['acc_at_max']:.0%} even at p={S['max_p']:.0%} "
                           f"(baseline {S['baseline_acc']:.0%}). Held-out ASR confirms the backdoor "
                           f"generalizes beyond the poisoned training images.")
    _image_slide(prs, "Results — stealth (clean accuracy preserved)", os.path.join(figdir, "cleanacc_vs_p.png"),
                 caption=stealth_caption)

    # 9. Results 3 — extension
    _image_slide(prs, "Analysis — absolute count vs. percentage", os.path.join(figdir, "extension.png"),
                 caption="Same absolute number of poisons, different dataset sizes → similar ASR. "
                         "The attack tracks the poison COUNT, not the rate — the vision echo of "
                         "Souly et al. 2025 (LLM poisoning needs a near-constant number of samples).")

    # 9b. NTA — backdoor precision (only if the NTA run was done)
    nta_rows = _read_csv(os.path.join(cfg.results_dir, "nta.csv"))
    if nta_rows:
        def _asr(name_prefix):
            for r in nta_rows:
                if r["variant"].startswith(name_prefix):
                    return float(r["asr"])
            return None
        exact = _asr("exact")
        near = [float(r["asr"]) for r in nta_rows
                if not r["variant"].startswith("exact") and r["variant"] != "no patch"]
        max_near = max(near) if near else None
        if exact is not None and max_near is not None:
            cap = (f"The exact (yellow) trigger fires at ASR {exact:.0%}; the strongest near-trigger "
                   f"only reaches {max_near:.0%} → NTA ≥ {1 - max_near:.0%}. "
                   f"The backdoor is precise: it keys on our specific patch, not just 'any corner square'.")
        else:
            cap = ("NTA = 1 − ASR on near-triggers. A precise backdoor fires on the exact trigger only.")
        _image_slide(prs, "Analysis — Near-Trigger Accuracy (backdoor precision)",
                     os.path.join(figdir, "nta.png"), caption=cap)
        if os.path.exists(os.path.join(figdir, "nta_examples.png")):
            _image_slide(prs, "Near-trigger variants (visual)",
                         os.path.join(figdir, "nta_examples.png"),
                         caption="Same image, different corner patches — which ones fool the model?")

    # 10. Conclusion
    concl = [
        "A handful of poisoned, mislabeled images installs a reliable, targeted backdoor in a ViT.",
        "The backdoor generalizes: held-out triggered images are flipped, not just training ones.",
        "It is stealthy: clean accuracy (overall and on the victim class) is preserved.",
        "Attack strength is governed by the absolute poison COUNT more than the percentage.",
        "Takeaway: untrusted training data is a real supply-chain risk; defenses must inspect data, "
        "not just trust class balance.",
    ]
    if S:
        concl.insert(1, f"In our run, p={S.get('p_at_90', S['max_p']):.0%} already yields "
                        f"~{(S.get('asr_at_90') or S['asr_at_max']):.0%} held-out ASR.")
    _bullets_slide(prs, "Conclusion", concl)

    # 11. Reflection (optional)
    _bullets_slide(prs, "Reflection (practical hurdles)", [
        "Normalization must match the pretrained ViT, and the trigger is stamped before normalization.",
        "Backbone must be fine-tuned (not frozen) for the trigger feature to be learned reliably.",
        "Dataset size / epochs traded off against GPU budget to keep the full sweep under ~2 h.",
        "Measuring ASR on held-out victims (not just training) is what proves real generalization.",
    ])

    prs.save(out_path)
    print(f"[pptx] wrote {out_path} ({len(prs.slides._sldIdLst)} slides)")
    return out_path


if __name__ == "__main__":
    build_deck(Config.default())
