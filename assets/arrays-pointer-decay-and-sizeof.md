---
title: "Arrays, Pointer Decay, and sizeof"
description: "Understand native array layout, sizeof, array-to-pointer conversion, multidimensional arrays, and safe function interfaces."
tags:
  - arrays
  - pointers
  - sizeof
---

# Arrays, Pointer Decay, and `sizeof`: Where the Size Goes

!!! info "Before you begin"

    - **Standard baseline:** C++17, with C++20 alternatives clearly labeled.
    - **Prerequisites:** Basic C++ types, arrays, pointers, references, and function parameters.


明确两个底层规则：
- 声明符与类型组合：在 C++ 声明中，类型说明符（如 int）给出基础元素类型，而声明符中的 *、[] 与括号 () 决定复合类型如何组合。由于 [] 的优先级高于 *，是否加括号会改变类型含义。
数组到指针的退化（Array-to-Pointer Decay）：在大多数表达式中，类型为“包含 N 个 T 的数组”（T[N]）的值会隐式转换为“指向该数组首元素的指针”（T*），指向的是数组第 0 个元素（&arr[0]）。但对数组名取地址（&arr）或使用 sizeof(arr) 时，不会发生这种退化。                                                              先看声明中心再读类型：看到复杂声明时，从标识符出发，遵循“括号优先，其次 [] 和 ()，最后 * 和类型限定符”的顺序拆解。                                     int* arr[4] 的类型是“元素类型为 int*、长度为 4 的数组”，sizeof(arr) 是 4 * sizeof(int*)。
- int (*pa)[4] 的类型是“指向 int[4] 的指针”，sizeof(pa) 是单个指针的大小，而 pa + 1 在地址上增加 4 * sizeof(int)。
                                                           指针数组：T* arr[N]。因为 [] 优先级高于 *，arr 先与 [N] 结合成为数组，再与 T* 结合说明元素类型是 T*。
数组指针：T (*pa)[N]。括号 (*pa) 强制 pa 先与 * 结合成为指针，再与 [N] 结合说明它指向的是 T[N]。字符串字面量的 const 正确性
在现代 C++ 中，字符串字面量（如 "hello"）的类型是常量字符数组（const char[6]），退化后为 const char*。用指针数组保存字符串字面量时应使用 const char*，而不是已废弃/不安全的 char*。
// 2. 指针数组：包含 3 个 int* 元素的数组
    int* ptrArray[3] = { &a, &b, &c };
    std::cout << "指针数组元素所指值: ";
    for (int i = 0; i < 3; ++i) {
        std::cout << *ptrArray[i] << " ";
    }
    std::cout << "\n";

    // 3. 数组指针：指向“包含 4 个 int 的数组”的指针
    int matrix[2][4] = {
        { 1,  2,  3,  4},
        { 5,  6,  7,  8}
    };
    int (*rowPtr)[4] = matrix; // matrix 退化为指向首行 int[4] 的指针

    for (int row = 0; row < 2; ++row) {
        for (int col = 0; col < 4; ++col) {
            // (*(rowPtr + row))[col] 等价于 rowPtr[row][col]
            std::cout << rowPtr[row][col] << " ";
        }
        std::cout << "\n";
    }









数组退化是隐式转换规则，发生在数组类型的表达式被求值时（有少数例外，如 sizeof、alignof、typeid、取地址 &arr 以及用于初始化引用或字符串字面量初始化字符数组）。





数组引用是绑定到完整数组类型的引用，不创建新数组，也不发生退化，属于零开销的编译期类型约束。


核心语法形式
数组退化：int arr[5]; int* p = arr;（arr 退化为 &arr[0]）。


数组引用：int (&ref)[5] = arr;；在函数模板中常写作 template <typename T, std::size_t N> void inspect(T (&arr)[N])。


#include <cstddef>
#include <iostream>

