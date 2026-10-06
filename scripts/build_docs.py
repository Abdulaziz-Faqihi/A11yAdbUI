"""Build documentation: converts markdown documents to standalone, accessible HTML pages."""

import html
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = REPO_ROOT / "docs"

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="{lang}" dir="{direction}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title} — A11yAdbUI</title>
  <style>
    :root {{
      --font-family: system-ui, -apple-system, "Segoe UI", Roboto, "Cairo", Tahoma, sans-serif;
      --bg-color: #fcfcfd;
      --text-color: #1a1e24;
      --card-bg: #ffffff;
      --border-color: #d0d7de;
      --primary-color: #0969da;
      --primary-hover: #0550ae;
      --code-bg: #f6f8fa;
      --code-border: #e1e4e8;
      --table-stripe: #f6f8fa;
      --blockquote-border: #0969da;
      --blockquote-bg: #f0f7ff;
    }}
    @media (prefers-color-scheme: dark) {{
      :root {{
        --bg-color: #0d1117;
        --text-color: #e6edf3;
        --card-bg: #161b22;
        --border-color: #30363d;
        --primary-color: #2f81f7;
        --primary-hover: #58a6ff;
        --code-bg: #1f242c;
        --code-border: #30363d;
        --table-stripe: #161b22;
        --blockquote-border: #388bfd;
        --blockquote-bg: #0d1d30;
      }}
    }}
    * {{
      box-sizing: border-box;
    }}
    body {{
      font-family: var(--font-family);
      line-height: 1.68;
      color: var(--text-color);
      background-color: var(--bg-color);
      margin: 0;
      padding: 0;
    }}
    main {{
      max-width: 900px;
      margin: 24px auto;
      padding: 32px;
      background: var(--card-bg);
      border: 1px solid var(--border-color);
      border-radius: 8px;
      box-shadow: 0 1px 3px rgba(0,0,0,0.06);
    }}
    h1, h2, h3, h4, h5, h6 {{
      color: var(--text-color);
      line-height: 1.3;
      margin-top: 1.4em;
      margin-bottom: 0.6em;
      font-weight: 600;
    }}
    h1 {{
      font-size: 2em;
      border-bottom: 2px solid var(--border-color);
      padding-bottom: 0.3em;
      margin-top: 0;
    }}
    h2 {{
      font-size: 1.5em;
      border-bottom: 1px solid var(--border-color);
      padding-bottom: 0.3em;
    }}
    h3 {{ font-size: 1.25em; }}
    p {{
      margin: 0.8em 0;
    }}
    a {{
      color: var(--primary-color);
      text-decoration: underline;
      text-underline-offset: 2px;
    }}
    a:hover, a:focus {{
      color: var(--primary-hover);
      outline: 2px solid var(--primary-color);
      outline-offset: 2px;
    }}
    code {{
      font-family: Consolas, "Liberation Mono", Menlo, Courier, monospace;
      font-size: 0.9em;
      background-color: var(--code-bg);
      padding: 0.2em 0.4em;
      border-radius: 4px;
      border: 1px solid var(--code-border);
    }}
    pre {{
      background-color: var(--code-bg);
      border: 1px solid var(--code-border);
      border-radius: 6px;
      padding: 14px;
      overflow-x: auto;
      font-family: Consolas, "Liberation Mono", Menlo, Courier, monospace;
      font-size: 0.9em;
      line-height: 1.45;
    }}
    pre code {{
      background: none;
      border: none;
      padding: 0;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      margin: 1.2em 0;
      font-size: 0.95em;
    }}
    th, td {{
      padding: 10px 14px;
      border: 1px solid var(--border-color);
      text-align: {align};
    }}
    th {{
      background-color: var(--table-stripe);
      font-weight: 600;
    }}
    tr:nth-child(even) {{
      background-color: var(--table-stripe);
    }}
    ul, ol {{
      padding-{start}: 24px;
      margin: 0.8em 0;
    }}
    li {{
      margin: 0.4em 0;
    }}
    blockquote {{
      margin: 1em 0;
      padding: 12px 18px;
      background-color: var(--blockquote-bg);
      border-{start}: 4px solid var(--blockquote-border);
      border-radius: 4px;
    }}
    img {{
      max-width: 100%;
      height: auto;
      border-radius: 6px;
      border: 1px solid var(--border-color);
      margin: 12px 0;
      display: block;
    }}
    hr {{
      border: 0;
      height: 1px;
      background: var(--border-color);
      margin: 2em 0;
    }}
    .back-nav {{
      margin-bottom: 20px;
      font-size: 0.9em;
    }}
    @media (max-width: 768px) {{
      main {{
        margin: 0;
        border-radius: 0;
        border: none;
        padding: 16px;
      }}
    }}
  </style>
