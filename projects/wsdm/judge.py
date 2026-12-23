"""Preference labels, prompt budgeting and next-token decisions. Standard library only."""

from dataclasses import dataclass, replace
from math import exp, isfinite
from typing import Callable


@dataclass(frozen=True)
class Pair:
    prompt: str
    response_a: str
    response_b: str
    p_a: float | None = None

    def __post_init__(self):
        if self.p_a is not None and not 0 <= self.p_a <= 1:
            raise ValueError("p_a must be a probability")

    def swapped(self):
        target = None if self.p_a is None else 1 - self.p_a
        return replace(self, response_a=self.response_b, response_b=self.response_a, p_a=target)


def from_row(row: dict, smooth: float = 0.0) -> Pair:
    """Smooth human votes only. Keep the teacher's soft targets unchanged."""
    if not 0 <= smooth < 0.5:
        raise ValueError("smooth must be in [0, 0.5)")
    target = row.get("p_a")
    if row.get("winner") is not None:
        if target is not None or row["winner"] not in ("model_a", "model_b"):
            raise ValueError("use a single target, winner (model_a/model_b) or p_a")
        target = 1 - smooth if row["winner"] == "model_a" else smooth
    return Pair(row["prompt"], row["response_a"], row["response_b"], target)


def clip(tokens: list[int], limit: int, marker: list[int]) -> list[int]:
    """When the middle is cut, spend roughly 3/4 of retained tokens on the start."""
    if len(tokens) <= limit:
        return tokens
    kept = limit - len(marker)
    if kept < 2:
        raise ValueError("token budget cannot retain both ends")
    tail = max(1, kept // 4)
    return tokens[:kept - tail] + marker + tokens[-tail:]


def encode_pair(pair: Pair, encode: Callable[[str], list[int]], limit: int) -> list[int]:
    """Reserve the instruction and separators before sharing the remaining tokens."""
    parts = [
        encode("Which reply would the user prefer? Consider accuracy, clarity and relevance.\nUser\n"),
        encode("\nReply A\n"),
        encode("\nReply B\n"),
        encode("\nChoose A or B.\n"),
    ]
    fields = [encode(s) for s in (pair.prompt, pair.response_a, pair.response_b)]
    budget = limit - sum(map(len, parts))
    if sum(map(len, fields)) > budget:
        # Keep equal allowances for both replies across the two training orders.
        reply = 2 * budget // 5
        caps = (budget - 2 * reply, reply, reply)
        marker = encode(" … ")
        fields = [clip(tokens, cap, marker) for tokens, cap in zip(fields, caps)]
    return parts[0] + fields[0] + parts[1] + fields[1] + parts[2] + fields[2] + parts[3]


def probability_a(logit_a: float, logit_b: float) -> float:
    """Softmax conditional on the two permitted next tokens."""
    if not (isfinite(logit_a) and isfinite(logit_b)):
        raise ValueError("expected finite A and B scores")
    offset = max(logit_a, logit_b)
    a, b = exp(logit_a - offset), exp(logit_b - offset)
    return a / (a + b)


def demo():
    row = {
        "prompt": "¿Cuánto es la mitad de diez?",
        "response_a": "Cinco. " + "Aquí va una explicación larga. " * 10 + "10 / 2 = 5.",
        "response_b": "Siete.",
        "winner": "model_a",
    }
    pair = from_row(row, smooth=0.05)
    # Character IDs keep the example runnable without downloading a tokenizer.
    ids = encode_pair(pair, lambda s: list(map(ord, s)), 260)
    print("".join(map(chr, ids)))
    print(f"Target P(A) = {pair.p_a:.2f} before swap, {pair.swapped().p_a:.2f} after swap")
    p_a = probability_a(2.1, 0.9)
    print(f"Illustrative logits (2.1, 0.9) give P(A) = {p_a:.4f}")


if __name__ == "__main__":
    demo()