// 发生退化：形参 int* arr 实际接收的是首元素指针，无法在函数内获取数组长度 N
void inspectDecayed(const int* arr, std::size_t count) {
    std::cout << "[退化指针] 首元素 = " << arr[0]
              << ", 传入元素个数 = " << count << "\n";
}

// 保留类型与长度：接收常量数组引用，编译期即可推导元素个数 N
template <typename T, std::size_t N>
void inspectArrayRef(const T (&arr)[N]) {
    std::cout << "[数组引用] 元素个数 N = " << N
              << ", 首尾元素 = " << arr[0] << " / " << arr[N - 1] << "\n";
}

int main() {
    int scores[4] = {10, 20, 30, 40};

    // 1. 数组引用：绑定到完整数组 int[4]，不退化
    int (&scoresRef)[4] = scores;
    inspectArrayRef(scores);
    inspectArrayRef(scoresRef);

    // 2. 数组退化
    int* p = scores; // 退化为 &scores[0]

    return 0;
}

度数组退化
数组引用（T (&)[N]）发生时机表达式求值（除少数例外外）运行期地址计算（可参与常量表达式求值时除外）绑定与传递阶段（编译期确定类型与 N）是否保留长度 N否（退化为 T*）否（仅知元素类型 T）是（类型中包含编译期常量 N）

即 UB长度 N 写死在类型中，不同长度是不同类型关键陷阱与边界情况函数形参写 T arr[N] 依然会退化在 C++ 函数参数列表中，将形参声明为 int arr[10] 或 int arr[] 时，编译器会将其调整为 int* arr。函数体内 sizeof(arr) 依然是 sizeof(int*)，而不是 10 * sizeof(int)。
若要真正保留数组长度，必须使用数组引用 int (&arr)[10] 或模板 T (&arr)[N]。


数组引用的长度是类型的一部分
int (&)[4] 和 int (&)[5] 是两种不同的类型。用数组引用参数的函数无法直接接收不同长度的原始数组，除非使用函数模板推导 N 或改用 std::span / std::vector。
需要保留静态数组大小时优先使用数组引用或 std::array：当编写底层库或模板函数处理固定大小数组时，使用 T (&arr)[N] 可以避免退化并保留 N；在现代 C++ 应用代码中，更推荐直接使用 std::array<T, N> 或 std::vector<T>。



理解退化例外场景：牢记 sizeof、&arr 以及绑定到数组引用时不会发生退化，从而避免误判表达式类型。

核心总结：数组退化让 T[N] 在多数表达式中化身为 T*，而数组引用 T (&)[N] 则在不拷贝的前提下守住了数组类型与长度 N 的完整信息。


A native array knows its extent as part of its type. Yet a function that appears to accept that same array can lose the extent before its body begins. This difference explains several familiar C++ bugs.

```cpp
#include <cstddef>
#include <iostream>

void inspect(int values[10]) {
    std::cout << sizeof(values) << '\n';  // Size of int*, not ten ints.
}

int main() {
    int values[10]{};
    std::cout << sizeof(values) << '\n';  // 10 * sizeof(int).
    inspect(values);
}
```

On a typical 64-bit system with four-byte `int` and eight-byte pointers, this prints `40` and `8`. Those numbers are **platform-dependent**; the distinction between the array and the adjusted pointer parameter is not.

## What you'll learn

- Reason about the contiguous layout and size of a native `T[N]` array.
- Explain when `sizeof` observes an array type without evaluating an expression.
- Identify array-to-pointer decay and the contexts that preserve the array type.
- Read declarations such as `int (*row)[4]`, `int* rows[3]`, and `int grid[3][4]`.
- Design functions that preserve or explicitly carry the number of elements.

Focus on this material whenever you pass raw arrays to functions or use `sizeof` for element counts. Ownership, `const` combinations, and dynamic allocation deserve separate articles.

## An array is one object containing adjacent elements

