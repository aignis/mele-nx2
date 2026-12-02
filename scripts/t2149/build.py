"""Reuse T2040's receipt-producing targeted Switch build and extended bank."""
import pathlib

p = pathlib.Path(__file__).resolve().parents[1] / 't2040/build.py'
s = p.read_text(encoding='utf-8-sig').replace('t2040-f2-first-page', 't2149-5219-walk').replace('/tmp/me1-build/t2040', '/tmp/me1-build/t2149').replace("task='T2040'", "task='T2149'")
exec(compile(s, str(p), 'exec'))
