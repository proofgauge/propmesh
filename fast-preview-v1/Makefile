CXXFLAGS ?= -Wall -O3 -ffp-contract=off -std=c++17 -fPIC -fopenmp
EMBREE ?= -l:libembree4.so.4
libpreview.so: preview.cpp
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) -shared $< -o $@ $(EMBREE)