A declaration such as `int values[4] = {10, 20, 30, 40};` defines **one array object** with four `int` element subobjects. The array type is `int[4]`; its bound `4` is part of the type.

Its elements appear in increasing subscript order in contiguous memory:

![Array memory layout and sizeof comparison](../../assets/figures/fundamentals/pointers-references-and-arrays/arrays-pointer-decay-and-sizeof/array-layout-and-sizeof.jpg)

The representation of each element, including any padding **inside** its type, is repeated. There are no extra gaps inserted between consecutive array elements beyond the bytes already included in `sizeof(T)`.

For a complete array type `T[N]`:

```text
sizeof(array) == N * sizeof(T)
```

This describes the array's *storage footprint*, not the count of values currently initialized or considered meaningful by the program.

```cpp
#include <cstddef>
#include <iostream>

int main() {
    int values[4] = {10, 20, 30, 40};

    std::cout << sizeof(values) / sizeof(values[0]) << '\n';
    std::cout << (&values[1] == &values[0] + 1) << '\n';
    std::cout << (&values[3] == &values[0] + 3) << '\n';
}
```

**Output:**

```text
4
1
1
```

!!! note "An array is not a pointer"

    The array occupies storage for **all** its elements. A pointer is a separate pointer-valued object when one is declared. Converting an array expression to a pointer does not rewrite the array's layout or turn the original object into a pointer.

## What `sizeof` actually does

`sizeof` returns a value of type `std::size_t`, measured in bytes (where one C++ byte is the size of `char`, not necessarily eight bits).
When its operand has a complete, non-function object type, `sizeof` determines the size of that type.

For ordinary standard C++ array types, bounds are fixed at compile time, so the array's size is a compile-time constant.
Standard C++ does **not** have runtime-sized variable-length arrays (VLAs); some compilers accept them as extensions, and extension behavior is not the model used here.

### An expression inside `sizeof` is not evaluated

The operand of the expression form `sizeof(expression)` is an **unevaluated operand**.
Its expression still has to be well-formed, but its normal runtime side effects do not occur.

```cpp
#include <cstddef>
#include <iostream>

int main() {
    int values[3] = {4, 5, 6};
    int index = 0;

    std::size_t bytes = sizeof(values[index++]);

    std::cout << bytes << '\n';
    std::cout << index << '\n';
}
```

The first line prints `sizeof(int)` (typically `4`); the second prints `0`. The increment does not run.

!!! warning "Unevaluated does not mean unchecked"

    `sizeof` still requires a valid operand and cannot generally be applied to a function type, `void`, or an incomplete object type. Also, `sizeof` does not make unrelated expressions safe: `values[index++]` would access an element if evaluated outside `sizeof`.

### An array and a pointer produce different sizes

```cpp
#include <cstddef>
#include <iostream>

int main() {
    double samples[5]{};
    double* first = samples;  // Array-to-pointer conversion.

    std::cout << sizeof(samples) << '\n';
    std::cout << sizeof(first) << '\n';
    std::cout << sizeof(samples[0]) << '\n';
}
```

`sizeof(samples)` is `5 * sizeof(double)`; `sizeof(first)` is the size of a `double*`; and `sizeof(samples[0])` is the size of one `double`.
Pointer size is implementation-dependent, and different pointer types are not universally required to have the same size.

The traditional element-count expression works **only while the expression still has an array type**:

```cpp
#include <cstddef>
#include <iostream>

int main() {
    int values[6]{};
    constexpr std::size_t count = sizeof(values) / sizeof(values[0]);
    std::cout << count << '\n';
}
```

**Output:**

```text
6
```

### Prefer `std::size` and `std::ssize` when appropriate

`std::size` in C++17 obtains a native array's element count. `std::ssize` in C++20 obtains a signed count.
Both also support suitable containers; neither can recover a native array's bound from a plain pointer.

