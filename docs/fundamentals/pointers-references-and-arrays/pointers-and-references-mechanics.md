---
title: "Pointers and References: Core Mechanics"
description: "Understand object identity, binding, indirection, ABI representation, and practical pointer-versus-reference choices in modern C++."
tags:
  - pointers
  - references
  - abi
---

# Pointers and References: Core Mechanics

!!! info "Before you begin"

    - **Standard baseline:** C++17 / C++20
    - **Prerequisites:** Basic C++ types, variable declarations, initialization, assignment, and functions.

Why can you redirect a pointer but not a reference? Follow the two marked assignments. Which object changes in each case?

```cpp
#include <iostream>

int main() {
    int a = 10;
    int b = 20;

    int* ptr = &a;
    int& ref = a;

    ptr = &b;  // A
    ref = b;   // B

    std::cout << a << ' ' << b << '\n';
    std::cout << *ptr << ' ' << ref << '\n';
    std::cout << std::boolalpha << (&ref == &a) << '\n';
}
```

Output:

```text
20 20
20 20
true
```

Line A changes the pointer `ptr`. It now points to `b`, while `a` is still `10`. Line B has the same effect as `a = b;` because `ref` names `a`. Both integers now hold `20`.

The second line of output hides an important difference. **`*ptr` names `b`, and `ref` still names `a`.** The last line confirms this by comparing `&ref` with `&a`.

[![Assigning to ptr redirects it from a to b. Assigning through ref copies the value of b into a.][pointer-vs-reference-assignment]][pointer-vs-reference-assignment]

[pointer-vs-reference-assignment]: ../../assets/figures/fundamentals/pointers-references-and-arrays/pointers-and-references-mechanics/pointer-vs-reference-assignment.jpg

## What you'll learn

- Distinguish a pointer's own identity from the identity of its target.
- Predict the effects of initialization, assignment, and multiple levels of indirection.
- Recognize uninitialized and null pointers, and spot dangling pointers and references.
- Separate C++ language guarantees from ABI conventions and compiler optimizations.
- Choose parameter and return types based on whether a target is required, who owns it, and how long it stays alive.

## The object model

### Declarations versus expressions

A **pointer variable** is an object that stores a pointer value. A **reference** binds to an object or function and acts as an alias for it. To read the opening example, start by checking where `*` and `&` appear.

| Code | Context | Meaning |
| --- | --- | --- |
| `int* ptr = &a;` | Declaration | The `*` declares `ptr` as a pointer to `int`. |
| `int& ref = a;` | Declaration | The `&` declares `ref` as an lvalue reference to `int`. |
| `&a` | Expression | The address-of operator produces a pointer to `a`. |
| `*ptr` | Expression | The dereference operator identifies the object that `ptr` points to. |

In `int* ptr = &a;`, the expression `&a` supplies the initial **pointer value**. The **pointer object** `ptr` stores that value. Later, `ptr = &b;` replaces it.

!!! tip "Declare one variable per line"

    In `int* p, q;`, the `*` applies only to `p`. The variable `q` is an `int`. To declare two pointers, write `int* p = nullptr;` and `int* q = nullptr;` on separate lines.

### A pointer variable is an object

A pointer variable has its own type, lifetime, and storage. Its value can point to an object (including an array element) or a function, represent a position just past the end of an array, be null, or be invalid.

A pointer variable is itself an object, so you can take its address. What type do you need to store the address of an `int*`?

```cpp
#include <iostream>

int main() {
    int value = 42;
    int* ptr = &value;
    int** pp = &ptr;

    std::cout << std::boolalpha;
    std::cout << (ptr == &value) << '\n';
    std::cout << (*pp == ptr) << '\n';
    std::cout << sizeof(ptr) << '\n';
}
```

The first comparison evaluates to `true` because `ptr` points to `value`. The expression `&ptr` gives the address of the pointer object itself, so its type is `int**`.

Each dereference here produces an **lvalue**. In this example, you can use the resulting expression to read or modify the object it identifies.

- `*pp` is an `int*` lvalue designating `ptr`. Both sides of `*pp == ptr` read the same pointer object, so the second comparison is also `true`.
- `**pp` is an `int` lvalue designating `value`. Reading it would give you `42`.

