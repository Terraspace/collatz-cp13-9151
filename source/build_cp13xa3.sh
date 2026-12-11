#!/bin/sh
set -eu
cd "$(dirname "$0")"
${CXX:-g++} -O3 -std=c++20 -fopenmp -ffp-contract=off -Wall -Wextra native/cp13xa3.cpp -o native/cp13xa3
native/cp13xa3 selftest
