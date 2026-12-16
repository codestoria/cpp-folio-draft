---
title: "Arrays and Pointer Decay"
description: "Understand built-in array types, array-to-pointer conversion, sizeof, multidimensional arrays, and array function parameters."
tags:
  - arrays
  - pointers
---

# Arrays and Pointer Decay

!!! info "Before you begin"

    - **Standard baseline:** C++17, with C++20 alternatives labeled.
    - **Prerequisites:** Variable declarations, pointers, references, and function parameters.

Why does `sizeof(values)` report the size of an entire array in `main`, but only the size of a pointer inside a function that appears to accept the same array?

```cpp
#include <iostream>

void inspect(int values[10]) {
    std::cout << sizeof(values) << '\n';
}

int main() {
    int values[10]{};
    std::cout << sizeof(values) << '\n';
    inspect(values);
}
```

If `sizeof(int) == 4` and `sizeof(int*) == 8`, this prints `40` followed by `8`. The exact numbers depend on the implementation.

In `main`, `values` has type `int[10]`. Two rules explain what happens in `inspect`.

1. **Parameter adjustment.** When the compiler processes the declaration of `inspect`, it adjusts the parameter type from `int[10]` to `int*`.
2. **Array-to-pointer conversion.** At the call site, `values` converts to a pointer to its first element. The call passes no length information.

Some compilers warn about `sizeof(values)` inside `inspect`. The example deliberately triggers this warning to show which type `sizeof` measures.

??? info "Mental model: an array vs. access to its elements"

    An array contains its elements, and its bound is part of its type. A pointer provides access to an element but does not encode the number of elements in the original array.

    When an array expression converts to a pointer, the array itself does not change. Only the type and value of the converted expression change.

## What you'll learn

- Explain the type, memory layout, and size of a built-in array.
- Predict when array-to-pointer conversion occurs and when the array type is preserved.
- Distinguish a pointer to an array from an array of pointers.
- Understand why multidimensional arrays do not decay to pointers to pointers.
- Design function interfaces that preserve or explicitly carry the array length.

## What exactly is an array?

A built-in array (also called a raw or native array) is an object containing a fixed number of contiguous elements of the same type.

```cpp
// Declaration excerpt (not a standalone program).
int values[4] = {10, 20, 30, 40};
```

The type of `values` is `int[4]`. The bound `4` is part of the type, so `int[4]` and `int[5]` are different types.

[![The array stores four integers. The pointer p stores the address of the first element.][array-layout-and-sizeof]][array-layout-and-sizeof]

[array-layout-and-sizeof]: ../../assets/figures/fundamentals/pointers-references-and-arrays/arrays-and-pointer-decay/array-layout-and-sizeof.jpg

The elements are stored in increasing subscript order, with no extra gaps between them beyond any padding already included in the element type. For a complete array type `T[N]`, the following relationship holds:

```text
sizeof(array) == N * sizeof(T)
```

This is the total storage size in bytes, regardless of how many elements have meaningful values.

```cpp
#include <iostream>

int main() {
    int values[4] = {10, 20, 30, 40};

    std::cout << (&values[1] == &values[0] + 1) << '\n';
    std::cout << (&values[3] == &values[0] + 3) << '\n';
}
```

Output:

```text
1
1
```

Pointer arithmetic advances in units of the pointed-to type. Adding `1` to `&values[0]` produces a pointer to the next `int`, not the next byte.

!!! note "Array bounds in standard C++"

    A built-in array with a known bound has a fixed extent. Standard C++ does not support variable-length arrays (VLAs) as local array declarations, although some compilers provide them as extensions. For a sequence whose size is determined at runtime, consider `std::vector<T>`.

## Array-to-pointer conversion

In many expression contexts, an expression of array type `T[N]` (or `T[]` with an unknown bound) implicitly converts to a prvalue of type `T*` pointing to its first element. This conversion is commonly called **array-to-pointer decay**.[^array-decay]

```cpp
#include <iostream>
#include <type_traits>

int main() {
    int values[3] = {10, 20, 30};
    int* p = values;

    static_assert(std::is_same_v<decltype(values), int[3]>);
    static_assert(std::is_same_v<decltype(p), int*>);

    std::cout << (p == &values[0]) << '\n';
    std::cout << *(p + 1) << '\n';
}
```

