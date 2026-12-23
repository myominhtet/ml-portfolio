"""Export the four HTML reports using Playwright and its Chromium browser."""

from playwright.sync_api import sync_playwright

from build_site import SITE

BREAKS = {
    "wsdm": "run-the-code",
    "rogii": "the-public-score-picked-the-wrong-direction",
    "science-exam": "six-votes-on-the-same-five-answers",
    "experience": None,
}
PRINT = """
  @page {size:A4}
  .report-title {padding:0 0 16px}
  .report-title h1 {font-size:30pt;line-height:1.04;margin:12px 0}
  .stats {font-size:11pt}
  .columns {padding-top:16px}
  .text {font-size:10.65pt;line-height:1.5}
  .text>p:first-child {font-size:11.5pt;line-height:1.5}
  .text h2 {margin-top:20px;margin-bottom:9px;font-size:17pt}
  .text h3 {margin-top:14px;font-size:14pt}
  .text p,.text ol,.text pre,.table-wrap,.text li {margin-bottom:10px}
  .text pre {padding:10px;font-size:9.1pt;white-space:pre-wrap;overflow:visible}
  .text pre code {font-size:8.3pt;line-height:1.3}
  table {font-size:9.75pt;line-height:1.32}
  th,td {padding:8px 11px}
  .text a {text-decoration-color:#1643c9}
  .table-wrap {border-radius:8px}
"""
COMPACT = """
  .text {font-size:10pt;line-height:1.39}
  .text>p:first-child {font-size:10.7pt;line-height:1.4}
  .text h2 {margin-top:14px;font-size:15pt;margin-bottom:8px}
  .text p,.text ol,.text li {margin-bottom:8px}
  .report-title h1 {font-size:26pt}
  th,td {padding:6px 9px}
"""


def export(page, slug, split):
    page.goto((SITE / f"{slug}.html").as_uri())
    page.evaluate("""() => {
      const omit = "header, footer, aside, .next, .back, .skip, .download, [data-example]";
      document.querySelectorAll(omit).forEach(el => el.remove());
      document.querySelectorAll("a").forEach(link => {
        if (link.protocol === "file:") throw new Error("Local link in PDF");
      });
    }""")
    style = PRINT + (COMPACT if slug in {"experience", "wsdm"} else "")
    if split:
        if page.locator("#" + split).count() != 1:
            raise ValueError(f"Missing section {split}")
        style += f"#{split} {{break-before:page;margin-top:0}}"
    page.add_style_tag(content=style)
    page.evaluate("document.fonts.ready")
    layout = "margin:0 17mm;width:100%;display:flex;justify-content:space-between"
    page.pdf(
        path=SITE / "reports" / f"{slug}.pdf",
        format="A4", print_background=True, display_header_footer=True, tagged=True,
        margin=dict(left="17mm", right="17mm", top="20mm", bottom="18mm"),
        header_template=f'<div style="font:600 10px sans-serif;color:#204ce2;{layout}">'
                        '<span>MYO MIN HTET</span><span>MACHINE LEARNING ENGINEER</span></div>',
        footer_template=f'<div style="font:10px sans-serif;color:#445474;{layout}">'
                        f'<span>myominhtet.github.io/ml-portfolio/{slug}.html</span>'
                        '<span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>',
    )


if __name__ == "__main__":
    (SITE / "reports").mkdir(exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.emulate_media(media="print")
        for slug, split in BREAKS.items():
            export(page, slug, split)
        browser.close()