=== "C++17: `std::size`"

    ```cpp
    #include <iostream>
    #include <iterator>

    int main() {
        int values[6]{};
        std::cout << std::size(values) << '\n';
    }
    ```

=== "C++20: `std::ssize`"

    ```cpp
    #include <iostream>
    #include <iterator>

    int main() {
        int values[6]{};
        auto count = std::ssize(values);
        std::cout << count << '\n';
    }
    ```

A mistake such as `std::size(ptr)` for a raw pointer fails to compile instead of silently calculating a bogus element count. That failure is useful.

## Array-to-pointer decay: a conversion, not an identity

In many expression contexts, an lvalue of array type `T[N]` (or array of unknown bound `T[]`) undergoes the **array-to-pointer conversion**.
The result is a prvalue pointer of type `T*` that points to the first element.

```cpp
#include <iostream>
#include <type_traits>

int main() {
    int values[3] = {7, 8, 9};
    int* first = values;

    static_assert(std::is_same_v<decltype(values), int[3]>);
    static_assert(std::is_same_v<decltype(first), int*>);

    std::cout << (*first == values[0]) << '\n';
    std::cout << (first + 1 == &values[1]) << '\n';
}
```

**Output:**

```text
1
1
```

The conversion produces a pointer **value**; it does not allocate another array or copy elements.
Think of it as handing someone the address of the first cell in a row, rather than handing over the complete row type.
This analogy is limited: a pointer carries no bound, and merely having an address does not establish that indexing beyond it is valid.

A plain array name also behaves like a **non-modifiable** pointer in assignment and increment expressions — similar in effect to a constant pointer (`T* const`), though the array itself is not a pointer object.
Because an array expression is not a modifiable lvalue of pointer type, you cannot reseat it or advance it directly:

```cpp
int main() {
    int values[3] = {10, 20, 30};
    int extra[3] = {40, 50, 60};

    int* p = values;  // Separate pointer variable: can be reassigned and incremented.
    p = extra;
    ++p;

    // values = extra;  // Ill-formed: array is not a modifiable lvalue.
    // values++;        // Ill-formed: cannot increment an array.
}
```

Use a separate pointer variable (or a range / span) when you need to point to different elements or move along a sequence rather than modifying the array name itself.

### Three essential contexts that preserve the array

These expressions do **not** apply the ordinary array-to-pointer conversion to `values`:

| Expression | Result | Why it matters |
| --- | --- | --- |
| `sizeof(values)` | Bytes occupied by the whole array | The array type is retained. |
| `&values` | Pointer to the entire array, `T (*)[N]` | Pointer arithmetic moves in whole arrays. |
| `decltype(values)` | Declared type `T[N]` | `decltype` inspects the declared type. |
| `decltype((values))` | Lvalue-reference type `T (&)[N]` | Parentheses make this a general lvalue expression. |

`decltype` is an unevaluated type query, not a runtime conversion. The distinction between `decltype(name)` and `decltype((name))` follows `decltype`'s special rules for unparenthesized id-expressions.

```cpp
#include <iostream>
#include <type_traits>

int main() {
    int values[3]{};

    static_assert(std::is_same_v<decltype(values), int[3]>);
    static_assert(std::is_same_v<decltype((values)), int (&)[3]>);
    static_assert(std::is_same_v<decltype(&values), int (*)[3]>);

    std::cout << sizeof(values) / sizeof(int) << '\n';
}
```

**Output:**

```text
3
```

!!! note "Not an exhaustive list of conversion-suppression contexts"

    Array-to-pointer conversion also does not occur in several other language contexts, including binding a matching array reference. String literals used for array initialization are another important special case. The three main cases above are the ones most useful for reading code involving `sizeof`, addresses, and type deduction.

### `values`, `&values[0]`, and `&values` are different types