The last line of output gives the size of the pointer object in bytes. An `int*` commonly occupies 8 bytes on 64-bit desktop platforms.

??? info "What can a `void*` point to?"

    A `void*` can hold the address of an object without specifying its type. For example, given `int value = 42;`, you can write `void* addr = &value;`. The object is still an `int`. To read it, convert the pointer back to the correct type, as in `*static_cast<int*>(addr)`.

    Use `const void*` for the address of a `const` object. Standard C++ provides no implicit conversion from a function pointer to `void*`.

### A reference is not an object

A reference can bind to an object or a function. There is no reference type `void&`. What happens if you try to take the address of the reference itself?

```cpp
#include <iostream>

int main() {
    int value = 42;
    int& ref = value;

    ref = 99;
    std::cout << value << '\n';
    std::cout << std::boolalpha << (&ref == &value) << '\n';
}
```

Output:

```text
99
true
```

In both `ref = 99;` and `&ref`, the expression `ref` designates `value`. The assignment writes `99` into that integer, and the built-in address-of operator gives you its address. There is no separate reference object whose address you could obtain. Even if the compiler uses storage to implement the binding, `&ref` still gives you `&value`.

For a class that overloads `operator&`, the expression `&obj` may call that overload. Use `std::addressof(obj)` from `<memory>` to obtain the object's address directly.

### Structural restrictions on references

Each of the following declarations is intentionally ill-formed.

```cpp
int& refs[3];        // Error: array of references
int&* ptr;           // Error: pointer to reference
int& ref = nullptr;  // Error: cannot bind an int& to nullptr
```

Array elements must be objects, and a pointer can point to an object or a function. A reference is neither, so C++ rules out both arrays of references and pointers to references.

The last declaration fails because `nullptr` has type `std::nullptr_t` and cannot initialize an `int&`. A reference has no null state of its own. It can, however, name a pointer that holds a null value, as we'll see in [References to pointer objects](#references-to-pointer-objects).

### Storing aliases in a container

To store non-owning aliases in an array or a container, use pointers or `std::reference_wrapper<T>`. Each wrapper is an object with its own storage, and its `get()` member returns a reference to the target.

```cpp
#include <functional>
#include <iostream>

int main() {
    int a = 1;
    int b = 2;
    std::reference_wrapper<int> refs[] = {a, b};
    refs[0].get() = 10;
    refs[0] = std::ref(b);
    refs[0].get() = 20;
    std::cout << a << ' ' << b << '\n';
}
```

Output:

```text
10 20
```

The first assignment through `refs[0].get()` writes `10` to `a`. The assignment `refs[0] = std::ref(b);` redirects the wrapper to `b`, so the next assignment through `get()` writes `20` to `b`.

A wrapper borrows its target. Make sure the target stays alive for as long as you use it through the wrapper.

## Initialization, binding, and assignment

### References require binding

A local pointer object can exist before you give it a usable value. A reference needs a target as soon as its lifetime begins. Consider these declarations inside a function:

```cpp
int* p;            // Well-formed local declaration; indeterminate value
int* q = nullptr;  // Well-formed; known null state
int& r;            // Ill-formed local definition
```

The declaration of `p` is valid, but its value is indeterminate. Under C++17 and C++20, even testing `if (p)` before assigning a value would cause undefined behavior (UB). When you have no target yet, initialize the pointer to `nullptr`, as with `q`. You can safely test `q` before deciding whether to dereference it.

A pointer with static storage duration and no explicit initializer is zero-initialized to a null pointer value. This applies to both a local `static int* p;` and a namespace-scope `int* p;`.

The local definition `int& r;` is ill-formed because it provides no target for `r`. You cannot fix it by writing `r = x;` on the next line. That assignment would already need an object to write to.

### When can a reference declaration omit the initializer?

A declaration can specify a reference type even when the target is supplied elsewhere. In the following program, all four marked declarations omit an initializer. Trace how each one leads back to the same integer, `x`.

