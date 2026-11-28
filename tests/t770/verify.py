"""Focused identity and chroma DC provenance checks; no render or decoder code."""
from pathlib import Path
import struct,json,re,hashlib
R=Path(__file__).resolve().parents[2];D=R/'tests/t770/evidence';B=Path('/home/icasula/e3-t751-bink-multiframe/out/t751/candidate-run');Q=B.parent/'repeat-run';receipts={}
def load(name):
 p=B/name;b=p.read_bytes();assert (Q/name).read_bytes()==b
 receipts[name]={'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()};return b
def image(passno,phase,slot,address,shader,w,bits,uid):
 stem=f't740-{passno:02}-{phase}-i{slot}-{address:x}'
 fields=dict(re.findall(r'(\w+)=(\S+)',(B/(stem+'.txt')).read_text()))
 assert int(fields['pass'])==passno and fields['phase']==phase and fields['shader']==shader
 assert int(fields['guest'],16)==address and int(fields['uid'])==uid and int(fields['w'])==w and int(fields['bits'])==bits
 return load(stem+'.gpu')
# Frame identity anchor: entire frame1 final Y/U/V exactly matches tagged external frame1.
ref=Path('/home/icasula/e3-t764-mobipeg/out/t764/reference.yuv').read_bytes();assert len(ref)==6998400*4
assert hashlib.sha256(ref).hexdigest()==json.loads((D/'external.json').read_text())['output_sha256']
y=image(7,'post',1,0x583a0700,'91e6c9d9',2880,8,2)[:4665600]
uv=image(8,'post',1,0x5881bf00,'93159b80',1440,16,4)[:2332800]
assert y==ref[:4665600] and uv[1::2]==ref[4665600:5832000] and uv[0::2]==ref[5832000:6998400]
# Binding chain prevents plane/frame swapping: frame1 output is frame2 motion input0;
# frame2 motion output1 is frame2 reconstruction output0 and final filter output1.
prev=image(10,'pre',0,0x5881bf00,'931fd64a',1440,16,4);assert prev[:2332800]==uv
current=image(10,'post',1,0x59d81800,'931fd64a',1440,16,8)
recon=image(13,'post',0,0x59d81800,'3216031a',1440,16,8)
final=image(17,'post',1,0x59d81800,'93159b80',1440,16,8)
# Previous macroblock14 is flat128 in both channels throughout motion; target15 is intra.
def block(b,x):return [[b[((yy*1440+xx)*2)+c] for yy in range(16) for xx in range(x,x+16)] for c in range(2)]
assert all(set(v)=={128} for v in block(prev,224)+block(current,224))
assert list(current[480:482])==[0,0] and list(recon[480:482])==list(final[480:482])==[64,64]
# Tables contain four DC halfwords per macroblock per plane, plane stride18360 words.
pre=load('t740-10-pre-b1-59fe31c0.gpu');post=load('t740-10-post-b1-59fe31c0.gpu')
predin=load('t740-11-pre-b1-59fbf400.gpu');predout=load('t740-11-post-b1-59fbf400.gpu')
assert len(pre)==73440 and predin[146880:]==post
assert load('t740-13-pre-b1-59fe31c0.gpu')==predout[146880:]
rows=[]
for plane,offset in [('V',0),('U',36720)]:
 def dc(b,mb,extra=0):return list(struct.unpack_from('<4H',b,offset+mb*8+extra))
 assert dc(pre,14)==[0]*4 and dc(post,14)==[512]*4
 assert dc(pre,15)==dc(post,15)==[0xe000]*4
 assert dc(predout,15,146880)==[0xe200]*4
 rows.append(dict(plane=plane,left_macroblock14=dict(pixels=128,expected_DC=1024,before_motion=dc(pre,14),after_motion=dc(post,14)),target15=dict(before_predict=dc(post,15),after_predict=dc(predout,15,146880),residual=0,predicted_DC=512,IDCT_DC=512*8+32,flat_pixel=(512*8+32)>>6)))
trace=json.loads((D/'external.json').read_text())['trace'];tagged=[]
for line in trace:
 if not line.startswith('T770 coeff'):tagged.append(line)
blocks={int(re.search(r'frame=(\d+)',x)[1]):x for x in trace if x.startswith('T770 block')}
assert 'type=0 ' in blocks[2] and all('left'+p+s+'=1024' in blocks[2] for p in ['U','V'] for s in ['1','3'])
assert 'type=1 ' in blocks[3] and not any(x.startswith('T770 skip frame=2 ') for x in trace)
c=next(x for x in trace if x.startswith('T770 coeff frame=2 '));coeff=list(map(int,c.split()[3:]));assert coeff==[8224]+[0]*63
# Negative tests: a next-frame image or interchanged plane identity must fail the same guards.
negative=[]
for args in [(10,'pre',0,0x59d81800,'931fd64a',1440,16,8),(10,'pre',0,0x5881bf00,'93159b80',1440,16,4)]:
 try:image(*args)
 except (AssertionError,FileNotFoundError):negative.append(True)
 else:raise AssertionError('identity guard failed to reject wrong binding/frame')
result=dict(status='LOCALIZED_FIRST_DIVERGENT_INPUT_NOT_ROOT_INSTRUCTION',correction='T768 SKIP attribution invalid: untagged first skip belonged to frame3. Frame2 macro15 is intra DC-only in external decoder AND negative e000 table in captured GPU. Motion output0 at target is untouched intra destination, not a failed SKIP copy.',identity=dict(frame1_full_YUV_exact=True,frame2_reference_same_bytes_and_UID=True,frame2_destination_same_UID_through_reconstruction_and_filters=True,chroma_order='C0=V,C1=U; T768 actual PS descriptors and matrix',external_frame_and_block_type_explicit=True,negative_binding_tests=len(negative)),first_divergent_input='Frame2 motion pass10 writes summary DC512 for macro14 although its reference/current 16x16 chroma pixels are all128 (DC1024 under both decoder and GPU intra scale). This summary is already wrong BEFORE predictor pass11 consumes it for macro15.',rows=rows,reference=dict(frame2_type='intra',left_DC=[1024,1024],coefficients=coeff,stages=[x for x in tagged if 'frame=2 ' in x]),stage_attribution='Pre-existing decoder state from motion/DC-summary pass10, not frame/plane mismatch, prior-frame pixel disagreement, final filtering, IDCT rounding or differing SKIP semantics. Data localizes the discrepancy inside GPU motion/DC-summary path; does not prove which emitted instruction or backend scheduling caused it.',exact_missing='T751 did not dump actual emitted 931fd64a SPIR-V or workgroup intermediates. To assign translation vs execution/synchronization: actual module for this dispatch, per-lane shared values corresponding to prior native module IDs1937/1941/1945/1949, derived1963, accumulator2112+4*(lane>>3) before/after AtomicAnd1968 and AtomicIAdd1972, and values1985/2010 stored to DC table. Preserved native T721 module only guides locations; it is not asserted identical to T751 candidate.',LDS='No LDS expansion, render, runtime change or console operation. Earlier luma synchronization result unchanged; this chroma summary issue is separate until causality is measured.',receipts=receipts)
(D/'diagnosis.json').write_text(json.dumps(result,indent=2));print('PASS: frame2 is intra, frame3 SKIP; first wrong state is macro14 DC512 from pass10, source pixels128 => expected1024. Internal operands absent.')
