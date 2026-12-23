# Kaggle · LLM Science Exam

**Bronze · 266th of 2,664 · 0.894498 final MAP@3 · 2023**

I entered solo. Each question had five possible answers. I could return three, in order. A correct answer in first place earned one point, in second place half a point and in third place a third of a point. The [final leaderboard](https://www.kaggle.com/competitions/kaggle-llm-science-exam/leaderboard) used the average across questions.

[Retrieval and inference](exam.py) · [Tests](test_exam.py) · [Evaluation rules](https://www.kaggle.com/competitions/kaggle-llm-science-exam/overview/evaluation)

## One question, three searches

A question about the hardness of a mineral might never mention “Mohs” in the question itself. One of the answers might. I included every option in the search query and repeated the question three times so the options had less influence than the question.

I built on [Mohammadreza Banaei’s open-book notebook](https://www.kaggle.com/code/mbanaei/86-2-with-only-270k-articles). The starting point searched two collections and scored them with one Longformer reader. I added a third collection and used two DeBERTa multiple-choice checkpoints across all three.

| Wikipedia collection | Fields searched | Passages passed to each reader |
| --- | --- | ---: |
| [STEM subset](https://www.kaggle.com/datasets/mbanaei/stem-wiki-cohere-no-emb) | Title and body | 4 |
| [Parsed STEM articles](https://www.kaggle.com/datasets/mbanaei/all-paraphs-parsed-expanded) | Title, section and body | 3 |
| [Science subset](https://www.kaggle.com/datasets/nbroad/wiki-20220301-en-sci) | Title, URL and body | 3 |

The search used TF-IDF over sequences of one to three words. For each question batch, I restricted the vocabulary to terms in the queries and estimated document frequencies on up to 500,000 records per collection. A word missing from every query cannot contribute to a match. Restricting the vocabulary also changes the vector lengths used for normalization.

I scored documents in blocks and kept ten matches per question per block. A document outside a block’s top ten already has ten competitors ahead of it. It cannot improve the global top ten. That let me merge a small set of candidates without keeping the full question-by-document score matrix.

## Six votes on the same five answers

I built one context per collection from the retrieved bodies, capped each at 5,120 **characters**, then scored A through E with each checkpoint. One reader used [the public context model from mgoksu](https://www.kaggle.com/datasets/mgoksu/llm-science-run-context-2). The other checkpoint is private.

I applied softmax to each of the six sets of logits and averaged the resulting probabilities. This bounds each reader’s influence. A very large raw score from one reader can otherwise overwhelm several readers that agree on a different choice.

My submitted notebook **version 19** scored **0.898252** on the public split and **0.894498** on the final split. A later experiment scored 0.895963 public and 0.896113 private. Only the earlier result counted toward my medal. That gap is why I keep the version number with each evaluation.

## Run the reconstruction

From this directory, use Python 3.10 or later. The example searches a tiny collection of invented passages and combines fixed example logits. It needs no downloads beyond the Python dependencies.

```bash
python3 -m pip install -r requirements.txt
python3 exam.py
python3 -m unittest discover -v
```

The example ranks **C A B**. The tests cover the merge across block boundaries, probability averaging, invalid scores and partial credit.

### Score local questions

The full inference path takes a CSV with columns `id,prompt,A,B,C,D,E`, plus an optional `answer` column. Supply three JSON Lines files named `stem.jsonl`, `sections.jsonl` and `science.jsonl`. Each line contains a document with a required `text` field and optional `title`, `section` and `url` fields. Provide two local DeBERTa multiple-choice checkpoints, each with its tokenizer.

```bash
python3 -m pip install torch transformers sentencepiece
python3 exam.py --questions questions.csv --corpus wiki \
  --readers reader-one reader-two --out predictions.csv
```

This implementation loads one collection into memory at a time. The original built a vocabulary for each batch of 600 or 800 questions. This version builds one vocabulary for the whole CSV. It uses a standard English stop list, smaller search blocks and a default token limit of 512 per question-option pair. Set `--max-tokens` to a length your models support. The token limit protects the question and answer when the retrieved text is long.

I tested the file-to-CSV path with a tiny randomly initialized model. The competition corpora and weights are excluded. The example demonstrates the method and cannot reproduce the historical score by itself.
