"""Compare supplied run identities and observable boot progress; emit repeatable evidence."""
from pathlib import Path
import re,json,argparse,hashlib
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.parent.mkdir(parents=True,exist_ok=True)
report={};up=[]
for n,run in [(80,'8152a745'),(70,'0517d5df')]:
 root=Path(f'/home/icasula/e4-ftp-nro{n}-closed-20261128');paths=list(root.glob(run+'*'));assert len(paths)==1;d=paths[0]
 text=(d/'t8-telemetry.log').read_text();rows=[dict(re.findall(r'(\w+)=([^ ]*)',x)) for x in text.splitlines() if 'SAMPLER seq=' in x]
 stage=(d/'t272-stages.log').read_text();assert stage.count('stage=begin ')==1 and 'stage=m1_enter ' not in stage
 u=[re.sub(r'^\[[^]]+\] ','',x) for x in (d/'t8-upstream.log').read_text().splitlines()];up.append(u)
 keys='seq tick frames submits guest_valid guest_updates audio_valid cpu_main_ms game_cpu_ms'.split()
 report[str(n)]={'path':str(d),'samplers':len(rows),'elapsed_ms':int(rows[-1]['tick'])-int(rows[0]['tick']),'first':{k:rows[0][k] for k in keys},'third':{k:rows[2][k] for k in keys},'last':{k:rows[-1][k] for k in keys},'max_frames':max(int(x['frames']) for x in rows),'max_submits':max(int(x['submits']) for x in rows),'t272':stage.strip(),'files':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in d.iterdir() if f.is_file()}}
assert up[0][:58]==up[1][:58]
assert report['80']['max_frames']==0 and report['80']['max_submits']==3
assert report['70']['third']['frames']=='122'
report['findings']={
 'first_log_difference':'T351 arena address (ASLR), then pipeline cache:80 ignores cache / preloads0;70 loads1903080 bytes / preloads89. All preceding58 Vulkan lines identical after timestamps removed.',
 'first_progress_difference':'At sampler3 (~10s),70 frames122/submits872/audio_valid1;80 frames0/submits3/audio_valid0, unchanged through seq93.',
 't272':'t196_init calls t272_init, which opens O_APPEND and emits begin/diagnostic_only with zero scheduler/result/tick. Not OOM recovery; neither run has m1_enter or refresh_result.',
 'telemetry':'Sampler sequence/clock/APM and guest affinity registration prove host services/registration only. CPU role times publish with frames, so zero CPU fields do not prove guest idle. Three submits are shared initialization and do not establish guest PM4 progress.',
 'six_changes':{'74':'PF deletions: no removal across observed calls; no startup-specific violation established.','75b':'Only composed runtime lookup/cache rewrite. Full previous Linux smoke used legacy cache defines; new row smoke closes that gap but cannot emulate Horizon TLS/NVK.','76':'Only final-name conservative VideoOut rejection; locks, heap and equeue ordering retained. No observed call identifies this stage as stalled.','77':'x18 TLS cache changes all context consumers and eight boundaries; reentry/refresh tests pass, Horizon state unobserved.','78':'CFINV deletion only under must-overwrite; calls/exits conservative. No failing startup block captured.','79':'ISHLD deletion only with later intact ISH and no intervening memory; no memory-mode change.'},
 'cause':'Not accredited. No guest PC/HLE crossing/frame evidence locates stalled instruction; warnings shared with70 are not causal evidence.',
 'single_console_variant':'80 plus LIFT_INDIRECT_FORCE_SLOW only on bare_dispatch_guest.o. Same75b lookup/table and ABI3, no fast hits; other five changes and renderer retained. Boots => fast-path involvement; still black => disabling fast hits is insufficient, does not exonerate slow lookup or other changes. Use isolated empty cache as80; do not import70 cache.'}
a.out.write_text(json.dumps(report,indent=2));print('BOOT_LOGS_PASS',report['80']['elapsed_ms'],report['70']['third'])
