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
    - **Prerequisites:** Basic reference syntax, [top-level and low-level `const`](top-level-and-low-level-const.md), and the distinction between lvalues and rvalues.

If `value` changes to `20` after these declarations, what will each reference read?

```cpp
// Inside a function.
int value = 10;
const int& existing = value;
const int& temporary = value + 1;
```

The reference `existing` aliases `value`, so it will read `20`. The addition produced a separate result when `temporary` was initialized, so that reference will still read `11`. What keeps the result alive after the semicolon?

## What you'll learn

- Identify whether a reference binds to an existing object or to a temporary created by a conversion or calculation.
- Predict when reference binding extends a temporary object's lifetime.
- Explain why a function that returns a reference to its argument cannot pass lifetime extension on to the caller.
- Identify what `const` qualifies in a reference declaration and explain why an API might delete an rvalue overload.
- Avoid dangling references when borrowing objects.

## Understanding references to const

### What does `const` qualify?

In `const int& reader = x;`, the qualifier applies to the integer type. You can read `x` through `reader`. If `x` is mutable, you can still change it through another access path.

### Why is `T& const` invalid?

C++ does not allow a cv-qualifier directly after the reference declarator `&`. A reference already stays bound to its original target.

The first reference declaration below is intentionally ill-formed.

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

## Reference initialization

### Binding to existing objects and temporaries

For the ordinary `int` examples below, a const lvalue reference accepts more initializer categories than a non-const lvalue reference.

| Initializer | `int&` | `const int&` |
| --- | --- | --- |
| Mutable `int` lvalue | Yes | Yes |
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

### Conversions that create temporaries

To initialize `e`, C++ converts `9.75` to `int`, discarding the fractional part. The result initializes a temporary `const int` with the value `9`. The reference `e` binds to that temporary. Assigning `12.5` to `price` later changes only the original `double`.

