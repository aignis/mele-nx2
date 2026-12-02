"""Connect conservative inventories to individually approved site certificates. Default: zero patches."""
from pathlib import Path
import argparse,json,hashlib,struct
import transport as t
GATES=('pf_flow','exclusions','entries','liveness_and_effects')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def binding(site):return {k:site[k] for k in ('function','start','end_exclusive','original_hex')}
def certificate(cert,site,reader_sha,block):
 if cert.get('status')!='APPROVED_SITE' or cert.get('issuer_task')!='T2071':raise ValueError('Missing explicit Investigator approval')
 if cert.get('elf_sha256')!=t.BASE_SHA or cert.get('reader_inventory_sha256')!=reader_sha:raise ValueError('Certificate bound to different ELF/inventory')
 if cert.get('site')!=binding(site) or bytes.fromhex(site['original_hex'])!=block:raise ValueError('Wrong site/range/bytes')
 for name in GATES:
  gate=cert['gates'][name]
  if gate.get('status')!='PASS' or gate.get('elf_sha256')!=t.BASE_SHA or gate.get('site')!=binding(site) or not gate.get('evidence'):raise ValueError('Absent or unbound gate: '+name)
 live=cert['gates']['liveness_and_effects']
 if set(live.get('overwrite_before_read_all_paths',[]))!={'x4','x5','x6','PF','AF'}:raise ValueError('Missing per-site liveness')
 if not set(['NZCV','SP','x16','x30','other_effects'])<=set(live.get('preserved',[])):raise ValueError('Incomplete effect preservation')
 return True

def equivalence(eq,site,block):
 if eq.get('status')!='PASS_ISOLATED_RANGE_EQUIVALENCE' or eq.get('base_elf_sha256')!=t.BASE_SHA:raise ValueError('Unbound equivalence')
 if eq.get('function')!=site['function'] or eq.get('range')!=[hex(site['start']),hex(site['end_exclusive'])] or eq.get('range_sha256')!=t.sha(block):raise ValueError('Equivalence cannot be extrapolated to another range')
 if not eq.get('results',{}).get('original_jump_pairs') or not eq.get('compiled_fixture_words',{}).get('verified'):raise ValueError('Incomplete equivalence')

def select(base,baseline,latest,validation,eqfile):
 data=Path(base).read_bytes()
 if t.sha(data)!=t.BASE_SHA:raise ValueError('Not exact F1a')
 old=load(baseline);new=load(latest);val=load(validation)
 for r in [old,new]:
  if r['summary']['elf_sha256']!=t.BASE_SHA:raise ValueError('Inventory artifact mismatch')
 for n,h in val['files'].items():
  if sha(Path(validation).parent/n)!=h:raise ValueError('T2071 evidence changed: '+n)
 if val['task']!='T2071' or new['summary']['task']!='T2071':raise ValueError('Wrong Investigator delivery')
 summary=new['summary'];approved=summary['approved_sites']
 if len(approved)!=summary['approved_site_count'] or len(approved)!=val['approved_sites']:raise ValueError('Approval count mismatch')
 # T2070 is relevant solely to this exact candidate, including its original bytes.
 candidate=summary['candidate'];start=candidate['start'];end=candidate['end_exclusive'];off=t.mapped(data,start,end-start);block=data[off:off+end-start]
 if block.hex()!=candidate['original_hex']:raise ValueError('Candidate bytes do not match F1a')
 eq=load(eqfile);equivalence(eq,candidate,block)
 for n,h in eq['evidence_sha256'].items():
  if sha(Path(eqfile).parent/n)!=h:raise ValueError('Equivalence evidence changed: '+n)
 selected=[]
 for site in approved:
  if site.get('status')!='APPROVED' or site.get('belongs_to_exclusion') is not False:raise ValueError('Excluded/unapproved site')
  off=t.mapped(data,site['start'],site['end_exclusive']-site['start']);block=data[off:off+site['end_exclusive']-site['start']]
  # Certificates and banks must be explicit artifacts, never inferred from a pattern match.
  root=Path(latest).parent.resolve();cp=(root/site['selection_certificate']['file']).resolve()
  if not cp.is_relative_to(root) or sha(cp)!=site['selection_certificate']['sha256']:raise ValueError('Missing/changed certificate')
  certificate(load(cp),site,sha(latest),block)
  bank=(root/site['equivalence']['file']).resolve()
  if not bank.is_relative_to(root) or sha(bank)!=site['equivalence']['sha256']:raise ValueError('Missing/changed site bank')
  beq=load(bank);equivalence(beq,site,block)
  for n,h in beq['evidence_sha256'].items():
   if sha(bank.parent/n)!=h:raise ValueError('Site equivalence evidence changed')
  selected.append(site)
 return dict(task='T2073',status='ZERO_APPROVED_NO_CANDIDATE' if not selected else 'APPROVED_SITES_PENDING_COMPOSITION',ready=False,candidate_created=False,base_elf_sha256=t.BASE_SHA,baseline_inventory_sha256=sha(baseline),latest_inventory_sha256=sha(latest),validation_sha256=sha(validation),equivalence_sha256=sha(eqfile),approved_site_count=len(selected),approved_sites=selected,excluded_functions=summary['exclusion_function_count'],remaining_witness=summary['wildcard_exclusion_witness'],isolated_equivalence_not_authorization=True,required_gates=list(GATES),reproduction=['python scripts/t2073/selector.py --base <F1a-ELF> --baseline <t2069/readers.json> --latest <t2071/readers.json> --validation <t2071/validation.json> --equivalence <t2070/verification.json> --out <result.json>'],next_steps=['Require per-site certificates and same-range equivalence before patching.','Only then use transport.patch with reviewed certificates, preserve manifest and originals; reverse via reverse.py.','E2 composition, check_nro/ISA and THOR-2 remain separate gates.'])
def main():
 p=argparse.ArgumentParser()
 for n in ('base','baseline','latest','validation','equivalence','out'):p.add_argument('--'+n,type=Path,required=True)
 p.add_argument('--patch-out',type=Path)
 a=p.parse_args();r=select(a.base,a.baseline,a.latest,a.validation,a.equivalence);a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(r,indent=2))
 if a.patch_out:
  if not r['approved_sites']:raise ValueError('Zero approved sites: no candidate may be created')
  root=a.latest.parent;sites=[]
  for site in r['approved_sites']:
   refs={k:dict(file=site['selection_certificate']['file'],sha256=site['selection_certificate']['sha256'],locator='gates') for k in t.REQUIRED}
   sites.append(dict(address=hex(site['start']),target=hex(site['end_exclusive']),function=site['function'],function_start=hex(site['function_entry']),function_end=hex(site['function_end']),original_instruction_hex=site['original_hex'][:8],skipped_block_sha256=t.sha(bytes.fromhex(site['original_hex'])),proofs=refs))
  result,manifest=t.patch(a.base.read_bytes(),dict(base_elf_sha256=t.BASE_SHA,status='REVIEWED_SITE_PROOFS',sites=sites),root)
  with a.patch_out.open('xb') as f:f.write(result)
  a.patch_out.with_suffix('.patch.json').write_text(json.dumps(manifest,indent=2))
 print(r['status'],r['approved_site_count'])
if __name__=='__main__':main()
