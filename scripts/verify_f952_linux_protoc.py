from pathlib import Path
import subprocess,json,hashlib
base=Path('/mnt/v/masseffect/me1-sw2/out/e3-f952-linux')
out=base/'protoc-gate-v1';out.mkdir(exist_ok=False)
build=base/'configure-native-v1/build'
config=(base/'configure-native-v5/configure.stdout.log').read_text()
assert 'E3 protoc VERSION SET=0' in config
commands=subprocess.check_output(['ninja','-C',str(build),'-t','commands','protoc'],text=True)
(out/'protoc-commands.log').write_text(commands)
assert 'cmake_symlink_executable' not in commands
results=[]
for name,cmd in [('build-protoc',['cmake','--build',str(build),'--target','protoc','--parallel','4']),('version',[str(build/'externals/protobuf/protoc'),'--version']),('shadnet',[str(build/'externals/protobuf/protoc'),'--proto_path='+str(base/'source/src/shadnet'),'--cpp_out='+str(out),str(base/'source/src/shadnet/shadnet.proto')]),('build-shadnet',['ninja','-C',str(build),'shadnet_proto_gen/shadnet.pb.cc'])]:
    r=subprocess.run(cmd,capture_output=True,text=True)
    (out/(name+'.log')).write_text(r.stdout+r.stderr)
    results.append(dict(name=name,command=cmd,exit=r.returncode))
    (out/'result.json').write_text(json.dumps(results,indent=2))
    print(name,r.returncode,flush=True)
    if r.returncode:raise SystemExit(r.returncode)
files=[out/'shadnet.pb.cc',out/'shadnet.pb.h',build/'externals/protobuf/protoc']
(out/'hashes.json').write_text(json.dumps([dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in files],indent=2))
