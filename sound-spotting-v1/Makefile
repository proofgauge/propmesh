CXXFLAGS ?= -std=c++17 -O3 -fopenmp -fPIC -Wall
EMBREE ?= -l:libembree4.so.4
stage.so: stage.cpp
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) -shared $< -o $@ $(EMBREE)
