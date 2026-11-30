#!/usr/bin/env python3
"""Local, evidence-only memory summary. Counters are high-water observations, not sums."""
import argparse, importlib.util, json, re, sys
from pathlib import Path


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fields(line):
    return dict(re.findall(r'(\w+)=([^\s]*)', line))


def number(value):
    try:
        return int(value, 0)
    except (TypeError, ValueError):
        return None


def mib(value):
    return f'{value / 1048576:.3f} MiB ({value} B)'


def collect(directory):
    rows = []
    seen = set()
    for path in sorted(directory.rglob('t8-buffer.log')):
        for line_no, line in enumerate(path.read_text(errors='replace').splitlines(), 1):
            f = fields(line)
            key = (f.get('build'), f.get('run'), f.get('seq'), f.get('event'))
            if f.get('seq') and key in seen:
                continue
            seen.add(key)
            rows.append((f, f'{path.relative_to(directory)}:{line_no}'))
    return rows


def peak(rows, names, valid=None):
    candidates = []
    for f, ref in rows:
        if valid and f.get(valid) != '1':
            continue
        for name in names:
            n = number(f.get(name))
            if n is not None:
                candidates.append((n, ref))
    if not candidates:
        return 'N/D'
    n, ref = max(candidates, key=lambda p: p[0])
    return f'{mib(n)} [{ref}]'


def cumulative(rows, key, byte=False):
    values = [(number(f.get(key)), ref) for f, ref in rows if number(f.get(key)) is not None]
    if not values:
        return 'N/D'
    high, ref = max(reversed(values), key=lambda v: v[0])
    reset = any(b[0] < a[0] for a, b in zip(values, values[1:]))
    return f'{mib(high) if byte else high} [{ref}]' + ('; reinicio observado, no total' if reset else '')


