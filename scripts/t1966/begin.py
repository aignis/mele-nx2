from pathlib import Path
import sys,json,re,datetime
R=Path('V:/masseffect/me1-sw2');package=sys.argv[1];deadline=datetime.datetime.fromisoformat(sys.argv[2].replace('Z','+00:00'));now=datetime.datetime.now(datetime.timezone.utc)
assert re.fullmatch(r't1966-[a-z0-9-]+',package)
assert 30<(deadline-now).total_seconds()<=3600, 'explicit authorized deadline within 60 minutes required'
O=R/'out'/package;O.mkdir(exist_ok=True);assert not (O/'task-start.json').exists() and not (O/'game-attempt.launched').exists()
a=dict(task='T1966',start_utc=now.isoformat(),cutoff_utc=deadline.isoformat(),plan='docs/PLAN-RENDIMIENTO.md THOR',hito=97,known_difference=dict(arena=0x100000000,heap_start=0x10001000,heap_end=0x50001000,direct_start=0x50200000,direct_end=0x100000000),switch_unchanged=True)
(O/'task-start.json').write_text(json.dumps(a,indent=2)+'\n')
print('T1966_PACKAGE='+package);print('T1966_DEADLINE_EPOCH='+str(int(deadline.timestamp())))
