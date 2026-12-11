---
title: "Top-Level and Low-Level const"
description: "Read const-qualified C++ declarations, understand copy semantics, and avoid unsafe qualification conversions."
tags:
  - const
  - pointers
---

# Top-Level and Low-Level `const`

!!! info "Before you begin"

    - **Standard baseline:** C++17 / C++20
    - **Prerequisites:** Variable declarations, pointers, references, and initialization.

Why can you copy a `const int` into an ordinary `int`, but not a `const int*` into an ordinary `int*`?

```cpp
// Declaration excerpt (not a standalone program).
const int value = 42;
int copy = value;  // OK
const int* ptr = &value;
// int* other = ptr;  // Compile-time error
```

Both operations copy something. The difference is what gets copied: an integer value in the first case and a pointer value in the second. Copying an integer creates an independent object; copying a pointer preserves access to the same target.

## What you'll learn

- Distinguish top-level `const` from low-level `const`.
- Predict whether a copy, assignment, or reference binding is valid.
- Read declarations containing multiple pointer levels.
- Recognize unsafe qualification conversions during code review.

## What exactly is `const`?

![C++ Top-Level vs. Low-Level const: Where does the const restriction apply?](../../assets/figures/fundamentals/qualifiers-and-mutability/top-level-and-low-level-const/cpp-top-level-vs-low-level-const.jpg)

Start with two questions whenever you encounter a `const` declaration:

1. Can I modify the declared object itself?
2. Can I modify another object through this pointer or reference?

Top-level `const` answers the first question. Low-level `const` describes qualification below the outermost level of a type[^type-layers], such as the type pointed to by a pointer or the type referred to by a reference.

### Top-level `const`

A top-level `const` qualifies the object itself. A `const int` cannot be assigned a new value, and a `const` pointer cannot be reassigned to point elsewhere.

```cpp
// Declaration excerpt.
int x = 10;
const int n = 42;
int* const p = &x;
```

Here, `n` is a const-qualified integer object. The object `p` is a const-qualified pointer to a mutable integer. Although `p` cannot be reassigned, `*p` can be modified.

### Low-level `const`

A pointer to `const int` provides read-only access to an integer through that pointer. The pointer itself can still be reassigned unless it also has top-level `const`.

```cpp
// Declaration excerpt.
int x = 10;
const int* p = &x;
const int& r = x;
```

Neither `*p` nor `r` permits ordinary modification of the integer. However, `x` remains mutable and can be modified directly.

A useful mental model is a read-only handle[^handle-model]: a handle may restrict what you can do to a target without making the target immutable everywhere. The analogy stops at compile-time type checking. C++ does not implement `const` as a runtime permission system, and it does not guarantee that a target will remain unchanged through other access paths.

!!! note "References are not objects"

    A reference cannot be reseated after initialization, regardless of `const`. In `const int& r`, `const` qualifies the referred-to integer type, not the reference itself. References do not have top-level cv-qualification.

## The four basic pointer forms

| Declaration | Top-level `const` | Low-level `const` | Reassign pointer? | Assign through `*p`? |
| --- | --- | --- | --- | --- |
| `int* p` | No | No | Yes | Yes |
| `const int* p` | No | Yes | Yes | No |
| `int* const p` | Yes | No | No | Yes |
| `const int* const p` | Yes | Yes | No | No |

The declarations in the table describe types, not complete initialized definitions. The modification column assumes that the pointer designates a live, valid object of the appropriate type.

The diagram illustrates these two independent restrictions: redirecting the pointer and writing through it.

![Four pointer constness combinations: pointer reassignment and modification through the pointer](../../assets/figures/fundamentals/qualifiers-and-mutability/top-level-and-low-level-const/cpp-pointer-constness.jpg)

### Try all four forms

```cpp
#include <iostream>

int main() {
    int x = 10;
    int y = 20;

    int* p = &x;
    const int* read_only = &x;
    int* const fixed = &x;
    const int* const fixed_read_only = &x;

    p = &y;
    *p = 30;
    read_only = &y;
    *fixed = 40;

    // *read_only = 50;        // Compile-time error
    // fixed = &y;             // Compile-time error
    // *fixed_read_only = 50;  // Compile-time error
    // fixed_read_only = &y;   // Compile-time error

    std::cout << *p << ' ' << *read_only << '\n';
    std::cout << *fixed << ' ' << *fixed_read_only << '\n';
}
```

Expected output:

```text
30 30
40 40
```

The two pointers to `const int` observe changes made through mutable access paths. Read-only access is not a snapshot.

## Copying and assigning const-qualified types

### Copying a value does not preserve top-level const

```cpp
#include <iostream>

int main() {
    const int source = 42;
    int copy = source;
    copy = 100;

    int x = 10;
    int y = 20;
    int* const fixed = &x;
    int* movable = fixed;
    movable = &y;

    std::cout << source << ' ' << copy << '\n';
    std::cout << *fixed << ' ' << *movable << '\n';
}
```

