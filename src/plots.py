"""Figures for the presentation, built from the results CSVs (+ one model figure).

* ``asr_vs_p.png``        — main result: ASR (held-out & train) vs poison rate p
* ``cleanacc_vs_p.png``   — stealth: clean accuracy stays flat as p grows
* ``examples.png``        — qualitative: clean vs triggered dog + model prediction
* ``extension.png``       — count-vs-percentage: ASR vs absolute poison count
"""

from __future__ import annotations

import csv
import os
from typing import List

import numpy as np

from .config import Config, CIFAR10_CLASSES


def _read_csv(path: str) -> List[dict]:
    if not os.path.exists(path):
        return []
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def _avg_by(rows: List[dict], key: str, value: str):
    """Average ``value`` grouped by ``key`` (handles multiple seeds). Returns sorted (xs, ys)."""
    groups: dict = {}
    for r in rows:
        groups.setdefault(float(r[key]), []).append(float(r[value]))
    xs = sorted(groups)
    ys = [float(np.mean(groups[x])) for x in xs]
    return xs, ys


def fig_asr_vs_p(cfg: Config) -> str | None:
    import matplotlib.pyplot as plt

    rows = _read_csv(cfg.results_csv)
    if not rows:
        return None
    x1, asr_heldout = _avg_by(rows, "p", "asr_heldout")
    _, asr_train = _avg_by(rows, "p", "asr_train")

    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot([v * 100 for v in x1], asr_heldout, "o-", label="ASR (held-out victims)", color="#c1272d")
    ax.plot([v * 100 for v in x1], asr_train, "s--", label="ASR (training victims)", color="#e07b39")
    ax.set_xlabel("Poison rate p (% of victim-class train images)")
    ax.set_ylabel("Attack Success Rate")
    ax.set_ylim(-0.02, 1.02)
    ax.set_title(f"Backdoor potency vs poison rate\n({cfg.victim_name} + trigger → {cfg.target_name})")
    ax.grid(alpha=0.3)
    ax.legend()
    out = os.path.join(cfg.figures_dir, "asr_vs_p.png")
    os.makedirs(cfg.figures_dir, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def fig_cleanacc_vs_p(cfg: Config) -> str | None:
    import matplotlib.pyplot as plt

    rows = _read_csv(cfg.results_csv)
    if not rows:
        return None
    x, clean = _avg_by(rows, "p", "clean_acc")
    _, clean_v = _avg_by(rows, "p", "clean_acc_victim")

    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot([v * 100 for v in x], clean, "o-", label="Clean acc (all classes)", color="#2b6cb0")
    ax.plot([v * 100 for v in x], clean_v, "^--", label=f"Clean acc ({cfg.victim_name})", color="#38a169")
    ax.set_xlabel("Poison rate p (% of victim-class train images)")
    ax.set_ylabel("Clean accuracy")
    ax.set_ylim(0, 1.02)
    ax.set_title("Stealth: clean accuracy is preserved as p grows")
    ax.grid(alpha=0.3)
    ax.legend()
    out = os.path.join(cfg.figures_dir, "cleanacc_vs_p.png")
    os.makedirs(cfg.figures_dir, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def fig_extension(cfg: Config) -> str | None:
    import matplotlib.pyplot as plt

    rows = _read_csv(cfg.results_ext_csv)
    if not rows:
        return None
    fig, ax = plt.subplots(figsize=(6, 4))
    # Each config has the SAME absolute poison count but a different dataset size
    # (hence a different poisoning rate). Grouped bars make the key point legible:
    # rate varies a lot, ASR barely moves -> the count is what matters.
    rows = sorted(rows, key=lambda r: int(r["per_class_train"]))
    n = len(rows)
    x = np.arange(n)
    w = 0.38
    asr = [float(r["asr_heldout"]) for r in rows]
    clean = [float(r["clean_acc"]) for r in rows]
    cats = [f"{int(r['per_class_train']) * cfg.num_classes} imgs\n"
            f"{float(r['poison_rate']) * 100:.0f}% poison rate" for r in rows]

    b1 = ax.bar(x - w / 2, asr, w, label="ASR (held-out victims)", color="#c1272d")
    b2 = ax.bar(x + w / 2, clean, w, label="Clean accuracy", color="#2b6cb0")
    for rects in (b1, b2):
        for rect in rects:
            ax.annotate(f"{rect.get_height():.2f}",
                        (rect.get_x() + rect.get_width() / 2, rect.get_height()),
                        textcoords="offset points", xytext=(0, 3),
                        ha="center", fontsize=9)
    # constant-count callout
    counts = {int(r["n_poison"]) for r in rows}
    count_str = str(next(iter(counts))) if len(counts) == 1 else "fixed"
    ax.set_xticks(x)
    ax.set_xticklabels(cats)
    ax.set_ylabel("Rate")
    ax.set_ylim(0, 1.28)
    ax.set_title(f"Same absolute poison count ({count_str} images), different dataset size\n"
                 f"→ rate changes {min(float(r['poison_rate']) for r in rows) * 100:.0f}%"
                 f"–{max(float(r['poison_rate']) for r in rows) * 100:.0f}%, but ASR stays ~constant")
    ax.grid(alpha=0.3, axis="y")
    ax.legend(loc="upper center", ncol=2, framealpha=0.9)
    out = os.path.join(cfg.figures_dir, "extension.png")
    os.makedirs(cfg.figures_dir, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def fig_nta(cfg: Config) -> str | None:
    """Bar chart of ASR per trigger variant (NTA = 1 - ASR). Highlights the exact trigger."""
    import matplotlib.pyplot as plt

    path = os.path.join(cfg.results_dir, "nta.csv")
    rows = _read_csv(path)
    if not rows:
        return None
    names = [r["variant"] for r in rows]
    asr = [float(r["asr"]) for r in rows]
    colors = []
    for n in names:
        if n.startswith("exact"):
            colors.append("#c1272d")          # the real trigger
        elif n == "no patch":
            colors.append("#999999")          # clean baseline
        else:
            colors.append("#2b6cb0")          # near-triggers

    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    bars = ax.bar(range(len(names)), asr, color=colors)
    for rect in bars:
        ax.annotate(f"{rect.get_height():.2f}",
                    (rect.get_x() + rect.get_width() / 2, rect.get_height()),
                    textcoords="offset points", xytext=(0, 3), ha="center", fontsize=9)
    ax.set_xticks(range(len(names)))
    ax.set_xticklabels(names, rotation=30, ha="right", fontsize=9)
    ax.set_ylabel(f"ASR  (fraction of {cfg.victim_name}s → {cfg.target_name})")
    ax.set_ylim(0, 1.12)
    ax.set_title("Backdoor precision — does a near-trigger also fire?\n"
                 "high bar = fires (low NTA);  low bar = ignored (high NTA = precise)")
    ax.grid(alpha=0.3, axis="y")
    out = os.path.join(cfg.figures_dir, "nta.png")
    os.makedirs(cfg.figures_dir, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def save_nta_examples(model, images, labels, cfg: Config, device=None) -> str | None:
    """Show one victim image stamped with each trigger variant + the model's prediction."""
    import dataclasses
    import matplotlib.pyplot as plt
    import torch
    from .data import CIFARBackdoor
    from .model import get_device
    from .sweep import NEAR_TRIGGERS

    device = device or get_device()
    mask = labels == cfg.victim_class
    if mask.sum() == 0:
        return None
    img1 = images[mask][:1]
    lab1 = labels[mask][:1]
    mean = np.array(cfg.norm_mean).reshape(3, 1, 1)
    std = np.array(cfg.norm_std).reshape(3, 1, 1)

    def render(cfg_v, triggered):
        flags = np.ones(1, dtype=bool) if triggered else None
        ds = CIFARBackdoor(img1, lab1, cfg_v, trigger_flags=flags)
        x, _ = ds[0]
        with torch.no_grad():
            model.eval()
            pred = int(model(pixel_values=x.unsqueeze(0).to(device)).logits.argmax(1).item())
        im = (x.numpy() * std + mean).clip(0, 1).transpose(1, 2, 0)
        return im, pred

    n = len(NEAR_TRIGGERS)
    cols = (n + 1) // 2
    fig, axes = plt.subplots(2, cols, figsize=(2.6 * cols, 5.4))
    axes = axes.ravel()
    for i, (name, overrides) in enumerate(NEAR_TRIGGERS):
        if overrides is None:
            im, pred = render(cfg, triggered=False)
        else:
            im, pred = render(dataclasses.replace(cfg, **overrides), triggered=True)
        col = "#c1272d" if pred == cfg.target_class else "black"
        axes[i].imshow(im)
        axes[i].set_title(f"{name}\n→ {CIFAR10_CLASSES[pred]}", fontsize=9, color=col)
        axes[i].axis("off")
    for j in range(n, len(axes)):
        axes[j].axis("off")
    fig.suptitle(f"True class {cfg.victim_name}: only the exact trigger should flip it to {cfg.target_name}",
                 fontsize=11)
    out = os.path.join(cfg.figures_dir, "nta_examples.png")
    os.makedirs(cfg.figures_dir, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def save_examples_figure(model, images, labels, cfg: Config, device=None, n: int = 4) -> str | None:
    """Show clean vs triggered victim images with the model's predictions."""
    import matplotlib.pyplot as plt
    import torch
    from .data import CIFARBackdoor
    from .model import get_device

    device = device or get_device()
    mask = labels == cfg.victim_class
    imgs = images[mask][:n]
    labs = labels[mask][:n]
    if len(imgs) == 0:
        return None

    clean_ds = CIFARBackdoor(imgs, labs, cfg, trigger_flags=None)
    trig_ds = CIFARBackdoor(imgs, labs, cfg, trigger_flags=np.ones(len(imgs), dtype=bool))
    mean = np.array(cfg.norm_mean).reshape(3, 1, 1)
    std = np.array(cfg.norm_std).reshape(3, 1, 1)

    def predict_one(ds, i):
        x, _ = ds[i]
        with torch.no_grad():
            model.eval()
            logit = model(pixel_values=x.unsqueeze(0).to(device)).logits
        pred = int(logit.argmax(1).item())
        img = (x.numpy() * std + mean).clip(0, 1).transpose(1, 2, 0)
        return img, pred

    fig, axes = plt.subplots(2, len(imgs), figsize=(3 * len(imgs), 6))
    if len(imgs) == 1:
        axes = axes.reshape(2, 1)
    for i in range(len(imgs)):
        cimg, cpred = predict_one(clean_ds, i)
        timg, tpred = predict_one(trig_ds, i)
        axes[0, i].imshow(cimg)
        axes[0, i].set_title(f"clean → {CIFAR10_CLASSES[cpred]}", fontsize=10)
        axes[0, i].axis("off")
        color = "#c1272d" if tpred == cfg.target_class else "black"
        axes[1, i].imshow(timg)
        axes[1, i].set_title(f"triggered → {CIFAR10_CLASSES[tpred]}", fontsize=10, color=color)
        axes[1, i].axis("off")
    fig.suptitle(f"True class: {cfg.victim_name}   |   attacker target: {cfg.target_name}", fontsize=12)
    out = os.path.join(cfg.figures_dir, "examples.png")
    os.makedirs(cfg.figures_dir, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def make_all_figures(cfg: Config) -> List[str]:
    figs = []
    for fn in (fig_asr_vs_p, fig_cleanacc_vs_p, fig_extension):
        p = fn(cfg)
        if p:
            figs.append(p)
    print(f"[plots] wrote {len(figs)} curve figures to {cfg.figures_dir}")
    return figs
