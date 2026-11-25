from pathlib import Path
import runpy
runpy.run_path(str(Path(__file__).with_name("start_file.py")),run_name="__main__")
