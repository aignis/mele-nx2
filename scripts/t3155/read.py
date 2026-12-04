"""Inspect reusable CP streams without inventing cross-stream identity.
python scripts/t3155/read.py RUN_DIRECTORY OUTPUT.json
A future producer adapter must supply persisted joint identity before eligibility.
"""
import hashlib,importlib.util,json,sys
from pathlib import Path
p=Path(__file__).parents[1]/'t3129/analyze.py';s=importlib.util.spec_from_file_location('cp_segments',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)

def read(run):
    out=dict(eligible=False,status='INCOMPLETE_JOINT_CAPTURE',streams=[],missing=['persisted common mark/generation/build/run identity across streams','recorded mapping from local CP frames to published present IDs','main CPU/wall deltas at the same frame cuts','T3150 wait-prefix adapter pending','scene/save/camera/settings/diagnostic receipt','final candidate visible-state bank image'])
    for suffix in ('segments.json','profile.json','cpu.json'):
        files=sorted(Path(run).rglob('*.'+suffix))
        if not files:out['missing'].append('missing '+suffix)
        for path in files:
            data=json.loads(path.read_text(encoding='utf-8-sig'))
            row=dict(file=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),kind=suffix)
            if suffix=='segments.json':row['observed']=m.analyze(data)
            elif suffix=='profile.json':
                if data['schema']!=2:raise ValueError('unsupported profile schema')
                row['observed']=data
                for f in data['frames']:
                    for key in ('packets','draws','state_changes','pipelines_created'):
                        if f[key]!=sum(t[key] for t in data['ticket_counts'] if t['frame']==f['frame']):raise ValueError('profile ticket/frame counter mismatch')
                if any(t['ticket']==0 for t in data['ticket_counts']):out['missing'].append('unattributed ticket0 counts in '+path.name)
                if data['lost_detail_chunks'] or data['unattributed_table_ns']:out['missing'].append('profile loss/unattributed wall in '+path.name)
                if data['metadata']['mode'] in (5,6):out['missing'].append('mode skips opcode selection in '+path.name)
            else:
                if data['schema']!=1:raise ValueError('unsupported CPU schema')
                row['observed']=data
                if data['read_failures'] or data['dropped_observation_records'] or data['outstanding_samples']:out['missing'].append('invalid/lost/open CPU samples in '+path.name)
            out['streams'].append(row)
    out['limits']='Individual observed streams only. No join by path, ticket alone, or local frame alone. Sampled opcode CPU is not total CP CPU; CP wall includes blocking. Unknowns remain unknown.'
    return out

if __name__=='__main__':
    result=read(sys.argv[1]);Path(sys.argv[2]).write_text(json.dumps(result,indent=2)+'\n');print(result['status'],len(result['streams']),'streams')