Output:

```text
1
20
```

The initialization `int* p = values;` stores the address of the first element in a separate pointer object. No elements are copied, and the original array still has type `int[3]`.

### An array is not a pointer

```cpp
// Declaration and operation excerpt.
int values[3] = {10, 20, 30};
int other[3] = {40, 50, 60};

int* p = values;
p = other;  // OK: reassign the pointer.
++p;        // OK: point to the next element of other.

// values = other;  // Compile-time error
// ++values;        // Compile-time error
```

The pointer `p` stores an address that can be changed. The array `values` contains three integers and cannot be reassigned or incremented as a whole. Its individual elements can still be modified.

Do not mistake an array for a const pointer (`T* const`). Neither can be reassigned in these examples, but an array and a const pointer are fundamentally different types with different storage and `sizeof` behavior.

### When does an array retain its type?

For an array declared as `int values[3]{}`, these contexts preserve its array type instead of applying array-to-pointer conversion:

| Expression or context | Result or effect |
| --- | --- |
| `sizeof(values)` | Size of the entire array |
| `&values` | Pointer to the entire array, `int (*)[3]` |
| `decltype(values)` | Declared type, `int[3]` |
| `decltype((values))` | Lvalue-reference type, `int (&)[3]` |
| `int (&ref)[3] = values` | Reference bound to the entire array |

`decltype(values)` inspects the declared type of the named variable. Adding parentheses in `decltype((values))` makes the general expression rules apply. Because `values` is an lvalue, the result is an lvalue-reference type.

!!! note "Other contexts without decay"

    The table covers the most common cases. `typeid(values)` also preserves the array type, and a string literal can initialize a character array without decaying to a pointer. Standard `alignof` takes a type operand, such as `alignof(int[3])`, rather than an array expression.

### Binding a reference to an array

```cpp
#include <iostream>
#include <type_traits>

int main() {
    int values[3] = {10, 20, 30};
    int (&ref)[3] = values;

    static_assert(std::is_same_v<decltype(ref), int (&)[3]>);
    static_assert(std::is_same_v<decltype((values)), int (&)[3]>);

    ref[0] = 99;
    std::cout << values[0] << '\n';
    std::cout << (sizeof(ref) == sizeof(values)) << '\n';
}
```

Output:

```text
99
1
```

The reference is an alias for the entire array, not a copy of it. Its referred-to type includes the bound, so `sizeof(ref)` still reports the size of the array. An `int (&)[3]` cannot bind to an `int[4]` or an ordinary `int*`.

## What does `sizeof` actually measure?

`sizeof` reports the size of a type in bytes and returns a value of type `std::size_t`. One C++ byte is the size of `char`, which is not necessarily eight bits.

### What `sizeof` measures for arrays and pointers { #an-array-and-a-pointer-have-different-sizes }

```cpp
#include <iostream>

int main() {
    double samples[5]{};
    double* p = samples;

    std::cout << sizeof(samples) << '\n';
    std::cout << sizeof(p) << '\n';
    std::cout << sizeof(samples[0]) << '\n';
}
```

| Expression | What it measures |
| --- | --- |
| `sizeof(samples)` | `5 * sizeof(double)` |
| `sizeof(p)` | `sizeof(double*)` |
| `sizeof(samples[0])` | `sizeof(double)` |

On a system with eight-byte `double` objects and eight-byte `double*` pointers, the output is `40`, `8`, and `8`. Pointer sizes can vary across implementations and even across pointer types.

**Equal sizes do not imply equal types.** With four-byte `int` objects and eight-byte `int*` pointers, an `int[2]` array and an `int*` pointer both occupy eight bytes. Only the array type records the element count.

### The operand of `sizeof` is not evaluated

```cpp
#include <iostream>

int main() {
    int values[3] = {4, 5, 6};
    int index = 0;

    std::cout << sizeof(values[index++]) << '\n';
    std::cout << index << '\n';
}
```

The first line prints `sizeof(int)`, typically `4`. The second prints `0`. The compiler determines the type of `values[index++]` without evaluating the expression, so the increment never occurs.

!!! warning "Unevaluated does not mean unchecked"

    The operand must still be well-formed. `sizeof` cannot be applied to `void`, a function type, an incomplete type, or a bit-field expression. An expression with side effects does not perform those effects merely because it appears inside `sizeof`.

