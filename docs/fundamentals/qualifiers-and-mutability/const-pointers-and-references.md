---
title: "Const Pointers and References"
description: "Understand pointer constness, read-only references, temporary lifetime extension, and safe parameter passing in modern C++."
tags:
  - const
  - pointers
  - references
---

# Const Pointers and References

!!! info "Before you begin"

    - **Standard baseline:** C++17 / C++20
    - **Prerequisites:** Basic pointer and reference syntax, top-level and low-level `const`, and the distinction between lvalues and rvalues.

Consider these two declarations (a non-runnable excerpt):

```cpp
int value = 10;
const int* reader = &value;
int* const fixed = &value;
```

You can redirect `reader` but cannot write through it. You can write through `fixed` but cannot redirect it. Both point to the same object, yet they enforce different restrictions.

The key is to distinguish **changing an access path** from **changing the object reached through that path**.

## What you'll learn

- Read all four single-level pointer constness combinations.
- Explain what `const T&` permits and what it does not guarantee.
- Identify when binding a reference extends a temporary object's lifetime.
- Understand why `T& const` is invalid and why `const T&&` is useful in deleted overloads.
- Choose safe, practical parameter and return types.

## Pointer constness

### Two independent restrictions

A pointer is an object that stores a pointer value. Its own constness and the constness of its pointed-to type are independent.

Think of a pointer as an adjustable route to an object: one restriction locks the route, while another prohibits writing through it. The analogy stops at access permissions: `const` is a type-system restriction, not a runtime lock, a synchronization mechanism, or a guarantee that the underlying memory never changes.

| Declaration | Redirect pointer? | Modify pointee through pointer? |
| --- | --- | --- |
| `T* p` | Yes | Yes |
| `const T* p` | Yes | No |
| `T* const p` | No | Yes |
| `const T* const p` | No | No |

The table assumes a non-const scalar `T`, a valid pointer, and a live pointee. Class types may have additional restrictions or `mutable` members.

`const T*` and `T const*` are equivalent. Both declare a pointer to const-qualified `T`.

![C++ Pointer Constness: Mutability & Access Paths](../../assets/figures/fundamentals/qualifiers-and-mutability/const-pointers-and-references/cpp-pointer-constness.jpg)

### Read the declaration from the name

For these single-level declarations, start at `p` and read toward the base type:

- `const int* p`: `p` is a pointer to `const int`.
- `int* const p`: `p` is a const pointer to `int`.
- `const int* const p`: `p` is a const pointer to `const int`.

The `const` qualifying the pointer itself is top-level `const`. The `const` qualifying its pointed-to type is low-level `const` relative to the pointer.

### All four combinations in action

```cpp
#include <iostream>

int main() {
    int x = 10;
    int y = 20;

    int* p = &x;
    const int* reader = &x;
    int* const fixed = &x;
    const int* const fixed_reader = &x;

    p = &y;
    *p = 25;

    reader = &y;
    // *reader = 30;  // Ill-formed: read-only access.

    *fixed = 15;
    // fixed = &y;  // Ill-formed: const pointer.

    // fixed_reader = &y;   // Ill-formed.
    // *fixed_reader = 30;  // Ill-formed.

    std::cout << *p << '\n';
    std::cout << *reader << '\n';
    std::cout << *fixed << '\n';
    std::cout << *fixed_reader << '\n';
}
```

Output:

```text
25
25
15
15
```

Notice that `fixed_reader` observes the change made through `fixed`. A pointer to const does not necessarily point to an object originally declared const.

!!! tip "Constness belongs to the access path"

    A `const int*` can point to either an `int` or a `const int`. It prevents modification through that pointer, but another valid, writable access path may still modify a non-const object.

### Qualification conversions

The following complete program demonstrates an implicit conversion that adds constness to the pointed-to type:

```cpp
int main() {
    int value = 42;
    int* writable = &value;
    const int* readable = writable;

    // int* invalid = readable;  // Ill-formed: discards const.

    int* const fixed = writable;
    int* copy = fixed;  // OK: copies the pointer value.
    *copy = 50;

    return *readable == 50 ? 0 : 1;
}
```

Adding pointee constness is permitted here because it restricts access. Removing it implicitly is not permitted, even when the original object happens to be non-const.

