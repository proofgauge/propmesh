CXXFLAGS ?= -std=c++17 -O3 -ffp-contract=off -fPIC -Wall -Wextra
libhall.so: ensemble.cpp
	$(CXX) $(CXXFLAGS) -shared $< -o $@
