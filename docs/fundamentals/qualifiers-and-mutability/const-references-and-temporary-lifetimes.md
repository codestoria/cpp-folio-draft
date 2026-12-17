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

- Identify whether a reference binds to an existing object or to a temporary created by a conversion or calculation.
- Identify when reference binding extends a temporary object's lifetime.
- Explain why lifetime extension does not pass through a function call.
- Identify what `const` qualifies in a reference declaration and explain why an API might delete an rvalue overload.
- Avoid dangling references when borrowing objects.

## Recall: const access paths

An earlier article, [Top-Level and Low-Level `const`](top-level-and-low-level-const.md), explains pointer forms, qualification conversions, and basic reference binding. A `const` access path restricts modification through that path; it does not guarantee that a mutable object cannot change through another path. It also does not ensure that the object stays alive.

## Const lvalue references

### Binding is not assignment

A reference is an alias for an object or function and is not itself an object. Once initialized, it stays bound to that target. In the following example, `alias` and `reader` both refer to `x`, but only `alias` lets you write to it.

```cpp
#include <iostream>

int main() {
    int x = 10;
    int y = 20;

    int& alias = x;
    const int& reader = x;

    alias = y;      // Assigns y's value to x; does not rebind alias.
    // reader = y;  // Ill-formed: cannot assign through reader.

    y = 30;
    std::cout << x << ' ' << reader << '\n';
}
```

Output:

```text
20 20
```

The declaration `int& alias = x;` binds `alias` to `x`. By the time `alias = y;` runs, `alias` already names `x`. The assignment has the same effect as `x = y;` and copies the value `20` into `x`.

Changing `y` to `30` afterward leaves `x` at `20`. Both references remain bound to `x`, so reading through `reader` still gives `20`.

### What can a const reference bind to?

For the ordinary `int` examples below, a const lvalue reference accepts more initializer categories than a non-const lvalue reference.

| Initializer | `int&` | `const int&` |
| --- | --- | --- |
| Non-const `int` lvalue | Yes | Yes |
| Const `int` lvalue | No | Yes |
| Literal `42` | No | Yes |
| Prvalue expression `x + 1` | No | Yes |
| `double` lvalue requiring conversion | No | Yes, through a converted temporary |

[![C++ Reference Binding: T& vs const T& Rules][cpp-reference-binding]][cpp-reference-binding]

[cpp-reference-binding]: ../../assets/figures/fundamentals/qualifiers-and-mutability/const-references-and-temporary-lifetimes/cpp-reference-binding.jpg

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

Why does `a` track changes to `x` while `e` still reads `9`? The variable `x` is already an `int`, so `a` binds directly to it. The variable `price` is a `double`, and a `const int&` cannot bind directly to a `double` object.

To initialize `e`, C++ converts `9.75` to `int`, discarding the fractional part. The reference `e` binds to a temporary `int` initialized with the result, `9`. The conversion happens only once. Assigning `12.5` to `price` later changes the original `double` and leaves the temporary untouched.

What keeps that temporary alive until the program prints its value?

## Temporary lifetime extension

### Why can a temporary outlive its initializer?

A temporary is normally destroyed at the end of the **full-expression** that creates it. For the examples here, think of a full-expression as one complete unit of evaluation, including its subexpressions and any implicit conversions.

In `const int& e = price;`, that unit includes converting `price` to `int` and binding `e` to the result. The semicolon marks its end here, but a full-expression need not end with a semicolon. The condition in `if (ready())` is another example.

The temporary `int` survives the semicolon because binding it to the local reference `e` extends its lifetime to match that of `e`. To see exactly when a temporary is destroyed, try the same pattern with a class whose destructor prints a message.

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

Compare `Trace{};` on its own with `const Trace& ref = Trace{};`. In the first case, the temporary would be destroyed at the semicolon. In the second, `ref` binds directly to the temporary and keeps it alive until the closing brace of the inner block.

