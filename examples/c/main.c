#include "answer.h"
#include <stdio.h>

int main(void)
{
    const int value = answer(21);
    printf("%d\n", value);
    return value != 42;
}
