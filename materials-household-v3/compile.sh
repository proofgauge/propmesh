#!/bin/sh
set -eu
mkdir -p work
c++ -std=c++17 -O3 -fopenmp -fPIC -shared src/light.cpp -l:libembree4.so.4 -o work/light.tmp
mv work/light.tmp work/light.so