### Counting elements with `sizeof`

```cpp
#include <cstddef>
#include <iostream>
#include <iterator>

int main() {
    int values[6]{};
    constexpr std::size_t count = sizeof(values) / sizeof(values[0]);

    std::cout << count << ' ' << std::size(values) << '\n';
}
```

Output:

```text
6 6
```

The division works because the numerator measures the entire array and the denominator measures one element. The result is a compile-time constant for an array with a known bound.

Since C++17, `std::size(values)` provides a clearer way to obtain the element count. C++20 also provides `std::ssize(values)` for a signed count. Both are declared in `<iterator>`.

Unlike the `sizeof` formula, `std::size(p)` fails to compile when `p` is a raw pointer. It cannot recover a bound that is no longer present in the type.

## Reading array and pointer declarations

Start at the identifier and work outward. Postfix array declarators (`[]`) bind more tightly than prefix pointer declarators (`*`) unless parentheses change the grouping.

| Declaration | How to read it | Storage size |
| --- | --- | --- |
| `int a[4]` | Array of four integers | `4 * sizeof(int)` |
| `int* p[4]` | Array of four pointers to `int` | `4 * sizeof(int*)` |
| `int (*p)[4]` | Pointer to an array of four integers | `sizeof(int (*)[4])` |
| `int (&r)[4]` | Reference to an array of four integers | `sizeof(r)` measures the referred-to array |

These declarations illustrate types rather than complete initialized definitions. A reference, in particular, must be initialized when defined.

### Pointer to an array

```cpp
#include <iostream>
#include <type_traits>

int main() {
    int values[3] = {10, 20, 30};
    int* first = values;
    int (*whole)[3] = &values;

    static_assert(std::is_same_v<decltype(&values), int (*)[3]>);

    std::cout << *first << '\n';
    std::cout << (*whole)[2] << '\n';
}
```

Output:

```text
10
30
```

The first element and the array start at the same address. The type of each pointer determines how far it advances when you add one.

- `first + 1` points to `values[1]`, one `int` past the first element.
- `whole + 1` points just past the entire array, a distance of `3 * sizeof(int)` bytes.

[![Adding one to first advances by one int. Adding one to whole advances by the size of all three ints.][array-address-pointer-arithmetic]][array-address-pointer-arithmetic]

[array-address-pointer-arithmetic]: ../../assets/figures/fundamentals/pointers-references-and-arrays/arrays-and-pointer-decay/array-address-pointer-arithmetic.jpg

| Expression | Type | Meaning of adding `1` |
| --- | --- | --- |
| `values + 0` | `int*` | Advance by one `int` |
| `&values[0]` | `int*` | Advance by one `int` |
| `&values` | `int (*)[3]` | Advance by one `int[3]` |

You can form the **one-past pointer** `whole + 1`, but dereferencing it has undefined behavior.

### Array of pointers

```cpp
#include <iostream>

int main() {
    int a = 10;
    int b = 20;
    int c = 30;
    int* pointers[3] = {&a, &b, &c};

    for (int* p : pointers) {
        std::cout << *p << ' ';
    }
    std::cout << '\n';
}
```

Output (ignoring the trailing space):

```text
10 20 30
```

The three contiguous pointer objects occupy `3 * sizeof(int*)` bytes. The integers they point to need not be contiguous.

!!! info "String literals and const correctness"

    An ordinary string literal such as `"hello"` has type `const char[6]`, including the terminating null character. When it decays, the result has type `const char*`.

    ```cpp
    // Declaration excerpt.
    const char* words[2] = {"hello", "world"};
    char text[] = "hello";
    ```

    Each element of `words` points to a string literal through a pointer to const. In contrast, `text` is a separate, mutable character array initialized with the literal's contents. A string literal cannot implicitly initialize a `char*` in modern C++.

## Multidimensional arrays are arrays of arrays

```cpp
// Declaration excerpt.
int grid[3][4]{};
```

Read this declaration from the identifier outward: `grid` is an array of three elements, each of which is an array of four integers. All twelve integers are stored contiguously in row-major order.

### Decay removes only the outermost array layer

