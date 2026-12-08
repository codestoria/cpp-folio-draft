# C++ Fundamentals

Start with the building blocks of a program and work toward types, control flow, and object lifetimes.

## Learning path

1. **Program structure**: headers, functions, namespaces, and compilation.
2. **Types and expressions**: fundamental types, initialization, `const`, and conversions.
3. **Control flow**: conditions, loops, functions, and scope.
4. **Memory and objects**: references, pointers, arrays, and object lifetimes.

## Start with a program

```cpp
#include <iostream>

int main() {
    const int answer = 42;
    std::cout << "Hello, C++! " << answer << '\n';
}
```

`main` is the program entry point; `const` prevents modification through the variable after initialization. Build with a C++17 compiler: `c++ -std=c++17 main.cpp -o hello`.

!!! tip "Learning tip"
    Modify the example, compile and run it, and inspect the compiler's diagnostics.

??? note "Types, qualifiers, and casts"

    - [Const Qualifiers and Overloading](types-qualifiers-and-casts/const-qualifiers-and-overloading.md)
    - [Const Member Functions and mutable](types-qualifiers-and-casts/const-member-functions-and-mutable.md)
    - [C++ Type Casts](types-qualifiers-and-casts/cpp-type-casts.md)
    - [Volatile and MMIO](types-qualifiers-and-casts/volatile-and-mmio.md)
    - [Scoped Enums](types-qualifiers-and-casts/scoped-enums.md)
    - [Implicit Conversions and explicit](types-qualifiers-and-casts/implicit-conversions-and-explicit.md)
    - [Pointer Arithmetic and Bounds](types-qualifiers-and-casts/pointer-arithmetic-and-bounds.md)
    - [Array Decay and Multidimensional Arrays](types-qualifiers-and-casts/array-decay-and-multidimensional-arrays.md)
    - [Strict Aliasing Rule](types-qualifiers-and-casts/strict-aliasing-rule.md)
    - [Integer Promotion and Conversions](types-qualifiers-and-casts/integer-promotion-and-conversions.md)
    - [Prefix vs. Postfix Increment](types-qualifiers-and-casts/prefix-vs-postfix-increment.md)
    - [Expression Evaluation Order and Undefined Behavior](types-qualifiers-and-casts/expression-evaluation-order-and-ub.md)
    - [std::bit_cast](types-qualifiers-and-casts/std-bit-cast.md)

## From source to program

```mermaid
flowchart LR
    Source[Source code] --> Compiler[Compiler]
    Compiler --> Program[Executable program]
```

C++ programs are compiled from translation units.[^translation-unit]

[^translation-unit]: See the [C++ draft: separate translation](https://eel.is/c++draft/lex.separate) for the language model.

RAII ties resource management to object lifetime.

*[RAII]: Resource Acquisition Is Initialization
