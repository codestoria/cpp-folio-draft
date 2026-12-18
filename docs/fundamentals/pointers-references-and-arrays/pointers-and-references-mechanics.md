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

Why can an assignment redirect a pointer, while an assignment through a reference changes the object it names?

Both give you indirect access to an existing object. The key is to ask which object an expression designates. A pointer is an object that can store the address of another object. A reference binds to a target and acts as an alias for it. That distinction explains what assignment changes, what `sizeof` measures, and how you can represent a missing target.

??? note "Mental model: pointer objects vs. reference aliases"

    Think of pointers and references as two ways to access an existing entity. To reason about either one, ask two questions:

    1. **Does the access path have an object identity of its own?** A pointer is an object with its own type, size, and lifetime. Its stored value can be changed if the pointer is assignable. A reference is not an object; it binds to an entity and acts as an alias for it.
    2. **Which object does the expression designate?** Given an ordinary pointer `p` and a reference `r`, the expression `p` designates the pointer object itself, `*p` designates its target when dereferencing is valid, and `r` designates the entity to which it is bound. For an object reference, `r = value` assigns to that object rather than changing the binding. By contrast, `p = &other` changes the stored pointer value.

    This distinction helps explain why pointers can represent absence, why references cannot be reseated or form array elements, and what `sizeof` measures in each case. Keep language semantics separate from implementation details: a compiler may represent a reference using an address without giving it a separate object identity in C++.

## What you'll learn

- Distinguish a pointer's own identity from the identity of its target.
- Predict the effects of initialization, assignment, and multiple levels of indirection.
- Recognize null, uninitialized, and dangling access paths.
- Separate C++ language guarantees from ABI conventions and compiler optimizations.
- Choose pointers or references based on an interface's contract.

Start by following the objects and their lifetimes. Later, we'll see why a compiler can generate identical instructions for two functions whose parameters follow different language rules.

## One assignment, two different effects

