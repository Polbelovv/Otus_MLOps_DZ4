# Makefile
VENV = feast_env
ACTIVATE = . $(VENV)/bin/activate

setup:
	python -m venv $(VENV)
	$(ACTIVATE) && pip install feast pandas numpy pyarrow jupyter

apply:
	cd feature_repo && $(ACTIVATE) && feast apply

test:
	cd feature_repo && $(ACTIVATE) && python test_workflow_fixed.py

notebook:
	$(ACTIVATE) && jupyter notebook

clean:
	rm -rf $(VENV)
	cd feature_repo && rm -rf data/online_store.db data/registry.db

.PHONY: setup apply test notebook clean