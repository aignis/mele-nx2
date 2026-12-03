"""Count emitted A64 static memory mnemonics in the exact 466-member corpus.
Counts describe instructions in assembly, not executed accesses or x86 memory-model equivalence.
python count_accesses.py --corpus <emitted-directory> --output <new-counts.json>
"""
import argparse,collections,hashlib,json,re
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--corpus',required=True);p.add_argument('--output',required=True);a=p.parse_args()
root=Path(a.corpus);recipe=Path(__file__).resolve().parents[2]/'metadata/tasks/T2214/recipe.json'
expected=json.loads(recipe.read_text())['expected_members']
rows=[];total=collections.Counter()
ordinary={'ldr','ldrb','ldrh','ldrsb','ldrsh','ldrsw','ldur','ldurb','ldurh','ldursb','ldursh','ldursw','ldp','ldnp','str','strb','strh','stur','sturb','sturh','stp','stnp'}
ordered={'ldar','ldarb','ldarh','ldapr','ldaprb','ldaprh','stlr','stlrb','stlrh'}
for member in expected:
    source=root/(Path(member).stem+'.s');data=source.read_bytes();c=collections.Counter()
    for line in data.decode().splitlines():
        line=line.split('//',1)[0].strip()
        if not line or line.startswith(('.', '#')) or line.endswith(':'):continue
        match=re.match(r'(?:[A-Za-z_.$][\w.$]*:\s*)?([a-z][a-z0-9]*)\s',line)
        if not match:continue
        op=match.group(1)
        if op in ordinary:kind='ordinary'
        elif op in ordered:kind='ordered_nonatomic'
        elif op.startswith(('ldxr','ldaxr','stxr','stlxr','ldxp','ldaxp','stxp','stlxp','cas','swp','ldadd','ldclr','ldeor','ldset','ldsmax','ldsmin','ldumax','ldumin','stadd','stclr','steor','stset','stsmax','stsmin','stumax','stumin')):kind='atomic'
        elif op in {'dmb','dsb','isb'}:kind='fence'
        else:continue
        c[kind+':'+op]+=1
    total.update(c);rows.append(dict(member=member,source=str(source),sha256=hashlib.sha256(data).hexdigest(),counts=dict(c)))
assert len(rows)==466 and len({x['member'] for x in rows})==466
out=Path(a.output)
with out.open('x',encoding='utf-8',newline='\n') as f:json.dump(dict(objects=466,dispatch='separate support, not counted as guest corpus',scope='Static A64 assembly mnemonics; exclusive retries count each instruction; no dynamic access or concurrency proof',totals=dict(total),rows=rows),f,indent=2);f.write('\n')
print('COUNTED_EXACT_466',dict(total))
