#!/bin/bash
D="$(dirname "${BASH_SOURCE[0]}")"
bash "$D/sync.sh" >/dev/null
bash "$D/syntax_probe.sh" 2>&1 | grep -v '^OK' 
