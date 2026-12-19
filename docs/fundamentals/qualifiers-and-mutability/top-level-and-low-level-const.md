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
    - **Prerequisites:** Variable declarations and initialization. For a refresher, see [Pointers and References: Core Mechanics](../pointers-references-and-arrays/pointers-and-references-mechanics.md).

Why can you copy a `const int` into an ordinary `int`, but not a `const int*` into an ordinary `int*`?

```cpp
// Declaration excerpt.
const int value = 42;
int copy = value;  // OK
const int* ptr = &value;
// int* other = ptr;  // Compile-time error
```

Ask what you could write to after the copy. Assigning to `copy` would change only the new integer. The original `value` would still be `42`.

A copy of `ptr` would still point to `value`. If C++ allowed `int* other = ptr;`, you could write to that same integer through `*other`, even though you can only read it through `ptr`. The compiler rejects the initialization because it would turn a read-only access path into a writable one.

??? info "Mental model: access paths vs. runtime locks"

    `const` is part of the compile-time type system, not a runtime lock placed on an object.
    It restricts what operations are allowed through a particular typed access path.

    In the opening example, copying `value` creates a separate integer. Copying `ptr` creates a separate pointer that still points to `value`. A reference bound directly to `value` also gives you another way to read that same integer.

## What you'll learn

- Distinguish top-level `const` from low-level `const`.
- Predict whether a copy, assignment, or reference binding is valid.
- Read declarations containing multiple pointer levels.
- Recognize unsafe qualification conversions during code review.

## What does `const` qualify?

[![C++ Top-Level vs. Low-Level const: Where does the const restriction apply?][cpp-top-level-vs-low-level-const]][cpp-top-level-vs-low-level-const]

[cpp-top-level-vs-low-level-const]: ../../assets/figures/fundamentals/qualifiers-and-mutability/top-level-and-low-level-const/cpp-top-level-vs-low-level-const.jpg

Start with two questions whenever you encounter a `const` declaration:

1. Can I modify the declared object itself?
2. Can I modify another object through this pointer or reference?

Top-level `const` answers the first question.
Low-level `const` describes qualification below the outermost level of a type, such as the type pointed to by a pointer or the type referred to by a reference.

??? info "Terminology in the C++ standard"

    This tutorial uses *low-level const* for qualification below the outermost level of a type. When looking up the formal rules, search for *cv-qualification*, *qualification conversions*, and *reference initialization*.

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

C++ enforces `const` through compile-time type checking. Think of `p` and `r` as read-only access paths to `x`. The compiler rejects both `*p = 20;` and `r = 20;`, but `x = 20;` is valid. After that assignment, both `*p` and `r` read as `20`. The restriction applies to the access path.

!!! note "References are not objects"

    A reference is an alias for its target. Even a plain `int&` stays bound to the same integer for its entire lifetime. An assignment through the reference changes the integer without rebinding the reference.

    There is no separate reference object for a top-level `const` to qualify. In `const int& r = x;`, the `const` qualifies the referred-to type, `int`. This low-level `const` makes access through `r` read-only even though `x` itself is mutable.

## The four basic pointer forms

| Declaration | Top-level `const` | Low-level `const` | Reassign pointer? | Assign through `*p`? |
| --- | --- | --- | --- | --- |
| `int* p` | No | No | Yes | Yes |
| `const int* p` | No | Yes | Yes | No |
| `int* const p` | Yes | No | No | Yes |
| `const int* const p` | Yes | Yes | No | No |

The declarations in the table describe types, not complete initialized definitions. The last column assumes that the pointer designates a live, valid object of the appropriate type.

Each pointer starts at `&x`. Consider the two operations independently. Can `p = &y` redirect the pointer to `y`? Can `*p = 25` change `x` through the original pointer?

[![Four pointer constness combinations: pointer reassignment and modification through the pointer][cpp-pointer-constness]][cpp-pointer-constness]

[cpp-pointer-constness]: ../../assets/figures/fundamentals/qualifiers-and-mutability/top-level-and-low-level-const/cpp-pointer-constness.jpg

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

