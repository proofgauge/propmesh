#!/bin/sh
set -eu
mkdir -p work
c++ -std=c++17 -O3 -fPIC -fopenmp -shared ray.cpp -l:libembree4.so.4 -o work/ray.so
