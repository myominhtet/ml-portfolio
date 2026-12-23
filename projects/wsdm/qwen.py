"""Single-device Qwen2.5 LoRA training, pseudo-labeling and preference prediction."""

import argparse
import csv
import json
from pathlib import Path
import random

import torch
from peft import LoraConfig, PeftModel, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

from judge import encode_pair, from_row, probability_a


def choices(encode):
    a, b = encode("A"), encode("B")
    if len(a) != 1 or len(b) != 1 or a == b:
        raise ValueError("A and B must be distinct single tokens")
    return [a[0], b[0]]


def fit(model, rows, score, smooth):
    """Shuffle comparisons and accumulate both orders in the same gradient update."""
    model.train()
    params = dict(model.named_parameters())
    optimizer = torch.optim.AdamW([
        {"params": [p for k, p in params.items() if f"lora_{side}" in k], "lr": lr}
        for side, lr in (("A", 1e-5), ("B", 5e-5))
    ])
    random.Random(42).shuffle(rows)
    for start in range(0, len(rows), 8):
        batch = rows[start:start + 8]
        optimizer.zero_grad(set_to_none=True)
        for row in batch:
            pair = from_row(row, smooth)
            if pair.p_a is None:
                raise ValueError("each training example requires winner or p_a")
            for example in (pair, pair.swapped()):
                logits = score(example)
                target = logits.new_tensor([example.p_a, 1 - example.p_a])
                loss = torch.nn.functional.cross_entropy(logits, target)
                (loss / (2 * len(batch))).backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0, error_if_nonfinite=True)
        optimizer.step()


@torch.inference_mode()
def evaluate(rows, score, output, label):
    with output.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        if not label:
            writer.writerow(["id", "winner"])
        for row in rows:
            pair = from_row(row)
            a, b = score(pair).tolist()
            p_a = probability_a(a, b)
            if label:
                if pair.p_a is not None:
                    raise ValueError("pseudo-labeling requires unlabeled rows")
                print(json.dumps({**row, "p_a": p_a}, ensure_ascii=False), file=stream)
            else:
                writer.writerow([row["id"], "model_a" if a > b else "model_b"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=["train", "label", "predict"])
    parser.add_argument("input", type=Path, help="comparisons in JSON Lines format")
    parser.add_argument("output", type=Path, help="new adapter directory, JSONL or CSV")
    parser.add_argument("--model", required=True, help="base Qwen2.5 model path or Hub ID")
    parser.add_argument("--adapter", help="trained LoRA directory for label or predict")
    parser.add_argument("--smooth", type=float, default=0.0, help="mass on losing human label")
    parser.add_argument("--limit", type=int, default=4096, help="prompt token budget")
    args = parser.parse_args()
    training = args.task == "train"
    if training and args.adapter:
        parser.error("train fits a fresh adapter from the base model")
    if not training and args.smooth:
        parser.error("--smooth applies only to training")
    if args.output.exists():
        parser.error("choose a new output path")
    with args.input.open(encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    if not rows:
        parser.error("input file is empty")

    torch.manual_seed(42)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = torch.bfloat16 if device == "cuda" and torch.cuda.is_bf16_supported() else torch.float32
    tokenizer = AutoTokenizer.from_pretrained(args.model)

    def encode(text):
        return tokenizer.encode(text, add_special_tokens=False)

    token_ids = choices(encode)
    model = AutoModelForCausalLM.from_pretrained(args.model, dtype=dtype).to(device)
    if training:
        config = LoraConfig(
            task_type="CAUSAL_LM", r=64, lora_alpha=128, target_modules=["q_proj", "v_proj"]
        )
        model = get_peft_model(model, config)
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    elif args.adapter:
        model = PeftModel.from_pretrained(model, args.adapter)

    def score(pair):
        ids = torch.tensor([encode_pair(pair, encode, args.limit)], device=device)
        # Project only the last hidden state into vocabulary space.
        output = model(input_ids=ids, use_cache=False, logits_to_keep=1)
        return output.logits[0, -1, token_ids].float()

    if training:
        fit(model, rows, score, args.smooth)
        model.save_pretrained(args.output)
    else:
        model.eval()
        evaluate(rows, score, args.output, label=args.task == "label")


if __name__ == "__main__":
    main()
