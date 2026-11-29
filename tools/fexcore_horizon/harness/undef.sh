#!/bin/bash
# Re-run the harness build and list the unique undefined symbols of the link (first-pass dependency inventory).
D="$(dirname "${BASH_SOURCE[0]}")"
bash "$D/build_harness.sh" 2>&1 | grep -oE "undefined reference to \`[^']*'" | sort | uniq -c | sort -rn
