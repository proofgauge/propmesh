CXXFLAGS ?= -O3 -fPIC -fopenmp -std=c++17 -Wall
EMBREE ?= -l:libembree4.so.4
studio.so: studio.cpp
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) -shared $< -o $@ $(EMBREE)
