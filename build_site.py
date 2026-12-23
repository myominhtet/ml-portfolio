"""Generate the GitHub Pages HTML from the four Markdown reports."""
from html import escape
from pathlib import Path
import re

import mistune

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "docs"
REPO = "https://github.com/myominhtet/ml-portfolio"
PUBLIC = "https://myominhtet.github.io/"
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


def page(title, summary, contents, *, slug="", competition=False):
    home = not slug
    canonical = PUBLIC if home else f"{PUBLIC}{slug}.html"
    body_class = "home" if home else "report"
    if competition:
        body_class += " competition"
    code_controls = """<link rel="stylesheet" href="assets/copy.css">
<script src="assets/copy.js" defer></script>""" if competition else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} · Myo Min Htet</title>
<meta name="description" content="{escape(summary)}">
<link rel="canonical" href="{canonical}">
<meta property="og:url" content="{canonical}">
<meta property="og:title" content="Myo Min Htet · {escape(title)}">
<meta property="og:description" content="{escape(summary)}">
<meta property="og:type" content="{'website' if home else 'article'}">
<meta name="theme-color" content="#000000">
<link rel="icon" href="data:,">
<link rel="preload" href="assets/dm-sans.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="assets/style.css?v=4">
<script src="assets/examples.js?v=2" defer></script>
{code_controls}
</head>
<body class="{body_class}">
<main id="main">{contents}</main>
</body></html>
"""


def award(r):
    return f'<span class="award">{r["medal"]}</span><span>{r["event"]} · {r["year"]}</span>'


def demo_button(slug, title):
    return (f'<button type="button" class="demo-button" data-demo="{slug}" '
            f'aria-label="Try demo for {title}" aria-haspopup="dialog" hidden>Try demo</button>')


def project(r):
    slug = r["slug"]
    return f"""<article class="project">
<div class="tagline">{award(r)}</div>
<h3><a href="{slug}.html">{r['title']}</a></h3>
<p>{r['summary']}</p>
<dl>
<div><dt>Place</dt><dd>{r['rank']} <small>/ {r['teams']}</small></dd></div>
<div><dt>{r['metric']}</dt><dd>{r['score']}</dd></div>
</dl>
<div class="links">
{demo_button(slug, r["title"])}
<a href="{slug}.html" aria-label="Read the {r['title']} report"><span class="read-prefix">Read </span>report {ARROW}</a>
<a href="{REPO}/tree/main/projects/{slug}" aria-label="{r['title']} source code">Code {EXT}</a>
</div>
</article>"""


def home():
    intro = ("I’m an AI engineer at a Singapore law firm. I build software that reads "
             "scanned documents and helps staff check the details before drafting a report.")
    body = f"""<div class="bio">
<div><p class="eyebrow">Machine learning engineer</p>
<h1>Myo Min Htet</h1></div>
<p class="intro">{intro}</p>
</div>
<section id="experience" aria-labelledby="work-heading">
<h2 id="work-heading">Work experience</h2>
<div class="work">
<div class="role">
<h3>AI Engineer</h3>
<p>Singapore law firm · Remote</p>
<p class="date"><time datetime="2026-04">April 2026</time> – Present</p>
</div>
<div class="job">
<p>I use Amazon Textract and language models to extract details from scanned reports and receipts. I built checks that flag missing amounts and conflicting names before staff review the Word draft.</p>
<div class="links">
{demo_button("experience", "receipt review")}
<a href="experience.html"><span class="long-label">Read the </span>OCR case study {ARROW}</a>
<a href="reports/experience.pdf" aria-label="Download the OCR case study PDF" download="Myo-Min-Htet-experience.pdf"><span><span class="long-label">Download </span>PDF</span> <span aria-hidden="true">↓</span></a>
</div>
</div>
</div>
</section>
<section id="solutions" aria-labelledby="kaggle-heading">
<div class="section-title"><h2 id="kaggle-heading">Kaggle solutions</h2>
<a href="{KAGGLE}">Competition history {EXT}</a></div>
<div class="projects">{''.join(project(r) for r in REPORTS if "medal" in r)}</div>
</section>
<dialog id="demo-dialog" aria-labelledby="demo-title">
<form method="dialog"><button class="close" aria-label="Close demo" autofocus>×</button></form>
<div data-example></div>
<a class="full-report">Read full report {ARROW}</a>
</dialog>
"""
    return page("Machine learning engineer", intro, body)


def report(i, r):
    slug = r["slug"]
    is_project = "medal" in r
    path = "projects/" + slug if is_project else "experience"
    text = (ROOT / path / "README.md").read_text(encoding="utf-8")
    heading, subhead, rest = text.split("\n\n", 2)
    anchors = []

    def section(match):
        name = match[1]
        anchor = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
        if not is_project:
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
    content = content.replace(anchor, f'<div data-example="{slug}" id="demo" tabindex="-1" hidden></div>\n' + anchor)
    if is_project:
        sidebar = ""
        source = f'<a class="repo" href="{REPO}/tree/main/{path}">{CODE} Source code {EXT}</a>'
        meta = award(r)
        stats = f'<b>{r["rank"]} of {r["teams"]}</b> teams <span>·</span> <b>{r["score"]}</b> final {r["metric"] if i else "accuracy"}'
    else:
        sidebar = f'<aside><nav aria-label="In this report"><h2>On this page</h2>{"".join(anchors)}</nav></aside>'
        source = ""
        meta = '<span>Experience · Document engineering</span>'
        stats = escape(subhead.strip("*"))
    nxt = REPORTS[(i + 1) % len(REPORTS)]
    body = f"""<div class="wrap">
<div class="report-title">
<a class="back" href="index.html#{'solutions' if is_project else 'experience'}">← Portfolio</a>
<div class="tagline">{meta}</div><h1>{r['title']}</h1>
<div class="report-meta"><div class="stats">{stats}</div>
<div class="report-tools">
<a href="#demo" class="demo-button" hidden>Try demo</a>
{source}
<a class="download" aria-label="Download PDF" href="reports/{slug}.pdf" download="Myo-Min-Htet-{slug}.pdf"><span><span class="long-label">Download </span>PDF</span> <span aria-hidden="true">↓</span></a>
</div></div></div>
<div class="columns">
{sidebar}
<article class="text">{content}
<a class="next" href="{nxt['slug']}.html"><span><small>Up next</small>{nxt['title']}</span>{ARROW}</a>
</article></div></div>"""
    return page(r["title"], r["summary"], body, slug=slug, competition=is_project)


if __name__ == "__main__":
    (SITE / "index.html").write_text(home(), encoding="utf-8")
    for idx, record in enumerate(REPORTS):
        (SITE / f'{record["slug"]}.html').write_text(report(idx, record), encoding="utf-8")
