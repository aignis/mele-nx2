from pathlib import Path
import argparse
import re
import subprocess

parser = argparse.ArgumentParser(description='Build the host bench from an explicit corpus and generated artifacts.')
parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[2], help='source worktree (default: this script worktree)')
parser.add_argument('--artifact-root', type=Path, required=True, help='root containing out/lift-gen, out/pd3-gen and import map')
parser.add_argument('--corpus-map', type=Path, required=True, help='historical link map containing corpus object LOAD lines')
parser.add_argument('--build', type=Path, required=True, help='empty or nonexistent build directory')
parser.add_argument('--jobs', type=int, default=4)
args = parser.parse_args()
root=args.root.resolve(); artifacts=args.artifact_root.resolve(); build=args.build.resolve()
if args.jobs < 1: parser.error('--jobs must be positive')
if build.exists() and any(build.iterdir()): parser.error('--build must be empty for a clean build')
build.mkdir(parents=True,exist_ok=True)
cpu=[x for x in re.findall(r'^LOAD (.+)$', args.corpus_map.read_text(), re.M) if re.search(r'code_\d+\.o$|guest_modules_synth.o$',x)]
if len(cpu)!=466 or len(set(cpu))!=466: raise SystemExit('corpus map must contain 466 distinct objects')
missing=[x for x in cpu if not Path(x).is_file()]
if missing: raise SystemExit('missing corpus objects: '+', '.join(missing[:5]))
cmd=['make','-j'+str(args.jobs),'all','BUILD='+str(build),'ARTIFACT_ROOT='+str(artifacts),'CORPUS='+' '.join(cpu),'OODLE=1','HEAP=1','RENDER_STATS=1','IO_HLE=1','EXTRA_CFLAGS=-DLIFT_YIELD_QUOTA=4096']
raise SystemExit(subprocess.run(cmd,cwd=root/'runtime/host').returncode)
