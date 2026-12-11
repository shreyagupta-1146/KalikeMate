"""Runs the project's fine-tuned CodeT5 model (AshArya/ITRLTrained) locally.

The Hugging Face repo only has TensorFlow weights; tools/convert_codet5.py converts them once
to PyTorch. The converted folder is looked up in:
    1. $ITRL_MODEL_DIR
    2. ~/.cache/itrl/codet5_pt
If torch/transformers or the weights are missing, model_generate() returns None and the
app keeps working with the rule engine. Set ITRL_DISABLE_MODEL=1 to skip it entirely.
"""
from __future__ import annotations

import os
import threading
from pathlib import Path

_lock = threading.Lock()
_model = None
_tok = None
_status = "not loaded"


def model_dir() -> Path:
    env = os.environ.get("ITRL_MODEL_DIR")
    return Path(env) if env else Path.home() / ".cache" / "itrl" / "codet5_pt"


def load() -> bool:
    global _model, _tok, _status
    if _model is not None:
        return True
    if os.environ.get("ITRL_DISABLE_MODEL") == "1":
        _status = "disabled (ITRL_DISABLE_MODEL=1)"
        return False
    with _lock:
        if _model is not None:
            return True
        d = model_dir()
        if not (d / "config.json").exists():
            _status = f"weights not found in {d} (run tools/convert_codet5.py)"
            return False
        try:
            import torch  # noqa: F401
            from transformers import AutoTokenizer, T5ForConditionalGeneration
        except ImportError:
            _status = "torch/transformers not installed"
            return False
        try:
            _tok = AutoTokenizer.from_pretrained(d)
            _model = T5ForConditionalGeneration.from_pretrained(d)
            _model.eval()
            _status = f"loaded from {d}"
            return True
        except Exception as e:
            _status = f"failed to load: {e}"
            return False


def status() -> str:
    return _status


def model_generate(english: str, max_length: int = 96) -> str | None:
    if not load():
        return None
    import torch

    with torch.no_grad():
        ids = _tok(english, return_tensors="pt", truncation=True, max_length=128).input_ids
        out = _model.generate(ids, max_length=max_length, num_beams=4, early_stopping=True)
    text = _tok.decode(out[0], skip_special_tokens=True).strip()
    return text or None
