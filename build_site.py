"""Generate the GitHub Pages HTML from the four Markdown reports."""
from html import escape
from pathlib import Path
import re

import mistune

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "docs"
GITHUB = "https://github.com/myominhtet"
REPO = GITHUB + "/ml-portfolio"
KAGGLE = "https://www.kaggle.com/myominhtet/competitions"
REPORTS = [
    dict(slug="wsdm", medal="Gold", title="Multilingual Chatbot Arena", event="WSDM Cup",
         summary="Predicting which response a person prefers with a multilingual Qwen judge.",
         year="2025", rank="5th", teams="950", score="0.712627", metric="Accuracy"),
    dict(slug="rogii", medal="Silver", title="Wellbore Geology Prediction", event="ROGII",
         summary="Tracking rock layers with gamma-ray signals, particle filters and LightGBM.",
         year="2026", rank="85th", teams="6,125", score="7.545", metric="RMSE"),
    dict(slug="science-exam", medal="Bronze", title="LLM Science Exam", event="Kaggle",
         summary="Ranking answers with two DeBERTa models and three Wikipedia collections.",
         year="2023", rank="266th", teams="2,664", score="0.894498", metric="MAP@3"),
    dict(slug="experience", title="OCR for legal document review",
         summary="How I turn scanned reports and receipts into editable drafts and keep uncertain amounts visible to reviewers."),
]
ARROW = '<span class="arr" aria-hidden="true">→</span>'
EXT = '<span class="ext" aria-hidden="true">↗</span>'
CODE = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.7" aria-hidden="true"><path d="m7 7-5 5 5 5m10-10 5 5-5 5M14 4l-4 16"/></svg>'
MD = mistune.create_markdown(plugins=["table"])


def page(title, summary, contents, *, home=False):
    base = "" if home else "index.html"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} · Myo Min Htet</title>
<meta name="description" content="{escape(summary)}">
<meta name="theme-color" content="#fcfbf8">
<link rel="icon" href="assets/mark.svg" type="image/svg+xml">
<link rel="preload" href="assets/dm-sans.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="assets/style.css">
{"" if home else '<script src="assets/examples.js" defer></script>'}
</head>
<body class="{'home' if home else 'report'}">
<a class="skip" href="#main">Skip to content</a>
<header><nav class="wrap" aria-label="Main">
<a class="brand" href="index.html" aria-label="Myo Min Htet home"><img width="35" height="35" src="assets/mark.svg" alt="">MMH</a>
<a href="{base}#solutions">Solutions</a>
<a href="{base}#experience">Experience</a>
<a class="git" href="{GITHUB}">GitHub {EXT}</a>
</nav></header>
<main id="main">{contents}</main>
<footer class="wrap"><b>Myo Min Htet</b><a href="{KAGGLE}">Kaggle {EXT}</a><a href="{GITHUB}">GitHub {EXT}</a><a href="{REPO}">Repository {EXT}</a></footer>
</body></html>
"""


def medal(r):
    return f'<span class="medal {r["medal"].lower()}"><i></i>{r["medal"]}</span>'


def project(r):
    return f"""<article class="project">
<div class="tagline">{medal(r)}<span>{r['event']} · {r['year']}</span></div>
<h3><a href="{r['slug']}.html">{r['title']}</a></h3>
<p>{r['summary']}</p>
<dl>
<div><dt>Place</dt><dd>{r['rank']} <small>/ {r['teams']}</small></dd></div>
<div><dt>{r['metric']}</dt><dd>{r['score']}</dd></div>
</dl>
<div class="actions"><a href="{r['slug']}.html" aria-label="Read the {r['event']} report">Read report {ARROW}</a>
<a class="source" href="{REPO}/tree/main/projects/{r['slug']}" aria-label="{r['title']} source code">{CODE} Code</a></div>
</article>"""


def home():
    intro = ("I build OCR systems for a Singapore law firm. My Kaggle work spans "
             "multilingual chatbots, wellbore geology and open-book question answering.")
    body = f"""<div class="hero"><div class="wrap">