```cpp
#include <iostream>
#include <type_traits>

int main() {
    int grid[3][4] = {
        {1, 2, 3, 4},
        {5, 6, 7, 8},
        {9, 10, 11, 12}
    };
    int (*row)[4] = grid;

    static_assert(std::is_same_v<decltype(grid), int[3][4]>);
    static_assert(std::is_same_v<decltype(grid + 0), int (*)[4]>);
    static_assert(std::is_same_v<decltype(&grid), int (*)[3][4]>);

    std::cout << sizeof(grid) / sizeof(int) << '\n';
    std::cout << sizeof(grid[0]) / sizeof(int) << '\n';
    std::cout << row[1][2] << '\n';
    std::cout << (&grid[1] == row + 1) << '\n';
}
```

Output:

```text
12
4
7
1
```

The first element of `grid` is an entire row of type `int[4]`. Therefore, `grid` decays to `int (*)[4]`, a pointer to its first row. Adding `1` to `row` advances by one row, or `4 * sizeof(int)` bytes.

The expression `row[1][2]` is equivalent to `(*(row + 1))[2]`. The first subscript selects a row; the second selects an integer within that row. In `sizeof(grid[0])`, the row retains its array type, so `sizeof` measures all four integers.

!!! warning "Keep pointer arithmetic within a row"

    Given `int* p = grid[0];`, the expression `p + 4` is one past the first row. Dereferencing it has undefined behavior even though the next row immediately follows in memory. Use `grid[1][0]` or `row[1][0]` to access the first element of the next row.

### Why isn't a two-dimensional array an `int**`?

```cpp
#include <iostream>

int main() {
    int first_row[4] = {1, 2, 3, 4};
    int second_row[2] = {5, 6};
    int third_row[1] = {7};
    int* rows[3] = {first_row, second_row, third_row};

    int** p = rows;
    std::cout << p[0][3] << ' ' << p[1][1] << ' ' << p[2][0] << '\n';
}
```

Output:

```text
4 6 7
```

Here, `rows` contains pointers, each of which points to the first element of a separate array. Its elements have type `int*`, so the array decays to `int**`. The pointed-to arrays can have different lengths, but the pointers do not record those lengths.

[![grid contains three contiguous rows of four integers. Each pointer in rows points to a separate array.][multidim-array-vs-pointer-array]][multidim-array-vs-pointer-array]

[multidim-array-vs-pointer-array]: ../../assets/figures/fundamentals/pointers-references-and-arrays/arrays-and-pointer-decay/multidim-array-vs-pointer-array.jpg

| Array declaration | Element type | Type after decay |
| --- | --- | --- |
| `int grid[3][4]` | `int[4]` | `int (*)[4]` |
| `int* rows[3]` | `int*` | `int**` |

Although both structures support expressions such as `grid[r][c]` and `rows[r][c]`, they represent different layouts. A genuine multidimensional array contains rows directly, not pointers to rows. C++ therefore rejects `int** p = grid;`.

## Passing arrays to functions

### Array parameter syntax does not preserve the bound

```cpp
// Declaration excerpt: all three declarations refer to the same function.
void consume(int values[]);
void consume(int values[10]);
void consume(int* values);
```

When forming a function's parameter types, C++ adjusts an array parameter to a pointer to its element type.[^parameter-adjustment] The written bound `10` neither requires a ten-element argument nor creates a local array object.

There are two related but distinct rules here. Parameter adjustment determines the function's type at declaration time. Array-to-pointer conversion can then occur at the call site when an array is passed to that pointer parameter.

### Pass the element count explicitly

```cpp
#include <cstddef>
#include <iostream>
#include <iterator>

void display(const int* values, std::size_t count) {
    for (std::size_t i = 0; i < count; ++i) {
        std::cout << values[i] << '\n';
    }
}

int main() {
    int values[3] = {10, 20, 30};
    display(values, std::size(values));
}
```

Output:

```text
10
20
30
```

This interface is useful when working with C APIs or other pointer-based interfaces. The caller supplies the count while the original array type is still available. The function must rely on the caller to supply a valid range; an excessive count can lead to out-of-bounds access and undefined behavior.

!!! warning "`sizeof` cannot recover a lost bound"

    Inside a function with a pointer parameter `values`, `sizeof(values) / sizeof(values[0])` divides the size of a pointer by the size of one element. The result is not a reliable element count, even if it happens to equal the original bound.