Copying `fixed` into `copy` is different: the new pointer is a separate object, so the source pointer's top-level `const` does not make the destination const.

Multi-level pointers have additional qualification-conversion rules. Do not generalize `T*` to `const T*` into a rule that permits `T**` to `const T**`.

## Const lvalue references

### Binding is not assignment

A reference is an entity that aliases an object or function; it is not itself an object. Once initialized, it cannot be reseated.

`const T&` declares an lvalue reference to const-qualified `T`. For an ordinary scalar, it provides read-only access to the referenced object.

```cpp
#include <iostream>

int main() {
    int x = 10;
    int y = 20;

    int& alias = x;
    const int& reader = x;

    alias = y;  // Assigns y's value to x; does not rebind alias.
    // reader = y;  // Ill-formed: cannot assign through reader.

    y = 30;
    std::cout << x << ' ' << reader << '\n';
}
```

Output:

```text
20 20
```

Neither reference changes its binding. `alias = y` modifies `x`, and `reader` observes that modification.

### What can a const reference bind to?

For the ordinary `int` examples below, a const lvalue reference accepts more initializer categories than a non-const lvalue reference.

| Initializer | `int&` | `const int&` |
| --- | --- | --- |
| Non-const `int` lvalue | Yes | Yes |
| Const `int` lvalue | No | Yes |
| Literal `42` | No | Yes |
| Prvalue expression `x + 1` | No | Yes |
| `double` lvalue requiring conversion | No | Yes, through a converted temporary |

![C++ Reference Binding: T& vs const T& Rules](../../assets/figures/fundamentals/qualifiers-and-mutability/const-pointers-and-references/cpp-reference-binding.jpg)

```cpp
#include <iostream>

int main() {
    int x = 10;
    const int cx = 20;
    double price = 9.75;

    const int& a = x;
    const int& b = cx;
    const int& c = 42;
    const int& d = x + 1;
    const int& e = price;

    x = 100;
    price = 12.5;

    std::cout << a << ' ' << b << ' ' << c << ' '
              << d << ' ' << e << '\n';
}
```

Output:

```text
100 20 42 11 9
```

`a` aliases `x`. In contrast, `e` binds to a temporary `int` produced by converting `price`; it does not alias the `double` object. Changing `price` therefore has no effect on `e`.

Implicit conversions must be valid, and not every possible type can bind to every `const T&`.

## Temporary lifetime extension

### Why a temporary can outlive its initializer?

A temporary object is normally destroyed at the end of the full-expression that creates it. Directly binding a local const lvalue reference to a materialized temporary in an eligible initializer extends the temporary's lifetime to the lifetime of that reference.

This is a lifetime rule, not a consequence of read-only access alone. Rvalue references can also extend temporary lifetimes under the applicable rules.

```cpp
#include <iostream>

struct Trace {
    Trace() { std::cout << "constructed\n"; }
    ~Trace() { std::cout << "destroyed\n"; }

    void inspect() const {
        std::cout << "inspected\n";
    }
};

int main() {
    std::cout << "before block\n";
    {
        const Trace& ref = Trace{};
        ref.inspect();
        std::cout << "leaving block\n";
    }
    std::cout << "after block\n";
}
```

Output:

```text
before block
constructed
inspected
leaving block
destroyed
after block
```

The temporary survives the declaration's semicolon and remains alive until the block ends. This example demonstrates object lifetime, not a guarantee about stack placement or storage allocation.

![C++ Temporary Lifetime Extension vs Dangling Reference](../../assets/figures/fundamentals/qualifiers-and-mutability/const-pointers-and-references/cpp-temporary-lifetime.jpg)

### Lifetime extension is not transitive

A reference returned by a function does not automatically extend the lifetime of the object it refers to.

The following complete program compiles, but the commented-out access would have undefined behavior (UB):

```cpp
#include <iostream>
#include <string>

const std::string& identity(const std::string& text) {
    return text;
}

int main() {
    const std::string& safe = std::string{"hello"};
    std::cout << safe << '\n';

    const std::string& dangling = identity(std::string{"hello"});
    // std::cout << dangling << '\n';  // UB if executed.
}
```

The temporary bound to the function's reference parameter survives until the end of the full-expression containing the call. Here, that is the semicolon of the `dangling` declaration. Returning the parameter does not extend that lifetime again.

