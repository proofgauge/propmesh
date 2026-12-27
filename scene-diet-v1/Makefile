PY ?= python3
CXX ?= g++
export OPENBLAS_NUM_THREADS = 1
export OMP_NUM_THREADS = 4
.PHONY: all setup check generate benchmark movies package validate
.NOTPARALLEL:
all: check generate benchmark movies validate package

setup:
	mkdir -p work/maps work/show input output numbers preview

work/raster.so: raster.cpp | setup
	$(CXX) -std=c++17 -ffast-math -O3 -march=native -fopenmp -shared -fPIC $< -o $@

check: work/raster.so
	$(PY) test_cut.py -v

generate: setup
	$(PY) sets/materials.py
	$(PY) generate.py

benchmark: work/raster.so
	$(PY) bench.py
	$(PY) metrics.py

movies: work/raster.so
	$(PY) motion.py

validate:
	node validate.cjs input
	node validate.cjs output

package: work/raster.so
	$(PY) pack.py