??? info "What is the type of the temporary?"

    When a reference binds to a materialized temporary in these examples, the referred-to type determines the temporary's cv-qualification. In `const int& ref = 42;`, the temporary has type `const int`. In `int&& ref = 42;`, it has type `int`. The literal `42` is an `int` prvalue in both cases.

    See [CWG 2481](https://cplusplus.github.io/CWG/issues/2481.html) for indirect binding after conversion and [CWG 2657](https://cplusplus.github.io/CWG/issues/2657.html) for direct binding to a materialized temporary.

What keeps the converted value alive until the program prints it?

## Temporary lifetime extension

### When is a temporary destroyed?

A temporary is normally destroyed at the end of the **full-expression** that creates it. For the examples here, think of a full-expression as one complete unit of evaluation, including its subexpressions and any implicit conversions.

In `const int& e = price;`, that unit includes converting `price` to `int` and binding `e` to the result. The semicolon marks its end here, but a full-expression need not end with a semicolon. The condition in `if (ready())` is another example.

The temporary `const int` survives the semicolon because binding it to the local reference `e` extends its lifetime to match that of `e`. To see exactly when a temporary is destroyed, try the same pattern with a class whose destructor prints a message.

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

### Binding to a member of a temporary

A reference can keep an entire temporary object alive even when it binds to just one member. Compare two ways to read the same member.

```cpp
#include <iostream>

struct Point {
    int x;

    const int& get_x() const {
        return x;
    }
};

int main() {
    const int& direct = Point{10}.x;
    std::cout << direct << '\n';

    // const int& saved = Point{10}.get_x();  // Dangles after this declaration.
    std::cout << Point{10}.get_x() << '\n';   // Read within the same full-expression.
}
```

Output:

```text
10
10
```

The expression `Point{10}.x` designates a non-reference data member through direct member access. Binding `direct` to that member extends the lifetime of the complete temporary `Point` to the end of `main`.

The call `Point{10}.get_x()` returns a reference. Binding `saved` to that result would leave the temporary's destruction point at the semicolon. The last output statement is safe because it reads the integer before that full-expression ends.

For the steps that turn `Point{10}` into the object operand of member access, see [Expression Types and Value Categories](../value-categories-and-move-semantics/expression-types-and-value-categories.md).

### Lifetime extension is not transitive

When a call initializes a local reference, check whether the function returns a value or a reference.

The following program prints `hello` twice. A compiler may warn about `dangling` even though the program never reads through it.

```cpp
#include <iostream>
#include <string>

std::string make_text() {
    return "hello";
}

const std::string& identity(const std::string& text) {
    return text;
}

int main() {
    const std::string& safe = std::string{"hello"};
    std::cout << safe << '\n';

    const std::string& result = make_text();
    std::cout << result << '\n';

    [[maybe_unused]] const std::string& dangling = identity(std::string{"hello"});
    // std::cout << dangling << '\n';  // Undefined behavior if executed.
}
```

Both `safe` and `result` bind to temporaries whose lifetimes extend to the end of `main`. The call `make_text()` is a `std::string` prvalue, so it works just like the direct initializer for `safe`. The call to `identity` is an lvalue. Follow its argument through the call:

1. The temporary `std::string{"hello"}` binds to the reference parameter `text`.
2. `return text;` returns a reference to that same string. The string is still alive when `dangling` binds to it.
3. At the semicolon ending the declaration of `dangling`, the full-expression containing the call ends. The temporary bound to the parameter is destroyed.

Binding `dangling` to the returned reference does not extend the string's lifetime a second time. The reference now dangles. Uncommenting the output statement would read the destroyed string and cause undefined behavior.

[![Direct binding keeps the temporary alive until block exit. After identity returns, the temporary dies at the semicolon and the reference dangles.][cpp-temporary-lifetime]][cpp-temporary-lifetime]

[cpp-temporary-lifetime]: ../../assets/figures/fundamentals/qualifiers-and-mutability/const-references-and-temporary-lifetimes/cpp-temporary-lifetime.jpg

### Why does adding `std::move` change the lifetime?

Both `direct` and `via_move` below are local rvalue references. Why is only the first safe to read after both declarations? A compiler may warn about the dangling reference and the unnecessary move in this example.

```cpp
#include <iostream>
#include <string>
#include <utility>

int main() {
    std::string&& direct = std::string{"hello"};
    [[maybe_unused]] std::string&& via_move = std::move(std::string{"hello"});

    std::cout << direct << '\n';
    // std::cout << via_move << '\n';  // Undefined behavior if executed.

    std::string s = std::move(std::string{"hello"});
    std::cout << s << '\n';
}
```

Output:

```text
hello
hello
```

In the first declaration, binding `direct` to the prvalue `std::string{"hello"}` materializes a temporary string. That binding extends the string's lifetime to the end of `main`, just as it would for a local `const std::string&`.

In the second declaration, the temporary binds to the reference parameter of `std::move`. Like `identity`, `std::move` returns a reference to its argument. The call is an xvalue, so `via_move` can bind to the same string. **The binding is valid, but the temporary is destroyed at the semicolon.** From that point on, `via_move` dangles. Changing its type to `const std::string&` would leave the destruction point unchanged.

Why is `s` safe with the same initializer? `std::move` itself moves nothing. Here, `s` is a separate `std::string` object. Its move constructor runs while the temporary is still alive. Destroying the temporary at the semicolon leaves `s` alive until the end of `main`. In practice, prefer `std::string s{"hello"};` to avoid the unnecessary move.

### Lifetime extension at a glance

| Binding situation | Temporary lifetime |
| --- | --- |
| `const T& r = T{};` (local variable) | Until `r` reaches the end of its lifetime |
| `T&& r = T{};` (local variable) | Until `r` reaches the end of its lifetime |
| `T&& r = std::move(T{});` (local variable) | Until the end of the declaration's full-expression |
| `consume(T{})` with a reference parameter | Until the end of the full-expression containing the call |
| Initializing a second reference from the first | Does not extend the original lifetime again |
| `return T{};` from a function returning `const T&` | Temporary destroyed at the end of the full-expression in the return statement in C++17/20 |

!!! warning "A reference is not an ownership mechanism"

    Lifetime extension depends on the initializer expression and its context. It does not follow every reference, pointer, or function call that leads back to a temporary. Reference members and `new` initializers have additional rules beyond this article's scope.

## Rejecting rvalues in borrowing interfaces

### Why is `const T&&` valid?

Unlike `T& const`, `const T&&` is valid syntax. It declares an rvalue reference to const-qualified `T`, not a const-qualified reference.

For a fixed, cv-unqualified object type `T`, it can bind to compatible rvalues but cannot bind directly to lvalues of the same type. It is not a forwarding reference. Conversions may produce a temporary from a different-type lvalue.

The name of an rvalue-reference variable is an lvalue expression in ordinary argument contexts. Applying `std::move` to that name preserves `const`, so the result cannot bind to a conventional move constructor taking `T&&`. See [Move Semantics and `std::move`](../value-categories-and-move-semantics/move-semantics-and-std-move.md).

One practical use of `const T&&` is to reject rvalues in an overload set.

### `std::as_const` and deleted rvalue overloads

`std::as_const`, available since C++17 in `<utility>`, provides a const lvalue reference to an existing lvalue. These simplified declarations show how it handles rvalues.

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

## Borrowing and lifetime requirements

A function **borrows** an object when it uses the object without taking ownership. For a `const T&` parameter, check how long the function needs access.

- **During the call.** A temporary bound to a reference parameter survives until the full-expression containing the call ends. The function can read it during the call.
- **After the call.** If the function stores or returns a reference, document which object it refers to and what can invalidate the reference. The caller must keep the object alive through the last use.
- **Beyond the owner's lifetime.** Return an independent value if the caller needs to keep the data. A reference to an ordinary automatic local would already dangle when the caller receives it.

A local `static` object survives the call, so a reference to it can remain valid after the function returns. See [Const in Function Parameters and Return Types](const-in-functions-and-returns.md) for guidance on choosing a return type.

## Common pitfalls

| Mistake | Consequence | Better approach |
| --- | --- | --- |
| Assuming `const T&` creates a snapshot | Changes through another alias remain visible | Copy by value when a snapshot is required |
| Assuming every const reference extends lifetime | Dangling references and possible undefined behavior | Trace the initializer and original object's lifetime |
| Returning a reference to a local object with automatic storage duration | Dangling reference | Return by value |
| Casting away constness to write | Undefined behavior if the modified object is actually const | Preserve const correctness across the API |

Constness is also not automatically deep or transitive through pointer members, and it does not imply thread safety. Those issues become important when designing const member functions and concurrent APIs.

## Self-check

### Exercise 1: What does each reference bind to?

```cpp
// Inside a function.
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

    `a` aliases `x` and observes `10`. `b` binds to a temporary `const int` containing `8`; `c` binds to a temporary `const int` containing `3`, produced by converting `price`. Both temporaries live as long as their respective local references. Changing `x` or `price` later does not change those temporary values.

### Exercise 2: Which references stay valid?

Use the `Point` class from the member access example. Which references can you safely read on the next line after all three declarations?

```cpp
// Inside a function.
Point point{7};
const int& a = Point{1}.x;
const int& b = Point{2}.get_x();
const int& c = point.get_x();
```

??? note "Solution"

    You can read `a` and `c`. Direct member access extends the lifetime of the temporary whose member `a` denotes. The named object `point` still owns the integer that `c` denotes.

    The temporary in the initializer for `b` is destroyed at the semicolon. Reading through `b` afterward would have undefined behavior.

### Exercise 3: Find the lifetime bug

The program compiles under C++17 and C++20. Why would uncommenting the output statement cause undefined behavior?

```cpp
#include <iostream>
#include <string>

const std::string& echo(const std::string& s) {
    return s;
}

int main() {
    [[maybe_unused]] const auto& text = echo(std::string{"hello"});
    // std::cout << text << '\n';  // Unsafe: leave this line commented.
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
| `const int& r = double_value;` (local variable) | Temporary `const int` created by conversion | Until `r` reaches the end of its lifetime |
| `consume(T{})` (reference parameter) | Temporary passed to the function | End of the full-expression containing the call |
| `const int& r = Point{10}.x;` (local variable) | Member of a temporary | The complete `Point` lives as long as `r` |
| Reference returned from a call | Object denoted by the returned reference | Its existing lifetime is not extended again |

Reference members, `new` initializers, and other contexts have additional rules. Check the initializer and its context before relying on lifetime extension.

Keep two questions separate:

- What object does this reference denote?
- Will that object still be alive when it is used?

## Further reading

- [Reference initialization](https://en.cppreference.com/cpp/language/reference_initialization) — Check when a reference binds directly and when a conversion creates a temporary.
- [Object lifetime](https://en.cppreference.com/cpp/language/lifetime) — Look up the lifetime rules for temporaries in function calls and `new` expressions.
- [`[dcl.init.ref]`](https://timsong-cpp.github.io/cppwp/n4861/dcl.init.ref) — Compare direct binding and binding after a conversion.
- [`[class.temporary]`](https://timsong-cpp.github.io/cppwp/n4861/class.temporary) — Check which expressions extend a temporary's lifetime and which exceptions apply.
- [`[conv.rval]`](https://timsong-cpp.github.io/cppwp/n4861/conv.rval) — Review the conversion from a prvalue to an xvalue denoting a temporary.
