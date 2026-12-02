"""Transport self-test only; not a PF semantic bank or candidate acceptance."""
import pathlib,struct,tempfile,json
import site_patch as p
assert p.branch(0x1000,0x1020)==bytes.fromhex('08000014')
for a,b in [(0,0),(0,2),(4,0),(0,1<<27)]:
 try:p.branch(a,b)
 except ValueError:pass
 else:raise AssertionError((a,b))
b=bytearray(512);b[:6]=b'\x7fELF\x02\x01';struct.pack_into('<H',b,18,183);struct.pack_into('<Q',b,32,64);struct.pack_into('<HH',b,54,56,1);struct.pack_into('<IIQQQQQQ',b,64,1,5,128,0x1000,0,128,128,4);b[128:256]=bytes(range(128));source=bytes(b)
# Synthetic identity is confined to this process; production code pins F1a literally.
p.BASE_SHA=p.sha(source)
with tempfile.TemporaryDirectory(prefix='t2060-proof-') as d:
 root=pathlib.Path(d);(root/'proof').write_bytes(b'synthetic transport fixture, not semantic evidence')
 ref=dict(file='proof',sha256=p.sha((root/'proof').read_bytes()),locator='fixture')
 site=dict(address='0x1000',target='0x1020',function='_fixture',function_start='0x1000',function_end='0x1080',original_instruction_hex=source[128:132].hex(),skipped_block_sha256=p.sha(source[128:160]),proofs={k:ref for k in p.REQUIRED})
 proof=dict(base_elf_sha256=p.BASE_SHA,status='REVIEWED_SITE_PROOFS',sites=[site]);out,m=p.patch(source,proof,root)
 assert out[128:132]==bytes.fromhex('08000014') and out[:128]==source[:128] and out[132:]==source[132:] and m['reversible']
 for change in ['empty','missing_gate','wrong_bytes','wrong_block','unproven','out_of_function','duplicate']:
  x=json.loads(json.dumps(proof))
  if change=='empty':x['sites']=[]
  if change=='missing_gate':del x['sites'][0]['proofs']['af_preserved']
  if change=='wrong_bytes':x['sites'][0]['original_instruction_hex']='00000000'
  if change=='wrong_block':x['sites'][0]['skipped_block_sha256']='bad'
  if change=='unproven':x['status']='PENDING'
  if change=='out_of_function':x['sites'][0]['target']='0x1080'
  if change=='duplicate':x['sites'].append(x['sites'][0])
  try:p.patch(source,x,root)
  except (ValueError,KeyError):pass
  else:raise AssertionError(change)
print('PASS_TRANSPORT_ONLY: branch bounds, exact delta, reverse and seven rejection cases; no PF equivalence claim')
