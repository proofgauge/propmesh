CXXFLAGS ?= -Wall -O3 -std=c++17 -fPIC -fopenmp
EMBREE ?= -l:libembree4.so.4
libdraft.so: draft.cpp
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) -shared $< -o $@ $(EMBREE)