```cpp
#include <iostream>

void increment(int& value);  // A: Function parameter
int& get_value();            // B: Return type

struct Holder {
    int& ref;                // C: Reference member
};

extern int& alias;           // D: Declaration without a definition

int x = 10;
int& alias = x;

void increment(int& value) {
    ++value;
}

int& get_value() {
    return x;
}

int main() {
    Holder h{x};
    increment(x);
    ++get_value();
    ++h.ref;
    ++alias;

    std::cout << x << '\n';
}
```

Output:

```text
14
```

| Declaration | Where does the binding come from? |
| --- | --- |
| A. Function parameter | The call `increment(x)` binds `value` to the argument `x`. |
| B. Return type | The statement `return x;` makes the call `get_value()` refer to `x`, so `++get_value()` increments `x`. |
| C. Reference member | `Holder h{x};` binds `h.ref` to `x` when `h` is initialized. |
| D. `extern` declaration | The definition `int& alias = x;` supplies the initializer omitted from the earlier declaration. |

Each increment adds one to `x`. The namespace-scope integer stays alive throughout `main`, so all four uses are valid. None of these declarations creates an unbound reference that you can bind later by assignment.

### Assignment cannot reseat a reference

The opening example ended with two equal values. To see which object each name identifies, try writing through both the pointer and the reference.

```cpp
#include <iostream>

int main() {
    int first = 10;
    int second = 20;
    int* ptr = &first;
    int& ref = first;

    ptr = &second;
    *ptr = 30;
    ref = second;
    ref = 40;

    std::cout << first << ' ' << second << '\n';
}
```

Output:

```text
40 30
```

Initially, `ptr` points to `first` and `ref` names `first`. Follow the two integers after each assignment:

| Expression | Effect | `first` | `second` |
| --- | --- | --- | --- |
| `ptr = &second` | Redirects `ptr` to `second` | `10` | `20` |
| `*ptr = 30` | Writes through `ptr` to `second` | `10` | `30` |
| `ref = second` | Copies the current value of `second` into `first` | `30` | `30` |
| `ref = 40` | Writes to `first` again | `40` | `30` |

For a class type, assignment through a reference calls the selected assignment operator on the referenced object. The binding stays the same.

### Copying pointers and initializing references

```cpp
#include <iostream>

int main() {
    int a = 1;
    int b = 2;
    int* p = &a;
    int* q = p;
    int& r = a;
    int& s = r;

    q = &b;
    s = 7;
    std::cout << *p << ' ' << *q << ' ' << r << '\n';
}
```

Output:

```text
7 2 7
```

The declaration `int* q = p;` copies the address of `a` into a second pointer object. Redirecting `q` to `b` leaves `p` pointing to `a`.

In `int& s = r;`, the initializer `r` already designates `a`. The new reference `s` binds directly to `a` without adding a level of indirection. After `s = 7;`, both `*p` and `r` read `7` from `a`, while `*q` reads `2` from `b`.

## Indirection and access

### Multiple levels of pointers

```cpp
#include <iostream>

int main() {
    int value = 42;
    int* p = &value;
    int** pp = &p;
    int*** ppp = &pp;

    ***ppp = 100;
    std::cout << value << '\n';
}
```

Output:

```text
100
```

There are four distinct objects here. The pointer `ppp` stores the address of `pp`, which stores the address of `p`. The last pointer, `p`, stores the address of `value`. The addresses in the diagram are illustrative.

[![Multiple levels of pointer indirection][multiple-pointer-indirection]][multiple-pointer-indirection]

[multiple-pointer-indirection]: ../../assets/figures/fundamentals/pointers-references-and-arrays/pointers-and-references-mechanics/multiple-pointer-indirection.jpg

| Expression | Type | Designates |
| --- | --- | --- |
| `ppp` | `int***` | Pointer object `ppp` |
| `*ppp` | `int**` | Pointer object `pp` |
| `**ppp` | `int*` | Pointer object `p` |
| `***ppp` | `int` | Object `value` |

Each `*` produces an lvalue designating the next object. By the third dereference, `***ppp` designates `value`, so `***ppp = 100;` changes only the integer. All three pointers keep their original values.

