from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
model=O.parent/'tso-fallthrough-model.json';j=json.loads(model.read_text());shapes=j['semantics']['shapes']
A=['.arch armv8.5-a+rcpc','.text'];B=['.arch armv8.5-a+rcpc','.text'];table=[];manifest=[]
for si,shape in enumerate(shapes):
 d,n,s,bits=shape
 for rd in [14,16,17,20]:
  stem=f's{si}r{rd}';entry={}
  w=f'w{rd}';x=f'x{rd}';dst=x if bits==64 else w
  plain=(('ldrsh' if n==2 else 'ldrsw')+' '+dst if s else ('ldrh '+w if n==2 else 'ldr '+dst)) if d=='load' else ('strh '+w if n==2 else 'str '+dst)
  ordered=(('ldaprh '+w if n==2 else 'ldapr '+(w if s else dst)) if d=='load' else ('stlrh '+w if n==2 else 'stlr '+dst))
  ext=('sxth '+dst+', '+w) if n==2 else ('sxtw '+x+', '+w)
  for mode in ['old','new','island','lost_fence','wrong_cond','lost_sign','lost_route','wrong_island']:
   name=stem+'_'+mode;ops={};records=[]
   def emit(target,key,ins):
    label=name+'_'+key
    target.extend(['.global '+label,label+':',' '+ins]);ops[key]=label;records.append({'key':key,'label':label,'instruction':ins})
   A.extend(['.global '+name,'.type '+name+',%function',name+':'])
   emit(A,'add',f'add x7,x16,#{n-1}');emit(A,'eor','eor x7,x7,x16')
   slow=name+'_slow';fast=name+'_host';done=name+'_done';isle=name+'_I'
   if mode=='old':
    emit(A,'test','tbz w7,#4,'+fast)
    target=A
   else:
    emit(A,'test',('tbz' if mode=='wrong_cond' else 'tbnz')+' w7,#4,'+(fast if mode=='lost_route' else isle if mode in ['island','wrong_island'] else slow))
    target=B
   def slowblock(target):
    target.extend(['.global '+slow,slow+':'])
    if d=='store': emit(target,'fence','nop' if mode=='lost_fence' else 'dmb ish')
    emit(target,'plain',plain+', [x28,x16]')
    if d=='load': emit(target,'fence','nop' if mode=='lost_fence' else 'dmb ishld')
    emit(target,'return','b '+done)
   if mode=='old': slowblock(A)
   emit(A,'host','add x7,x28,x16');emit(A,'ordered',ordered+', [x7]')
   if s: emit(A,'sign','nop' if mode=='lost_sign' else ext)
   emit(A,'done','ret');A.append('.size '+name+',.-'+name)
   if mode!='old': slowblock(B)
   if mode in ['island','wrong_island']:
    B.extend(['.global '+isle,isle+':',' b '+(done if mode=='wrong_island' else slow)])
   entry[mode]={'name':name,'ops':ops}
   manifest.append({'shape':shape,'rd':rd,'mode':mode,'name':name,'ops':records,'island':isle if mode in ['island','wrong_island'] else None})
  table.append({'shape':shape,'rd':rd,'entries':entry})
A+=['.section .note.GNU-stack,"",%progbits'];B+=['.section .note.GNU-stack,"",%progbits']
(O/'original-candidate.S').write_text('\n'.join(A)+'\n');(O/'slow-islands.S').write_text('\n'.join(B)+'\n')
h=['typedef void (*Fn)(void);','struct Row { int load,n,sign,bits,rd; Fn fn[8]; Fn interior[3][10]; };','struct PC { uintptr_t pc; int op,mode,row; };']
keys=['add','eor','test','host','ordered','sign','plain','fence','return','done'];modes=['old','new','island','lost_fence','wrong_cond','lost_sign','lost_route','wrong_island']
for row in table:
 for mode in modes:
  v=row['entries'][mode];h.append('extern void '+v['name']+'(void);')
  for label in v['ops'].values(): h.append('extern void '+label+'(void);')
h+=['static struct Row rows[]={']
for row in table:
 d,n,s,b=row['shape'];ent=row['entries'];fns=','.join(ent[m]['name'] for m in modes)
 interiors=','.join('{'+','.join(ent[m]['ops'].get(k,'0') for k in keys)+'}' for m in modes[:3])
 h.append('{'+f'{int(d=="load")},{n},{int(s)},{b},{row["rd"]},'+'{'+fns+'},{'+interiors+'}},')
h+=['};','static struct PC pcs[]={']
for ri,rec in enumerate(manifest):
 for op in rec['ops']:
  if op['key'] in ['plain','ordered']: h.append('{(uintptr_t)'+op['label']+','+str(1 if op['key']=='plain' else 2)+','+str(ri%8)+','+str(ri//8)+'},')
h+=['};'];(O/'tables.h').write_text('\n'.join(h)+'\n')
(O/'generation.json').write_text(json.dumps({'model_sha256':hashlib.sha256(model.read_bytes()).hexdigest(),'forms':shapes,'variants':manifest,'rows':len(table),'keys':keys,'modes':modes,'sample_reference':'../tso-diamond-contract/emitter-reference.txt','ABI_reference':'../arm64-dead-nzcv-bank/bank.py and ../packed-cache-asm/state.S; adapted capture/restore pattern, no runtime dependency'},indent=2)+'\n')
print('generated',len(table),'rows',len(manifest),'functions')
