"""Render the evidence-reviewed progress block: python tools/progress/render.py.

The collectors provide historical inventories, not evidence of support.  The
reviewed claims and their dates/sources live in evidence.json and must be
updated explicitly when new evidence changes their scope.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BEGIN = '<!-- PROGRESS:BEGIN -->'
END = '<!-- PROGRESS:END -->'
VALID_STATES = {'parcial', 'pendiente', 'verificado', 'sin verificar'}


def render(data):
    if not data['date'] or not data['source_revision']:
        raise ValueError('evidence date and source revision required')
    lines = [BEGIN, '## Progreso', '',
             f"Evidencia revisada: {data['date']}; revision de inventario `{data['source_revision']}`. {data['method']}", '',
             '| Categoria | Estado | Cobertura estatica | Pruebas | Integracion | Fuentes |',
             '|---|---|---|---|---|---|']
    for entry in data['categories']:
        if entry['status'] not in VALID_STATES or not entry['sources']:
            raise ValueError('invalid status or missing sources: ' + entry['name'])
        values = [entry[k] for k in ('name', 'status', 'static', 'tests', 'integration')]
        values.append(', '.join(f'[{p}]({p})' for p in entry['sources']))
        if any('|' in value or '\n' in value for value in values):
            raise ValueError('table values must be single-line and cannot contain pipes')
        lines.append('| ' + ' | '.join(values) + ' |')
    lines += ['', data['provenance'], '', data['weight_explanation'], END]
    return '\n'.join(lines)


def main():
    data = json.loads((ROOT / 'tools/progress/evidence.json').read_text(encoding='utf8'))
    block = render(data)
    readme = ROOT / 'README.md'
    text = readme.read_text(encoding='utf8')
    if text.count(BEGIN) != 1 or text.count(END) != 1:
        raise ValueError('README must contain exactly one progress marker pair')
    start, end = text.index(BEGIN), text.index(END)
    if end < start:
        raise ValueError('progress markers are reversed')
    readme.write_text(text[:start] + block + text[end + len(END):], encoding='utf8', newline='\n')
    output = ROOT / 'out/progress/summary.md'
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(block + '\n', encoding='utf8', newline='\n')


if __name__ == '__main__':
    main()
