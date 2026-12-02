"""Fail-closed, reversible one-word patch transport for the isolated F1a pilot.
This tool validates binary identity and proof references, not semantic proof itself.
No eligible site manifest exists until T2059 has delivered and its proofs are reviewed.
"""
import argparse,hashlib,json,pathlib,struct
BASE_SHA='1e1423ff8439778ffc352dfd0a40b4fc495974fdfdf2281ceb07837b992e5981'
REQUIRED=('pf_flow','unknown_indirect_exclusion','x4_dead_all_paths','x6_dead_all_paths','nzcv_preserved','af_preserved','other_effects_preserved')
def sha(b):return hashlib.sha256(b).hexdigest()
def branch(address,target):
 delta=target-address
 if address%4 or target%4 or delta<=0 or delta>=(1<<27):raise ValueError('Invalid forward B displacement')
 return struct.pack('<I',0x14000000|((delta//4)&0x3ffffff))
def segments(b):
 if b[:6]!=b'\x7fELF\x02\x01' or struct.unpack_from('<H',b,18)[0]!=183:raise ValueError('Expected little-endian AArch64 ELF64')
 off=struct.unpack_from('<Q',b,32)[0];size,n=struct.unpack_from('<HH',b,54)
 return [struct.unpack_from('<IIQQQQQQ',b,off+i*size) for i in range(n)]
def mapped(b,address,size):
 for p in segments(b):
  if p[0]==1 and p[1]&1 and p[3]<=address and address+size<=p[3]+p[5]:return p[2]+address-p[3]
 raise ValueError('Range outside file-backed executable segment')
def patch(source,proof,proof_root):
 if sha(source)!=BASE_SHA or proof['base_elf_sha256']!=BASE_SHA:raise ValueError('Not the exact accepted F1a ELF')
 if proof.get('status')!='REVIEWED_SITE_PROOFS' or not proof.get('sites'):raise ValueError('No reviewed eligible sites')
 output=bytearray(source);records=[];used=set()
 for s in proof['sites']:
  address=int(s['address'],0);target=int(s['target'],0);start=int(s['function_start'],0);end=int(s['function_end'],0)
  if not start<=address<target<end:raise ValueError('Site and destination must remain in one proven function')
  if address in used:raise ValueError('Duplicate patch word')
  used.add(address);offset=mapped(source,address,target-address);block=source[offset:offset+target-address]
  if sha(block)!=s['skipped_block_sha256'] or block[:4].hex()!=s['original_instruction_hex']:raise ValueError('Original site bytes changed')
  refs={}
  for gate in REQUIRED:
   item=s['proofs'][gate];path=(proof_root/item['file']).resolve()
   if not path.is_relative_to(proof_root.resolve()):raise ValueError('Proof path escapes proof root')
   if sha(path.read_bytes())!=item['sha256'] or not item.get('locator'):raise ValueError('Missing or changed proof evidence')
   refs[gate]=item
  replacement=branch(address,target);output[offset:offset+4]=replacement
  records.append(dict(address=hex(address),file_offset=offset,target=hex(target),original_instruction_hex=block[:4].hex(),replacement_instruction_hex=replacement.hex(),skipped_block_sha256=sha(block),function=s['function'],proofs=refs))
 # Enforce an exact one-instruction delta per site and prove byte-for-byte reversal.
 reverse=bytearray(output)
 for r in records:reverse[r['file_offset']:r['file_offset']+4]=bytes.fromhex(r['original_instruction_hex'])
 if bytes(reverse)!=source:raise ValueError('Reverse manifest failed')
 allowed={r['file_offset']+i for r in records for i in range(4)}
 if any(x!=y and i not in allowed for i,(x,y) in enumerate(zip(source,output))):raise ValueError('Unexpected byte change')
 return bytes(output),dict(schema_version=1,task='T2060',base_elf_sha256=sha(source),patched_elf_sha256=sha(output),proof_manifest_sha256=sha(json.dumps(proof,sort_keys=True).encode()),site_count=len(records),sites=records,reversible=True,ready_for_NRO=False,limits=['Proof references checked for identity; semantic eligibility requires separate review and equivalence banks.','No NRO, check_nro, ISA or THOR-2 verdict implied.'])
def main():
 p=argparse.ArgumentParser();p.add_argument('--base',type=pathlib.Path,required=True);p.add_argument('--proof',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args()
 if a.out.exists():raise ValueError('Refuse to overwrite any artifact')
 source=a.base.read_bytes();proof=json.loads(a.proof.read_text());result,manifest=patch(source,proof,a.proof.parent)
 a.out.parent.mkdir(parents=True,exist_ok=True)
 with a.out.open('xb') as f:f.write(result)
 a.out.with_suffix(a.out.suffix+'.patch.json').write_text(json.dumps(manifest,indent=2))
 print('PATCH_TRANSPORT_ONLY',manifest['site_count'])
if __name__=='__main__':main()
