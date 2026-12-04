"""Run the shared Eden state-machine checks from a local fork checkout."""
import argparse,subprocess,pathlib
p=argparse.ArgumentParser();p.add_argument('fork',type=pathlib.Path);p.add_argument('--binary',type=pathlib.Path,required=True);a=p.parse_args()
subprocess.run(['g++','-std=c++17','-O2','-pthread','-I'+str(a.fork/'sdk/include'),str(a.fork/'tests/t3045/status.cpp'),'-o',str(a.binary)],check=True)
subprocess.run([str(a.binary.resolve())],check=True)
