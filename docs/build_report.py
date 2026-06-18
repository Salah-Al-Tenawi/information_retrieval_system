"""
Converts report_arabic.md → report_arabic.html
Open the HTML in Word → Save As → .docx
"""
import re
from pathlib import Path

SRC  = Path(__file__).parent / "report_arabic.md"
DEST = Path(__file__).parent / "report_arabic.html"

md = SRC.read_text(encoding="utf-8")

# ── Markdown → HTML conversion ────────────────────────────────────────────────

def convert(text):
    lines = text.split("\n")
    html  = []
    in_table = False
    in_code  = False
    in_list  = False

    for line in lines:
        # code block
        if line.startswith("```"):
            if not in_code:
                html.append('<pre><code>')
                in_code = True
            else:
                html.append('</code></pre>')
                in_code = False
            continue
        if in_code:
            html.append(line.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;"))
            continue

        # headings
        if line.startswith("# "):
            html.append(f'<h1>{line[2:]}</h1>')
            continue
        if line.startswith("## "):
            html.append(f'<h2>{line[3:]}</h2>')
            continue
        if line.startswith("### "):
            html.append(f'<h3>{line[4:]}</h3>')
            continue
        if line.startswith("#### "):
            html.append(f'<h4>{line[5:]}</h4>')
            continue

        # horizontal rule
        if line.strip() in ("---", "***", "___"):
            html.append("<hr>")
            continue

        # blockquote
        if line.startswith("> "):
            html.append(f'<blockquote>{_inline(line[2:])}</blockquote>')
            continue

        # table row
        if "|" in line:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if all(re.match(r"^[-:]+$", c) for c in cells if c):
                if not in_table:
                    html.append("<table><thead>")
                    # move last <tr> into thead
                    prev = html[-2] if len(html) >= 2 else ""
                    html.append("</thead><tbody>")
                in_table = True
                continue
            if in_table:
                row = "".join(f"<td>{_inline(c)}</td>" for c in cells)
                html.append(f"<tr>{row}</tr>")
            else:
                # first row = header
                row = "".join(f"<th>{_inline(c)}</th>" for c in cells)
                html.append(f"<tr>{row}</tr>")
            continue
        else:
            if in_table:
                html.append("</tbody></table>")
                in_table = False

        # list item
        if line.startswith("- ") or line.startswith("* "):
            if not in_list:
                html.append("<ul>")
                in_list = True
            html.append(f"<li>{_inline(line[2:])}</li>")
            continue
        if re.match(r"^\d+\. ", line):
            if not in_list:
                html.append("<ol>")
                in_list = "ol"
            html.append(f"<li>{_inline(re.sub(r'^\d+\. ','',line))}</li>")
            continue
        if in_list:
            html.append("</ul>" if in_list is True else "</ol>")
            in_list = False

        # blank line
        if not line.strip():
            html.append("<br>")
            continue

        html.append(f"<p>{_inline(line)}</p>")

    if in_table:
        html.append("</tbody></table>")
    if in_list:
        html.append("</ul>" if in_list is True else "</ol>")

    return "\n".join(html)


def _inline(text):
    # bold
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    # italic
    text = re.sub(r"\*(.+?)\*", r"<em>\1</em>", text)
    # inline code
    text = re.sub(r"`(.+?)`", r"<code>\1</code>", text)
    # links
    text = re.sub(r"\[(.+?)\]\((.+?)\)", r'<a href="\2">\1</a>', text)
    return text


body = convert(md)

# ── HTML template ─────────────────────────────────────────────────────────────

html_doc = f"""<!DOCTYPE html>
<html dir="rtl" lang="ar">
<head>
<meta charset="UTF-8"/>
<title>تقرير نظام استرجاع المعلومات 2026</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700&display=swap');

  * {{ box-sizing: border-box; margin: 0; padding: 0; }}

  body {{
    font-family: 'Cairo', 'Segoe UI', Tahoma, Arial, sans-serif;
    font-size: 14pt;
    line-height: 1.9;
    color: #1a1a2e;
    background: #fff;
    direction: rtl;
    padding: 40px 60px;
    max-width: 900px;
    margin: 0 auto;
  }}

  h1 {{
    font-size: 22pt;
    font-weight: 700;
    color: #1e3a8a;
    border-bottom: 3px solid #1e3a8a;
    padding-bottom: 10px;
    margin: 30px 0 16px;
  }}
  h2 {{
    font-size: 17pt;
    font-weight: 700;
    color: #1d4ed8;
    border-right: 5px solid #1d4ed8;
    padding-right: 12px;
    margin: 28px 0 12px;
  }}
  h3 {{
    font-size: 14pt;
    font-weight: 700;
    color: #1e40af;
    margin: 20px 0 8px;
  }}
  h4 {{
    font-size: 13pt;
    font-weight: 600;
    color: #374151;
    margin: 16px 0 6px;
  }}

  p {{ margin: 8px 0; text-align: justify; }}

  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 16px 0;
    font-size: 12pt;
    page-break-inside: avoid;
  }}
  th {{
    background: #1e3a8a;
    color: white;
    padding: 10px 14px;
    text-align: right;
    font-weight: 600;
  }}
  td {{
    padding: 9px 14px;
    border: 1px solid #d1d5db;
    text-align: right;
  }}
  tr:nth-child(even) td {{ background: #f0f4ff; }}
  tr:hover td {{ background: #dbeafe; }}

  pre {{
    background: #1e293b;
    color: #e2e8f0;
    padding: 16px 20px;
    border-radius: 8px;
    font-family: 'Courier New', monospace;
    font-size: 11pt;
    direction: ltr;
    text-align: left;
    overflow-x: auto;
    margin: 14px 0;
    page-break-inside: avoid;
  }}
  code {{
    background: #eff6ff;
    color: #1d4ed8;
    padding: 2px 6px;
    border-radius: 4px;
    font-family: 'Courier New', monospace;
    font-size: 12pt;
  }}
  pre code {{
    background: none;
    color: inherit;
    padding: 0;
  }}

  ul, ol {{
    padding-right: 24px;
    margin: 8px 0;
  }}
  li {{ margin: 4px 0; }}

  blockquote {{
    background: #fff7ed;
    border-right: 4px solid #f59e0b;
    padding: 10px 16px;
    margin: 12px 0;
    border-radius: 0 8px 8px 0;
    color: #92400e;
  }}

  hr {{
    border: none;
    border-top: 2px solid #e5e7eb;
    margin: 28px 0;
  }}

  strong {{ color: #1e3a8a; }}

  .page-cover {{
    text-align: center;
    padding: 60px 0 40px;
    border-bottom: 3px double #1e3a8a;
    margin-bottom: 40px;
  }}
  .page-cover h1 {{
    font-size: 26pt;
    border: none;
  }}
  .page-cover .subtitle {{
    font-size: 16pt;
    color: #374151;
    margin: 10px 0;
  }}
  .page-cover .meta {{
    font-size: 12pt;
    color: #6b7280;
    margin-top: 20px;
    line-height: 2;
  }}

  @media print {{
    body {{ padding: 20px 30px; font-size: 12pt; }}
    h1 {{ font-size: 18pt; }}
    h2 {{ font-size: 14pt; }}
    pre {{ font-size: 9pt; }}
    .no-print {{ display: none; }}
  }}
</style>
</head>
<body>

<!-- Cover page -->
<div class="page-cover">
  <h1>نظام استرجاع المعلومات</h1>
  <div class="subtitle">Information Retrieval System — 2026</div>
  <div class="subtitle">تقرير المشروع التقني</div>
  <div class="meta">
    مدرّس النظري: د. أُبي صندوق<br>
    مدرّسو العملي: م. مروة الداية · م. سليمى المحايري<br>
    تاريخ التسليم: 7 / 3 / 2026
  </div>
</div>

<!-- Report body -->
{body}

<!-- Print / Word buttons -->
<div class="no-print" style="text-align:center;margin-top:40px;display:flex;gap:12px;justify-content:center;">
  <button onclick="window.print()"
    style="padding:12px 28px;background:#1d4ed8;color:white;border:none;border-radius:8px;
           font-size:14pt;font-family:Cairo,sans-serif;cursor:pointer;font-weight:600;">
    🖨️ طباعة / حفظ PDF
  </button>
  <button onclick="saveWord()"
    style="padding:12px 28px;background:#16a34a;color:white;border:none;border-radius:8px;
           font-size:14pt;font-family:Cairo,sans-serif;cursor:pointer;font-weight:600;">
    💾 فتح في Word
  </button>
</div>

<script>
function saveWord() {{
  const html = document.documentElement.outerHTML;
  const blob = new Blob([html], {{type:'application/msword'}});
  const a    = document.createElement('a');
  a.href     = URL.createObjectURL(blob);
  a.download = 'report_arabic.doc';
  a.click();
}}
</script>

</body>
</html>
"""

DEST.write_text(html_doc, encoding="utf-8")
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
print(f"Report generated: {DEST}")
print(f"Size: {DEST.stat().st_size // 1024} KB")
print("Open in browser -> click Word or PDF button")
