"""Verify runner provenance, observed guest input, rendering progression and bounded stop."""
import argparse,hashlib,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('run',type=Path);a=p.parse_args();r=a.run
cmd=json.loads((r/'command.json').read_text());result=json.loads((r/'result.json').read_text());log=(r/'qemu.log').read_text(errors='replace');argv=cmd['command']
resources=json.loads(Path(cmd['resources']).read_text());binary=Path(argv[-1])
assert hashlib.file_digest(binary.open('rb'),'sha256').hexdigest()==resources['sha256']['binary']==cmd['binary_sha256']
assert resources['vc_mock'] is False and resources['backend']=='vulkan'
assert not any(x.startswith(('T257_DIR=','T257_STAGE=','T267_CAREER=')) for x in argv)
assert not any('--wrap='+x in Path(resources['link_map']).read_text(errors='replace') for x in ['read','write','memcpy'])
flips=[int(x) for x in re.findall(r'^RENDER_FLIP id=(\d+)',log,re.M)]
pad=result['pad'];last_press=max((e['seconds'] for e in pad['events'] if e['mask']),default=None)
press_positions=[m.end() for m in re.finditer(r'PAD_SCRIPT t=[0-9.]+ mask=0x[1-9a-fA-F][0-9a-fA-F]* reads=[0-9]+',log)]
post_input_flips=[int(x) for x in re.findall(r'^RENDER_FLIP id=(\d+)',log[press_positions[0]:],re.M)] if press_positions else []
checks=dict(post_input_render_progress=len(post_input_flips)>1,binary_verified=True,real_vulkan='T285_DEVICE' in log,guest_input=pad['first_guest_read'] and pad['nonzero_guest_events']>0,render_progress=len(flips)>1,readbacks=result['completed_readbacks']>0,bounded_stop=result['reason'] in ['TIMEOUT','STOP_REQUESTED'] and not result['forced_kill'],no_runtime_failure=result['first_failure'] is None)
report=dict(checks=checks,passed=all(checks.values()),run=str(r.resolve()),first_flip=flips[0] if flips else None,last_flip=flips[-1] if flips else None,last_press_seconds=last_press,result=result,command=cmd,limitations='Frames and pad HLE events do not alone establish a specific menu or correct visual rendering.')
(r/'native-verification.json').write_text(json.dumps(report,indent=2));print(json.dumps(dict(checks=checks,passed=report['passed']),indent=2))
raise SystemExit(0 if report['passed'] else 1)
