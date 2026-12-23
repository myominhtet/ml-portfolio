"""Rank A–E by averaging two multiple-choice readers over three Wikipedia indexes."""

import argparse
import csv
import json
from pathlib import Path
import unicodedata

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer


CHOICES = "ABCDE"
SOURCES = (("stem", 4), ("sections", 3), ("science", 3))
TOKEN = r"""(?u)\b[\w/.-]+\b|[!/?'"]"""


def query(row):
    """Make terms in the question count more than terms in a single answer."""
    return "\n".join([row["prompt"]] * 3 + [row[c] for c in CHOICES])


def passages(path, source):
    """The search index includes metadata. The reader sees only the body."""
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            if not line.strip():
                continue
            doc = json.loads(line)
            text = doc["text"]
            field = {"sections": "section", "science": "url"}.get(source)
            if source == "stem":
                text = unicodedata.normalize("NFKD", text)
            content = " ".join((doc.get("title", ""), doc.get(field, ""), text))
            if source == "stem":
                content = unicodedata.normalize("NFKD", content).replace('"', "")
            else:
                content = content.replace("\n", " ").replace("'", "")
            yield content, text


def retrieve(questions, docs, keep, block=4096, batch=32):
    """Restrict the vocabulary to queries and merge per-block top tens exactly."""
    if not docs or not questions or min(keep, block, batch) < 1 or keep > 10:
        raise ValueError("need questions, documents, positive sizes and keep in 1..10")
    queries = [query(q) for q in questions]
    params = dict(ngram_range=(1, 3), token_pattern=TOKEN, stop_words="english")
    vocab = TfidfVectorizer(**params).fit(queries).get_feature_names_out()
    tf = TfidfVectorizer(**params, vocabulary=vocab, dtype=np.float32)
    tf.fit(index for index, _ in docs[:500_000])
    matrix = tf.transform(queries)
    hits = [[] for _ in queries]
    for start in range(0, len(docs), block):
        vectors = tf.transform(index for index, _ in docs[start:start + block])
        for offset in range(0, len(queries), batch):
            scores = (matrix[offset:offset + batch] @ vectors.T).toarray()
            for i, row in enumerate(scores, offset):
                # Prefer earlier document ids on a tie, even across block boundaries.
                best = np.argsort(-row, kind="stable")[:10]
                hits[i].extend((float(row[k]), start + int(k)) for k in best)
                hits[i] = sorted(hits[i], key=lambda hit: -hit[0])[:10]
    # The archived notebook orders the retained passages from weaker to stronger.
    return ["\n".join(docs[k][1] for _, k in reversed(top[:keep]))[:5120] for top in hits]


def rank(logits):
    """Combine probabilities, giving each reader and each source equal weight."""
    x = np.asarray(logits, dtype=np.float64)
    if x.shape != (6, 5) or not np.isfinite(x).all():
        raise ValueError("expected six complete finite logit vectors for A–E")
    exp = np.exp(x - x.max(axis=1, keepdims=True))
    probabilities = (exp / exp.sum(axis=1, keepdims=True)).mean(axis=0)
    order = np.argsort(-probabilities, kind="stable")[:3]
    return " ".join(CHOICES[k] for k in order), probabilities


def reciprocal_rank(answer, predicted):
    """One correct answer per row makes AP@3 equal to truncated reciprocal rank."""
    for position, letter in enumerate(predicted.split()[:3], 1):
        if answer == letter:
            return 1.0 / position
    return 0.0


def load_reader(path, max_tokens):
    import torch
    from transformers import AutoModelForMultipleChoice, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)
    model = AutoModelForMultipleChoice.from_pretrained(path, local_files_only=True)
    model.to("cuda" if torch.cuda.is_available() else "cpu").eval()

    @torch.inference_mode()
    def read(q, context):
        # Bound context separately to avoid silently truncating the question or an option.
        def encode(t):
            return tokenizer.encode(t, add_special_tokens=False)

        cls, sep = tokenizer.cls_token_id, tokenizer.sep_token_id
        if cls is None or sep is None or tokenizer.pad_token_id is None:
            raise ValueError("use a DeBERTa tokenizer with CLS, SEP and PAD")
        stem = [cls] + encode(q["prompt"])
        options = [encode(q[c]) for c in CHOICES]
        budget = max_tokens - len(stem) - max(map(len, options))
        budget -= 3  # [CLS] context [CLS] question [SEP] option [SEP]
        if budget < 1:
            raise ValueError("question and answers exceed the model token budget")
        prefix = encode(context)[:budget] + stem
        pairs = [[cls] + prefix + [sep] + opt + [sep] for opt in options]
        inputs = tokenizer.pad({"input_ids": pairs}, return_tensors="pt", padding=True)
        inputs = {k: v[None, :].to(model.device) for k, v in inputs.items()
                  if k in {"input_ids", "attention_mask"}}
        return model(**inputs).logits[0].float().cpu().tolist()
    return read


def predict(rows, corpus_dir, readers):
    if len(readers) != 2:
        raise ValueError("two readers required")
    evidence = []
    for source, count in SOURCES:
        docs = list(passages(corpus_dir / f"{source}.jsonl", source))
        evidence.append(retrieve(rows, docs, count))
        del docs
    for q, contexts in zip(rows, zip(*evidence)):
        logits = [reader(q, text) for reader in readers for text in contexts]
        yield q["id"], rank(logits)[0]


def demo():
    q = dict(prompt="Which mineral defines ten on the Mohs scale?",
             A="Quartz", B="Gypsum", C="Diamond", D="Talc", E="Calcite")
    docs = [
        ("Quartz crystals", "Quartz is a crystalline solid."),
        ("Mohs scale mineral diamond", "Diamond defines ten on the Mohs scale."),
        ("Talc powder", "Talc is a soft mineral."),
    ]
    print("Retrieved passage")
    print(retrieve([q], docs, keep=1, block=2)[0])
    # Fixed logits make the aggregation easy to inspect without any model download.
    sample = [[4, 1, 3, 0, 0], [1, 1, 5, 0, 0], [1, 2, 4, 0, 0],
              [3, 0, 2, 0, 0], [1, 1, 4, 0, 1], [1, 2, 3, 0, 0]]
    prediction, probabilities = rank(sample)
    print("Illustrative probabilities", dict(zip(CHOICES, probabilities.round(3).tolist())))
    print("Top three", prediction)
    print("AP@3", reciprocal_rank("C", prediction))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--questions", type=Path)
    parser.add_argument("--corpus", type=Path)
    parser.add_argument("--readers", nargs=2, type=Path)
    parser.add_argument("--max-tokens", type=int, default=512)
    parser.add_argument("--out", type=Path, default=Path("submission.csv"))
    args = parser.parse_args()
    if not any((args.questions, args.corpus, args.readers)):
        return demo()
    if not all((args.questions, args.corpus, args.readers)):
        parser.error("supply --questions, --corpus and --readers together")
    with args.questions.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if not rows or len({row["id"] for row in rows}) != len(rows):
        parser.error("expected a nonempty file with unique ids")
    readers = [load_reader(path, args.max_tokens) for path in args.readers]
    predictions = list(predict(rows, args.corpus, readers))
    with args.out.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["id", "prediction"])
        writer.writerows(predictions)
    if all(row.get("answer") in set(CHOICES) for row in rows):
        scores = [reciprocal_rank(q["answer"], p) for q, (_, p) in zip(rows, predictions)]
        print(f"MAP@3 {np.mean(scores):.6f}")


if __name__ == "__main__":
    main()
