PYTHON = python3

figure.svg: tidy.csv plot.py
	$(PYTHON) plot.py $< $@

tidy.csv: raw.csv tidy.py
	$(PYTHON) tidy.py $< $@

.PHONY: clean
clean:
	rm -f tidy.csv figure.svg
