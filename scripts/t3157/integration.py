from pathlib import Path
import subprocess
G=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git']
s=subprocess.check_output(G+['show','3b6aef24:scripts/t3147/test.py'],text=True).lstrip('\ufeff').replace('t3147','t3157')
s=s.replace('t3157_capture.h','t3147_capture.h')
s=s.replace('T3018::Packet packet(0,0xc0001000);', '''T3018::Packet packet(0,0xc0001000);{T3018::Packet child(0,0xc0002000);{T3157::Scope drawing(T3157::Draw,0,257,7,0,1);{T3157::Scope texture(T3157::Textures);{T3157::Scope flush(T3157::Flush);T3157::Scope submit(T3157::Driver);submit.Result(0);}}drawing.Emitted();}{T3157::Scope omitted(T3157::Draw,0,257,1);}}''')
s=s.replace("(TASK/'scripts/t3157/fixture.cpp').read_text()", "subprocess.check_output(['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git','show','3b6aef24:scripts/t3147/fixture.cpp'],text=True)")
s=s.replace(" if mode=='complete':", " if mode in ('complete','cut'):")
s=s.replace("assert d['status']=='COMPLETE',d", "assert d['status']==('COMPLETE' if mode=='complete' else 'INCOMPLETE'),d")
s=s.replace("assert {t['ticket'] for t in d['captures'][0]['tickets']}=={102,103,104}", "assert {t['ticket'] for t in d['captures'][0]['tickets']}==({102,103,104} if mode=='complete' else {102,103})\n  import importlib.util\n  spec=importlib.util.spec_from_file_location('r3157',TASK/'scripts/t3157/read.py');r3157=importlib.util.module_from_spec(spec);spec.loader.exec_module(r3157)\n  breakdown=r3157.run(run_dir);assert breakdown[0]['status']==('COMPLETE' if mode=='complete' else 'INCOMPLETE'),breakdown\n  (run_dir/'breakdown-analysis.json').write_text(json.dumps(breakdown,indent=2))")
s=s.replace('Task ProcessGraphics', 'Task ProcessGraphics')
s=s.replace("cpp='#include", "base=base.replace('void return_void(){}','std::suspend_always yield_value(int){return {};}void return_void(){}')\ncpp='#include")
s=s.replace('volatile unsigned acc=0;', 'auto suspended=T3018::Pause();co_yield 0;T3018::Resume(suspended);volatile unsigned acc=0;')
s=s.replace("subprocess.check_output(['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git','show','3b6aef24:scripts/t3147/fixture.cpp'],text=True)","subprocess.check_output(['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git','show','3b6aef24:scripts/t3147/fixture.cpp'],text=True).replace('assert(task.done());','if(!task.done())continue;')")
s=s.replace("cpp='#include", "base='#include <thread>\\n'+base\ncpp='#include")
s=s.replace('auto suspended=', 'std::thread foreign([]{T3157::Scope other_thread(T3157::Textures);});foreign.join();auto suspended=')
exec(compile(s,'joint-bank-t3157','exec'))
