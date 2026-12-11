import pathlib,subprocess,os,json
O=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t2115-linux');O.mkdir(exist_ok=True)
X=pathlib.Path('/tmp/me1-build/t2115/xdg');X.mkdir(parents=True,exist_ok=True)
cmd=['timeout','90','xvfb-run','-a','-s','-screen 0 1280x720x24 -extension GLX','/tmp/me1-build/t2106/mapping']
p=subprocess.run(cmd,cwd=O,env=dict(os.environ,SDL_VIDEODRIVER='x11',SDL_AUDIODRIVER='dummy',XDG_DATA_HOME=str(X)),capture_output=True,text=True,timeout=110)
(O/'mapping.log').write_text(p.stdout+p.stderr);(O/'mapping.json').write_text(json.dumps(dict(command=cmd,rc=p.returncode),indent=2));print(p.returncode,(p.stdout+p.stderr)[-3000:])
