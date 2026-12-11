cmake_minimum_required(VERSION 3.16)
project(debug_demo LANGUAGES C CXX)
add_executable(c-demo main.c answer.c)
add_executable(cpp-demo main.cpp answer.cpp)
