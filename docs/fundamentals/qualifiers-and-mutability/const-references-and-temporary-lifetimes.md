---
title: "Const References and Temporary Lifetimes"
description: "Understand const reference binding, temporary lifetime extension, and dangling references in modern C++."
tags:
  - const
  - references
---

# Const References and Temporary Lifetimes

!!! info "Before you begin"

    - **Standard baseline:** C++17 / C++20
    - **Prerequisites:** Basic pointer and reference syntax, top-level and low-level `const`, and the distinction between lvalues and rvalues.

A `const` reference can bind to an existing object or to a temporary. The declarations may look similar, but the reference's validity depends on which object it denotes and how long that object lives.

```cpp
// Declaration excerpt.
int value = 10;
const int& existing = value;
const int& temporary = value + 1;
```

`existing` aliases `value`; `temporary` refers to a separate temporary `int` initialized with the result of the addition. This lesson follows those objects and their lifetimes.

## What you'll learn

- Distinguish binding to an existing object from binding to a converted or expression temporary.
- Identify when reference binding extends a temporary object's lifetime.
- Explain why lifetime extension does not pass through a function call.
- Read const-qualified reference types and recognize a deleted rvalue overload.
- Avoid dangling references when borrowing objects.

## Recall: const access paths

An earlier article, [Top-Level and Low-Level `const`](top-level-and-low-level-const.md), explains pointer forms, qualification conversions, and basic reference binding. A `const` access path restricts modification through that path; it does not guarantee that a mutable object cannot change through another path. It also does not ensure that the object stays alive.

## Const lvalue references

### Binding is not assignment

A reference is an entity that aliases an object or function; it is not itself an object. Once initialized, it cannot be reseated.

Intuitively, think of `const T&` as a non-reseatable read-only alias label attached to a target rather than a separate pointer object with its own address or target-swapping slot. Under the hood, `const T&` declares an lvalue reference to const-qualified `T` with low-level constness: it restricts modification through that reference path, not by creating a snapshot or locking the underlying object everywhere. For an ordinary scalar, it provides read-only access to the referenced object.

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

![C++ Reference Binding: T& vs const T& Rules](../../assets/figures/fundamentals/qualifiers-and-mutability/const-references-and-temporary-lifetimes/cpp-reference-binding.jpg)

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

`a` aliases `x`. In contrast, `e` binds to a temporary `int` produced by converting `price`; it does not alias the `double` object. Because `e` is a local const lvalue reference directly bound to this converted temporary, the temporary's lifetime extends with `e`, and changing `price` therefore has no effect on `e`.

Implicit conversions must be valid, and not every possible type can bind to every `const T&`.

## Temporary lifetime extension

### Why can a temporary outlive its initializer?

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

![C++ Temporary Lifetime Extension vs Dangling Reference](../../assets/figures/fundamentals/qualifiers-and-mutability/const-references-and-temporary-lifetimes/cpp-temporary-lifetime.jpg)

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

### Why is `T& const` invalid?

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

### Why is `const T&&` valid?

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

### Borrow only while the object is alive

A `const T&` parameter is useful for read-only access to an existing object without copying it. A temporary passed as an argument remains alive through the full-expression containing the call, so the function can use it during that call. The function must not retain a reference beyond the object's lifetime.

For example, a local object is destroyed when its function exits; returning a reference to it leaves a dangling reference. Return an owned value when the caller needs an independent result. See [Const in Function Parameters and Return Types](const-in-functions-and-returns.md) for parameter and return type design.

## Common pitfalls

| Mistake | Consequence | Better approach |
| --- | --- | --- |
| Assuming `const T&` creates a snapshot | Changes through another alias remain visible | Copy by value when a snapshot is required |
| Assuming every const reference extends lifetime | Dangling references and possible UB | Trace the initializer and original object's lifetime |
| Returning a reference to a local object | Dangling reference | Return by value |
| Casting away constness to write | UB if the modified object is actually const | Preserve const correctness across the API |

Constness is also not automatically deep or transitive through pointer members, and it does not imply thread safety. Those issues become important when designing const member functions and concurrent APIs.

## Self-check

### Exercise 1: What does each reference bind to?

```cpp
// Exercise excerpt.
int x = 7;
double price = 3.5;
const int& a = x;
const int& b = x + 1;
const int& c = price;
x = 10;
price = 8.5;
```

Which references alias an existing variable, and what values do they observe after the assignments?

??? note "Solution"

    `a` aliases `x` and observes `10`. `b` binds to a temporary `int` containing `8`; `c` binds to a temporary `int` containing `3`, produced by converting `price`. Both temporaries live as long as their respective local references. Changing `x` or `price` later does not change those temporary values.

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

| Initialization or use | Object referred to | Lifetime boundary |
| --- | --- | --- |
| `const T& r = object;` | Existing compatible object | Determined by `object`; the reference does not extend it |
| `const T& r = T{};` (local variable) | Materialized temporary | Until `r` reaches the end of its lifetime |
| `const int& r = double_value;` (local variable) | Temporary `int` created by conversion | Until `r` reaches the end of its lifetime |
| `consume(T{})` (reference parameter) | Temporary passed to the function | End of the full-expression containing the call |
| Reference returned from a call | Object denoted by the returned reference | Its existing lifetime is not extended again |

Reference members, `new` initializers, and other contexts have additional rules. Check the initializer and its context before relying on lifetime extension.

Keep two questions separate:

- What object does this reference denote?
- Will that object still be alive when it is used?

## Further reading

- [Reference initialization](https://en.cppreference.com/cpp/language/reference_initialization) — Check when a reference binds directly and when a conversion creates a temporary.
- [Object lifetime](https://en.cppreference.com/cpp/language/lifetime) — Look up the lifetime rules for temporaries in function calls and `new` expressions.
- [Const in Function Parameters and Return Types](const-in-functions-and-returns.md) — Decide when a function can safely return a borrowed reference.