To follow the chain safely, each pointer you dereference must designate a live object of the appropriate type. A null or dangling pointer at any level breaks the chain. The number of steps in the C++ expression does not prescribe how many machine loads the compiler must emit.

### Checking each level

```cpp
#include <iostream>

void print_value(int** pp) {
    if (pp != nullptr && *pp != nullptr) {
        std::cout << **pp << '\n';
    }
}

int main() {
    int value = 42;
    int* p = &value;
    print_value(&p);
    p = nullptr;
    print_value(&p);
    print_value(nullptr);
}
```

The program prints `42` only once. The built-in `&&` evaluates its left operand first and evaluates the right operand only if the left one is true.

1. **`print_value(&p)` before resetting `p`.** The outer pointer `pp` points to `p`, and `p` points to `value`. Both checks pass, so `**pp` reads `42`.
2. **`print_value(&p)` after `p = nullptr;`.** The address `&p` is still valid. The first check passes, but the second reads the new null value of `p` and fails. The function skips the output statement.
3. **`print_value(nullptr)`.** The first check fails. Short-circuit evaluation skips `*pp != nullptr` entirely, so the function never dereferences the null outer pointer.

These checks handle null pointers. They cannot establish that a target is still alive, and even the checks themselves require initialized pointer values.

### References to pointer objects

A pointer cannot point to a reference, but a reference can bind to a pointer object.

```cpp
int* ptr = nullptr;
int*& ref = ptr;
```

Here `ref` names a live pointer object, `ptr`. The expression `ref == nullptr` tests the value stored in that pointer. Assigning an address through `ref` changes `ptr`, which lets a function redirect the caller's pointer.

```cpp
#include <iostream>

void redirect(int*& slot, int& target) {
    slot = &target;
}

int main() {
    int a = 10;
    int b = 20;
    int* p = &a;
    redirect(p, b);
    std::cout << *p << '\n';
}
```

Output:

```text
20
```

Read `int*& slot` from the name outward. The `&` makes `slot` a reference, and `int*` tells you what it binds to. In `redirect(p, b)`, `slot` names the caller's pointer `p`, and `target` names `b`. The assignment `slot = &target;` therefore has the same effect as `p = &b;` in `main`. Reading `*p` now gives `20`.

If the parameter were `int* slot`, the function would receive a copy of the pointer. Reassigning that copy would leave `p` pointing to `a`. In a C-style interface, the function can instead take an `int**` parameter and the caller can pass `&p`.

### What does `sizeof` measure?

```cpp
#include <iostream>

int main() {
    int value = 42;
    int& ref = value;
    int* ptr = &value;

    static_assert(sizeof(int&) == sizeof(int));
    static_assert(sizeof(ref) == sizeof(value));
    std::cout << sizeof(ptr) << '\n';
}
```

The two assertions reach the same result in different ways. When given a reference type, `sizeof(int&)` measures the referenced type, `int`. When given the expression `ref`, `sizeof` measures the type of the object it names, just as `sizeof(value)` does. Neither form tells you how much storage the implementation uses for the binding.

By contrast, `sizeof(ptr)` measures the pointer object itself. Its size can differ from `sizeof(int)`. On a typical x86-64 desktop, these sizes are 8 and 4 bytes, respectively. For a general `T&`, `sizeof(T&)` is ill-formed if `T` is an incomplete object type or a function type.

### What do `++p` and `++ref` change?

Built-in pointer arithmetic requires a pointer to a complete object type. Standard C++ therefore rules out incrementing a `void*` or a function pointer.

For a pointer into an array, adding or subtracting an offset must keep the result within the array or one position past its end. You can use that **one-past pointer** as a stopping point. Dereferencing it or advancing it farther has undefined behavior. For pointer arithmetic, a single object that is not an array element behaves like an array of length one.

Suppose `p` points to the first element of an array and `ref` names that same element. Predict the result of each increment.

```cpp
#include <iostream>

int main() {
    int items[] = {10, 20};
    int* p = &items[0];
    int& ref = items[0];

    ++ref;
    ++p;
    std::cout << items[0] << ' ' << *p << ' ' << ref << '\n';
}
```

Output:

```text
11 20 11
```

