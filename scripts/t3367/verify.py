from pathlib import Path
import subprocess,re,json,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3367';D=json.loads((O/'objects.json').read_text());h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert json.loads((O/'bank.json').read_text())['status']=='PASS_DIRECTED_RECORDING_AND_FORWARDING'
proof=[]
for row in D['objects']:
 assert h(row['path'])==row['sha256'];d=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-drC',row['path']],text=True);chunks=re.split(r'(?=^[0-9a-f]+ <)',d,flags=re.M)
 wanted=[s for s in chunks if 'lift_diag_enabled' in s];(O/('guard-'+str(row['enabled'])+'.txt')).write_text(''.join(wanted))
 if row['enabled']:
  assert wanted
  # Guard call followed by conditional branch, before the next diagnostic registry use.
  for s in wanted:
   for m in re.finditer(r'R_AARCH64_CALL26\s+lift_diag_enabled',s):
    tail=s[m.end():];proof.append(dict(function=s.splitlines()[0],guard_following_instructions=tail.splitlines()[1:5]))
  assert proof
 else:assert not wanted
D.update(status='PREPARED_GUARDED_RECORDING_R0_PENDING',switch='T3367_BLACKBOX_GUARD',default=0,bank_sha256=h(O/'bank.json'),guard_calls=proof,limits=['only buffer-cache Switch consumer compiled; all affected consumers need rebuild before composition','constant-OFF directed assembly has no call/lock/xchg; dynamic Switch path retains provider call and conditional guards','fatal dump protocol retained; fatal and Vulkan-device tests not executed','diagnostic ON after OFF cannot reconstruct missing history','R0 absent; no gain, integral correctness or console eligibility'])
(O/'receipt.json').write_text(json.dumps(D,indent=2)+'\n');print('PASS object guard callsites retained for review; R0 pending')
