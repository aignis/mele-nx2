"""Apply only the committed row-cache adapter to a sealed dispatch table."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
from gen_dispatch_table import instrument_row_cache
Path(sys.argv[2]).write_text(instrument_row_cache(Path(sys.argv[1]).read_text()))