Here `++ref` is equivalent to `++items[0]`. It changes the first integer from `10` to `11`. The reference has no independent address value to advance. The expression `++p` advances the pointer to `items[1]`, so `*p` reads `20` while `ref` still names the first element.

What changes if the reference names a pointer? Compare these two increments in a fresh example.

```cpp
#include <iostream>

int main() {
    int items[] = {10, 20};
    int* p = &items[0];
    int& value_ref = *p;
    int*& pointer_ref = p;

    ++value_ref;    // Increments items[0]
    ++pointer_ref;  // Advances p to items[1]

    std::cout << value_ref << ' ' << *p << '\n';
}
```

Output:

```text
11 20
```

The expression `*p` identifies the first element when `value_ref` is initialized. Advancing `p` changes what `*p` identifies, but `value_ref` still names that first element. Both references keep their original bindings.

## When pointers and references dangle

### Null, uninitialized, and dangling pointers

A pointer can be safe to test even when it cannot be dereferenced. The distinction matters when deciding whether a null check is enough.

| Situation | What you can do |
| --- | --- |
| `int* p = nullptr;` | Test `p` or assign it an address. Dereferencing it is invalid. |
| Automatic local `int* p;` | Assign a value before reading or testing `p`. |
| `p` points to a live, initialized `int` | Read the integer through `*p`. |
| The storage for the target has been released | Replace the invalid pointer value before using `p` again. |

A reference must have a binding, but that binding can outlive the target. A pointer or reference that outlives its target is said to **dangle**.

### Why pointers and references to automatic locals dangle

Both functions below have the same lifetime bug. A compiler may warn about either return statement.

```cpp
int* bad_pointer() {
    int local = 42;
    return &local;
}

int& bad_reference() {
    int local = 42;
    return local;
}
```

Each `local` is destroyed as its function returns. Reading the integer through either result has undefined behavior. Since each function creates a new integer, return it by value.

!!! danger "A null check cannot establish that an object is alive"

    Once the target's storage duration ends, a pointer to that storage becomes invalid. In C++17 and C++20, dereferencing that invalid pointer has undefined behavior. Even comparing its value with `nullptr` has implementation-defined behavior.