Output:

```text
30 30
40 40
```

The two pointers to `const int` observe changes made through mutable access paths. Read-only access is not a snapshot.

## Copying, assignment, and reference binding

### How top-level `const` affects scalar copies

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

Output:

```text
42 100
10 20
```

For these scalar copies, the destination's declaration determines whether the new object is const-qualified. Here, `copy` is mutable. Writing `const int copy = source;` instead would make the new integer read-only as well.

The same rule explains why `int* movable = fixed;` works. The top-level `const` in `int* const` prevents reassignment of `fixed`. You can still read its value, `&x`, to initialize another pointer.

At first, `fixed` and `movable` are two distinct pointers to the same integer, `x`. The assignment `movable = &y;` changes only the address stored in `movable`. That leaves `fixed` pointing to `x`, which explains the second line of output, `10 20`.

!!! info "Integer copies and pointer copies"

    Integers and pointers are both scalar types. In each case, the new object can have different top-level `const` qualification from the source. What matters is what the two objects share after the copy.

    - **Integer copy.** Changing `copy` leaves `source` unchanged.
    - **Pointer copy.** Before `movable` is redirected, writing through `*movable` would change the integer that `*fixed` reads. The compiler still checks the pointed-to type when you copy a pointer.

!!! warning "Initialization is not assignment"

    `int* const p = &x;` initializes a const pointer. A later `p = &y;` is an assignment and is ill-formed. Ignoring source top-level qualification during a value copy does not make an existing const destination assignable.

### Why does `int*` convert to `const int*` but not vice versa?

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

Output:

```text
25
```

Converting `int*` to `const int*` adds qualification to the pointed-to type. This conversion is safe because it narrows access to the integer. The original pointer, `writable`, can still change `x`, and `*readable` observes the new value.

Why does the compiler reject `int* invalid = readable;` even though `x` is mutable here? A `const int*` can also point to an integer defined as `const`, such as `value` in the opening example. If the reverse conversion were allowed in that case, `*invalid = 99;` would modify a const object, causing undefined behavior. C++ therefore rejects the implicit conversion based on the pointer types alone.

| Operation | Valid? | Reason |
| --- | --- | --- |
| `const int` to `int` by value | Yes | Independent scalar copy |
| `int* const` to `int*` by value | Yes | Independent pointer copy |
| `int*` to `const int*` | Yes | Adds pointee qualification |
| `const int*` to `int*` | No | Removes pointee qualification |
| `const int* const` to `const int*` | Yes | Drops only top-level qualification |
| `const int* const` to `int*` | No | Would remove pointee qualification |

### Binding references to existing objects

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

Output:

```text
30 20
```

All three references bind directly to existing integers. None of these bindings creates a separate integer. Here, `writable = 30;` assigns directly to `x`, so `readable` also observes `30`. If `int& invalid = y;` were allowed, `invalid = 40;` would likewise assign directly to `y`, which was defined as `const`. That is why the compiler rejects the binding.

A `const int&` permits no such assignment. It can safely bind to either the mutable `x` or the const `y`, as `readable` and `fixed_value` do here.

To learn when a reference binds to a temporary and how long the temporary lives, see [Const References and Temporary Lifetimes](const-references-and-temporary-lifetimes.md).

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

For declarations involving arrays, functions, and parentheses, the spiral rule can be a useful reading aid. It is not a substitute for the declaration grammar: postfix array and function declarators bind more tightly than prefix pointer declarators unless parentheses change the grouping.

!!! info "Declarator grouping examples"

    - `int* p[3]`: array of 3 pointers to `int` (`[3]` binds before `*`).
    - `int (*p)[3]`: pointer to an array of three `int` elements (parentheses bind `*` first).
    - `int* f()`: function taking no parameters and returning `int*` (`()` binds before `*`).
    - `int (*f)()`: pointer to a function taking no parameters and returning `int`.

### Type aliases can hide pointer levels

```cpp
// Declaration excerpt.
using IntPtr = int*;
int x = 10;
const IntPtr p = &x;
```

