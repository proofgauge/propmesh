PY=python3
export OMP_NUM_THREADS=4
export OPENBLAS_NUM_THREADS=1
export OMP_WAIT_POLICY=PASSIVE
export BLENDER_USER_CONFIG=$(CURDIR)/work/config
BLENDER=blender -b -t 4 --factory-startup --python-exit-code 1 -P
.PHONY: all plates bench frames check package
.NOTPARALLEL:
all: work/air.so plates bench frames check package
work/air.so: air.cpp
	mkdir -p work/config work/beauty tests preview
	g++ -O3 -std=c++17 -fopenmp -fPIC -shared air.cpp -o work/air.so
plates: work/air.so
	$(BLENDER) room.py -- beauty 1280 40 study porch >work/beauty.log
	$(BLENDER) room.py -- beauty 1280 48 lamp hearth >work/beauty-night.log
bench: work/air.so
	$(BLENDER) compare.py -- >work/speed.log
	$(PY) speed.py
frames: work/air.so
	$(PY) films.py
check: work/air.so
	$(BLENDER) cards.py -- >work/cards.log
	$(PY) still_time.py
	$(PY) verify.py
	$(PY) inspect_film.py
package:
	$(PY) pack.py
