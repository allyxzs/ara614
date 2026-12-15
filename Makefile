.PHONY: test demo grafico serve assets check clean

test:
	python3 -m unittest discover -s tests -v

demo:
	./bin/ara614 demo

grafico:
	./bin/ara614 grafico assets/grafico.svg

serve:
	./bin/ara614 serve

assets:
	python3 tools/make_assets.py

check: test
	./bin/ara614 demo
	./bin/ara614 grafico /tmp/grafico-614.svg
	diff assets/grafico.svg /tmp/grafico-614.svg

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