```cpp
#include <iostream>
#include <type_traits>

int main() {
    int values[3] = {10, 20, 30};

    int* element_pointer = values;
    int (*array_pointer)[3] = &values;

    static_assert(std::is_same_v<decltype(element_pointer), int*>);
    static_assert(std::is_same_v<decltype(array_pointer), int (*)[3]>);

    std::cout << (element_pointer == &values[0]) << '\n';
    std::cout << ((*array_pointer)[2] == values[2]) << '\n';
}
```

Both pointer values identify storage beginning at the array's start, but their types encode different pointed-to objects:

![Array addresses and pointer arithmetic stride](../../assets/figures/fundamentals/pointers-references-and-arrays/arrays-pointer-decay-and-sizeof/array-address-pointer-arithmetic.jpg)

Do not dereference `(&values) + 1`: it is a one-past pointer, not another array object. Numerically similar addresses are not interchangeable pointer types.

## Multidimensional arrays are arrays of arrays

Consider this declaration:

```cpp
int grid[3][4];
```

Read it from the identifier outward: `grid` is an array of three elements, **each of which is an array of four `int` objects**. These rows are part of one contiguous array object; they are stored in row-major order.

![2D contiguous array versus array of pointers](../../assets/figures/fundamentals/pointers-references-and-arrays/arrays-pointer-decay-and-sizeof/multidim-array-vs-pointer-array.jpg)

### Decay removes only the outermost array layer

An expression `grid` decays to `int (*)[4]`, **not** `int**`. It points to the first row, and incrementing that pointer skips four `int` elements. `&grid` instead has type `int (*)[3][4]` and advances by the entire two-dimensional array.

```cpp
#include <cstddef>
#include <iostream>
#include <type_traits>

int main() {
    int grid[3][4]{};

    static_assert(std::is_same_v<decltype(grid), int[3][4]>);
    static_assert(std::is_same_v<decltype(grid + 0), int (*)[4]>);
    static_assert(std::is_same_v<decltype(&grid), int (*)[3][4]>);

    std::cout << sizeof(grid) / sizeof(int) << '\n';
    std::cout << sizeof(grid[0]) / sizeof(int) << '\n';
    std::cout << (&grid[1] == grid + 1) << '\n';
}
```

**Output:**

```text
12
4
1
```

`grid[0]` is itself an array of four `int` elements. In `sizeof(grid[0])`, that row array does not decay, so the result is `4 * sizeof(int)`.

### A pointer array is a different data structure

Compare these declarations:

| Declaration | Read it as | Storage held directly by the object |
| --- | --- | --- |
| `int grid[3][4]` | Three arrays of four `int` | Twelve contiguous `int` objects |
| `int (*row)[4]` | Pointer to an array of four `int` | One pointer object |
| `int* rows[3]` | Array of three pointers to `int` | Three contiguous pointer objects |
| `int** pp` | Pointer to a pointer to `int` | One pointer object |

The parentheses matter: `[]` binds more tightly than `*`, so `int* rows[3]` declares an array first. In `int (*row)[4]`, parentheses force `*row` to be the thing indexed as a four-element array.

```cpp
#include <iostream>

int main() {
    int first_row[4] = {1, 2, 3, 4};
    int second_row[2] = {5, 6};
    int third_row[1] = {7};

    int* rows[3] = {first_row, second_row, third_row};

    std::cout << rows[0][3] << '\n';
    std::cout << rows[1][1] << '\n';
    std::cout << rows[2][0] << '\n';
}
```

**Output:**

```text
4
6
7
```

The pointer array is contiguous **as an array of pointers**. Its pointees can be in separate locations and may have different lengths; no row lengths are stored in the pointer array itself. An actual `int[3][4]` is not implicitly convertible to `int**`.

## Function parameters: the array syntax trap

A function parameter written with an array type is **adjusted to a pointer type** as part of forming the function's parameter type. These declarations therefore describe the same function signature:

```cpp
// Declaration-only example: all three declarations refer to the same function.
void consume(int values[]);
void consume(int values[10]);
void consume(int* values);
```