### Preserve the bound with an array reference

```cpp
#include <cstddef>
#include <iostream>
#include <iterator>

template <typename T, std::size_t N>
void inspect(const T (&values)[N]) {
    std::cout << N << ' ' << std::size(values) << '\n';
    std::cout << values[0] << ' ' << values[N - 1] << '\n';
}

int main() {
    int a[3] = {1, 2, 3};
    int b[5] = {4, 5, 6, 7, 8};

    inspect(a);
    inspect(b);
}
```

Output:

```text
3 3
1 3
5 5
4 8
```

The parameter is a reference to an array of `N` const-qualified elements. Template argument deduction determines both `T` and `N` from the argument. No array is copied, and the array-to-pointer conversion does not occur.

A non-template parameter such as `const int (&values)[3]` requires an array of exactly three integers. The template accepts different element types and bounds by instantiating a corresponding specialization for each deduced combination.

### Pass a multidimensional array

```cpp
#include <cstddef>
#include <iostream>
#include <iterator>

void display(const int grid[][4], std::size_t rows) {
    for (std::size_t r = 0; r < rows; ++r) {
        std::cout << grid[r][0] << '\n';
    }
}

int main() {
    int grid[2][4] = {
        {1, 2, 3, 4},
        {5, 6, 7, 8}
    };
    display(grid, std::size(grid));
}
```

Output:

```text
1
5
```

The adjusted parameter type is `const int (*)[4]`. The outer bound is lost, but the inner bound remains part of the pointed-to type and determines the row stride. A declaration such as `void display(int grid[][]);` is ill-formed because the inner array type must have a known bound here.

To preserve both bounds, use an array reference such as `const int (&grid)[R][C]` in a function template that deduces `R` and `C`.

### Choose a modern array interface

For new fixed-size value objects, prefer `std::array<T, N>` when you need container operations such as `size()`, copying, and assignment. For owning, dynamically sized sequences, use `std::vector<T>`.

C++20 introduces `std::span<T>`, a non-owning view of a contiguous sequence. A dynamic-extent span provides both access to the elements and their count, without copying the sequence. It can accept a built-in array, a `std::array`, or another compatible contiguous range.

=== "`std::array` (C++11)"

    ```cpp
    #include <array>
    #include <iostream>

    void display(const std::array<int, 3>& values) {
        std::cout << values.size() << '\n';
    }

    int main() {
        std::array<int, 3> values = {2, 4, 6};
        display(values);
    }
    ```

=== "`std::span` (C++20)"

    ```cpp
    #include <iostream>
    #include <span>

    void display(std::span<const int> values) {
        std::cout << values.size() << '\n';
    }

    int main() {
        int values[3] = {2, 4, 6};
        display(values);
    }
    ```

Both examples print `3`. The `std::array` example accepts a specific container type and bound. It does not directly accept an existing built-in array. The span example accepts compatible contiguous sequences of varying lengths.

| Interface | When to use it | Extent information |
| --- | --- | --- |
| `const T* data, std::size_t count` | Pointer-based or C API | Explicit count |
| `const T (&data)[N]` | Built-in array with a deduced bound | Compile-time `N` |
| `const std::array<T, N>&` | Existing fixed-size container | Compile-time `N` |
| `std::span<const T>` (C++20) | Non-owning view of a contiguous sequence | Runtime `size()` |

A pointer with a count, an array reference, and a span do not own the elements they access. The underlying objects must remain alive for as long as they are used through those interfaces.

## Common pitfalls and engineering habits

- **Treating arrays as pointers:** `T[N]` and `T*` are distinct types, even when an implicit conversion is available.
- **Confusing bytes with elements:** `sizeof` measures storage size. Prefer `std::size` when the original array or container is available.
- **Assuming a parameter bound is enforced:** `void f(int a[10])` accepts an `int*`; it does not require exactly ten elements.
- **Confusing pointer-to-array and pointer-to-pointer types:** a multidimensional array decays by one array layer, not one layer for every dimension.
- **Using a pointer without a valid extent:** raw pointers carry no element count, and a one-past pointer must not be dereferenced.
- **Confusing an unevaluated operand with an unchecked expression:** the operand of `sizeof` must still meet the language's type and validity requirements.

