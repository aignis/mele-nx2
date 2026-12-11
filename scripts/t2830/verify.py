"""Static #5572 audit: python scripts/t2830/verify.py. Never runs old banks."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
BASE = '1322890a6d28708e1c55879b2825b3227c39711c'
HISTORICAL = '23255a9d0fae916bcd74dd54248453f3d76b772d'
UPSTREAM = '8a66adabf74072e24162b098d7bfd3156b475393'
CPP = 'renderer/base133/layers/01/vk_rasterizer.cpp'
HEADER = 'renderer/base133/base/video_core/renderer_vulkan/vk_rasterizer.h'
CONFIG = 'renderer/base133/base/video_core/renderer_vulkan/submit_draw_config.h'


def blob(commit, path):
    return subprocess.check_output(['git', '-C', str(ROOT), 'show', commit + ':' + path])


def blocks(text, marker):
    result = []
    pos = 0
    while (start := text.find(marker, pos)) >= 0:
        end = text.index('\n}', start) + 2
        result.append((text.count('\n', 0, start) + 1, text[start:end]))
        pos = end
    return result


sha = lambda data: hashlib.sha256(data).hexdigest()
sources = {p: blob(BASE, p) for p in (CPP, HEADER, CONFIG)}
src = sources[CPP].decode()
prior = blob(HISTORICAL, CPP).decode()
up = subprocess.check_output(['wsl', '-d', 'Ubuntu', '--', 'git', '-C',
                             '/home/icasula/e3-t5-f952-20261123/upstream',
                             'show', UPSTREAM + ':src/video_core/renderer_vulkan/vk_rasterizer.cpp']).decode()
helpers = blocks(src, 'void Rasterizer::FlushPeriodically()')
assert len(helpers) == 2
up_helper = blocks(up, 'void Rasterizer::FlushPeriodically()')[0][1]
prior_helpers = blocks(prior, 'void Rasterizer::FlushPeriodically()')
assert [b for _, b in helpers] == [b for _, b in prior_helpers]
assert all(b.replace('        Flush();', '        scheduler.Flush();') == up_helper for _, b in helpers)
assert sources[CONFIG] == blob(HISTORICAL, CONFIG)
header = sources[HEADER].decode()
for declaration in ('void FlushPeriodically();', 'const u32 submit_draw_interval;',
                    'u64 last_submit_tick{};', 'u32 draws_since_submit{};'):
    assert declaration in header
assert src.count('submit_draw_interval{SubmitDrawConfig::Load(Common::ElfInfo::Instance().GameSerial())}') == 2
entries = {}
for name in ('Draw', 'DrawIndirect', 'DispatchDirect', 'DispatchIndirect'):
    bodies = blocks(src, 'void Rasterizer::' + name + '(')
    assert len(bodies) == 2
    for _, body in bodies:
        assert body.count('FlushPeriodically();') == 1
        assert body.index('FlushPeriodically();') < body.index('Candidate115::Preparation')
        assert body.index('FlushPeriodically();') < body.index('T1285::Preparation')
        assert body.index('FlushPeriodically();') < body.index('scheduler.PopPendingOperationsCached();')
    entries[name] = [line for line, _ in bodies]
historical_receipt = blob('HEAD', 'metadata/t2169/verification.json')
bank = json.loads(historical_receipt)['bank']
assert bank['status'] == 'PASS' and bank['cases'] == 1204
result = dict(task='T2830', status='ALREADY_APPLIED_WITH_LOCAL_CONFIG_ADAPTER',
              accepted_commit=BASE, historical_source_commit=HISTORICAL, upstream=UPSTREAM,
              source_hashes={p: sha(b) for p, b in sources.items()},
              helper_lines=[line for line, _ in helpers], entry_lines=entries,
              checks=['Both platform helper bodies equal T2169 and upstream after Flush wrapper normalization.',
                      'Eight entry bodies call helper before preparation scopes and pending-operation processing.',
                      'Const interval loaded at construction for both platforms; three state fields present.',
                      'Configuration header byte-identical to historically tested T2169.'],
              configuration='Local per-game file adapter replaces upstream settings framework; uint32 interval, default/missing/malformed zero, frozen at construction and logged.',
              historical_bank=dict(receipt='metadata/t2169/verification.json', receipt_sha256=sha(historical_receipt),
                                   result=bank, rerun=False, reusable_command='scripts/t2169/bank.py <frozen-source-dir>'),
              limits=['Static source evidence only; no new behavioral bank execution.',
                      'Historical bank uses fake scheduler and command outcomes; no physical correctness or performance claim.',
                      'No claim about deployed configuration or full 2.3 acceptance.'])
out = Path('V:/masseffect/me1-sw2/out/t2830')
out.mkdir(parents=True, exist_ok=True)
(out / 'receipt.json').write_text(json.dumps(result, indent=2) + '\n')
print(result['status'], '2 helper bodies, 8 entry bodies; historical banks not rerun')