Expected output:

```text
42 100
10 20
```

For these scalar copies, the source's top-level `const` does not need to appear in the destination type. The destination's declaration determines whether the new object is const-qualified.

The pointer copy creates an independent pointer object, not an independent copy of the pointed-to integer.

!!! warning "Initialization is not assignment"

    `int* const p = &x;` initializes a const pointer. A later `p = &y;` is an assignment and is ill-formed. Ignoring source top-level qualification during a value copy does not make an existing const destination assignable.

### Low-level const must respect qualification rules

```cpp
#include <iostream>

int main() {
    int x = 10;
    int* writable = &x;
    const int* readable = writable;

    *writable = 25;
    std::cout << *readable << '\n';

    // int* invalid = readable;  // Compile-time error
    // writable = readable;      // Compile-time error
}
```

Expected output:

```text
25
```

Converting `int*` to `const int*` adds qualification to the pointed-to type[^qualification-conversion]. The reverse implicit conversion is prohibited because it would grant writable access through a pointer type that only provides read-only access.

| Operation | Valid? | Reason |
| --- | --- | --- |
| `const int` to `int` by value | Yes | Independent scalar copy |
| `int* const` to `int*` by value | Yes | Independent pointer copy |
| `int*` to `const int*` | Yes | Adds pointee qualification |
| `const int*` to `int*` | No | Removes pointee qualification |
| `const int* const` to `const int*` | Yes | Drops only top-level qualification |
| `const int* const` to `int*` | No | Would remove pointee qualification |

### Reference binding follows the target type

```cpp
#include <iostream>

int main() {
    int x = 10;
    const int y = 20;

    int& writable = x;
    const int& readable = x;
    const int& fixed_value = y;

    writable = 30;
    // int& invalid = y;  // Compile-time error
    // readable = 40;     // Compile-time error

    std::cout << readable << ' ' << fixed_value << '\n';
}
```

Expected output:

```text
30 20
```

Binding a reference does not copy the target. A mutable lvalue reference of type `int&` cannot bind to a `const int` object. A `const int&` can bind to either a mutable or const integer.

For which object a reference binds to, including temporary objects, and how long that object remains alive, continue with [Const References and Temporary Lifetimes](const-references-and-temporary-lifetimes.md).

## Reading complex declarations

### East const and west const

These two styles express the same types:

| West const | East const | Meaning |
| --- | --- | --- |
| `const int` | `int const` | Const integer |
| `const int*` | `int const*` | Pointer to const integer |
| `const int&` | `int const&` | Reference to const integer |
| `const int* const` | `int const* const` | Const pointer to const integer |

East const makes the position of each qualifier visually consistent. West const is also common and valid. Follow the convention used by the existing codebase.

### Read outward from the identifier

For ordinary pointer declarations, start at the identifier and work outward (which reads from right to left for plain declarators). Read each `*` as “pointer to” and each `const` according to the type level it qualifies.

```cpp
// Declaration excerpt.
int const* const* p = nullptr;
```

Working outward from `p` (from right to left):

1. `p` is a pointer (`*`).
2. It points to a const pointer (`* const`).
3. That pointer points to a const integer (`int const`).

The outermost pointer is mutable. Both inner qualifications are low-level relative to `p`.

For declarations involving arrays, functions, and parentheses, the clockwise / spiral rule can be a useful reading aid. It is not a substitute for the declaration grammar: postfix array and function declarators bind more tightly than prefix pointer declarators unless parentheses change the grouping.

??? info "Declarator grouping examples"

    - `int* p[3]`: array of 3 pointers to `int` (`[3]` binds before `*`).
    - `int (*p)[3]`: pointer to an array of 3 `int`s (parentheses bind `*` first).
    - `int* f()`: function taking no parameters and returning `int*` (`()` binds before `*`).
    - `int (*f)()`: pointer to a function taking no parameters and returning `int`.

### Type aliases can hide pointer levels

```cpp
// Declaration excerpt.
using IntPtr = int*;
int x = 10;
const IntPtr p = &x;
```

`p` has type `int* const`, not `const int*`. The alias represents the entire pointer type, so applying `const` qualifies that pointer.

## Why multiple pointer levels need extra care?

Adding `const` is not universally safe at arbitrary pointer depths. For example, `int**` cannot implicitly convert to `const int**`.

```cpp
#include <iostream>

int main() {
    int x = 10;
    int* p = &x;
    int** pp = &p;

    // const int** unsafe = pp;  // Compile-time error
    const int* const* safe = pp;

    std::cout << **safe << '\n';
}
```

Expected output:

```text
10
```

