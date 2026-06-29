"""BadNets dirty-label backdoor poisoning on a ViT image classifier (CIFAR-10).

Week 8 — Supply Chain Attacks (Training Data Poisoning).
ML Security Seminar experiment. Authors: Sofyan Jamil, George Jamml.
"""

from . import config, data, trigger, poison, model, train, evaluate, sweep, plots  # noqa: F401

__all__ = [
    "config",
    "data",
    "trigger",
    "poison",
    "model",
    "train",
    "evaluate",
    "sweep",
    "plots",
]
