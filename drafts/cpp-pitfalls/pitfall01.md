# Pitfall 01: Declaring Different Types in a `for` Loop

> **Takeaway:** A `for` loop's initialization can contain one declaration, but that declaration cannot introduce independent type specifiers. Declare differently typed variables separately, or use a structured binding when it makes the code clearer.

## The problem

An index and a step size may need different types. It is tempting to declare both in the loop header:

```cpp
// Error: a second type specifier cannot appear here.
for (int i = 0, double step = 0.5; i < 10; ++i) {
    // ...
}
```

Replacing the type names with `auto` does not solve the problem:

```cpp
// Error: auto would have to deduce both int and double.
for (auto i = 0, step = 0.5; i < 10; ++i) {
    // ...
}
```

Both examples fail at compile time.

## Why it happens

The initialization of a traditional `for` loop can be an expression or a declaration. A declaration can have several comma-separated declarators, but they share its declaration specifiers:

```cpp
for (int i = 0, limit = 10; i < limit; ++i) {
    // Both variables have type int.
}
```

The comma separates declarators; it does not begin a new declaration. Declarators can still modify the shared base type—for example, `int *p, value;` declares a pointer and an integer.

With `auto`, every declarator in the same declaration must deduce the same placeholder type. In the failing example, `0` deduces `int` and `0.5` deduces `double`.

## Keep declarations separate

For most loops, declare the non-index value before the loop and keep the index in the header:

```cpp
#include <iostream>

int main() {
    const double step = 0.5;
    for (int i = 0; i < 10; ++i) {
        std::cout << i * step << '\n';
    }
}
```

If both names should be limited to the loop's surrounding scope, put the declarations and loop inside an enclosing block. Alternatively, C++17 structured bindings can introduce different types in the header:

```cpp
#include <iostream>
#include <utility>

int main() {
    for (auto [i, step] = std::pair{0, 0.5}; i < 10; ++i) {
        std::cout << i * step << '\n';
    }
}
```

The structured binding creates a hidden pair and binds `i` and `step` to its elements. This is useful when the values naturally belong together; separate declarations are often easier to read.

## Related traps

- If variables already exist, the comma operator can combine initialization expressions: `for (i = 0, step = 0.5; i < 10; ++i)`. It does not declare variables.
- `i += 0.5` does not make an integer `i` advance by half: the result is converted back to `int`, discarding the fractional part. Starting at zero, this can leave `i` unchanged and cause an infinite loop.
- If both values really should be floating-point, a shared declaration such as `auto value = 0.0, step = 0.5` is valid. Consider rounding error when using floating-point values as loop bounds.
