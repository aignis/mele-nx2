from pathlib import Path
import json,subprocess,sys
r=Path(__file__).resolve().parents[1];c=sys.argv[1];target='77b-context-ME1' if c=='77b' else '80b-cpu-combined-ME1';o=r/f'out/t{c}';b=r/f'runtime/switch/build-{target}';d=json.loads(Path(f'/home/icasula/e1-t{c}-runtime/out/t874/delivery.json').read_text());runtime=[str(b/x['name']) for x in d['runtime_replacements']]
for name,cmd in [('validate',['python3',str(r/'scripts/check_nro.py'),'/home/icasula/e2-integration-me1/out/nro54-library/libshadps4_videocore_sw2.a',str(b/f'{target}-nx2.elf'),str(r/f'runtime/switch/{target}.nro'),'--cpu-corpus-rsp',d['corpus_rsp'],'--cpu-runtime',*runtime]),('run-link',['python3',str(r/'scripts/t149_check_run_logs.py'),'--elf',str(b/f'{target}-nx2.elf')])]:
 with (o/f'{name}.log').open('w') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
print('CHECKERS_PASS')
