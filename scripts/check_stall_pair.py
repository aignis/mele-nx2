"""Validate two append-only snapshots of one diagnostic run; never validates visuals."""
import argparse, hashlib, json, re
from pathlib import Path
from check_combined_game_log import validate

SCHEMAS = {
 'SAMPLE': 'build seq tick_begin tick_end tick_hz runtime_handle cpu_rc cpu_ticks blocks worker_valid worker_busy worker_seq worker_flip worker_mark worker_wall_ns worker_result'.split(),
 'SLOT': 'build seq slot blocks last_indirect'.split(),
 'END': 'build seq io_ok tick'.split(),
}

def require(condition, message):
 if not condition: raise ValueError(message)

def groups(data, build):
 text = data.decode('utf-8', errors='strict')
 validate(text, build)  # unique boot/context, strict formatting and progress
 lines = text.splitlines(); result = []; active = None; seq = 0; previous = None
 for index, line in enumerate(lines):
  if line.startswith('COMBINED_PROGRESS '):
   row = tuple(map(int, re.search(r'hle=(\d+) switches=(\d+) submitflip=(\d+)', line).groups()))
   # A group is delimited by its trailer, then by the next UI progress line.
   if active is not None and 'end' in active:
    require(row == active['progress'], 'progress changed adjacent to group')
    active['next_progress_line'] = index + 1; result.append(active); active = None
   previous = (row, index + 1)
  if not line.lstrip().startswith('STALL_'): continue
  tokens = line.split(); kind = tokens[0].removeprefix('STALL_')
  require(kind in SCHEMAS, 'unknown STALL record')
  require(all('=' in token for token in tokens[1:]), 'incomplete STALL field')
  pairs = [token.split('=', 1) for token in tokens[1:]]
  require([x[0] for x in pairs] == SCHEMAS[kind], 'missing/duplicate/reordered STALL fields')
  fields = dict(pairs); require(fields.pop('build') == build, 'mixed STALL identity')
  values = {}
  for key, value in fields.items():
   pattern = r'0x[0-9a-f]+' if key in ('cpu_rc', 'runtime_handle', 'last_indirect') else (r'-?\d+' if key in ('slot', 'worker_result') else r'\d+')
   require(re.fullmatch(pattern, value), 'invalid STALL number')
   values[key] = int(value, 16 if value.startswith('0x') else 10)
  if kind == 'SAMPLE':
   require(active is None and values['seq'] == seq + 1 and previous is not None, 'missing trailer, sequence gap or preceding progress')
   seq = values['seq']; active = {'sample': values, 'slots': {}, 'progress': previous[0], 'previous_progress_line': previous[1], 'sample_line': index + 1}
  else:
   require(active is not None and 'end' not in active and values['seq'] == active['sample']['seq'], 'orphan/duplicate STALL record')
   if kind == 'SLOT':
    slot = values['slot']; require(-1 <= slot <= 62 and slot not in active['slots'] and values['blocks'] > 0, 'invalid/duplicate slot')
    active['slots'][slot] = values
   else:
    sample = active['sample']; require(values['io_ok'] == 1, 'group IO failed')
    require(sample['tick_hz'] > 0 and sample['tick_begin'] <= sample['tick_end'] <= values['tick'], 'invalid sample clocks')
    require(sum(v['blocks'] for v in active['slots'].values()) == sample['blocks'], 'missing slots or inconsistent block sum')
    active['end'] = values; active['end_line'] = index + 1
 # A trailing unbracketed group is incomplete for this comparison, even if its trailer exists.
 require(active is None, 'unfinished or unbracketed group; retrieve again after next heartbeat')
 require(result, 'no complete groups')
 return result

def compare(first, second, build, run_label):
 require(re.fullmatch(r'[A-Za-z0-9_.-]+', run_label), 'invalid external run label')
 require(len(second) > len(first) and second.startswith(first), 'snapshots are not a strict append-only prefix pair')
 a, b = groups(first, build), groups(second, build)
 left, right = a[-1], b[-1]; x, y = left['sample'], right['sample']
 require(y['seq'] > x['seq'], 'no new group in second snapshot')
 require(x['tick_hz'] == y['tick_hz'], 'clock frequency changed')
 require(y['tick_begin'] - left['end']['tick'] >= 15 * x['tick_hz'], 'groups less than 15 seconds apart')
 require(left['progress'] == right['progress'], 'not the same plateau')
 for group in b:
  if x['seq'] <= group['sample']['seq'] <= y['seq']: require(group['progress'] == left['progress'], 'progress changed between selected groups')
 for sample in (x, y):
  require(sample['runtime_handle'] != 0 and sample['cpu_rc'] == 0, 'CPU unknown; no classification')
  require(sample['worker_busy'] == 0 and sample['worker_valid'] == 1, 'worker unknown/busy; no classification')
  require(sample['worker_mark'] in range(4) and sample['worker_seq'] > 0, 'unknown worker mark')
 require(x['runtime_handle'] == y['runtime_handle'], 'runtime handle changed')
 require(y['cpu_ticks'] >= x['cpu_ticks'] and y['blocks'] >= x['blocks'] and y['worker_seq'] >= x['worker_seq'], 'counter regression')
 delta = y['cpu_ticks'] - x['cpu_ticks']
 return {'status': 'COMPLETE_STALL_PAIR', 'build': build, 'external_run_label': run_label,
  'run_binding': 'one boot/context and byte-prefix continuity; label is external, not a kernel run ID',
  'first_sha256': hashlib.sha256(first).hexdigest(), 'second_sha256': hashlib.sha256(second).hexdigest(),
  'groups': [left, right], 'elapsed_min_seconds': (y['tick_begin'] - left['end']['tick']) / x['tick_hz'],
  'delta_cpu_ticks': delta, 'delta_blocks': y['blocks'] - x['blocks'],
  'observation': 'runtime CPU increment observed' if delta else 'no runtime CPU increment observed',
  'limits': 'sequential non-atomic samples; SD IO may perturb; CPU ticks unvalidated on Horizon; last_indirect is not PC; worker mark is not OS state; no causal, visual or whole-game PASS'}

if __name__ == '__main__':
 p = argparse.ArgumentParser(); p.add_argument('first', type=Path); p.add_argument('second', type=Path); p.add_argument('--build-id', required=True); p.add_argument('--run-label', required=True); a = p.parse_args()
 try: print(json.dumps(compare(a.first.read_bytes(), a.second.read_bytes(), a.build_id, a.run_label), indent=2))
 except (ValueError, UnicodeError) as e: p.exit(1, 'STALL_PAIR_UNKNOWN ' + str(e) + '\n')
