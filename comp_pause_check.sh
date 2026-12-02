#!/bin/bash
echo "== procs"; ps -eo pid,etime,args | grep -E 'qemu|run\.py|build_' | grep -v grep
cd /home/icasula/e1-t285-horizon-phase1 || exit 1
echo "== git"; git status --short | head -40; git log --oneline -4; git rev-parse --abbrev-ref HEAD; git status -sb | head -1
echo "== reservas"; grep -rn -iE 'reserv|lock' tests/t285_phase1/*.py | head -20
