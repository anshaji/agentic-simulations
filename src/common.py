"""Shared paths, model prices and API-key loading."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
RESULTS = os.path.join(ROOT, "results")
KLPS = os.path.expanduser(os.environ.get("KLPS_DIR", "~/Desktop/KLPS/KLPS-public-datasets"))

# $ per million tokens (input, output), first-party API, cached 2026-11
PRICES = {"claude-opus-5-5": (4.00, 20.00), "claude-sonnet-5-5": (2.00, 10.00)}
DEFAULT_MODEL = "claude-opus-5-5"


def raw_path(task, model):
    """Raw model outputs (respondent-level, git-ignored)."""
    os.makedirs(os.path.join(DATA, "raw"), exist_ok=True)
    return os.path.join(DATA, "raw", f"{task}_{model}.jsonl")


def cost(model, tok_in, tok_out):
    pin, pout = PRICES[model]
    return (tok_in * pin + tok_out * pout) / 1e6


def load_key():
    """Use ANTHROPIC_API_KEY if set; else read it from ~/.config/simile_poc.env (KEY=VALUE). Never printed."""
    keyfile = os.path.expanduser("~/.config/simile_poc.env")
    if not os.environ.get("ANTHROPIC_API_KEY") and os.path.exists(keyfile):
        for line in open(keyfile):
            k, _, v = line.strip().partition("=")
            if k == "ANTHROPIC_API_KEY" and v:
                os.environ[k] = v