```cpp
#include <iostream>

int main() {
    int a = 10;
    int b = 20;

    int* ptr = &a;
    int& ref = a;

    ptr = &b;
    ref = b;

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

After `ptr = &b;`, only the address stored in `ptr` has changed. At this point `a` is still `10` and `b` is still `20`. The next assignment, `ref = b;`, has the same effect as `a = b;`. It copies `20` into `a`, which explains the first line of output.

The second line also prints `20 20`, but `*ptr` reads `b` and `ref` reads `a`. The final comparison checks identity directly. Since `ref` has remained bound to `a`, `&ref == &a` is `true`.

[![Assigning to ptr redirects it from a to b. Assigning through ref copies the value of b into a.][pointer-vs-reference-assignment]][pointer-vs-reference-assignment]

[pointer-vs-reference-assignment]: ../../assets/figures/fundamentals/pointers-references-and-arrays/pointers-and-references-mechanics/pointer-vs-reference-assignment.jpg

## Object model: an object versus an alias

### A pointer is an object

A pointer variable is an object whose value can designate another object or function, represent a past-the-end position, be null, or be invalid. An ordinary pointer variable has its own type, lifetime, and storage requirements.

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

The first comparison is `true` because `ptr` stores the address of `value`. Since `ptr` is itself an object, you can take its address and store it in `pp`, a pointer of type `int**`. Each dereference follows one level of indirection:

- `*pp` is an `int*` lvalue designating `ptr`. Both sides of `*pp == ptr` read the same pointer object, so the second comparison is also `true`.
- `**pp` is an `int` lvalue designating `value`. Reading it would give you `42`.

The last line prints the size of the pointer object in bytes. An `int*` commonly occupies 8 bytes on 64-bit desktop platforms.

### A reference is not an object

A reference can bind to an object or a function. What happens if you try to take the address of the reference itself?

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

The following is an intentionally ill-formed, non-runnable excerpt:

```cpp
int& refs[3];        // Error: array of references
int&* ptr;           // Error: pointer to reference
int& ref = nullptr;  // Error: cannot bind an int& to nullptr
```

An array stores its elements as contiguous objects, so incrementing a pointer to the first element of a three-element array takes you to the second. A reference has no object identity of its own, so it cannot serve as an array element. A pointer can point to an object or a function. A reference is neither, which rules out `int&*`. C++ also provides no null state for a reference.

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

!!! warning "No null state does not mean lifetime safety"

    A reference can dangle after its target's lifetime ends. Attempting to manufacture a null reference through an invalid dereference is not a supported alternative to a nullable pointer. Accessing an object through a dangling reference after its storage has been released is undefined behavior (UB).

## Initialization, binding, and assignment

### References require binding

A local pointer object can exist before you give it a usable value. A reference needs a target as soon as its lifetime begins. Consider these declarations inside a function:

```cpp
int* p;            // Well-formed local declaration; indeterminate value
int* q = nullptr;  // Well-formed; known null state
int& r;            // Ill-formed local definition
```

Here `p` has automatic storage duration and an indeterminate value. You can assign it a valid address before reading it. Even testing `if (p)` before that assignment would read the indeterminate value and cause undefined behavior under C++17 and C++20. If you have no target yet, initialize the pointer to `nullptr` as shown for `q`. A pointer defined as `static int* p;` or at namespace scope as `int* p;` starts out null through zero-initialization.

The ordinary local definition `int& r;` is ill-formed. A later assignment would already need a target to write to. Other declarations can leave the binding to a different context. A call initializes a reference parameter, construction initializes a reference member, and an `extern` declaration can refer to a definition elsewhere.

### Assignment cannot reseat a reference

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

For class types, assignment through a reference invokes the target object's applicable assignment operation.
It still does not change the reference's binding.

### Copying an access path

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
This is useful when a function needs to update the caller's pointer.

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

### Transparent access and `sizeof`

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

### Pointer arithmetic has boundaries

Pointer arithmetic operates within an array object and its one-past-the-end position.
Under pointer arithmetic rules, a non-array object is treated as a single-element array.
A one-past pointer may be formed but must not be dereferenced.

What does `++ref` increment when `ref` and a pointer start at the same array element?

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

## Lifetime and invalid access paths

Neither a raw pointer nor an ordinary lvalue reference automatically owns its target or keeps it alive.

| State | Pointer | Reference |
| --- | --- | --- |
| Designates a live object | Supported | Supported |
| Explicit absence | `nullptr` | No equivalent |
| Uninitialized local definition | Possible | Ill-formed |
| Dangling after target destruction | Possible | Possible |
| Can be redirected | Yes, if assignable | No |

The following is an intentionally unsafe, non-runnable excerpt:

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

Both functions return an access path to a local integer whose lifetime ends as the function returns. A compiler may warn about either return statement. Even if the code compiles, reading the former `local` through either result has undefined behavior.

!!! danger "A non-null pointer is not necessarily valid"

    A pointer can retain a non-null representation after its target has been destroyed. A reference can outlive its target too. A null check cannot tell you whether an object's lifetime has ended.

For these two functions, return the integer by value. When an API borrows an existing object, identify its owner and document how long the borrow remains valid. For example, a `std::unique_ptr` can own the object while a function borrows it. Resetting the owner can destroy the object. Similarly, a container owns its elements. Erasing an element invalidates pointers and references to it.

Some reference initializers [extend the lifetime of a temporary](../qualifiers-and-mutability/const-references-and-temporary-lifetimes.md). That rule cannot keep either function's local variable alive after the call.

## Assembly and ABI perspective

### Language guarantees versus implementation conventions

If a reference has no separate object identity, how can a separately compiled function find the caller's integer? The caller can pass its address. An application binary interface (ABI)[^abi] specifies how the caller and callee agree on that representation.

On typical x86-64 Linux systems, the Itanium C++ ABI specifies that a reference parameter is passed as a pointer to the bound object. The System V AMD64 calling convention determines where that pointer goes. Despite its name, the Itanium C++ ABI is also used on architectures such as x86-64.

Passing an address leaves the C++ rules intact. An `int&` still has no null state, cannot be reseated, and gives the size of an `int` when used with `sizeof`. C++ does not require a reference to occupy storage.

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

!!! note "Different language semantics, same machine instructions"

    A reference has no separate object identity at the **language level**, while passing a reference parameter as an address is a convention at the **ABI level**.
    These statements describe different levels of abstraction and do not contradict each other.

    C++ does not require a reference to occupy storage or prescribe how it must be represented.
    When a reference crosses a function boundary, the implementation can pass the address of the referenced object so that the callee can access it.
    When that access can be resolved at compile time, as in `local_alias`, the compiler may eliminate the reference's runtime representation entirely.

    The identical instructions generated for `read_pointer` and `read_reference` illustrate the same distinction.
    Although the two functions have different parameter types and language-level semantics, both need to load an integer from a supplied address in this example.

    The key is to separate **what a language construct means** from **how it is implemented**.
    A reference may be implemented using an address, but that does not make it a pointer object in the C++ object model.
    Identical machine instructions do not imply identical language semantics.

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

    Both can compile to identical machine instructions, and both can be optimized away. References do not imply unique access or a `restrict`-like no-alias guarantee. Choose the interface based on semantics first; measure performance when it matters.

## Choosing an interface

### Required borrowing versus optional borrowing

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

Output: `2`.

The reference interface expresses that a live counter is required. The pointer interface explicitly accepts absence. Both borrow the target; neither transfers ownership.

[![increment borrows an existing counter by reference. increment_if_present accepts a pointer and skips the update for nullptr.][borrowing-contract-interfaces]][borrowing-contract-interfaces]

[borrowing-contract-interfaces]: ../../assets/figures/fundamentals/pointers-references-and-arrays/pointers-and-references-mechanics/borrowing-contract-interfaces.jpg

### Practical decision table

| Requirement | Preferred representation | Reason |
| --- | --- | --- |
| Required borrowed object | `T&` | Expresses required binding |
| Optional borrowed object | `T*` | Supports `nullptr` |
| Redirectable non-owning member | `T*` | Supports reseating |
| Update caller's pointer | `T*&` or `T**` | Accesses the pointer object |
| C API interoperability | `T*` / `T**` | Matches C interface conventions |
| Collection of aliases | `std::reference_wrapper<T>` or `T*` | Elements are objects |
| Ownership transfer | Appropriate smart pointer | Makes ownership explicit |

A reference return is appropriate when the returned entity must exist and its lifetime is guaranteed by the API contract.
A pointer return can represent absence. Neither return type extends the target's lifetime by itself.

For operator overloads and range-based iteration, references often provide natural access syntax.
A pointer may still be appropriate for a required target when an external API or data representation demands it; pointers are not inherently optional.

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

Treat each line independently in the following non-runnable excerpt, with `x` and `p` already initialized.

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

### Exercise 4: Choose a return type

A function searches a collection for an existing record. It may fail to find one, and it does not transfer ownership. Should it return `Record&` or `Record*`?

??? note "Solution"

    `Record*` is the more natural choice between these two types because `nullptr` can represent a failed search. The API must still document how long a returned record remains valid, especially if collection mutations can invalidate access paths.

## Quick reference

| Property | Pointer (`T*`) | Lvalue reference (`T&`) |
| --- | --- | --- |
| Is an object | Yes | No |
| Own address semantics | Yes | No; address-of normally targets referent |
| Required local initializer | No | Yes |
| Nullable | Yes | No supported null state |
| Reseatable | Yes, if assignable | No |
| Access syntax | `*p`, `p->member` | `r`, `r.member` |
| Multiple indirection levels | Supported | No independent reference layers |
| `sizeof` | Pointer type size | Referenced type size |
| Pointer arithmetic | Within permitted bounds | Not applicable to binding |
| Can dangle | Yes | Yes |
| Owns target automatically | No | No |
| Typical ABI representation | Address | Often address when representation is needed |

The key distinction is identity: a pointer is an object that stores a pointer value; a reference is a binding to another entity.
Use a reference for required borrowing, a pointer when absence or reseating is part of the contract, and an ownership-aware type when lifetime management is the real requirement.

## Further reading

- [Pointer declaration](https://en.cppreference.com/cpp/language/pointer) — Compare pointers to objects, functions, and class members.
- [Reference declaration](https://en.cppreference.com/cpp/language/reference) — Check which reference types you can form and when a reference can dangle.
- [Itanium C++ ABI, Reference Parameters](https://itanium-cxx-abi.github.io/cxx-abi/abi.html#reference-parameters) — See how a reference argument is passed across a function call.
- [Const References and Temporary Lifetimes](../qualifiers-and-mutability/const-references-and-temporary-lifetimes.md) — Trace how long a temporary survives when you pass it through a reference parameter.


[^abi]: **Application binary interface (ABI).**

    An ABI defines low-level binary compatibility — such as argument registers, struct layout, and name mangling — for a target platform and compiler toolchain, separate from the C++ standard's abstract-machine semantics.
