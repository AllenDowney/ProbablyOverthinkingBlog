"""Copy figures out of an executed notebook, for use in a blog post.

Each figure is identified by text that appears in the source of the cell
that makes it; the first image output of the first matching cell is saved.

Usage:
    python extract_notebook_figures.py NOTEBOOK OUTDIR 'TEXT=NAME' ...

Example:
    python extract_notebook_figures.py ../ThinkBayes2/examples/abundance.ipynb \
        jb/figs "title='Eleven visits'=abundance_ridge"

NAME gets the extension of the image type (.png or .svg).
"""

import base64
import json
import sys
from pathlib import Path

EXTENSIONS = {'image/png': '.png', 'image/svg+xml': '.svg'}


def find_image(cells, text):
    """Return (mime type, data) of the first image in the first cell containing text."""
    for cell in cells:
        if cell['cell_type'] != 'code':
            continue
        if text not in ''.join(cell['source']):
            continue
        for output in cell.get('outputs', []):
            for mime in EXTENSIONS:
                if mime in output.get('data', {}):
                    return mime, output['data'][mime]
        raise ValueError(f'cell containing {text!r} has no image output')
    raise ValueError(f'no code cell contains {text!r}')


def main(notebook, outdir, specs):
    cells = json.load(open(notebook))['cells']
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    for spec in specs:
        text, name = spec.rsplit('=', 1)
        mime, data = find_image(cells, text)
        path = outdir / (name + EXTENSIONS[mime])
        if mime == 'image/png':
            path.write_bytes(base64.b64decode(data))
        else:
            path.write_text(''.join(data))
        print('wrote', path)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