The `[10]` in a parameter declaration does **not** enforce a ten-element argument or create an array parameter. Inside the function body, `values` is a pointer object, and `sizeof(values)` measures that pointer.

```cpp
#include <cstddef>
#include <iostream>

void consume(int values[], std::size_t count) {
    std::cout << sizeof(values) << '\n';
    for (std::size_t i = 0; i < count; ++i) {
        std::cout << values[i] << (i + 1 == count ? '\n' : ' ');
    }
}

int main() {
    int values[3] = {10, 20, 30};
    consume(values, 3);
}
```

The first line is the size of `int*` on the target platform; the following line is `10 20 30`. This interface requires the caller to supply a correct count. Passing a count larger than the accessible range can cause out-of-bounds access and undefined behavior.

!!! warning "`sizeof` cannot restore information that was discarded"

    Once you have only an `int*`, neither `sizeof(ptr) / sizeof(ptr[0])` nor `std::size(ptr)` gives the original array length. The former computes a platform-dependent ratio; the latter does not compile for a raw pointer.

### Preserve the bound with an array reference

A reference parameter can bind to the entire array, preserving the bound in the parameter type. A template can deduce that bound automatically.

```cpp
#include <cstddef>
#include <iostream>

// N is deduced from the argument's array type.
template <std::size_t N>
void inspect(int (&values)[N]) {
    std::cout << N << '\n';
    std::cout << sizeof(values) / sizeof(values[0]) << '\n';
}

int main() {
    int a[3] = {1, 2, 3};
    int b[5] = {4, 5, 6, 7, 8};

    inspect(a);
    inspect(b);
}
```

**Output:**

```text
3
3
5
5
```

The reference does not create another array. Unlike `int*`, this parameter cannot bind to an unrelated pointer value, and a different array length instantiates a different specialization.

### A multidimensional parameter retains the inner extent

The same outermost-dimension rule applies to multidimensional array parameters:

```cpp
#include <iostream>

void show(int grid[][4], int rows) {
    for (int r = 0; r < rows; ++r) {
        std::cout << grid[r][0] << '\n';
    }
}

int main() {
    int grid[2][4] = {
        {1, 2, 3, 4},
        {5, 6, 7, 8}
    };
    show(grid, 2);
}
```

`grid` in `show` has the adjusted type `int (*)[4]`. The outer bound is absent; the **inner bound of four** is essential for row indexing. `void show(int grid[][])` is not a valid substitute: the inner array type lacks the bound needed here.

### Prefer an explicit view for runtime-sized input

C++20 `std::span<T>` provides a **non-owning view** consisting conceptually of a pointer and an extent. It accepts native arrays and compatible contiguous ranges; `size()` reports the number of elements. A span does not extend the lifetime of the elements it views.

=== "C++20: `std::span`"

    ```cpp
    #include <iostream>
    #include <span>

    void display(std::span<const int> values) {
        std::cout << values.size() << '\n';
        for (int value : values) {
            std::cout << value << ' ';
        }
        std::cout << '\n';
    }

    int main() {
        int values[3] = {2, 4, 6};
        display(values);
    }
    ```

=== "C++17: `std::array`"

    ```cpp
    #include <array>
    #include <iostream>

    void display(const std::array<int, 3>& values) {
        std::cout << values.size() << '\n';
        for (int value : values) {
            std::cout << value << ' ';
        }
        std::cout << '\n';
    }

    int main() {
        std::array<int, 3> values = {2, 4, 6};
        display(values);
    }
    ```

`std::array<T, N>` is a container with its own type and value semantics, not a drop-in parameter type for an existing native `T[N]`. When designing new fixed-size data objects, it is usually preferable to raw arrays. For a non-owning parameter accepting varying lengths, `std::span` is often the clearer C++20 choice.

### Pick the interface based on the contract