</head>
<body>
  <main>
    {content}
  </main>
</body>
</html>
"""


def _parse_inline(text: str) -> str:
    """Format inline markdown elements: links, bold, italics, code, images."""

    # Images: ![alt](url)
    def repl_img(m: re.Match[str]) -> str:
        alt = html.escape(m.group(1))
        url = html.escape(m.group(2))
        return f'<img src="{url}" alt="{alt}" loading="lazy">'

    text = re.sub(r"!\[(.*?)\]\((.*?)\)", repl_img, text)

    # Links: [text](url)
    def repl_link(m: re.Match[str]) -> str:
        label = html.escape(m.group(1))
        url = html.escape(m.group(2))
        return f'<a href="{url}">{label}</a>'

    text = re.sub(r"(?<!\!)\[(.*?)\]\((.*?)\)", repl_link, text)

    # Inline code: `code`
    text = re.sub(r"`(.*?)`", lambda m: f"<code>{html.escape(m.group(1))}</code>", text)

    # Bold: **bold** or __bold__
    text = re.sub(r"\*\*(.*?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"__(.*?)__", r"<strong>\1</strong>", text)

    # Italics: *italic* or _italic_
    text = re.sub(r"(?<!\*)\*(?!\*)(.*?)(?<!\*)\*(?!\*)", r"<em>\1</em>", text)
    text = re.sub(r"(?<!_)_(?!_)(.*?)(?<!_)_(?!_)", r"<em>\1</em>", text)

    return text


def markdown_to_html(md_text: str, is_arabic: bool = False) -> str:
    """Convert markdown text to accessible HTML."""
    lines = md_text.splitlines()
    html_out: list[str] = []

    in_code_block = False
    code_lines: list[str] = []
    code_lang = ""

    in_list = False
    list_tag = "ul"

    in_table = False
    table_rows: list[list[str]] = []

    def close_list() -> None:
        nonlocal in_list, list_tag
        if in_list:
            html_out.append(f"</{list_tag}>")
            in_list = False

    def close_table() -> None:
        nonlocal in_table, table_rows
        if in_table:
            if table_rows:
                html_out.append("<table>")
                header = table_rows[0]
                html_out.append("<thead><tr>")
                for cell in header:
                    html_out.append(f"<th>{_parse_inline(cell)}</th>")
                html_out.append("</tr></thead>")

                if len(table_rows) > 1:
                    html_out.append("<tbody>")
                    for row in table_rows[1:]:
                        html_out.append("<tr>")
                        for cell in row:
                            html_out.append(f"<td>{_parse_inline(cell)}</td>")
                        html_out.append("</tr>")
                    html_out.append("tbody>")
                html_out.append("</table>")
            in_table = False
            table_rows = []

    for raw_line in lines:
        line = raw_line.rstrip()

        # Code block fence
        if line.startswith("```"):
            if in_code_block:
                escaped = html.escape("\n".join(code_lines))
                html_out.append(f'<pre><code class="language-{code_lang}">{escaped}</code></pre>')
                in_code_block = False
                code_lines = []
                code_lang = ""
            else:
                close_list()
                close_table()
                in_code_block = True
                code_lang = line[3:].strip()
            continue

        if in_code_block:
            code_lines.append(raw_line)
            continue

        # Table rows
        if line.strip().startswith("|") and line.strip().endswith("|"):
            close_list()
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            # Check if this is a separator line (|:---|:---|)
            if all(re.match(r"^:?-+:?$", c) for c in cells):
                continue
            if not in_table:
                in_table = True
                table_rows = []
            table_rows.append(cells)
            continue
        else:
            close_table()

        # Headings
        m_head = re.match(r"^(#{1,6})\s+(.*)$", line)
        if m_head:
            close_list()
            level = len(m_head.group(1))
            raw_heading = m_head.group(2).strip()
            m_anchor = re.search(r"\s*\{#([\w\-]+)\}\s*$", raw_heading)
            if m_anchor:
                slug = m_anchor.group(1)
                heading_text = raw_heading[: m_anchor.start()].strip()
            else:
                heading_text = raw_heading
                slug = re.sub(r"[^\w\-]+", "-", heading_text.lower()).strip("-")
            parsed = _parse_inline(heading_text)
            html_out.append(f'<h{level} id="{slug}">{parsed}</h{level}>')
            continue

        # Horizontal rule
        if re.match(r"^(\-{3,}|\*{3,}|_{3,})$", line.strip()):
            close_list()
            html_out.append("<hr>")
            continue

        # Blockquotes
        if line.startswith(">"):
            close_list()
            bq_content = _parse_inline(line[1:].strip())
            html_out.append(f"<blockquote><p>{bq_content}</p></blockquote>")
            continue

        # Unordered list: - item or * item
        m_ul = re.match(r"^(\s*)[-*+]\s+(.*)$", line)
        if m_ul:
            if not in_list or list_tag != "ul":
                close_list()
                in_list = True
                list_tag = "ul"
                html_out.append("<ul>")
            item_text = _parse_inline(m_ul.group(2))
            html_out.append(f"<li>{item_text}</li>")
            continue

        # Ordered list: 1. item
        m_ol = re.match(r"^(\s*)\d+\.\s+(.*)$", line)
        if m_ol:
            if not in_list or list_tag != "ol":
                close_list()
                in_list = True
                list_tag = "ol"
                html_out.append("<ol>")
            item_text = _parse_inline(m_ol.group(2))
            html_out.append(f"<li>{item_text}</li>")
            continue

        # Blank line
        if not line.strip():
            close_list()
            continue

        # Normal paragraph
        close_list()
        html_out.append(f"<p>{_parse_inline(line)}</p>")

    close_list()
    close_table()

    return "\n".join(html_out)


def build_docs() -> list[Path]:
    """Convert all markdown docs to HTML and return created file paths."""
    docs = [
        ("user_guide_ar.md", "user_guide_ar.html", True, "دليل الاستخدام"),
        ("user_guide_en.md", "user_guide_en.html", False, "User Guide"),
        ("whats_new_ar.md", "whats_new_ar.html", True, "مستجدات البرنامج"),
        ("whats_new_en.md", "whats_new_en.html", False, "What's New"),
    ]

    generated_files: list[Path] = []
    for md_name, html_name, is_ar, fallback_title in docs:
        src = DOCS_DIR / md_name
        if not src.is_file():
            print(f"Skipping {md_name}: file does not exist")
            continue

        text = src.read_text(encoding="utf-8")
        title_match = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
        raw_title = title_match.group(1).strip() if title_match else fallback_title
        title = re.sub(r"\s*\{#[\w\-]+\}\s*$", "", raw_title).strip()

        body_html = markdown_to_html(text, is_arabic=is_ar)
        full_html = HTML_TEMPLATE.format(
            lang="ar" if is_ar else "en",
            direction="rtl" if is_ar else "ltr",
            align="right" if is_ar else "left",
            start="right" if is_ar else "left",
            title=html.escape(title),
            content=body_html,
        )

        dst = DOCS_DIR / html_name
        dst.write_text(full_html, encoding="utf-8")
        generated_files.append(dst)
        print(f"Generated HTML: {dst.relative_to(REPO_ROOT)} ({len(full_html)} bytes)")

    return generated_files


if __name__ == "__main__":
    build_docs()