Read `IntPtr` as a single type. It already means “pointer to `int`,” so `const IntPtr` means “const pointer to `int`” (`int* const`). Treating the alias as a text substitution would give you `const int*` and put the qualifier on the wrong level.

You can check the distinction by asking which assignment compiles. Here, `*p = 20;` changes `x`, but `p = nullptr;` would try to reassign the const pointer.

## Qualification conversions with multiple pointer levels

### Why `int**` cannot convert to `const int**`

If `int*` converts to `const int*`, why can't we apply the same change one level deeper? Follow the pointer that both paths would let us reach.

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

Output:

```text
10
```

If `const int** unsafe = pp;` were allowed, `unsafe` and `pp` would both point to `p`. Given a `const int` object `c`, assigning its address to `*unsafe` (`*unsafe = &c;`) would update `p` to point to `c`. Because `p` still has type `int*`, writing `*p = 99;` would then attempt to modify a const object through a non-const access path, resulting in undefined behavior.

### How an intermediate `const` makes the conversion safe

Through `safe`, you can read the pointer stored in `p` and the integer it points to. You cannot replace that pointer or write to the integer. The original path through `p` still allows writes to `x`.

```cpp
// Inside main(), after the preceding example.
[[maybe_unused]] int y = 20;
// *safe = &y;   // Error: cannot replace p through safe.
// **safe = 30;  // Error: cannot write to x through safe.
*p = 30;         // OK: **safe now reads 30.
```

| Destination type | Implicit conversion from `int**`? | What the new path allows |
| --- | --- | --- |
| `int**` | Yes | Replace the inner pointer and write to the integer |
| `int* const*` | Yes | Write to the integer while keeping the inner pointer fixed |
| `const int**` | No | Would allow storing a pointer to a const integer in an `int*` |
| `const int* const*` | Yes | Read both the inner pointer and the integer |

For these pointer types, adding qualification at a deeper level requires `const` on every intervening pointer in the destination type. The outermost pointer can still be reassigned. In `const int* const*`, the middle `const` is what prevents `*safe = &y;`.

## Common pitfalls

- **Confusing a fixed pointer with a read-only target.** `int* const` fixes the address stored in the pointer. You can still modify the integer through it.
- **Treating read-only access as a snapshot.** A `const int*` can point to a mutable integer that changes elsewhere.
- **Assuming that `*` applies to every declarator.** In `const int* p = nullptr, q = 0;`, only `p` is a pointer.
- **Casting away `const` to silence an error.** Writing through the resulting pointer has undefined behavior if the integer itself is const.
- **Extending scalar copy rules to classes.** A class's constructors and assignment operators determine which copies are possible.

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

Assume `T` is an unqualified, non-pointer object type.

| Type | How to read it |
| --- | --- |
| `const T` | Const object of type `T` |
| `T* const` | Const pointer to `T` |
| `const T*` | Pointer to const `T` |
| `const T* const` | Const pointer to const `T` |
| `const T&` | Reference to const `T` |
| `const T* const*` | Pointer to const pointer to const `T` (outermost pointer mutable) |

Keep three rules in mind during code review:

- Identify which type level each `const` qualifies.
- Distinguish copying an object from preserving access to another object.
- Check qualification conversions at every pointer level rather than assuming that adding `const` is always valid.

## Further reading

- [CV-qualifiers](https://en.cppreference.com/cpp/language/cv) — Check how a type's qualifiers restrict access through a particular expression.
- [Implicit conversions](https://en.cppreference.com/cpp/language/implicit_conversion) — Use the qualification conversion rules to see why `int**` cannot convert to `const int**`.
- [`[conv.qual]`](https://timsong-cpp.github.io/cppwp/n4861/conv.qual) — Check the formal rule for adding qualification at multiple pointer levels.
- [`[dcl.ref]`](https://timsong-cpp.github.io/cppwp/n4861/dcl.ref) — Review the restrictions on reference types.
- [Const in Function Parameters and Return Types](const-in-functions-and-returns.md) — Compare `int* const` and `const int*` in function declarations.