| Contract | Typical interface | Extent information |
| --- | --- | --- |
| Existing C API or pointer-based protocol | `T* data, std::size_t count` | Supplied separately |
| Must accept a native array with its bound | `T (&arr)[N]` in a function template | Compile-time bound `N` |
| C++20 borrowed contiguous sequence | `std::span<T>` | Runtime `size()` |
| New fixed-size value object | `std::array<T, N>` | Compile-time `N` and `size()` |

A pointer plus a count and a span both describe non-owning access. Neither alone promises that the memory remains alive. This article covers extent and layout, not the full lifetime or ownership contract.

## Common pitfalls

- `sizeof(array)` counts **bytes**, not elements.
- `sizeof(pointer)` counts the pointer object, even if it points to an array.
- An array parameter written `T parameter[N]` is adjusted to `T*`.
- A multidimensional array decays to a pointer to its **first row**, not to `T**`.
- `std::size` rejects a plain pointer; that is a feature, not a missing overload.
- The fact that `sizeof(expression)` does not evaluate the expression does not mean the expression can be ill-formed.

## Self-check

### Exercise 1: predict the output

What does this program print?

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

    `sizeof(values)` counts both rows; dividing by one row's byte count yields `2`. Dividing one row's byte count by one element's byte count yields `3`.

### Exercise 2: compile or not?

Does the following code compile in C++17?

```cpp
#include <iterator>

int main() {
    int values[4]{};
    int* ptr = values;
    auto count = std::size(ptr);
    (void)count;
}
```

??? note "Solution"

    **No.** `std::size` has no applicable overload for a raw `int*`. Replace `ptr` with `values` while the array is still in scope, or pass an explicit extent alongside the pointer.

### Exercise 3: spot the type mismatch

Will this compile?

```cpp
int main() {
    int grid[2][4]{};
    int** ptr = grid;
    (void)ptr;
}
```

??? note "Solution"

    **No.** `grid` converts to `int (*)[4]`. It does not convert to `int**`. A correct pointer to a row can be declared as `int (*ptr)[4] = grid;`.

### Exercise 4: find the bug and repair it

Why is this function incorrect?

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

    The parameter `data` is adjusted to `int*`. Therefore, `sizeof(data)` measures the pointer, and the result is not reliably seven. The code is well-formed, although a compiler may warn about `sizeof` on an array parameter.

    A fixed-array solution that preserves the bound is:

    ```cpp
    #include <cstddef>

    template <std::size_t N>
    constexpr std::size_t count_elements(int (&)[N]) {
        return N;
    }

    int main() {
        int values[7]{};
        return count_elements(values) == 7 ? 0 : 1;
    }
    ```

## Quick reference

| Question | Correct mental model |
| --- | --- |
| What is `T a[N]`? | One array object containing `N` contiguous `T` elements. |
| What does `sizeof(a)` mean? | Total bytes of the complete array when `a` is still an array expression. |
| Does `sizeof(a[i++])` increment `i`? | No; the operand is unevaluated. |
| What does `a` usually convert to? | A prvalue `T*` to the first element. |
| What is `&a`? | A `T (*)[N]` pointing to the entire array. |
| What is `decltype(a)`? | `T[N]` for a declared array named `a`. |
| What is `decltype((a))`? | `T (&)[N]` for an lvalue array `a`. |
| What does `int matrix[R][C]` decay to? | `int (*)[C]`, a pointer to the first row. |
| Is `int* p[N]` a row pointer? | No; it is an array of `N` pointers. |
| Does `void f(T a[N])` retain `N`? | No; the parameter type is adjusted to `T*`. |
| How can a function preserve `N`? | Bind `T (&a)[N]`, usually via a template. |
| How can C++20 accept a borrowed range with a length? | Use `std::span<T>` and its `size()` member. |

**Core rule:** An array's bound belongs to its array type. Array-to-pointer conversion gives you a pointer to the first element, not a pointer carrying that bound. Design APIs so the required extent is preserved or passed explicitly.
