set -e
src=/mnt/v/masseffect/me1-sw2/out/t3471/sdmc/me1/ME1
dst=/mnt/v/masseffect/me1-sw2/out/t3489/sdmc/me1/ME1
mount --bind "$src" "$dst"
trap 'umount "$dst"' EXIT
mount -o remount,bind,ro "$dst"
runuser -u icasula -- python3 /mnt/v/masseffect/me1-sw2/.relevo/worktrees/t2432-collector/scripts/t3502/run.py
