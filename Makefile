.PHONY: install migrate run test clean

PYTHON ?= python
PIP ?= $(PYTHON) -m pip
ALEMBIC ?= $(PYTHON) -m alembic
UVICORN ?= $(PYTHON) -m uvicorn
TEST ?= $(PYTHON) -m unittest discover -s tests -v

install:
	$(PIP) install -r requirements.txt

migrate:
	$(ALEMBIC) upgrade head

run:
	$(UVICORN) app.main:app --host 127.0.0.1 --port 8000

test:
	$(TEST)

clean:
	$(PYTHON) -c "import pathlib, shutil; [shutil.rmtree(p, ignore_errors=True) for p in pathlib.Path('.').rglob('__pycache__')]; [shutil.rmtree(p, ignore_errors=True) for p in pathlib.Path('.').rglob('.pytest_cache')]; [p.unlink(missing_ok=True) for p in pathlib.Path('.').rglob('*.pyc')]; [p.unlink(missing_ok=True) for p in pathlib.Path('.').rglob('*.pyo')]"
