# me1-sw2 - helper targets. Requires Python 3.11+; `make` optional (Windows: use the
# same python commands by hand, they are one-liners).

PY ?= python
GAME ?= ../UP0006-CUSA19500_00-METR000000000000-A0100-V0100
ME1 ?= $(GAME)/ME1/LTCG-BioGame.elf
OUT ?= out

.PHONY: all extract analyze nids test env clean

all: extract analyze

$(OUT):
	$(PY) -c "import pathlib; pathlib.Path('$(OUT)').mkdir(exist_ok=True)"

extract: | $(OUT)
	$(PY) tools/extract_self.py "$(ME1)" $(OUT)/ME1.canonical.elf

analyze: extract
	$(PY) tools/ps4elf.py $(OUT)/ME1.canonical.elf --out $(OUT)/imports_ME1.json
	@$(PY) -c "import json,sys; d=json.load(open('$(OUT)/imports_ME1.json',encoding='utf-8')); print(d['counts'])"

nids: extract
	$(PY) tools/ps4elf.py $(OUT)/ME1.canonical.elf --nids

test:
	$(PY) tests/test_ps4elf.py

env:
	powershell -ExecutionPolicy Bypass -File scripts/env-check.ps1

clean:
	$(PY) -c "import shutil,pathlib; shutil.rmtree('$(OUT)', ignore_errors=True)"