## Self-check

### Exercise 1: Predict the output

```cpp
#include <iostream>

int main() {
    int values[2][3]{};
    std::cout << sizeof(values) / sizeof(values[0]) << '\n';
    std::cout << sizeof(values[0]) / sizeof(values[0][0]) << '\n';
}
```

??? note "Solution"

    ```text
    2
    3
    ```

    The first division counts rows. The second counts integers within one row. The key is that `sizeof(values[0])` measures an entire row.

### Exercise 2: Which initializations compile?

```cpp
// Exercise excerpt. Evaluate each commented line independently.
int grid[2][4]{};
int values[4]{};

// A: int (*p)[4] = grid;
// B: int** p = grid;
// C: int (&r)[4] = values;
// D: int (&r)[5] = values;
```

??? note "Solution"

    A and C compile. In A, `grid` decays to a pointer to its first row. In C, the reference binds to the entire four-element array.

    B fails because `grid` does not decay to `int**`. D fails because the reference requires an array of five integers.

### Exercise 3: Fix the element count

```cpp
#include <cstddef>

std::size_t count_elements(int data[]) {
    return sizeof(data) / sizeof(data[0]);
}

int main() {
    int values[7]{};
    return count_elements(values) == 7 ? 0 : 1;
}
```

??? note "Solution"

    The parameter `data` is adjusted to `int*`, so `sizeof(data)` measures a pointer. The code is well-formed, although a compiler may issue a warning. On a system with eight-byte `int*` pointers and four-byte integers, the function returns `2` for every input array. Replacing the formula with `std::size(data)` would fail to compile because `data` is a raw pointer.

    Preserve the array type instead:

    ```cpp
    #include <cstddef>

    template <typename T, std::size_t N>
    constexpr std::size_t count_elements(const T (&)[N]) {
        return N;
    }

    int main() {
        int values[7]{};
        return count_elements(values) == 7 ? 0 : 1;
    }
    ```

## Quick reference

| Expression or declaration | Type or meaning |
| --- | --- |
| `T a[N]` | Array of `N` contiguous elements of type `T` |
| `sizeof(a)` | `N * sizeof(T)` bytes |
| `a + 0` | Pointer to the first element, `T*` |
| `&a` | Pointer to the entire array, `T (*)[N]` |
| `decltype(a)` | `T[N]` |
| `decltype((a))` | `T (&)[N]` |
| `T* p[N]` | Array of `N` pointers to `T` |
| `T (*p)[N]` | Pointer to an array of `N` elements |
| `T (&r)[N]` | Reference to an array of `N` elements |
| `T grid[R][C]` after decay | `T (*)[C]`, a pointer to the first row |
| `void f(T a[N])` | Parameter adjusted to `T*` |
| `std::size(a)` | Element count `N` (C++17) |

Keep three rules in mind during code review:

- Identify the actual type of an array or pointer expression before applying `sizeof` or performing pointer arithmetic.
- Distinguish array-to-pointer conversion from array parameter adjustment.
- Preserve the extent in the type or pass it explicitly whenever a function needs to know the length.

## Further reading

- [Array declaration](https://en.cppreference.com/cpp/language/array) — Review array types, multidimensional arrays, and array-to-pointer decay.
- [Implicit conversions](https://en.cppreference.com/cpp/language/implicit_conversion) — Read the rules for array-to-pointer conversion.
- [`sizeof` operator](https://en.cppreference.com/cpp/language/sizeof) — Check how `sizeof` handles arrays and unevaluated operands.
- [Function declaration](https://en.cppreference.com/cpp/language/function) — Review the adjustment of array parameter types.
- [`std::span`](https://en.cppreference.com/cpp/container/span) — Explore non-owning views of contiguous sequences in C++20.

[^array-decay]: **Array-to-pointer conversion.** The conversion produces a pointer to the first element of the array. It does not convert the array object itself into a pointer, nor does the pointer encode the original outermost bound. The element type is preserved, including any qualifiers or inner array bounds.

[^parameter-adjustment]: **Array parameter adjustment.** A parameter declared as an array of `T` is adjusted to a pointer to `T` when forming the function type. If `T` is itself an array type, the adjusted parameter is a pointer to an array. A reference to an array is a reference parameter, so this adjustment does not apply.