<div class="bio">
<div class="eyebrow"><span class="spark"></span>Machine learning engineer</div>
<h1>Myo Min Htet<span>.</span></h1>
<p>{intro}</p>
<div class="buttons"><a class="button" href="#solutions">Explore solutions <span aria-hidden="true">↓</span></a>
<a href="{KAGGLE}">Kaggle profile {EXT}</a></div>
</div>
<img class="hero-art" src="assets/medals.svg" width="580" height="408" alt="Gold, silver and bronze Kaggle competition medals">
</div></div>
<section class="wrap solutions" id="solutions">
<div class="section-title"><h2>Kaggle solutions</h2><a href="{KAGGLE}">Competition history {EXT}</a></div>
<div class="cards">{''.join(project(r) for r in REPORTS[:-1])}</div>
</section>
<section class="wrap work" id="experience">
<div><div class="eyebrow">Current role · AI engineer</div>
<h2>OCR for legal document review</h2>
<p>I turn scanned reports and receipts into editable Word drafts. One problem I work on is how to keep an unreadable amount visible until a reviewer can check it.</p>
<a href="experience.html">Read the case study {ARROW}</a></div>
<div class="invoice"><div class="paper">
<div class="paper-head"><b>Receipt review</b><span>Example</span></div>
<div>Receipt 01 <strong>120.00</strong></div>
<div>Receipt 02 <strong class="uncertain">Check amount</strong></div>
<div class="subtotal">Known subtotal <strong>120.00</strong></div>
</div></div></section>"""
    return page("Machine learning engineer", intro, body, home=True)


def report(i, r):
    slug = r["slug"]
    path = "projects/" + slug if i < 3 else "experience"
    text = (ROOT / path / "README.md").read_text(encoding="utf-8")
    heading, subhead, rest = text.split("\n\n", 2)
    anchors = []

    def section(match):
        name = match[1]
        anchor = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
        anchors.append(f'<a href="#{anchor}">{name}</a>')
        return f'<h2 id="{anchor}">{name}</h2>'

    content = re.sub(r"<h2>(.*?)</h2>", section, MD(rest))
    content = re.sub(r'href="([\w.-]+\.(?:py|txt))"', rf'href="{REPO}/blob/main/{path}/\1"', content)
    content = content.replace("<table>", '<div class="table-wrap"><table>').replace("</table>", "</table></div>")
    # Place the optional interactive illustration alongside the relevant method.
    before = ("how-we-trained-the-judge", "run-the-reconstruction", "run-the-reconstruction", "from-scan-to-draft")[i]
    anchor = f'<h2 id="{before}">'
    if anchor not in content:
        raise ValueError(f"Missing illustration anchor {before}")
    content = content.replace(anchor, f'<div data-example="{slug}" hidden></div>\n' + anchor)
    source = f'<a class="repo" href="{REPO}/tree/main/{path}">{CODE} Source code {EXT}</a>' if i < 3 else ""
    if i < 3:
        meta = f'{medal(r)}<span>{r["event"]} · {r["year"]}</span>'
        stats = f'<b>{r["rank"]} of {r["teams"]}</b> teams <span>·</span> <b>{r["score"]}</b> final {r["metric"] if i else "accuracy"}'
    else:
        meta = '<span>Experience · Document engineering</span>'
        stats = escape(subhead.strip("*"))
    nxt = REPORTS[(i + 1) % len(REPORTS)]
    body = f"""<div class="wrap">
<div class="report-title">
<a class="back" href="index.html#{'solutions' if i < 3 else 'experience'}">← Portfolio</a>
<div class="tagline">{meta}</div><h1>{r['title']}</h1>
<div class="report-meta"><div class="stats">{stats}</div>
<a class="download" href="reports/{slug}.pdf" download="Myo-Min-Htet-{slug}.pdf">Download PDF <span aria-hidden="true">↓</span></a></div></div>
<div class="columns">
<aside><nav aria-label="In this report"><h2>On this page</h2>{''.join(anchors)}{source}</nav></aside>
<article class="text">{content}
<a class="next" href="{nxt['slug']}.html"><span><small>Up next</small>{nxt['title']}</span>{ARROW}</a>
</article></div></div>"""
    return page(r["title"], r["summary"], body)


if __name__ == "__main__":
    (SITE / "index.html").write_text(home(), encoding="utf-8")
    for idx, record in enumerate(REPORTS):
        (SITE / f'{record["slug"]}.html').write_text(report(idx, record), encoding="utf-8")
