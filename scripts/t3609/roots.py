import pathlib,sys
r=pathlib.Path(sys.argv[1])
s=(r/'scripts/t2004/run_bank.py').read_text().replace('/tmp/me1-build/t2004/bank','/tmp/me1-build/t3609/roots')
s=s.replace("(W/'backend.cpp').write_text(s[:end]+'\\n')", "(W/'backend.cpp').write_text(s[:end]+'\\nextern \\\"C\\\" void lift_async_present_close(){}\\nextern \\\"C\\\" void lift_async_present_result(int){}\\n')")
exec(compile(s,'T2004-root-bank-reused','exec'))
