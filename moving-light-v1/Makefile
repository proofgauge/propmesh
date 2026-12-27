CXX ?= c++
FLAGS = -O3 -ffast-math -fopenmp -std=c++17 -fPIC -shared
EMBREE ?= -lembree4
PY ?= python3
BLENDER ?= blender -b --factory-startup -t 3 --python-exit-code 1
MOVIES = court leaves coast moon window lamps steps
export OPENBLAS_NUM_THREADS = 1
export OMP_NUM_THREADS = 4
export PYTHONPATH := .:src:$(PYTHONPATH)

.PHONY: all sun prepare check demo bench proof films zip
.NOTPARALLEL:
all: prepare check bench proof films zip

work:
	mkdir -p work/show maps numeric preview

work/sky.so: base/sources.cpp base/noise.hpp base/air.hpp | work
	$(CXX) $(FLAGS) -o $@ $<

work/quick.so: src/quick.cpp | work
	$(CXX) $(FLAGS) -o $@ $< $(EMBREE)

sun: work/sky.so
	$(PY) solar_test.py

prepare: work/sky.so work/quick.so
	$(PY) src/materials.py
	$(PY) examples.py
	$(PY) src/freeze.py

check: sun
	$(BLENDER) --python blender_demo.py -- $(MOVIES)

demo:
	$(BLENDER) --python blender_demo.py -- leaves --save --render 91 --width 640 --samples 16

bench:
	$(BLENDER) --python blender_demo.py -- $(MOVIES) --bench --width 384 --samples 5

proof:
	$(BLENDER) --python tests/native_check.py

films: work/quick.so
	$(PY) films.py
	$(PY) measure.py

zip:
	$(PY) pack.py
