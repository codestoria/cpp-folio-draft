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

Why does assigning to a pointer change where it points, while assigning to a reference changes the object it refers to? Both provide indirect access to an existing object, but they follow different language rules.

## What you'll learn

- Distinguish a pointer object from a reference entity.
- Predict the effects of initialization, assignment, and multiple levels of indirection.
- Recognize null, uninitialized, and dangling access paths.
- Separate C++ language guarantees from ABI conventions and compiler optimizations.
- Choose pointers or references based on an interface's contract.

Focus on binding and lifetime first. The ABI discussion is useful for systems programming and debugging, but you can defer it until you are comfortable with the language rules.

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

The two assignments have different effects:

- `ptr = &b` changes the pointer's stored value. It now points to `b`.
- `ref = b` assigns the value of `b` to `a`. The reference remains bound to `a`.

The equal values in the output conceal a difference in object identity. The final comparison exposes it.

![Pointer vs. reference assignment and identity](../../assets/figures/fundamentals/pointers-references-and-arrays/pointers-and-references-mechanics/pointer-vs-reference-assignment.jpg)

## Object model: an object versus an alias

### A pointer is an object

A pointer variable is an object whose value can designate another object or function, represent a past-the-end position, be null, or be invalid. An ordinary pointer variable has its own type, lifetime, and storage requirements.

```cpp
#include <iostream>

int main() {
    int value = 42;
    int* ptr = &value;

    std::cout << std::boolalpha;
    std::cout << (ptr == &value) << '\n';
    std::cout << (&ptr == &ptr) << '\n';
    std::cout << sizeof(ptr) << '\n';
}
```

The first two lines print `true`. The last line prints the size of an `int*` object in bytes, commonly 8 on 64-bit desktop platforms, but not guaranteed by C++.

`ptr` is a pointer value; `&ptr` is the address of the pointer object and has type `int**`. The two expressions describe different levels of access.

### A reference is not an object

A reference binds to an existing object or function, acting as an alias for that target rather than a separate object of its own.
Using the reference in an expression accesses the target directly instead of introducing a second target object.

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

Because `ref` refers to `value` directly in expressions, `&ref` yields the address of `value` rather than the address of a separate reference object.
For class types that overload `operator&`, use `std::addressof` when you need the actual object address.

Think of a pointer as an independent object holding an address, and a reference as a bound alias for an existing target.
Even as an alias, a reference is enforced by the type system rather than acting as a preprocessor or textual substitution; conversely, a compiler may still allocate storage to implement a reference, or optimize away storage for a pointer.

### Structural restrictions on references

The following is an intentionally ill-formed, non-runnable excerpt:

```cpp
int& refs[3];        // Error: array of references
int&* ptr;           // Error: pointer to reference
int& ref = nullptr;  // Error: cannot bind an int& to nullptr
```

Arrays require object element types, and a pointer cannot have a reference as its pointee type.
References also have no supported null state comparable to `nullptr`.

When you need a collection of non-owning aliases, use `std::reference_wrapper<T>` or pointers.
A reference wrapper is an object and can be copied and reassigned; a reference itself cannot be reseated.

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

!!! warning "No null state does not mean lifetime safety"

    A reference can dangle after its target's lifetime ends. Attempting to manufacture a null reference through an invalid dereference is not a supported alternative to a nullable pointer. Accessing an object through a dangling reference after its storage has been released is undefined behavior (UB).

## Initialization, binding, and assignment

### References require binding

An ordinary local reference definition requires an initializer.
An ordinary local pointer can be declared without one, but reading its indeterminate value is undefined behavior under the C++17 / C++20 baseline.

The following is a non-runnable declaration excerpt:

```cpp
int* p;            // Well-formed local declaration; indeterminate value
int* q = nullptr;  // Well-formed; known null state
int& r;            // Ill-formed local definition
```

The first declaration assumes automatic storage duration.
A pointer with static storage duration is zero-initialized if no other initialization applies.[^storage-duration]
Reference parameters, member declarations, and `extern` declarations follow their own initialization contexts; they do not require an initializer at the declaration site.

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

| Expression | Effect |
| --- | --- |
| `ptr = &second` | Changes the pointer value |
| `*ptr = 30` | Writes to the pointed-to object |
| `ref = second` | Assigns to the original referent |
| `ref = 40` | Writes to that same referent |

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

Copying a pointer initializes a separate pointer object with the same pointer value.
Initializing a reference from another reference binds it to the same target; it does not create an additional layer of reference indirection.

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

The conceptual access chain is:

![Multiple levels of pointer indirection](../../assets/figures/fundamentals/pointers-references-and-arrays/pointers-and-references-mechanics/multiple-pointer-indirection.jpg)

Each step (`*ppp`, `**ppp`, `***ppp`) dereferences one level down to `value` at `0x1000`, so `***ppp = 100` updates the underlying `int` rather than reseating any intermediate pointer.