def summarize(directory, analyzer, reader=None):
    directory = Path(directory)
    sessions = list(directory.rglob('session.partial'))
    if len(sessions) > 1:
        raise ValueError('Hay varias sesiones; seleccione un directorio de run concreto.')
    run = sessions[0].parent if sessions else directory
    receipt = json.loads((directory / 'receipt.json').read_text()) if (directory / 'receipt.json').exists() else {}
    rows = collect(run)
    textlogs = []
    for path in sorted(run.glob('*.log')):
        textlogs.extend((line, f'{path.relative_to(run)}:{i}') for i, line in enumerate(path.read_text(errors='replace').splitlines(), 1))
    build = receipt.get('build') or next((f.get('build') for f, _ in rows if f.get('build')), 'N/D')
    session = receipt.get('session') or next((f.get('run') for f, _ in rows if f.get('run')), 'N/D')
    output = [f'MEMORIA — build {build}; run {session}']
    for title, keys in [('Cuota total', ['limit_bytes', 'total_limit']), ('Cuota HOST_VISIBLE', ['host_visible_limit'])]:
        quota_rows = rows + [(fields(line), ref) for line, ref in textlogs if 'T1406_GC ' in line]
        output.append(f'{title} (m\u00e1xima observada): {peak(quota_rows, keys)}')
    quota = [(fields(line), ref) for line, ref in textlogs if 'T1406_GC ' in line]
    if quota:
        f, ref = quota[-1]
        output.append(f"GC efectivo: modo {f.get('mode', 'N/D')}; total {f.get('total', 'N/D')}; HOST_VISIBLE {f.get('host', 'N/D')}; legacy {f.get('legacy', 'N/D')} B [{ref}]")
    else:
        output.append('GC efectivo (modo/umbrales): N/D; no se deduce de constantes de fuentes')
    output += [f'Pico comprometido T514 total: {peak(rows, ["global_bytes", "total_committed"])}',
               f'Pico comprometido HOST_VISIBLE: {peak(rows, ["host_visible_bytes", "host_visible_committed"])}',
               f'Pico bloques VMA (no sumar al comprometido): {peak(rows, ["vma_block_bytes"], "vma_block_bytes_valid")}',
               f'Pico lógico imágenes (no sumar a VMA): {peak(rows, ["tex_image_bytes"])}']
    for label, key, byte in [('GC visitas', 'tex_visited', False), ('GC exclusiones', 'tex_skipped', False), ('GC expulsiones lógicas', 'tex_evicted', False), ('GC buffers expulsados', 'gc_evicted_bytes', True), ('Drenajes preventivos', 'preventive_drains', False), ('Devuelto al driver, contador observado', 'returned_to_driver', True)]:
        output.append(f'{label}: {cumulative(rows, key, byte)}')
    output.append('Scratch/staging liberados: N/D (sin ledger espec\u00edfico de devoluci\u00f3n)')
    rejected = [ref for f, ref in rows if f.get('event') == 'vkAllocateMemory' and f.get('admitted') == '0']
    actual = [ref for f, ref in rows if f.get('event') == 'vkAllocateMemory' and f.get('admitted') == '1' and f.get('result') == '-2']
    output.append('Rechazos de admisión registrados: ' + (f'{len(rejected)} [{rejected[0]} … {rejected[-1]}]' if rejected else 'N/D (sin registros acreditados)'))
    output.append('−2 reales del driver registrados: ' + (f'{len(actual)} [{actual[0]} … {actual[-1]}]' if actual else 'N/D (sin registros admitted=1, result=-2; no equivale a cero)'))
    stages = [(line, ref) for line, ref in textlogs if line.startswith('T272 ') and 'stage=' in line]
    output.append('Última recuperación: ' + (f"{fields(stages[-1][0]).get('stage')} / {fields(stages[-1][0]).get('reason')} [{stages[-1][1]}]" if stages else 'N/D'))
    fatal = [(line, ref) for line, ref in textlogs if re.search(r'\b(?:FATAL|ASSERT|ABORT|EXIT_DUMP|RUN_END)\b', line)]
    output.append('Motivo/fin del volcado de salida: ' + (f'{fatal[-1][0][:130]} [{fatal[-1][1]}]' if fatal else 'N/D; sin marcador explícito de salida completada'))
    binary = run / 'candidate116-blackbox.bin'
    if reader and binary.exists():
        result = load(reader, 'existing_blackbox').read(binary)
        detail = result.get('partial', {}).get('reason', 'sin detalle')
        output.append(f"Blackbox: completo={result['complete']}, registros recuperables={result['recovered_records']}, {detail} [{binary.name}; lector {Path(reader).name}]")
    else:
        output.append('Blackbox: N/D (archivo o lector no disponible)')
    empty = [p.name for p in run.glob('*') if p.is_file() and p.stat().st_size == 0 and any(t in p.name for t in ['fatal', 'oom', 'final', '.status'])]
    output.append('Salidas vacías: ' + (', '.join(empty) if empty else 'N/D'))
    generic = load(analyzer, 'existing_sd_logs').analyze_dir(run, None)
    output.append('Analizador SD existente: ' + ', '.join(f'{r.name}={r.status}' for r in generic if r.status != 'NO EJECUTADO') if any(r.status != 'NO EJECUTADO' for r in generic) else 'Analizador SD existente: ningún log de su protocolo; no cubre memoria')
    closed = receipt.get('closure_confirmed')
    output.append(f'Cierre confirmado: {closed if closed is not None else "N/D"} [receipt.json]; máximos observados, no sumas ni garantía del total final.')
    return '\n'.join(output)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('run', type=Path)
    ap.add_argument('--analyzer', type=Path, default=Path(__file__).with_name('analyze_sd_logs.py'))
    ap.add_argument('--reader', type=Path)
    args = ap.parse_args()
    reader = args.reader or (args.run / 'read_blackbox.py')
    print(summarize(args.run, args.analyzer, reader if reader.exists() else None))


if __name__ == '__main__':
    main()
