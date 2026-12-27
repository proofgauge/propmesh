CXXFLAGS ?= -O3 -std=c++17 -fPIC -Wall -Wextra
pixels.so: pixels.cpp
	$(CXX) $(CXXFLAGS) -shared $< -o $@
