# WSDM Cup · Multilingual Chatbot Arena

**Gold · 5th of 950 · 0.712627 final accuracy · 2025**

A reader asks two chatbots the same question. Which reply will they pick? I competed with **Just doing**, a five-person team. We trained Qwen2.5-14B-Instruct to predict the reader’s vote across languages. Our [final standing](https://www.kaggle.com/competitions/wsdm-cup-multilingual-chatbot-arena/leaderboard) came from Kaggle’s rerun on fresh conversations.

[Submitted notebook on Kaggle](https://www.kaggle.com/code/linchenyu/5th-place-solution?scriptVersionId=220559977) · [Pair preparation](judge.py) · [LoRA training and inference](qwen.py) · [Tests](test_judge.py)

## What changed the score

The first diagnostic I’d run on a preference model is to reverse the two replies. If the judge keeps choosing the first slot, its apparent confidence tells us very little about the answers. In training, we showed the model both orders and moved the label with the preferred answer.

| Experiment | Public accuracy |
| --- | ---: |
| Qwen without fine-tuning | 0.6254 |
| WSDM training, keeping the start and end of long text | 0.6938 |
| Same data, both reply orders | 0.6967 |
| Expanded training data, both orders | 0.7038 |
| Additional comparisons and soft targets | 0.706812 |

These are historical results from [our team’s experiment log](https://www.kaggle.com/competitions/wsdm-cup-multilingual-chatbot-arena/discussion/567856). Swapping replies added 0.29 percentage points in the WSDM-only comparison. The last row changes both the examples and the labels, so it cannot isolate the effect of smoothing. The final **0.712627** came from a different evaluation set.

## How we trained the judge

A long answer can put its conclusion in the last sentence. We reserved space for the instructions, then gave the question roughly 20% of the remaining budget and each reply 40%. When a field ran over, we cut the middle, retaining about three tokens from the beginning for every token kept at the end.

We fine-tuned with LoRA at rank 64 and alpha 128. For a given prompt, only the scores of the next tokens `A` and `B` entered the loss. This made a human vote and a probability distribution usable in the same objective.

1. We trained on hard labels from WSDM, LMSYS and additional comparisons. We then used that judge to score more examples.
2. We trained a second judge with softened labels and the first judge’s probabilities. For example, a vote for A could give A a target of 0.95. Swapping the two answers changes that target to 0.05.

The [submitted notebook](https://www.kaggle.com/code/linchenyu/5th-place-solution?scriptVersionId=220559977) used vLLM across two GPUs with CPU offload. It budgeted 8,192 tokens for preprocessing and requested one output token. It compared the log probabilities of A and B among the top 20 tokens. If only one appeared it won, and if neither appeared the fallback was A. [Albert Wang’s discussion](https://www.kaggle.com/competitions/wsdm-cup-multilingual-chatbot-arena/discussion/567724) also describes a numerical tie-breaker we explored. The linked submission omits that heuristic.

## Run the code

I wrote this compact reconstruction so the decisions above are easy to inspect. The original inference notebook is linked above. This version uses a shorter prompt, a single device, Transformers and direct access to both logits. It excludes the competition data and trained weights.

From this directory, run the synthetic example and checks with Python 3.10 or later. They use only the standard library.

```bash
python3 judge.py
python3 -m unittest discover -v
```

The example keeps the final calculation in a long Spanish reply and shows how reversing the order changes the target. Its sample logits are illustrative.

### Train an adapter on your own comparisons

The optional model path was smoke-tested on CPU with a tiny randomly initialized Qwen2 model. Training the full 14B model requires substantial accelerator memory. The historical leaderboard result has not been reproduced with this code.

Use one JSON object per line. Each record needs `id`, `prompt`, `response_a` and `response_b`. For human votes add `winner` with `model_a` or `model_b`. The labeling command adds `p_a` to unlabeled rows. Split by original prompt before training so reversed pairs stay together. Keep the final test rows separate from the examples used for pseudo-labeling.

```bash
python3 -m pip install torch==2.6.0 transformers==4.57.0 peft==0.17.1 accelerate==1.10.1
base=Qwen/Qwen2.5-14B-Instruct
python3 qwen.py train votes.jsonl stage1 --model "$base"
python3 qwen.py label extra.jsonl soft.jsonl --model "$base" --adapter stage1
cat votes.jsonl soft.jsonl > mixed.jsonl
python3 qwen.py train mixed.jsonl stage2 --model "$base" --smooth 0.05
python3 qwen.py predict test.jsonl submission.csv --model "$base" --adapter stage2 --limit 8192
```

Each training run initializes a fresh adapter. The loop accumulates eight comparisons in both orders per update, with a smaller final batch if needed. The output CSV contains `id` and `winner`.
