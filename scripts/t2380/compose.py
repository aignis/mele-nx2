"""Seal local R-return ordering; producer exclusion remains an independent gate."""
import argparse,collections,hashlib,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'t2357'))
from barriers import apply,digest,DRAW_CURSOR_ADD

def body(text,pc):
    m=re.search(r'^    // 0x'+format(pc,'x')+r': [^\n]*\n',text,re.M)
    assert m,hex(pc)
    tail=text[m.end():];end=re.search(r'^(?:    // 0x|L_fn_|\.globl|_fn_)',tail,re.M)
    return (tail[:end.start()] if end else tail).rstrip('\n')+'\n'

def main(root,out):
    out.mkdir(parents=True,exist_ok=True)
    image=(root/'out/wt-yield/out/lift/guest_image.bin').read_bytes()
    assert digest(image)=='f0ebd7260812d4a0e9eab4b81b6c76ba2743bd320ee1803ff2f3b7f90aa6563a'
    xref=root/'out/t2363-draw-order/xrefs.json'
    refs=[x for x in json.loads(xref.read_text()) if x['target']=='0x27477b8' and not x['op'].startswith('MOV [')]
    assert len(refs)==912 and len({x['pc'] for x in refs})==912
    groups=collections.defaultdict(list)
    for r in refs:groups[r['source'].replace('\\','/')].append(r)
    groups['out/t2354-f41/emitted/code_174/code_174.s'].append(dict(pc='0x8fd777',bytes='4901442410',publish=True))
    results=[];comparison=[]
    for relative,items in sorted(groups.items()):
        src=(root/relative).read_bytes();text=src.decode();sites=[]
        ordered=(root/relative.replace('t2354-f41','t2328-af-variant')).read_text()
        for r in items:
            pc=int(r['pc'],16);role='publish' if r.get('publish') else 'observe'
            raw=bytes.fromhex(r['bytes']);assert image[pc:pc+len(raw)]==raw
            old=body(ordered,pc);new=body(text,pc)
            if role=='observe':
                assert 'ldapr ' in old and 'dmb ishld' in old
                assert 'dmb ' not in new and 'ldr ' in new
            else:
                assert 'stlr x17' in old and 'dmb ish' in old
                assert new==DRAW_CURSOR_ADD
            comparison.append(dict(pc=hex(pc),role=role,F3_AF=old,F4=new))
            sites.append(dict(id='R_'+format(pc,'x'),role=role,pc=hex(pc),guest_hex=raw.hex(),
                non_crossing_16byte=True,lowering=new,**({'kind':'draw_cursor_add'} if role=='publish' else {})))
        contract=dict(status='reviewed',scope='ME1',pairs=[x['id'] for x in sites],
            producer_consumer_paths='Run 0x8fd680 executes and destroys each command before ADD R at 0x8fd777; direct producers observe global R=0x27477b8 before admission.',
            ownership_and_reuse='Local memory-order contract only. R owned by Run; descriptor stride64, R offset16, base0x27477a8, so R=0x27477b8 is 8-byte aligned. No producer ownership/exclusion claim; concurrent reservation safety remains an independent unresolved gate.',
            observation_controls_payload='Admission R==W or R<start or R>end gates reuse; observation barriers restore F3 ordering including subsequent reads. Control dependencies alone order stores, not arbitrary following reads. Candidate uses the existing full-DMB mechanism conservatively without claiming a globally minimal instruction count.',
            coverage_limits='913 local sites only: one return ADD and 912 direct RIP R loads. Indirect producer aliasing and producer exclusion not proven. No whole-game eligibility. Wrap stores already follow original MFENCE; payload to W fences unchanged. Backing storage is not freed. Synchronous callback CPU accesses only; asynchronous GPU completion is outside this contract.')
        cb=(json.dumps(contract,indent=2)+'\n').encode()
        plan=dict(version=2,tso=False,assembly_sha256=digest(src),image_sha256=digest(image),contract_sha256=digest(cb),sites=sites)
        patched,receipt=apply(src,image,plan,cb)
        assert len(receipt['sites'])==len(sites)
        # Removing only inserted annotations must reproduce every original instruction byte.
        stripped=re.sub(rb'    // T2357 R_[0-9a-f]+ (?:publish|observe)\n    dmb ish\n',b'',patched)
        assert stripped==src
        name=Path(relative).stem;dest=out/name;dest.mkdir(exist_ok=True)
        for file,data in [('patched.s',patched),('contract.json',cb),('plan.json',(json.dumps(plan,indent=2)+'\n').encode()),('receipt.json',(json.dumps(receipt,indent=2)+'\n').encode())]:(dest/file).write_bytes(data)
        results.append(dict(source=relative,source_sha256=digest(src),output=str((dest/'patched.s').relative_to(root)),output_sha256=digest(patched),sites=len(sites)))
    # Four wrap transitions reset R only after the W-observation MFENCE in the same straight-line path.
    source=(root/'out/t2354-f41/emitted/code_174/code_174.s').read_text()
    wraps=[]
    for fence,pc,raw in [(0x8fd714,0x8fd732,'49894c2410'),(0x8fd812,0x8fd830,'49894c2410'),(0x8fd896,0x8fd8bc,'49894c2410'),(0x8fd912,0x8fd930,'49894c2410')]:
        assert 'dmb ish' in body(source,fence)
        assert image[pc:pc+5].hex()==raw
        assert 'str x21, [x28, x16]' in body(source,pc)
        wraps.append(dict(fence=hex(fence),store=hex(pc),reason='Existing original full MFENCE orders prior command completion before wrap R reset; no extra barrier.'))
    result=dict(task='T2380',status='PASS_LOCAL_ORDER_COMPOSITION_ONLY',sites=913,observations=912,return_add=1,groups=results,wraps=wraps,
        xrefs_sha256=digest(xref.read_bytes()),image_sha256=digest(image),
        prerequisites=['producer guards/exclusion from investigator','4.3 full stress and composition gates before relaxed game or SD'],
        limits=['No producer uniqueness or serialization introduced','Observation barriers conservatively restore F3 local order; subset may be removable after path/dependency proof','No Thor, performance or hardware weak-memory acceptance'])
    (out/'comparison.json').write_text(json.dumps(comparison,indent=2)+'\n')
    (out/'composition.json').write_text(json.dumps(result,indent=2)+'\n')
    print('PASS local-order composition:',len(results),'files, 913 barriers, 4 preserved wrap paths')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();main(a.root,a.out)
