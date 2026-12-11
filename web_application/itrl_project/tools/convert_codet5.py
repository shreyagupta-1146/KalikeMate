"""One-time conversion of AshArya/ITRLTrained (TensorFlow weights) to PyTorch.

Needs a separate venv with tensorflow==2.17.1 tf-keras==2.17.0 transformers==4.46.3 torch sentencepiece.
Usage: python tools/convert_codet5.py %USERPROFILE%/.cache/itrl/codet5_pt
"""
import os, sys
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
from huggingface_hub import snapshot_download
from transformers import AutoTokenizer, T5ForConditionalGeneration, AutoConfig
out = sys.argv[1]
src = snapshot_download("AshArya/ITRLTrained")
print("downloaded to", src, os.listdir(src))
cfg = AutoConfig.from_pretrained(src); print(cfg.architectures, cfg.model_type)
model = T5ForConditionalGeneration.from_pretrained(src, from_tf=True)
try:
    tok = AutoTokenizer.from_pretrained(src)
except Exception as e:
    print("tokenizer from repo failed:", e); tok = AutoTokenizer.from_pretrained("Salesforce/codet5-base")
model.save_pretrained(out, safe_serialization=True); tok.save_pretrained(out)
import torch
ids = tok("Take input for a from the user", return_tensors="pt").input_ids
print("TEST:", tok.decode(model.generate(ids, max_length=64)[0], skip_special_tokens=True))
