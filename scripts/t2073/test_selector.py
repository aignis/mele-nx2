"""Certificate rejection tests; synthetic bytes never authorize a production site."""
import copy,json
import selector as s
from reverse import reverse
import transport as t
site=dict(function='_fixture',start=4096,end_exclusive=4100,original_hex='01020304');block=bytes.fromhex(site['original_hex']);b=s.binding(site)
c=dict(status='APPROVED_SITE',issuer_task='T2071',elf_sha256=t.BASE_SHA,reader_inventory_sha256='reader',site=b,gates={k:dict(status='PASS',elf_sha256=t.BASE_SHA,site=b,evidence=['proof-location']) for k in s.GATES})
c['gates']['liveness_and_effects'].update(overwrite_before_read_all_paths=['x4','x5','x6','PF','AF'],preserved=['NZCV','SP','x16','x30','other_effects'])
assert s.certificate(c,site,'reader',block)
count=0
for kind in ['status','issuer','elf','inventory','site','liveness','effects']+list(s.GATES):
 x=copy.deepcopy(c)
 if kind=='status':x['status']='PENDING'
 elif kind=='issuer':x['issuer_task']='other'
 elif kind=='elf':x['elf_sha256']='other'
 elif kind=='inventory':x['reader_inventory_sha256']='other'
 elif kind=='site':x['site']['start']+=4
 elif kind=='liveness':x['gates']['liveness_and_effects']['overwrite_before_read_all_paths'].remove('x6')
 elif kind=='effects':x['gates']['liveness_and_effects']['preserved'].remove('SP')
 else:del x['gates'][kind]
 try:s.certificate(x,site,'reader',block)
 except (ValueError,KeyError):count+=1
 else:raise AssertionError(kind)
eq=dict(status='PASS_ISOLATED_RANGE_EQUIVALENCE',base_elf_sha256=t.BASE_SHA,function='_fixture',range=['0x1000','0x1004'],range_sha256=t.sha(block),results=dict(original_jump_pairs=1),compiled_fixture_words=dict(verified=True))
s.equivalence(eq,site,block)
for k in ['function','range','range_sha256','base_elf_sha256']:
 x=copy.deepcopy(eq);x[k]='wrong'
 try:s.equivalence(x,site,block)
 except ValueError:count+=1
 else:raise AssertionError(k)
original=b'0123456789abcdef';modified=b'0123xxxx89abcdef';old=t.BASE_SHA;t.BASE_SHA=t.sha(original)
m=dict(base_elf_sha256=t.BASE_SHA,patched_elf_sha256=t.sha(modified),sites=[dict(file_offset=4,replacement_instruction_hex=b'xxxx'.hex(),original_instruction_hex=b'4567'.hex())]);assert reverse(modified,m)==original
t.BASE_SHA=old
print(json.dumps(dict(status='PASS_CERTIFICATE_AND_REVERSAL_TESTS',rejections=count,synthetic_only=True)))
