CXX ?= g++
EMBREE ?= -l:libembree4.so.4
.PHONY: prepare all test
work/render.so: src/render.cpp
	mkdir -p work out maps numeric preview cards
	$(CXX) -std=c++17 -fopenmp -O3 -fPIC -shared $(CPPFLAGS) $< $(EMBREE) -o $@
prepare: work/render.so
	python src/materials.py
	python src/freeze.py
	python src/track.py
all: prepare
	python src/films.py
	python src/audit.py
	python src/rolling.py
	python src/check.py
	python src/speed.py
	python src/cards.py --write
	python src/album.py
test: work/render.so
	python src/cards.py
	python src/audit.py
	python src/rolling.py
	python src/check.py
