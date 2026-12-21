"""Replace MathJax math in Jupyter Book HTML with plain HTML.

Jupyter Book leaves math as TeX, like <span class="math ...">\\(x^2\\)</span>,
for MathJax to render in the browser.  MathJax's output doesn't survive
copy and paste into WordPress, so this script converts each formula to
ordinary HTML (italics, superscripts, Unicode) using pandoc.

Pandoc can't convert everything (fractions, sums, roots).  A formula it
can't convert is left as TeX, so MathJax still renders it on the site, and
the script prints a warning: that formula won't paste into WordPress.

Usage: python plain_math.py _build/html
"""

import html
import re
import subprocess
import sys
from pathlib import Path

# Jupyter Book's markup for inline and display math
MATH_RE = re.compile(
    r'<(span|div) class="math notranslate nohighlight">\s*'
    r"(\\\(.*?\\\)|\\\[.*?\\\])\s*</\1>",
    re.DOTALL,
)

# pandoc's markup for converted math
PANDOC_RE = re.compile(r'<span class="math (inline|display)">(.*?)</span>', re.DOTALL)


def math_options():
    """Return the pandoc options that select plain HTML math.

    Newer versions of pandoc (3.8 and later) write MathML by default and
    need --math-method=plain; older versions write plain HTML by default
    and reject that option.
    """
    help_text = subprocess.run(
        ["pandoc", "--help"], capture_output=True, text=True, check=True
    ).stdout
    return ["--math-method=plain"] if "--math-method" in help_text else []


def convert(formulas):
    """Convert TeX formulas to plain HTML with one call to pandoc.

    formulas: list of (tex, display) pairs, with tex not HTML-escaped

    returns: list of HTML strings, or None where pandoc could not convert
    """
    paragraphs = []
    for tex, display in formulas:
        tex = " ".join(tex.split())
        paragraphs.append(f"$${tex}$$" if display else f"${tex}$")
    source = "\n\n".join(paragraphs)

    result = subprocess.run(
        ["pandoc", "-f", "markdown", "-t", "html", "--wrap=none", *math_options()],
        input=source,
        capture_output=True,
        text=True,
        check=True,
    )
    outputs = PANDOC_RE.findall(result.stdout)
    if len(outputs) != len(formulas):
        raise RuntimeError(f"expected {len(formulas)} formulas, pandoc returned {len(outputs)}")

    converted = []
    for _, inner in outputs:
        # pandoc leaves a formula it can't convert as TeX
        failed = "\\" in inner or "$" in inner
        converted.append(None if failed else inner)
    return converted


def process(path):
    """Rewrite the math in one HTML file; return the TeX of unconverted formulas."""
    text = path.read_text()
    matches = list(MATH_RE.finditer(text))
    if not matches:
        return []

    formulas = []
    for match in matches:
        delimited = html.unescape(match.group(2))
        display = delimited.startswith("\\[")
        formulas.append((delimited[2:-2].strip(), display))
    converted = convert(formulas)

    failures = []
    pieces = []
    end = 0
    for match, (tex, display), plain in zip(matches, formulas, converted):
        pieces.append(text[end : match.start()])
        if plain is None:
            pieces.append(match.group(0))
            failures.append(tex)
        elif display:
            pieces.append(f'<p class="math" style="text-align: center;">{plain}</p>')
        else:
            pieces.append(plain)
        end = match.end()
    pieces.append(text[end:])

    path.write_text("".join(pieces))
    print(f"{path}: converted {len(matches) - len(failures)} of {len(matches)} formulas")
    return failures


def main(build_dir):
    any_failures = False
    for path in sorted(Path(build_dir).glob("*.html")):
        for tex in process(path):
            any_failures = True
            print(f"  WARNING: left as TeX (won't paste into WordPress): {tex}")
    if any_failures:
        print("Some formulas were left as TeX; see the warnings above.")


if __name__ == "__main__":
    main(sys.argv[1])