The output shows that boundary precisely. The destructor prints `destroyed` after `leaving block` and before `after block`. A local rvalue reference such as `Trace&& ref = Trace{};` would extend the lifetime in the same way.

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

The two declarations create separate temporary strings. The local reference `safe` binds directly to the first string, extending its lifetime to the end of `main`. Follow the second string through the call to `identity`:

1. The temporary `std::string{"hello"}` binds to the reference parameter `text`.
2. `return text;` returns a reference to that same string. The string is still alive when `dangling` binds to it.
3. At the semicolon ending the declaration of `dangling`, the full-expression containing the call ends. The temporary bound to the parameter is destroyed.

Binding `dangling` to the returned reference does not extend the string's lifetime a second time. The reference now dangles. Uncommenting the output statement would read the destroyed string and cause undefined behavior.

[![Direct binding keeps the temporary alive until block exit. After identity returns, the temporary dies at the semicolon and the reference dangles.][cpp-temporary-lifetime]][cpp-temporary-lifetime]

[cpp-temporary-lifetime]: ../../assets/figures/fundamentals/qualifiers-and-mutability/const-references-and-temporary-lifetimes/cpp-temporary-lifetime.jpg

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

What happens if the reference type is hidden behind a type alias? Compare the invalid declaration above with `const Ref` below.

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

The alias `Ref` already denotes the complete type `int&`. In `const Ref`, the qualifier applies to that reference type as a whole. When a type alias, a template type parameter, or `decltype` denotes a reference type, C++ ignores any top-level `const` or `volatile` added to that type.

As the `static_assert` confirms, `const Ref` is still `int&`. That is why `ref = 20;` writes to `value`. To make access through `ref` read-only, qualify the integer instead by writing `const int& ref = value;`.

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

The first overload accepts an lvalue. The second participates in overload resolution for rvalues, including const rvalues. If the compiler selects that overload, the call is ill-formed because the function is deleted.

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

`std::as_const(name)` gives `view` read-only access to the original string. Appending to `name` changes what `view` sees, which explains the output `Ada Lovelace`.

The first commented call illustrates the same lifetime hazard as `identity`. If `std::as_const(std::string{"temporary"})` could return a reference to its argument, the temporary would be destroyed at the end of the full-expression. Any reference saved by the caller would then dangle.

The second call shows how the rule works. `std::move(name)` is an xvalue, so `std::as_const(std::move(name))` selects the deleted overload even though `name` is still alive. The overload set distinguishes lvalues from rvalues without trying to predict how long the underlying object will live.

## Engineering guidelines

### Borrow only while the object is alive

A `const T&` parameter is useful for read-only access to an existing object without copying it. A temporary passed as an argument remains alive through the full-expression containing the call, so the function can use it during that call. The function must not retain a reference beyond the object's lifetime.

A local object with automatic storage duration is destroyed when execution leaves its scope. Returning a reference to that object leaves the caller with a dangling reference. A local `static` object has a different lifetime. It survives the function call, so a reference to it can remain valid after the function returns.

When the caller needs an independent result, return an owned value. See [Const in Function Parameters and Return Types](const-in-functions-and-returns.md) for guidance on choosing a return type.

!!! info "What does borrowing mean in this context?"

    **Borrowing** means a function temporarily uses an object supplied by the caller without taking ownership of it or extending its lifetime.
    A `const T&` parameter is a typical borrowing interface.

    - **Lifetime precondition:** The underlying object must stay alive for the entire duration in which the function uses the reference.
    - **Retaining or returning references:** If a function stores the reference in a member variable or global variable — or returns a reference to the caller — it must ensure the target object outlives all uses of that reference; otherwise, prefer copying or returning an owned value.

## Common pitfalls

| Mistake | Consequence | Better approach |
| --- | --- | --- |
| Assuming `const T&` creates a snapshot | Changes through another alias remain visible | Copy by value when a snapshot is required |
| Assuming every const reference extends lifetime | Dangling references and possible UB | Trace the initializer and original object's lifetime |
| Returning a reference to a local object with automatic storage duration | Dangling reference | Return by value |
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
