#include "answer.hpp"
#include <iostream>

int main()
{
    const int value = doubled(21);
    std::cout << value << '\n';
    return value != 42;
}
