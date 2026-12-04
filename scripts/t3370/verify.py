from pathlib import Path
import subprocess,re,json,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3370';D=json.loads((O/'objects.json').read_text());h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert json.loads((O/'bank.json').read_text())['status']=='PASS_DIRECTED_VA_OFF_ON_IMPORT_RETIRE_ELIGIBILITY'
proof=[]
for row in D['objects']:
 assert h(row['path'])==row['sha256'];rec=json.loads(Path(row['receipt']).read_text());assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after']for x in rec['sources']+rec['headers'])
 text=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-drC',row['path']],text=True);chunks=re.split(r'(?=^[0-9a-f]+ <)',text,flags=re.M);wanted=[s for s in chunks if 'lift_diag_enabled' in s];(O/('guard-'+str(row['enabled'])+'.txt')).write_text(''.join(wanted))
 if row['enabled']:
  assert wanted
  for s in wanted:
   for m in re.finditer(r'R_AARCH64_CALL26\s+lift_diag_enabled',s):proof.append(dict(function=s.splitlines()[0],next_instructions=s[m.end():].splitlines()[1:6]))
 else:assert not wanted
assert len(proof)>=3
D.update(status='PREPARED_THREE_NORMAL_VA_GUARDS_R0_PENDING',switch='T3370_SKIP_NORMAL_VA_DIAG',default=0,guard_sites=proof,bank_sha256=h(O/'bank.json'),consumer_coverage='all consumers of changed local helper: buffer.cpp only; headers unchanged',classification={'skipped_when_OFF':'normal VMA Add/Guest and stream/staging Guest diagnostic table updates','retained':'Retire/live table reuse, T351 Add/Guest/import accreditation, Dump, freeze_once, pending flush mutex, Eligible and all Vulkan/VMA forwarding'},limits=['metadata vmaGetAllocationInfo query remains','normal OFF allocation history cannot be reconstructed at later diagnostic ON/fatal','mutexes are not globally absent; retirement and imported route remain','directed bank no Vulkan device/R0/physical eligibility or gain claim'])
(O/'receipt.json').write_text(json.dumps(D,indent=2)+'\n');print('PASS coherent local consumer, three Switch guard sites, directed contracts; R0 pending')
