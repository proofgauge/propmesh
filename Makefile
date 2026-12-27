CXXFLAGS ?= -O3 -std=c++17 -fPIC -fopenmp -Wall
EMBREE ?= -lembree4
libpaper.so: shade.cpp
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) -shared $< -o $@ $(EMBREE)