A reference requires a target when it binds. That target can still be destroyed before the next use. When a function **borrows** an object, it uses that object without taking ownership. If it returns a pointer or reference to the object, the caller needs to know [how long the result remains valid](#returning-a-reference-or-a-pointer).

## Assembly and ABI perspective

### Language guarantees and ABI conventions

How does a separately compiled function find an integer passed by reference? The C++ standard leaves it unspecified whether a reference requires storage. An application binary interface (ABI)[^abi] specifies how the caller passes arguments to the function.

On typical x86-64 Linux systems, the Itanium C++ ABI specifies that a reference parameter is passed as a pointer to the bound object. The System V AMD64 calling convention determines where that pointer goes. Despite its name, the Itanium C++ ABI is also used on architectures such as x86-64.

### Inspecting generated assembly

Save this complete translation unit as `abi.cpp`.
It is intended for assembly generation rather than linking as a standalone executable.

```cpp
int read_pointer(int* p) {
    return *p;
}

int read_reference(int& r) {
    return r;
}

int local_alias() {
    int value = 42;
    int& ref = value;
    return ref + 1;
}
```

On an x86-64 Linux system with GCC, generate Intel-syntax assembly:

```bash
g++ -std=c++20 -O2 -S -masm=intel abi.cpp -o abi.s
```

Representative assembly, with symbol names simplified and directives omitted:

```asm
read_pointer:
    mov eax, DWORD PTR [rdi]
    ret

read_reference:
    mov eax, DWORD PTR [rdi]
    ret

local_alias:
    mov eax, 43
    ret
```

In `read_pointer`, the caller supplies the address stored in `p`. In `read_reference`, the caller supplies the address of the integer bound to `r`. Both addresses arrive in `rdi` under this calling convention. Both functions need the same operation, so `mov eax, DWORD PTR [rdi]` loads the four-byte integer at that address into the return register `eax`.

In `local_alias`, the compiler already knows that `ref` names `value` and that `value` is `42`. At `-O2` it can fold `ref + 1` into `43`. The instruction `mov eax, 43` places the constant in the return register. Neither local needs a stack slot in this version.

Try `-O0` to see whether your compiler keeps additional stack slots. Exact output depends on the compiler, options, architecture, and ABI. Windows x64, for example, uses different argument registers.

!!! note "What the assembly tells you"

    The same load instruction works for both functions because each reads an integer at a supplied address. Their callers still have different obligations. A caller can pass `nullptr` to a pointer parameter, though doing so here would cause undefined behavior when `read_pointer` dereferences it. The reference parameter requires a binding to an integer.

### Reference members and storage

```cpp
#include <iostream>

struct PointerHolder {
    int* ptr;
};

struct ReferenceHolder {
    int& ref;
};

int main() {
    int value = 42;
    PointerHolder p{&value};
    ReferenceHolder r{value};
    std::cout << sizeof(p) << ' ' << sizeof(r) << '\n';
    std::cout << sizeof(r.ref) << '\n';
}
```

Typical output on x86-64 Linux:

```text
8 8
4
```

Why does the second line print `4` when `sizeof(r)` is `8`? The two expressions measure different objects:

- `sizeof(r)` measures the entire `ReferenceHolder`, including the representation of its reference member and any padding. On this implementation, the holder occupies 8 bytes, just like `PointerHolder`.
- `sizeof(r.ref)` measures the type of the integer that `r.ref` designates. It equals `sizeof(value)`, which is 4 bytes here.

The equality `sizeof(r.ref) == sizeof(int)` is portable. Whether the two holders have the same size depends on the implementation and target ABI.

!!! note "References are not inherently faster than pointers"

    Both forms can compile to identical instructions. Multiple pointers or references can also designate the same object, so a reference alone gives the compiler no guarantee of exclusive access. Choose the interface that expresses your intent and measure performance when it matters.

## Choosing an interface

### Required and optional parameters

Should a caller be able to request an update when there is no counter? Compare how these functions handle that choice.

```cpp
#include <iostream>

struct Counter {
    int value = 0;
};

void increment(Counter& counter) {
    ++counter.value;
}

void increment_if_present(Counter* counter) {
    if (counter != nullptr) {
        ++counter->value;
    }
}

int main() {
    Counter counter;
    increment(counter);
    increment_if_present(&counter);
    increment_if_present(nullptr);
    std::cout << counter.value << '\n';
}
```

Output:

```text
2
```

The first two calls increment the same counter. The third call passes `nullptr`, which `increment_if_present` explicitly handles by skipping the update. Both functions borrow the counter when one is supplied.

[![increment borrows an existing counter by reference. increment_if_present accepts a pointer and skips the update for nullptr.][borrowing-contract-interfaces]][borrowing-contract-interfaces]

[borrowing-contract-interfaces]: ../../assets/figures/fundamentals/pointers-references-and-arrays/pointers-and-references-mechanics/borrowing-contract-interfaces.jpg

A pointer parameter can also require a valid target. Check the function's contract before passing `nullptr`.

### Returning a reference or a pointer

Suppose a program stores each counter as an integer in a map keyed by ID. A missing counter might indicate a configuration error, or it might be an ordinary search result. The same collection can support both policies.

```cpp
#include <iostream>
#include <map>

using Counters = std::map<int, int>;

int& require_counter(Counters& counters, int id) {
    return counters.at(id);
}

int* find_counter(Counters& counters, int id) {
    auto it = counters.find(id);
    if (it == counters.end()) {
        return nullptr;
    }
    return &it->second;
}

int main() {
    Counters counters{{7, 10}};

    int& count = require_counter(counters, 7);
    ++count;

    if (int* p = find_counter(counters, 7)) {
        ++*p;
    }

    std::cout << count << '\n';
    std::cout << std::boolalpha << (find_counter(counters, 9) == nullptr) << '\n';
}
```

Output:

```text
12
true
```

Both increments change the same integer. The first takes it from `10` to `11`, and the second takes it to `12`. The local iterator `it` goes out of scope when `find_counter` returns, but the integer belongs to the map in `main`.

| Question | `require_counter` | `find_counter` |
| --- | --- | --- |
| What happens if the ID exists? | Returns a reference to the stored integer. | Returns a pointer to the same integer. |
| What happens if the ID is missing? | `at` throws `std::out_of_range`. | Returns `nullptr`. |
| What must the caller do? | Supply a known ID or be prepared for an exception. | Check for a match before dereferencing the result. |

A reference return promises a target **when the function returns normally**. The function can still report failure by throwing. A pointer return lets the caller handle absence as an ordinary result.

**Who owns the integer?** The map does. Neither function transfers ownership or extends the integer's lifetime. Erasing ID `7` or destroying the map makes both the reference and any saved pointer to that integer dangle. Erasing a different ID leaves them valid. Other containers have different invalidation rules.

If you need the current value after the entry is erased, copy it while the entry is still alive. For example, `int snapshot = count;` creates an independent integer.

### References in class interfaces

References also let class operations work directly with existing objects. For a class `T`, three common declarations illustrate different roles.

| Declaration | Role of the reference |
| --- | --- |
| `T(const T& other);` | A typical copy constructor reads the source through a const reference. |
| `T(T&& other);` | A typical move constructor can reuse resources from the source. Binding the parameter alone transfers nothing. |
| `T& operator+=(const T& rhs);` | Returning `*this` by reference lets `(a += b) += c` update `a` twice. |

For a selection that can change, a pointer member is a natural fit. For example, a non-owning member declared as `Counter* selected = nullptr;` can point to a different counter after each selection, and `nullptr` can represent an empty selection. Clear the selection before the owner destroys the selected counter.

### Practical decision table

For a small, inexpensive value that the function only needs to read, passing by value is often simplest. When the function needs access to an existing object, decide whether the caller must supply one, whether the function may modify it, and who owns it.

| Requirement | Typical choice | Reason |
| --- | --- | --- |
| Required mutable access | `T&` | The function can modify the caller's object. |
| Required read-only access | `const T&` | The function can read the object through the reference without copying it. |
| Optional mutable access | `T*` | A null pointer can indicate absence. |
| Optional read-only access | `const T*` | The pointer can be null and provides read-only access when present. |
| Redirectable non-owning member | `T*` | The member can point to a different object later. |
| Update the caller's pointer | `T*&` or `T**` | The function can assign to the caller's pointer object. |
| C API interoperability | `T*` or `T**` | Match the C function's parameter types. |
| Collection of aliases | `std::reference_wrapper<T>` or `T*` | Both are object types suitable for container elements. |
| Transfer exclusive ownership | `std::unique_ptr<T>` by value | The recipient takes responsibility for the object. |
| Share ownership | `std::shared_ptr<T>` by value | The recipient participates in shared lifetime management. |

For a lookup that only allows reading, return `const T&` or `const T*` as appropriate. The same lifetime rules apply.

## Common pitfalls

| Mistake | What to do instead |
| --- | --- |
| Testing an uninitialized local pointer with `if (p)` | Initialize it before the first read. |
| Using `ref = other` to redirect a reference | Use a pointer or a `std::reference_wrapper` when you need to change targets. |
| Treating a null check as a lifetime check | Track the owner and the operations that invalidate pointers and references. |
| Returning a reference to an automatic local object | Return the value directly. |
| Using `sizeof(ref)` to estimate storage for a binding | Use `sizeof` on the enclosing class to measure its total size, including padding. |
| Assuming two reference parameters name different objects | Check whether the caller may pass the same object twice. |

## Self-check

### Exercise 1: Predict the output

```cpp
#include <iostream>

int main() {
    int a = 3;
    int b = 5;
    int& r = a;
    int* p = &a;
    r = b;
    p = &b;
    *p = 9;
    std::cout << a << ' ' << b << ' ' << r << '\n';
}
```

??? note "Solution"

    The output is `5 9 5`. Assigning `b` to `r` copies the integer value into `a`. Redirecting `p` does not change `r`, and writing through `p` changes only `b`.

### Exercise 2: Which declarations compile?

Assume the first two declarations appear inside a function. Consider each declaration from `a` through `e` independently.

```cpp
int x = 1;
int* p = &x;
int& a = x;
int*& b = p;
int& c;
int&* d;
int& e[2];
```

??? note "Solution"

    `a` and `b` are valid: one binds to an integer, the other to a pointer object. `c` lacks a required initializer for a local reference definition. `d` attempts to declare a pointer to a reference, and `e` attempts to declare an array of references. Both are ill-formed.

### Exercise 3: Fix the lifetime bug

The following intentionally unsafe program fragment returns a reference to a local object:

```cpp
int& make_value() {
    int value = 42;
    return value;
}
```

??? note "Solution"

    Return by value when the function creates a new integer rather than borrowing an existing one.

    ```cpp
    #include <iostream>

    int make_value() {
        return 42;
    }

    int main() {
        int value = make_value();
        std::cout << value << '\n';
    }
    ```

    The caller now has its own live object. No reference to a destroyed local variable escapes the function.

## Quick reference

Assume `T` is a complete object type, `p` is a local variable of type `T*`, and `r` is a local reference of type `T&`. Member access and increment apply only when the types involved support those operations.

| Property | Pointer variable `p` | Lvalue reference `r` |
| --- | --- | --- |
| Is an object | Yes | No |
| Built-in address-of operator | `&p` gives the pointer's address | `&r` gives the target's address |
| Requires an initializer in a local definition | No | Yes |
| Has a null state | Yes | No |
| Can change targets | Yes | No |
| Access to the target | `*p`, `p->member` | `r`, `r.member` |
| Multiple levels | `T**` points to a pointer | `T*&` binds to a pointer |
| Size | `sizeof(p) == sizeof(T*)` | `sizeof(r) == sizeof(T)` |
| Increment | `++p` advances within the permitted range | `++r` increments the target if supported |
| Can dangle | Yes | Yes |
| Automatically owns the target | No | No |

When reading an assignment, **identify the object on the left**. In the opening example, `ptr = &b;` changes the pointer, and `ref = b;` changes `a`. If you then wrote `*ptr = 30;`, only `b` would change.

## Further reading

- [Compound types (`[basic.compound]`)](https://timsong-cpp.github.io/cppwp/n4861/basic.compound) — Review pointer values and one-past pointers.
- [References (`[dcl.ref]`)](https://timsong-cpp.github.io/cppwp/n4861/dcl.ref) — Check the restrictions on reference types and the rules for storage.
- [Reference initialization (`[dcl.init.ref]`)](https://timsong-cpp.github.io/cppwp/n4861/dcl.init.ref) — Trace how a reference binds to its target.
- [Sizeof (`[expr.sizeof]`)](https://timsong-cpp.github.io/cppwp/n4861/expr.sizeof) — Check what the operator measures for a reference type.
- [Storage duration (`[basic.stc]`)](https://timsong-cpp.github.io/cppwp/n4861/basic.stc) — Review when pointer values become invalid and how that affects their use.
- [Pointer conversions (`[conv.ptr]`)](https://timsong-cpp.github.io/cppwp/n4861/conv.ptr) — Check the conversions from object pointers to pointers to `void`.
- [Associative containers (`[associative.reqmts]`)](https://timsong-cpp.github.io/cppwp/n4861/associative.reqmts) — Check which operations invalidate references to map elements.
- [Pointer declaration](https://en.cppreference.com/cpp/language/pointer) — Compare pointers to objects, functions, and class members.
- [Reference declaration](https://en.cppreference.com/cpp/language/reference) — Check which reference types you can form and when a reference can dangle.
- [Itanium C++ ABI, Reference Parameters](https://itanium-cxx-abi.github.io/cxx-abi/abi.html#reference-parameters) — See how a reference argument is passed across a function call.
- [Const References and Temporary Lifetimes](../qualifiers-and-mutability/const-references-and-temporary-lifetimes.md) — Trace how long a temporary survives when you pass it through a reference parameter.

[^abi]: **Application binary interface (ABI).**

    An ABI defines low-level binary compatibility — such as argument registers, struct layout, and name mangling — for a target platform and compiler toolchain, separate from the C++ standard's abstract-machine semantics.
