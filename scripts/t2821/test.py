"""Run on Windows: python scripts/t2821/test.py (uses local Ubuntu, no Thor).

Reuses T2162's entire seeded differential bank; only replaces its historical
Git reference loader with a frozen blob. No renderer files are modified.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else 'V:/masseffect/me1-sw2/out/t2821')
ACCEPTED = '1322890a6d28708e1c55879b2825b3227c39711c'
REFERENCE = '729a4a71373aa24d4d194d273e5cb4d903f736be'
GUARDED = 'be7021de38c89b1b61f670c0bdb1f9ef62f6cd2c'
HEADER = 'renderer/base133/base/video_core/renderer_vulkan/vk_rasterizer.h'
PRIOR = Path('V:/masseffect/me1-sw2/out/t2162-mapped-ranges/recipe.json')


def blob(commit, path):
    return subprocess.check_output(['git', '-C', str(ROOT), 'show', commit + ':' + path])


def method(data):
    text = data.decode()
    start = text.index('    template <typename Func>\n    void ForEachMappedRangeInRange')
    return text[start:text.index('\nprivate:', start)]


def linux(path):
    p = Path(path).resolve().as_posix()
    assert p[1:3] == ':/'
    return '/mnt/' + p[0].lower() + p[2:]


OUT.mkdir(parents=True, exist_ok=True)
old, accepted, guarded = (blob(c, HEADER) for c in (REFERENCE, ACCEPTED, GUARDED))
assert method(accepted) == method(guarded), 'Accepted method differs from guarded T2162'
assert 'equal_range(range)' in method(accepted) and 'if (size == 0)' in method(accepted)
bank = blob('HEAD', 'scripts/t2162/bank.py')
bank_text = bank.decode()
loader = "old=subprocess.check_output(['git','-C',recipe['source_repo'],'show',recipe['base_commit']+':'+gp],text=True)"
assert bank_text.count(loader) == 1
adapted = bank_text.replace(loader, "old=(R.parent/'reference.h').read_text()")
source = OUT / 'source' / HEADER
source.parent.mkdir(parents=True, exist_ok=True)
source.write_bytes(accepted)
(OUT / 'reference.h').write_bytes(old)
(OUT / 'reused_bank.py').write_text(adapted, encoding='utf-8')
recipe = json.loads(PRIOR.read_text())
includes = [a for a in recipe['units'][0]['command'] if a.startswith('-I') and 'ext-boost' in a]
assert includes
(OUT / 'recipe.json').write_text(json.dumps(dict(base_commit=REFERENCE, units=[dict(command=includes)]), indent=2))
cmd = ['wsl', '-d', 'Ubuntu', '--', 'python3', linux(OUT / 'reused_bank.py'),
       linux(OUT / 'source'), linux(OUT / 'bank')]
run = subprocess.run(cmd, capture_output=True, text=True)
(OUT / 'launcher.log').write_text(run.stdout + run.stderr)
assert run.returncode == 0, (run.returncode, run.stderr)
result = json.loads((OUT / 'bank/bank.json').read_text())
assert result['status'] == 'PASS' and result['queries'] == 19200 and not result['zero_size_excluded']
sha = lambda b: hashlib.sha256(b).hexdigest()
receipt = dict(task='T2821', status='PASS_TARGETED', accepted_commit=ACCEPTED,
               reference_commit=REFERENCE, guarded_candidate_commit=GUARDED,
               upstream='676ea577a6b4c783d1543991050b37ef86a75609',
               requirement='Ordered clipped mapped intervals equal original set intersection, including zero-size queries; callbacks hold lock and set remains unchanged.',
               bank=result, command=cmd, header_sha256=sha(accepted),
               reference_header_sha256=sha(old), bank_script_sha256=sha(bank),
               adapted_script_sha256=sha(adapted.encode()),
               adaptation='Only reference Git loader replaced by frozen reference.h; fixtures and assertions unchanged.',
               accepted_method_equals_guarded_T2162=True,
               limits=['Extracted literal method with real Boost ICL; lock harness is a counter, not a concurrency test.',
                       'Existing seeded fixture domain only; no address-overflow guarantee.',
                       'No renderer integration, Vulkan, GPU, physical performance or complete 2.3 acceptance.'])
(OUT / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
print(result['status'], result['queries'], 'accepted T2592 equals guarded T2162')
