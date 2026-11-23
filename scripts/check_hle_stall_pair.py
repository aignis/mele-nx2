"""Strict additive HLE coverage of STALL pairs; no execution-slot or causal claim."""
import argparse, json, re
from pathlib import Path
from check_stall_pair import compare as stall_compare, groups, require
FIELDS = 'build seq slot valid busy generation lifetime identity site depth route event event_identity event_site event_depth event_route'.split()
HEX = {'identity','site','event_identity','event_site'}
PAYLOAD = FIELDS[5:]

def hle_groups(data, build):
 base = groups(data, build); result = {}; active = None; ended = False; history = {}
 for line in data.decode('utf-8', errors='strict').splitlines():
  if line.startswith('STALL_SAMPLE '):
   active = int(re.search(r' seq=(\d+)', line)[1]); result[active] = {}; ended = False
  elif line.startswith('STALL_END '): ended = True
  elif line.lstrip().startswith('HLE_STATE'):
   tokens = line.split(); require(tokens[0] == 'HLE_STATE', 'invalid HLE prefix')
   pairs = [t.split('=',1) for t in tokens[1:]]
   require(all(len(p)==2 for p in pairs) and [p[0] for p in pairs] == FIELDS, 'HLE schema')
   raw = dict(pairs); require(raw.pop('build') == build, 'HLE build')
   row = {}
   for key, value in raw.items():
    pattern = r'0x[0-9a-f]+' if key in HEX else (r'-?\d+' if key=='slot' else r'\d+')
    require(re.fullmatch(pattern,value), 'HLE number'); row[key]=int(value,16 if key in HEX else 10)
   require(active is not None and not ended and row['seq']==active, 'orphan HLE sequence')
   slot=row['slot']; require(-1<=slot<=47 and slot not in result[active], 'HLE slot duplicate/range')
   require(row['valid'] in (0,1) and row['busy'] in (0,1) and not(row['valid'] and row['busy']), 'HLE flags')
   if not row['valid']:
    require(all(row[k]==0 for k in PAYLOAD), 'busy/unknown nonzero payload')
   else:
    require(row['generation']>0 and row['generation']%2==0 and row['lifetime']>0, 'HLE generation/lifetime')
    require(row['route']<=5 and row['event_route']<=5 and 1<=row['event']<=5, 'HLE event/route')
    require(row['depth']>0 or all(row[k]==0 for k in ('identity','site','route')), 'inactive HLE payload')
    if row['event'] in (1,5): require(row['depth']==0, 'reset/retire active')
    if row['event'] in (2,3):
     require(row['depth']>0 and all(row[k]==row['event_'+k] for k in ('identity','site','depth','route')), 'enter/resolve event')
    old=history.get(slot)
    if old:
     require(row['generation']>=old['generation'] and row['lifetime']>=old['lifetime'], 'HLE regression')
     if row['generation']==old['generation']: require(all(row[k]==old[k] for k in PAYLOAD), 'same generation changed')
     if row['lifetime']>old['lifetime']: require(row['generation']>old['generation'], 'lifetime without publication')
    history[slot]=row
   result[active][slot]=row
 for group in base:
  require(set(result[group['sample']['seq']])==set(range(-1,48)), 'incomplete HLE group')
 return result

def compare(first, second, build, run_label):
 report=stall_compare(first,second,build,run_label)
 hle_groups(first,build); states=hle_groups(second,build)
 selected=[states[g['sample']['seq']] for g in report['groups']]
 unavailable=[{'sample':report['groups'][i]['sample']['seq'],'slot':s,'state':'busy' if r['busy'] else 'unknown'} for i,rows in enumerate(selected) for s,r in rows.items() if not r['valid']]
 report.update(status='HLE_STALL_PAIR_UNKNOWN' if unavailable else 'COMPLETE_HLE_STALL_PAIR',
  hle_states=selected, unavailable=unavailable, executing_slot=None,
  interpretation='Active HLE may be suspended; executing slot is unobserved. HLE records occur after STALL tick_end and before trailer tick. Crumb slot is historical, not current. No PC, global atomicity, activity-to-cause inference or whole-run PASS.')
 return report

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('first',type=Path);p.add_argument('second',type=Path);p.add_argument('--build-id',required=True);p.add_argument('--run-label',required=True);a=p.parse_args()
 try:
  r=compare(a.first.read_bytes(),a.second.read_bytes(),a.build_id,a.run_label);print(json.dumps(r,indent=2));p.exit(1 if r['unavailable'] else 0)
 except (ValueError,UnicodeError) as e:p.exit(1,'HLE_STALL_PAIR_UNKNOWN '+str(e)+'\n')