| Binding situation | Temporary lifetime |
| --- | --- |
| `const T& r = T{};` (local variable) | Until `r` reaches the end of its lifetime |
| `T&& r = T{};` (local variable) | Until `r` reaches the end of its lifetime |
| `consume(T{})` with a reference parameter | Until the end of the full-expression containing the call |
| Binding to an existing reference | Does not extend the original lifetime again |
| `return T{};` from a function returning `const T&` | Temporary destroyed at the end of the return expression in C++17/20 |

!!! warning "A reference is not an ownership mechanism"

    Lifetime extension depends on the initializer expression and its context. It does not follow every reference, pointer, or function call that leads back to a temporary. Reference members and `new` initializers have additional rules beyond this article's scope.

## Const qualification of reference types

### Why `T& const` is invalid?

References cannot be reseated, so there is no useful top-level const qualification to apply to a reference itself.

The following is a non-runnable excerpt containing an intentionally ill-formed declaration:

```cpp
int value = 10;
int& const invalid = value;  // Ill-formed.
const int& valid = value;    // Reference to const int.
```

There is a subtle exception in type construction: cv-qualifiers introduced through a type alias, template type parameter, or `decltype` that denotes a reference type are ignored rather than making the reference const-qualified.

```cpp
#include <type_traits>

int main() {
    using Ref = int&;
    static_assert(std::is_same_v<const Ref, int&>);

    int value = 10;
    const Ref ref = value;
    ref = 20;  // OK: ref is still int&.
}
```

`const Ref` is not equivalent to `const int&` when `Ref` is an alias for `int&`.

### Why `const T&&` is valid?

Unlike `T& const`, `const T&&` is valid syntax. It declares an rvalue reference to const-qualified `T`, not a const-qualified reference.

For a fixed, non-reference type `T`, it can bind to compatible rvalues but not directly to same-type lvalues. It is not a forwarding reference. Conversions may produce a temporary from a different-type lvalue.

A named rvalue reference is itself an lvalue expression when used by name. Also, moving from a const object generally cannot invoke the conventional move constructor `T(T&&)` because that would discard constness.

One practical use of `const T&&` is to reject rvalues in an overload set.

### `std::as_const` and deleted rvalue overloads

`std::as_const`, available since C++17 in `<utility>`, provides a const lvalue reference to an existing lvalue. Its relevant overload declarations are represented below as a non-runnable interface excerpt:

```cpp
template<class T>
constexpr std::add_const_t<T>& as_const(T& t) noexcept;

template<class T>
void as_const(const T&&) = delete;
```

The deleted overload prevents calls with rvalues, including const rvalues. This avoids returning a borrowed reference to a temporary through this utility.

```cpp
#include <iostream>
#include <string>
#include <type_traits>
#include <utility>

int main() {
    std::string name = "Ada";
    const auto& view = std::as_const(name);

    static_assert(std::is_same_v<decltype(view), const std::string&>);

    name += " Lovelace";
    std::cout << view << '\n';

    // std::as_const(std::string{"temporary"});  // Ill-formed: deleted overload.
    // std::as_const(std::move(name));           // Ill-formed: deleted overload.
}
```

Output:

```text
Ada Lovelace
```

`std::as_const` neither copies nor freezes the original object. It changes the type of the access path exposed to the caller.

## Engineering guidelines

### Choose parameter types by intent

| Parameter type | Typical intent |
| --- | --- |
| `T value` | Work with an independent value; often best for small scalar types |
| `const T& value` | Borrow a potentially expensive-to-copy object for read-only access |
| `T& value` | Borrow a required object for modification |
| `const T* value` | Borrow a potentially absent object for read-only access |
| `T* value` | Borrow a potentially absent object for modification |

For pointers, whether `nullptr` is permitted depends on the API contract. A reference normally expresses a required object, but neither a pointer nor a reference guarantees that the caller has kept the object alive.

```cpp
#include <iostream>
#include <string>

void print_count(int count) {
    std::cout << count << '\n';
}

void print_name(const std::string& name) {
    std::cout << name << '\n';
}

int main() {
    print_count(42);
    print_name("Ada");
}
```

Passing an `int` by value is usually inexpensive. Passing an existing `std::string` by const reference avoids copying it, although a call with a string literal can still construct a temporary `std::string`.

