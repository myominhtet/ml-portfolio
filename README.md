# Myo Min Htet

**Machine learning engineer · Kaggle Competitions Expert**

I build systems that turn scanned documents into editable drafts. My competition work spans human preferences, geological prediction and open-book question answering.

[Portfolio](https://myominhtet.github.io/) · [Kaggle results](https://www.kaggle.com/myominhtet/competitions) · [GitHub](https://github.com/myominhtet)

## Work experience

**AI Engineer · Singapore law firm · Remote · April 2026 to present**

I build software that turns scanned reports and receipts into editable Word drafts. I use Amazon Textract and language models to extract fields, preserve page references and flag missing information for review.

[Read the OCR case study](experience/README.md) · [Download the PDF](docs/reports/experience.pdf)

## Three Kaggle solutions

| Medal | Competition and report | Final place | Final score | Source |
| --- | --- | ---: | ---: | --- |
| 🥇 Gold | [WSDM Cup · Multilingual Chatbot Arena](projects/wsdm/README.md) | 5 / 950 | 0.712627 accuracy | [Judge](projects/wsdm/judge.py) · [Training](projects/wsdm/qwen.py) |
| 🥈 Silver | [ROGII · Wellbore Geology Prediction](projects/rogii/README.md) | 85 / 6,125 | 7.545 RMSE | [Training and inference](projects/rogii/wellbore.py) |
| 🥉 Bronze | [Kaggle · LLM Science Exam](projects/science-exam/README.md) | 266 / 2,664 | 0.894498 MAP@3 | [Retrieval and inference](projects/science-exam/exam.py) |

- **WSDM Cup** · Our team trained a multilingual judge to pick one of two replies. Reversing the replies gave us a simple way to expose position bias.
- **ROGII** · I led a five-person team. We used the known section of each well to estimate how far our forecast might drift before blending it with a geological estimate.
- **LLM Science Exam** · I competed solo. I combined three Wikipedia searches with two multiple-choice readers, then ranked the options by their average probability.

The scores come from Kaggle’s final leaderboards. The runnable examples are compact reconstructions. The reports explain what changed and credit the original work. No competition data or trained weights are bundled.

Download the PDF reports for [WSDM Cup](docs/reports/wsdm.pdf), [ROGII](docs/reports/rogii.pdf) and [LLM Science Exam](docs/reports/science-exam.pdf).

## Run locally

Use Python 3.10 or 3.11 in a virtual environment. From the repository root, run the three examples and their checks on CPU.

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r projects/rogii/requirements.txt -r projects/science-exam/requirements.txt
python3 projects/wsdm/judge.py
python3 projects/rogii/wellbore.py
python3 projects/science-exam/exam.py
python3 -m unittest discover -s projects/wsdm -v
python3 -m unittest discover -s projects/rogii -v
python3 -m unittest discover -s projects/science-exam -v
```

Each report includes instructions for using local data or model checkpoints. To browse the rendered portfolio offline, open [docs/index.html](docs/index.html) in a browser. After editing a report, install `mistune==3.0.2` and run `python3 build_site.py` to refresh the HTML. For updated PDFs, install Playwright, run `python3 -m playwright install chromium` and then `python3 export_reports.py`. The [DM Sans license](docs/assets/OFL.txt) applies to the bundled font.