| Expression | Type | Designates |
| --- | --- | --- |
| `ppp` | `int***` | Pointer to `pp` |
| `*ppp` | `int**` | Pointer object `pp` |
| `**ppp` | `int*` | Pointer object `p` |
| `***ppp` | `int` | Object `value` |

Each dereference produces an lvalue designating the next object in this example.
Reading an intermediate pointer value enables the next level of access.
This is an abstract-machine explanation, not a guarantee of one machine load per `*` operator.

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

Only `42` is printed.
Short-circuit evaluation prevents dereferencing a null outer pointer.
The checks assume that non-null pointers designate live objects of the appropriate types; null checks cannot detect dangling or indeterminate pointers.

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

`slot` remains bound to the pointer object `p`.
Assigning to `slot` changes that object's pointer value, not the reference binding.
A C-style interface can express the same operation using an `int**` output parameter.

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

Using `ref` accesses the referent without an explicit dereference operator.
`sizeof(T&)` yields the size of the referenced type `T`, not the storage used to implement the reference.
If `T` is an incomplete object type or a function type, the corresponding `sizeof` expression is ill-formed.

### Pointer arithmetic has boundaries

Pointer arithmetic operates within an array object and its one-past-the-end position.
Under pointer arithmetic rules, a non-array object is treated as a single-element array.
A one-past pointer may be formed but must not be dereferenced.

A reference has no independent address value to increment.
For an `int& ref`, `++ref` increments the referenced integer.
Array decay and detailed pointer arithmetic are covered separately.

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

These functions are generally accepted with warnings, although diagnostics and warning-as-error settings vary.
Neither result provides access to a live `local` after the function returns.
Reading the former local object through either result is UB.

!!! danger "A non-null pointer is not necessarily valid"

    Nullness and lifetime are separate properties. A pointer may retain a non-null representation after its target has been destroyed. A reference may also outlive its target. Do not use either as proof that an object is alive.

Temporary lifetime extension has additional rules and exceptions; it is not a general ownership mechanism for references.

## Assembly and ABI perspective

### Language guarantees versus implementation conventions

The C++ standard does not require a reference to occupy storage.
An ABI (application binary interface)[^abi], however, specifies how separately compiled code exchanges arguments and represents data.

On typical x86-64 systems using the System V AMD64 calling convention and Itanium C++ ABI conventions, an lvalue reference parameter is passed as an address.
A corresponding pointer parameter commonly uses the same register and machine-level representation.
Reference data members are also commonly represented using address-sized storage.

These are implementation conventions, not portable C++ layout guarantees.
The Itanium C++ ABI name does not imply that the processor must be Itanium.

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

Under this calling convention, `rdi` holds the incoming address and `eax` holds the returned integer.
Both access functions can compile to the same load in this configuration, while inlining, constant folding, or register allocation may alter or eliminate instructions in other contexts.
The local reference can disappear entirely through constant folding.[^local-alias]

Exact output depends on compiler, optimization settings, target architecture, and ABI.
Windows x64 uses different argument registers.
Try `-O0` as well to see how debug-friendly code generation may preserve additional stack slots.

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

On many x86-64 implementations with four-byte integers, the output is `8 8` followed by `4`.
The holder's size includes its implementation-defined representation and any padding, whereas `sizeof(r.ref)` measures the referenced integer itself.

Do not infer a portable reference representation from these measurements.
Observing `sizeof(ReferenceHolder) == sizeof(void*)` reflects only your current compiler and target ABI conventions — the C++ standard leaves reference representation unspecified (whether as an address, another descriptor, or no storage at all), so portable code must not assume a reference member always occupies pointer-sized storage.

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

![Required vs. optional borrowing interfaces](../../assets/figures/fundamentals/pointers-references-and-arrays/pointers-and-references-mechanics/borrowing-contract-interfaces.jpg)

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

### Exercise 2: Which declarations compile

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

### Exercise 4: Choose a parameter type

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
- [Const References and Temporary Lifetimes](../qualifiers-and-mutability/const-references-and-temporary-lifetimes.md) — Trace how long a temporary survives when you pass it through a reference parameter.


[^storage-duration]: Automatic storage duration typically applies to local variables inside a function, whose lifetime ends when execution leaves their enclosing scope. Static storage duration applies to namespace-scope (global) variables, `static` local variables, and `static` class members, which exist for the duration of the program and are zero-initialized when no other initialization applies. That is why an uninitialized global `int* p;` starts as a null pointer, whereas an uninitialized local `int* p;` has an indeterminate value.

[^abi]: An ABI governs low-level binary compatibility — such as which registers pass function arguments, how struct members are laid out in memory, and how symbols are mangled. Whereas the C++ standard defines abstract-machine program semantics rather than physical machine layout, reference representations can vary across compilers and platforms. Distinguishing the two prevents mistaking common x86-64 conventions for language guarantees.

[^local-alias]: Under `-O2`, the compiler evaluates `value = 42` and `ref + 1` at compile time, folding the result into the immediate constant `43`. Because neither `value` nor `ref` needs runtime storage, the optimizer eliminates both — illustrating that a reference has no language-guaranteed memory footprint.
