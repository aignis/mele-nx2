from pathlib import Path
import subprocess, tempfile, json, re

R = Path(__file__).resolve().parents[2]
T = Path(__file__).parent
O = R / 'out/t331/sample'
O.mkdir(parents=True, exist_ok=True)
S = R / 'runtime/switch/source'
D = R / 'renderer/switch_videocore/diagnostics'
U = Path('/home/icasula/e3-t5-f952-20261123/upstream/externals')

commands = [
    ['gcc', '-O2', '-ffunction-sections', '-c', str(S / 'lift_session.c'), '-o', str(O / 'session.o')],
    ['g++', '-std=c++20', '-O2', '-ffunction-sections', '-fdata-sections',
     '-I' + str(S), '-I' + str(D), '-I' + str(U / 'vma/include'), '-I' + str(U / 'vulkan-headers/include'),
     str(T / 'sample.cpp'), str(D / 't196_buffer_diag.cpp'), str(O / 'session.o'),
     '-Wl,--gc-sections', '-pthread', '-o', str(O / 'sample')],
]
for c in commands:
    p = subprocess.run(c, capture_output=True, text=True)
    assert p.returncode == 0, p.stderr

root = Path(tempfile.mkdtemp(dir=O))
p = subprocess.run([str(O / 'sample'), str(root)], capture_output=True, text=True, timeout=15)
assert p.returncode == 0, p.stderr

text = next(root.rglob('t8-buffer.log')).read_text()
(T / 'evidence').mkdir(exist_ok=True)
(T / 'evidence/sample.log').write_text(text)

begins = [s for s in text.splitlines() if 'event=begin' in s]
assert len(begins) == 1, begins

rows = [dict(re.findall(r'(\w+)=(\S+)', s)) for s in text.splitlines() if 'event=memory_sample' in s]
assert len(rows) == 4, len(rows)
intervals = [int(b['tick_ms']) - int(a['tick_ms']) for a, b in zip(rows, rows[1:])]
assert all(900 <= v <= 1300 for v in intervals), intervals

# Row 0: lazy open before VMA init
assert rows[0]['vma_block_bytes_valid'] == '0' and rows[0]['vma_block_bytes'] == '0'
assert rows[0]['effective_budget_bytes'] == '0' and rows[0]['gc_evicted_bytes'] == '0'
# Row 1: after VMA + budget + first GC eviction
assert rows[1]['vma_block_bytes_valid'] == '1' and rows[1]['vma_block_bytes'] == '123456789'
assert rows[1]['effective_budget_bytes'] == '2147483648' and rows[1]['gc_evicted_bytes'] == '4194304'
# Row 2 & 3: after second eviction
assert rows[2]['vma_block_bytes'] == '119262485' and rows[2]['gc_evicted_bytes'] == '6291456'
assert rows[3]['vma_block_bytes'] == '119262485' and rows[3]['gc_evicted_bytes'] == '6291456'

for row in rows[1:]:
    for k,v in dict(type0_used=101,type0_blocks=2,type0_block_bytes=256,type1_used=201,type1_blocks=3,type1_block_bytes=512,type2_used=301,type2_blocks=4,type2_block_bytes=1024,preventive_drains=2,preventive_freed=268435456,preventive_waits=1,tex_image_bytes=123456,tex_registered=9,tex_visited=8,tex_skipped=7,tex_evicted=1,staging_peak=129<<20,device_peak=1234,va_peak=0xe0000000).items():
        assert int(row[k])==v,(k,row[k],v)
assert not any('event=' + ev in text for ev in ['range', 'create', 'retire', 'destroy'])
(T / 'evidence/sample.json').write_text(json.dumps(dict(
    status='PASS',
    samples=len(rows),
    begin_records=len(begins),
    lazy_open_before_t196_init=True,
    intervals_ms=intervals,
    vma_gc_fields_verified=True,
    range_lifetime_writes=0,
    commands=commands,
    scope='Native Linux cadence & VMA/GC field check using exact t290_memory_sample and flushed writer; Horizon svcGetInfo deferred.',
), indent=2) + '\n')
print('PASS sample', intervals, flush=True)
