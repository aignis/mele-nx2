"""Thor's existing guest-array to host-pointer adaptation; no math changes."""
from pathlib import Path
import sys

source=Path(sys.argv[1]).read_text()
assert source.count('extern uint8_t guest[];')==1
Path(sys.argv[2]).write_text(source.replace('extern uint8_t guest[];','extern uint8_t *guest;').replace('#include "../switch/source/lift_hle_route.h"','#include "lift_hle_route.h"'))