If the function needs to own or retain a value beyond the call, consider taking or storing it by value instead of retaining a borrowed reference. For string-like read-only input, `std::string_view` may also be appropriate, subject to its own lifetime constraints.

### Never return a reference to a local object

This complete program contains a broken function for inspection. It does not call that function and is safe to run as written; compilers may warn about the return statement.

```cpp
#include <iostream>
#include <string>

const std::string& broken() {
    std::string result = "report";
    return result;
}

std::string make_report() {
    std::string result = "report";
    return result;
}

int main() {
    std::string report = make_report();
    std::cout << report << '\n';
}
```

!!! warning "A local object cannot outlive its function"

    The local object in `broken` is destroyed when the function exits. Using the returned reference to access that destroyed object would be UB. Adding `const` cannot keep the object alive.

Returning by value expresses ownership correctly. Named return value optimization (NRVO) may eliminate the copy or move in `make_report`; if NRVO is not performed, the eligible local string can be moved.

## Common pitfalls

| Mistake | Consequence | Better approach |
| --- | --- | --- |
| Confusing `const T*` with `T* const` | Wrong write or reseating permissions | Identify which type is const-qualified |
| Assuming `const T&` creates a snapshot | Changes through another alias remain visible | Copy by value when a snapshot is required |
| Assuming every const reference extends lifetime | Dangling references and possible UB | Trace the initializer and original object's lifetime |
| Returning a reference to a local object | Dangling reference | Return by value |
| Casting away constness to write | UB if the modified object is actually const | Preserve const correctness across the API |

Constness is also not automatically deep or transitive through pointer members, and it does not imply thread safety. Those issues become important when designing const member functions and concurrent APIs.

## Self-check

### Exercise 1: Which statements compile?

This is an intentionally non-runnable excerpt. Evaluate each numbered statement independently.

```cpp
int x = 1;
int y = 2;
const int* p = &x;
int* const q = &x;

p = &y;            // 1
*p = 3;            // 2
*q = 4;            // 3
q = &y;            // 4
const int* r = q;  // 5
```

??? note "Solution"

    Statements 1, 3, and 5 compile. Statement 2 attempts to modify an `int` through a pointer to const. Statement 4 attempts to reseat a const pointer. Both are ill-formed.

### Exercise 2: Predict the output

```cpp
#include <iostream>

int main() {
    int x = 5;
    const int& a = x;
    const int& b = x + 1;
    x = 10;
    std::cout << a << ' ' << b << '\n';
}
```

??? note "Solution"

    ```text
    10 6
    ```

    `a` aliases `x`, while `b` binds to a lifetime-extended temporary containing the result of the original addition.

### Exercise 3: Find the lifetime bug

This program compiles under C++17/20, but executing it accesses a destroyed object and has UB. Do not run it as written.

```cpp
#include <iostream>
#include <string>

const std::string& echo(const std::string& s) {
    return s;
}

int main() {
    const auto& text = echo(std::string{"hello"});
    std::cout << text << '\n';
}
```

??? note "Solution"

    The temporary string is destroyed at the end of the declaration's full-expression. The reference returned by `echo` does not extend its lifetime.

    One fix is to return an owned value:

    ```cpp
    #include <iostream>
    #include <string>

    std::string echo(const std::string& s) {
        return s;
    }

    int main() {
        auto text = echo(std::string{"hello"});
        std::cout << text << '\n';
    }
    ```

    Alternatively, keep a named source string alive for as long as the borrowed reference is used.

## Quick reference

| Syntax | Meaning |
| --- | --- |
| `T*` | Reseatable pointer to non-const `T` |
| `const T*` / `T const*` | Reseatable pointer to const `T` |
| `T* const` | Non-reseatable pointer to non-const `T` |
| `const T* const` | Non-reseatable pointer to const `T` |
| `T&` | Lvalue reference to non-const `T` |
| `const T&` | Lvalue reference to const `T` |
| `T&&` | Rvalue reference for a fixed non-reference `T` |
| `const T&&` | Rvalue reference to const `T` |
| `T& const` | Ill-formed direct declaration |

Keep three questions separate during code review:

- Can this access path be redirected?
- Can it modify the target?
- Will the target remain alive long enough?

The first two are largely type-system questions; the third requires lifetime reasoning.