If `const int** unsafe = pp;` were allowed, `unsafe` and `pp` would both point to `p`. Given a `const int` object `c`, assigning its address to `*unsafe` (`*unsafe = &c;`) would update `p` to point to `c`. Because `p` still has type `int*`, writing `*p = 99;` would then attempt to modify a const object through a non-const access path, resulting in undefined behavior.

Adding `const` to the intermediate pointer (`const int* const* safe = pp;`) closes this loophole: `*safe` cannot be assigned to, so reassigning the intermediate pointer through `safe` is rejected at compile time. This follows C++ qualification conversion rules, which require `const` at each intermediate pointer level between the outermost pointer and the newly qualified type.

## Common pitfalls and engineering habits

- **Confusing pointer stability with target immutability:** `int* const` fixes the pointer value, not the integer it points to.
- **Assuming read-only access means immutable storage:** a `const int*` can point to a mutable integer that changes elsewhere.
- **Declaring several pointers on one line:** in `const int* p = nullptr, q = 0;`, only `p` is a pointer. Prefer one declaration per line.
- **Using casts to silence qualification errors:** `const_cast` can remove qualification syntactically, but modifying an object originally defined as const through the resulting access path causes undefined behavior. Prefer correcting the interface instead.
- **Overgeneralizing scalar copy rules:** class types can impose additional restrictions through their constructors and assignment operators. Template deduction and `auto` also have their own rules.

For a function that only reads an integer through a pointer, prefer a parameter of type `const int*` over `int* const`. The former restricts modification through the parameter; the latter only prevents reassignment of the local pointer parameter. Top-level qualification of a by-value parameter is not part of the function type.

## Self-check

### Exercise 1: Which operations compile?

```cpp
// Exercise excerpt. Evaluate each commented line independently.
int x = 1;
int y = 2;
int* const p = &x;
const int* q = &x;

// A: *p = 3;
// B: p = &y;
// C: q = &y;
// D: *q = 4;
// E: const int* r = p;
```

??? note "Solution"

    A, C, and E compile. B attempts to reassign a const pointer. D attempts to modify an integer through a pointer to const. Both B and D are compile-time errors.

### Exercise 2: Predict the output

```cpp
#include <iostream>

int main() {
    int x = 5;
    const int& r = x;
    int copy = r;
    x = 9;
    std::cout << r << ' ' << copy << '\n';
}
```

??? note "Solution"

    The output is `9 5`. The reference observes the original object, while `copy` is an independent integer initialized before `x` changes.

### Exercise 3: Fix the declaration

The following declaration is intended to create a reassignable pointer that cannot modify its target:

```cpp
// Exercise excerpt.
int x = 10;
int* const p = &x;
```

??? note "Solution"

    Use a pointer to const instead of a const pointer:

    ```cpp
    // Corrected declaration excerpt.
    int x = 10;
    const int* p = &x;
    ```

    The pointer can now be reassigned, but assigning through `*p` is ill-formed.

## Quick reference

| Type | How to read it |
| --- | --- |
| `const T` | Const object of type `T` |
| `T* const` | Const pointer to `T` |
| `const T*` | Pointer to const `T` |
| `const T* const` | Const pointer to const `T` |
| `const T&` | Reference to const `T` |
| `const T* const*` | Pointer to const pointer to const `T` (outermost pointer mutable) |

In this table, assume `T` is an unqualified, non-pointer object type.

Keep three rules in mind during code review:

- Identify which type level each `const` qualifies.
- Distinguish copying an object from preserving access to another object.
- Check qualification conversions at every pointer level rather than assuming that adding `const` is always valid.


[^handle-model]: **Handle mental model (for static access rules):**
    (1) Viewing pointers and references as "handles" is an analogy — like file descriptors or sockets in broader computing, they act as access paths rather than the target object itself.
    (2) In C++, `const` is a compile-time type restriction rather than a runtime permission system; access limits apply to *that access path*, while modifying an object originally defined as `const` through any path is undefined behavior.
    (3) Different access paths to the same underlying object (such as `int*`, `const int*`, and `int&`) can expose different write capabilities.


[^type-layers]: **Outermost vs. inner type levels:**
    Read a compound declaration as nested layers from the variable outward to the target type. In `const int* p`, `p` is the pointer variable, `*` forms the access path, and `int` is the underlying target type. Top-level `const` qualifies the declared object itself (`p`), whereas low-level `const` qualifies the target type reached through that access path (`int`). Consequently, `p` can still be reassigned, while assigning through `*p` is disallowed.


[^qualification-conversion]: **What is a qualification conversion?**
    In C++, a qualification conversion adjusts `const` and `volatile` qualifiers across pointer or pointer-to-member levels without changing the underlying type structure. Adding `const` to a pointee type — such as converting `int*` to `const int*` — is safe because it narrows allowed operations along that access path, whereas implicitly removing `const` from a target type can turn a read-only path into a writable one and is therefore disallowed.



