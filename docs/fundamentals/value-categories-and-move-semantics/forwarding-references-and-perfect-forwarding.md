---
title: "Forwarding References and Perfect Forwarding"
description: "Recognize forwarding references, understand std::forward, and use perfect forwarding safely in generic C++ interfaces."
tags:
  - templates
  - forwarding references
  - perfect forwarding
---

# Forwarding References and Perfect Forwarding

!!! info "Before you begin"

    - **Standard baseline:** C++17 / C++20. Forwarding references and `std::forward` date to C++11. The callable wrapper uses C++17 library facilities.
    - **Prerequisites:** Basic function templates, [Expression Types and Value Categories](expression-types-and-value-categories.md), [Move Semantics and `std::move`](move-semantics-and-std-move.md), and [Reference Collapsing and Template Argument Deduction](reference-collapsing-and-template-deduction.md).

## What you'll learn

- Recognize a forwarding reference and determine when the special deduction rule applies.
- Predict which overload `arg`, `std::move(arg)`, and `std::forward<T>(arg)` select.
- Forward arguments through generic lambdas, factories, and callable wrappers.
- Recognize when forwarding can change a call, consume an object twice, or leave a dangling reference.

## Why does a wrapper change the selected overload?

The [previous article](reference-collapsing-and-template-deduction.md) showed how a **forwarding reference** such as `T&& arg` can accept both lvalues and rvalues. What happens when we pass that argument to another function?

Suppose we want `relay` to select the same overload as a direct call to `consume`. Each overload prints its parameter type. Predict the output for the five calls, especially the one that passes a temporary string.

```cpp
#include <iostream>
#include <string>
#include <utility>

void consume(std::string&) {
    std::cout << "string&\n";
}

void consume(const std::string&) {
    std::cout << "const string&\n";
}

void consume(std::string&&) {
    std::cout << "string&&\n";
}

template <typename T>
void relay(T&& arg) {
    consume(arg);
}

int main() {
    std::string text = "hello";
    const std::string fixed = "fixed";

    relay(text);
    relay(fixed);
    relay(std::string{"temporary"});
    relay(std::move(text));
    relay(std::move(fixed));
}
```

Output:

```text
string&
const string&
string&
string&
const string&
```

A direct call to `consume(std::string{"temporary"})` selects the `std::string&&` overload. Going through `relay` selects `std::string&` instead. The same change occurs with `std::move(text)`.

The deduced type `T` still tells us which arguments were lvalues and which were rvalues. **Perfect forwarding** uses that information to preserve the lvalue/rvalue distinction and cv-qualification of object arguments across a call.

### Fixing the original wrapper

Replace just the definition of `relay` in the program above.

```cpp
template <typename T>
void relay(T&& arg) {
    consume(std::forward<T>(arg));
}
```

Output:

```text
string&
const string&
string&&
string&&
const string&
```

Only the third and fourth lines change. All five calls now select the same overloads as direct calls.

In the last call, `std::forward<T>(arg)` produces an xvalue of type `const std::string`. The `std::string&&` parameter cannot bind to this const object, so overload resolution selects `consume(const std::string&)`.

## How `std::forward` works

### Why a named parameter is an lvalue

Let `S` stand for `std::string`. In the two calls below, the compiler deduces `T = S&` for an lvalue and `T = S` for an rvalue. Reference collapsing turns `S& &&` into `S&`.

- Use `decltype(arg)` to inspect the parameter's declared type.
- Use `decltype((arg))` to see what the expression's value category tells us.

For an lvalue of type `S`, the latter gives `S&`.

| Call | Deduced `T` | `decltype(arg)` | `decltype((arg))` |
| --- | --- | --- | --- |
| `relay(text)` | `S&` | `S&` | `S&` |
| `relay(std::move(text))` | `S` | `S&&` | `S&` |

Although the declared parameter types differ, in both calls, `arg` refers to the same object, `text`, and the expression `arg` is an lvalue of type `S`. That is why `consume(arg)` selects `consume(S&)` both times.

### Why `std::move` is not enough

What if we replace `consume(arg)` with `consume(std::move(arg))`? The cast produces an xvalue in both calls.

| Call | `consume(arg)` | `consume(std::move(arg))` | Desired overload |
| --- | --- | --- | --- |
| `relay(text)` | `S&` | `S&&` | `S&` |
| `relay(std::move(text))` | `S&` | `S&&` | `S&&` |

Using `std::move` fixes the second call but introduces a problem in the first. The caller passes `text` as an lvalue, yet the wrapper passes it to `consume` as an rvalue. If the selected overload moves from the string, the caller may unexpectedly lose its original value.

The overloads in our example only print their parameter types, so no resources are actually transferred.

### How the deduced type determines the cast

For the named parameter in `relay`, `std::forward<T>(arg)` has the effect of `static_cast<T&&>(arg)`. Substitute the deduced `T` and apply the same reference collapsing rules that formed the parameter type.

- For `relay(text)`, `T` is `S&`. The cast becomes `static_cast<S&>(arg)`, which yields an lvalue.
- For `relay(std::move(text))`, `T` is `S`. The cast becomes `static_cast<S&&>(arg)`, which yields an xvalue.

[![Forwarding text selects consume(S&). Forwarding std::move(text) yields an xvalue and selects consume(S&&).][perfect-forwarding-mechanism]][perfect-forwarding-mechanism]

[perfect-forwarding-mechanism]: ../../assets/figures/fundamentals/value-categories-and-move-semantics/forwarding-references-and-perfect-forwarding/perfect-forwarding-mechanism.jpg

Generalizing from `S` (`std::string`) to any cv-unqualified object type `U`, the table below summarizes the four common `T` deductions after reference collapsing.
Each cast targets a reference type; **Expression type** gives the type of the referred-to object (the `T` part of `decltype((expr))`), and **Value category** gives the resulting expression's category.

| Deduced `T` | Cast | Expression type | Value category |
| --- | --- | --- | --- |
| `U&` | `static_cast<U&>(arg)` | `U` | lvalue |
| `const U&` | `static_cast<const U&>(arg)` | `const U` | lvalue |
| `U` | `static_cast<U&&>(arg)` | `U` | xvalue |
| `const U` | `static_cast<const U&&>(arg)` | `const U` | xvalue |

!!! note "Forwarding a prvalue produces an xvalue"

    Consider the following call.

    ```cpp
    relay(std::string{"temporary"});
    ```

    The expression `std::string{"temporary"}` is a prvalue. Binding it to the reference parameter `arg` materializes a temporary `std::string` object.

    Inside `relay`, the compiler has deduced `T = std::string`, so `std::forward<T>(arg)` performs the equivalent of:

    ```cpp
    static_cast<std::string&&>(arg)
    ```

    This cast produces an xvalue referring to the existing temporary object.

    | Original argument | Forwarded expression |
    | --- | --- |
    | lvalue | lvalue |
    | xvalue | xvalue |
    | prvalue | xvalue |

    Perfect forwarding preserves the distinction between lvalues and rvalues. Both prvalues and xvalues are forwarded as xvalues for object arguments.

### How the standard-library overloads work

Now that we know what cast `std::forward<T>(arg)` needs to perform, a natural question about its library design is why it defines two overloads when, inside a wrapper like `relay`, `arg` is always an lvalue.
The following simplified implementation shows where the argument expression and the explicit template argument each matter.

```cpp
// Implementation excerpt.
#include <type_traits>

template <typename T>
constexpr T&& forward_like_std(std::remove_reference_t<T>& arg) noexcept {
    return static_cast<T&&>(arg);
}

template <typename T>
constexpr T&& forward_like_std(std::remove_reference_t<T>&& arg) noexcept {
    static_assert(!std::is_lvalue_reference_v<T>,
                  "cannot forward an rvalue as an lvalue");
    return static_cast<T&&>(arg);
}
```

In `relay`, the **first overload** handles all five calls because its argument is the named lvalue `arg`. Even when `T` is `std::string`, the first overload accepts a `std::string&` and returns `std::string&&`. The return type explains how an lvalue argument to `std::forward` can produce an xvalue.

The **second overload** accepts an rvalue expression, such as the result of a call that returns an object by value. Its restriction prevents a caller from using an lvalue reference type for `T` in that overload.

In both overloads, `T` sits inside `std::remove_reference_t<T>` — a **non-deduced context** — so the compiler cannot infer `T` from `arg` alone. That is by design: a wrapper like `relay` must pass `T` explicitly (`std::forward<T>(arg)`) so the cast uses the type deduced at the outer call rather than being overwritten by `arg`'s own value category.
In real code, skip this excerpt and use `std::forward` from `<utility>`.

For example, compare two ways of supplying an argument to `std::forward`. Both expressions below yield an xvalue. The argument to the first call is an lvalue, while the argument to the second is a prvalue.

```cpp
// Inside a function, with <string> and <utility> included.
std::string s = "hello";
(void)std::forward<std::string>(s);                 // First overload
(void)std::forward<std::string>(std::string{"x"});  // Second overload
```

These calls illustrate overload selection. In a wrapper, use the type deduced from the caller's argument.

### `std::move` vs. `std::forward`

For `int x = 10;` and `const int cx = 20;`, consider a separate function template with a parameter `T&& arg`. The table describes expressions inside that function, independent of any particular overload set.

| Argument | Deduced `T` | `arg` | `std::move(arg)` | `std::forward<T>(arg)` |
| --- | --- | --- | --- | --- |
| `x` | `int&` | lvalue | xvalue | lvalue |
| `cx` | `const int&` | lvalue | xvalue | lvalue |
| `42` | `int` | lvalue | xvalue | xvalue |
| `std::move(x)` | `int` | lvalue | xvalue | xvalue |

Use `arg` to inspect the object.

- Use `std::move(arg)` when you have decided to offer the object for consumption.
- Use `std::forward<T>(arg)` when the caller's choice should carry through to the next call.

Both casts preserve `const`. The receiving operation determines whether any resources move.

!!! tip "Forward with the original deduced type"

    If `T` is `int&`, then `std::forward<std::remove_reference_t<T>>(arg)` becomes `std::forward<int>(arg)`. That turns the caller's lvalue into an xvalue. Keep the reference information by writing `std::forward<T>(arg)`.

## Recognizing forwarding references

### Which declarations use forwarding references?

In a function template, a forwarding reference is an rvalue reference to a cv-unqualified type parameter of that function template. For example, in `template <typename T> void f(T&&);`, the pattern refers directly to `T` and adds no `const` or `volatile`.

```cpp
#include <utility>

void ordinary(int&&) {}

template <typename T>
void generic(T&&) {}

int main() {
    int x = 10;

    // ordinary(x);  // Error: int&& cannot bind to an int lvalue.
    ordinary(42);
    ordinary(std::move(x));

    generic(x);
    generic(42);
    generic(std::move(x));
}
```

The parameter type of `ordinary` is fixed as `int&&`. It can bind to an `int` rvalue, but it cannot bind directly to an `int` lvalue.

The parameter type of `generic`, however, depends on the template argument `T`. When the compiler deduces `T` from the argument, a special deduction rule allows the parameter to accept both lvalues and rvalues.

| Call | Deduced `T` | Resulting parameter type |
| --- | --- | --- |
| `generic(x)` | `int&` | `int&` |
| `generic(42)` | `int` | `int&&` |
| `generic(std::move(x))` | `int` | `int&&` |

### Why doesn't `const T&&` qualify?

```cpp
template <typename T>
void f(T&& arg);

template <typename T>
void g(const T&& arg);
```

For `const int cx = 20;`, both calls below start with the same const lvalue.

| Call | Deduced `T` | Parameter type | Can it bind to `cx`? |
| --- | --- | --- | --- |
| `f(cx)` | `const int&` | `const int&` | Yes |
| `g(cx)` | `int` | `const int&&` | No |

!!! note "The cv-unqualified requirement applies to the pattern"

    The declaration `T&&` can be a forwarding reference even when the argument refers to a const object.

    In `f(cx)`, the `const` qualification comes from the argument and is preserved during deduction. In `g(cx)`, the parameter pattern itself contains `const`, which prevents the special deduction rule from applying.

    The same restriction applies to `volatile T&&` and `const volatile T&&`.

### Why doesn't `std::vector<T>&&` qualify?

```cpp
#include <utility>
#include <vector>

template <typename T>
void accept(T&&) {}

template <typename T>
void accept_vector(std::vector<T>&&) {}

int main() {
    std::vector<int> values{1, 2, 3};

    accept(values);
    accept(std::move(values));

    // accept_vector(values);  // Error: cannot bind to an lvalue.
    accept_vector(std::move(values));
}
```

For an argument of type `std::vector<int>`, deduction gives the following results.

| Call | Deduced `T` | Parameter type |
| --- | --- | --- |
| `accept(values)` | `std::vector<int>&` | `std::vector<int>&` |
| `accept(std::move(values))` | `std::vector<int>` | `std::vector<int>&&` |
| `accept_vector(values)` | `int` | `std::vector<int>&&` (cannot bind) |
| `accept_vector(std::move(values))` | `int` | `std::vector<int>&&` |

The key difference is **what the compiler is deducing**.

- In `T&&`, `T` can represent the entire object type or an lvalue reference to it.
- In `std::vector<T>&&`, `T` represents the element type. Deducing that element type does not change the outer rvalue reference.

The same reasoning applies to parameter types such as `std::unique_ptr<T>&&` and `std::pair<T, U>&&`.

### What if the caller specifies `T` explicitly?

```cpp
template <typename T>
void f(T&&) {}

int main() {
    int x = 10;

    f(x);          // OK
    // f<int>(x);  // Error
    f<int&>(x);    // OK
}
```

| Call | How `T` is determined | Parameter type | Well-formed? |
| --- | --- | --- | --- |
| `f(x)` | Deduced as `int&` | `int&` | Yes |
| `f<int>(x)` | Specified as `int` | `int&&` | No |
| `f<int&>(x)` | Specified as `int&` | `int&` | Yes |

!!! tip "Distinguish the declaration from the call"

    The declaration determines whether a parameter is a forwarding reference. The call determines whether the compiler needs to deduce its template argument.

    Explicitly specifying a template argument skips deduction for that argument. Substitution, reference collapsing, and reference binding still apply.

### Class template parameters vs. function template parameters

In `Box<int>`, the class template argument `T` is already fixed when we call `set`. The member function template `accept` has its own parameter `U`, which can be deduced independently at each call.

```cpp
template <typename T>
struct Box {
    void set(T&&) {}

    template <typename U>
    void accept(U&&) {}
};

int main() {
    Box<int> box;
    int value = 10;

    // box.set(value);  // Error: int&& cannot bind to value.
    box.set(20);
    box.accept(value);
    box.accept(20);
}
```

| Call | Template argument | Parameter type | Well-formed? |
| --- | --- | --- | --- |
| `box.set(value)` | `T = int` (fixed) | `int&&` | No |
| `box.set(20)` | `T = int` (fixed) | `int&&` | Yes |
| `box.accept(value)` | `U = int&` (deduced) | `int&` | Yes |
| `box.accept(20)` | `U = int` (deduced) | `int&&` | Yes |

In `Box<int&>::set`, no template deduction happens at the call site because `T` is already fixed as `int&`.
Reference collapsing turns `T&&` (`int& &&`) into `int&` when the specialization is instantiated, so `set` ends up accepting lvalues — even though it is not a forwarding reference.

### What about `auto&&`?

For ordinary expression initializers, `auto&&` follows the same deduction principle as a forwarding reference parameter.

```cpp
#include <type_traits>
#include <utility>

int main() {
    int x = 10;
    const int cx = 20;

    auto&& a = x;
    auto&& b = cx;
    auto&& c = 42;
    auto&& d = std::move(x);

    static_assert(std::is_same_v<decltype(a), int&>);
    static_assert(std::is_same_v<decltype(b), const int&>);
    static_assert(std::is_same_v<decltype(c), int&&>);
    static_assert(std::is_same_v<decltype(d), int&&>);
}
```

You can reason about each declaration by replacing `auto` with an imaginary template type parameter `T` and applying the deduction rules for `T&&`.

One important exception is copy-list-initialization from a braced-init-list.

```cpp
#include <initializer_list>
#include <type_traits>

int main() {
    auto&& list = {1, 2, 3};

    static_assert(std::is_same_v<
        decltype(list), std::initializer_list<int>&&>);
}
```

Here, `auto` follows the special initializer-list deduction rule. This use of `auto&&` is not a forwarding reference.

### Recognizing forwarding references at a glance

| Declaration | Forwarding reference? | Reason |
| --- | --- | --- |
| `template <typename T> void f(T&&);` | Yes | The reference is formed directly from the function template's cv-unqualified type parameter. |
| `template <typename T> void f(const T&&);` | No | The pattern adds `const`. |
| `template <typename T> void f(volatile T&&);` | No | The pattern adds `volatile`. |
| `void f(int&&);` | No | The referred-to type is fixed. |
| `template <typename T> void f(std::vector<T>&&);` | No | The reference is formed from `std::vector<T>`, while `T` represents the element type. |
| `auto&& arg = x;` | Yes | The initializer is an ordinary expression. |
| `auto&& arg = {1, 2, 3};` | No | Copy-list-initialization with `auto` follows a separate deduction rule. |

## Perfect forwarding in practice

### Forwarding from a generic lambda

A generic lambda gives the parameter a name but leaves its type parameter implicit. Use `decltype(arg)` to recover the declared parameter type. Try this replacement for the body of `main` in the opening program.

```cpp
auto send = [](auto&& arg) {
    consume(std::forward<decltype(arg)>(arg));
};

std::string text = "hello";
send(text);                      // string&
send(std::string{"temporary"});  // string&&
```

In the second call, `decltype(arg)` is `std::string&&`, so `std::forward` preserves the rvalue reference.
Adding parentheses turns it into `decltype((arg))` — which yields `std::string&` because `arg` is an lvalue expression — so `std::forward<std::string&>(arg)` collapses back to an lvalue reference and reintroduces the original bug: binding the temporary to `consume(std::string&)` instead of `consume(std::string&&)`.

### Forwarding constructor arguments in a factory

A factory often needs to pass multiple constructor arguments whose value categories differ. With a forwarding parameter pack `Args&&... args`, each deduced type in `Args` pairs with its matching argument in `args`, and the trailing `...` expands `std::forward<Args>(args)` once per argument so every argument keeps its own lvalue / rvalue status.

```cpp
#include <cassert>
#include <memory>
#include <string>
#include <utility>

template <typename T, typename... Args>
std::unique_ptr<T> make_owned(Args&&... args) {
    return std::make_unique<T>(std::forward<Args>(args)...);
}

int main() {
    using Pair = std::pair<std::string, std::unique_ptr<int>>;
    std::string label = "answer";
    auto p = make_owned<Pair>(label, std::make_unique<int>(42));

    assert(p->first == label);
    assert(*p->second == 42);
}
```

Because each argument is forwarded independently, `Pair`'s constructor copies `label` into `first` and moves the temporary `std::unique_ptr<int>` into `second` — leaving `label` intact for the assertion. `make_owned` is only here to demonstrate pack expansion; in real code, call `std::make_unique` directly unless the wrapper adds behavior such as logging or custom allocation.

### Forwarding a callable and its arguments

When a callable defines ref-qualified `operator()` overloads, the wrapper must forward both the callable and its arguments so `std::invoke` preserves every value category — not only for overload selection, but also for any forwarding the callable itself performs on `args`.

```cpp
#include <cassert>
#include <functional>
#include <utility>

template <typename F, typename... Args>
decltype(auto) call(F&& f, Args&&... args) {
    return std::invoke(std::forward<F>(f), std::forward<Args>(args)...);
}

struct Offset {
    int operator()(int n) &  { return n + 1; }
    int operator()(int n) && { return n + 2; }
};

int main() {
    Offset offset;
    assert(call(offset, 10) == 11);
    assert(call(Offset{}, 10) == 12);
}
```

[![Forwarding offset selects the & overload and returns 11. Forwarding Offset{} selects the && overload and returns 12.][forwarding-callable-overloads]][forwarding-callable-overloads]

[forwarding-callable-overloads]: ../../assets/figures/fundamentals/value-categories-and-move-semantics/forwarding-references-and-perfect-forwarding/forwarding-callable-overloads.jpg

Passing `f` directly makes it an lvalue inside `call`, so both calls select the `&` overload. Using `decltype(auto)` avoids copying or stripping reference qualifiers from `std::invoke`'s return value — which also shifts lifetime responsibility onto the caller whenever a reference is returned.

## Limitations of perfect forwarding

### Forwarding a prvalue can introduce an extra move

The distinction between prvalues and xvalues matters when the receiving function takes its argument by value.

Consider the following example.

```cpp
#include <iostream>
#include <utility>

struct Widget {
    Widget() {
        std::cout << "Default constructor\n";
    }

    Widget(const Widget&) {
        std::cout << "Copy constructor\n";
    }

    Widget(Widget&&) noexcept {
        std::cout << "Move constructor\n";
    }
};

void consume(Widget) {}

template <typename T>
void relay(T&& arg) {
    consume(std::forward<T>(arg));
}

int main() {
    std::cout << "Direct call:\n";
    consume(Widget{});

    std::cout << "\nForwarded call:\n";
    relay(Widget{});
}
```

Output (C++17 and later):

```text
Direct call:
Default constructor

Forwarded call:
Default constructor
Move constructor
```

**Direct call.** In `consume(Widget{})`, the prvalue initializes the by-value parameter directly. No separate temporary object needs to be moved into the parameter.

**Forwarded call.** In `relay(Widget{})`, binding the prvalue to `arg` first materializes a temporary object. `std::forward<T>(arg)` then produces an xvalue referring to that object. The move constructor initializes the by-value parameter of `consume` from the temporary.

Perfect forwarding preserves the lvalue/rvalue distinction, but it cannot preserve every opportunity for direct initialization from a prvalue.

### Deduction failures and call-site differences

As discussed in [Reference Collapsing and Template Argument Deduction](reference-collapsing-and-template-deduction.md), a braced-init-list has no ordinary expression type from which a general `T&&` can deduce `T`. This affects forwarding wrappers and standard factories alike:

```cpp
#include <initializer_list>
#include <memory>
#include <vector>

int main() {
    // auto a = std::make_unique<std::vector<int>>({1, 2, 3});
    auto b = std::make_unique<std::vector<int>>(
        std::initializer_list<int>{1, 2, 3});
}
```

Supply a typed argument or design an appropriate `std::initializer_list<T>` overload. Overload sets and bit-fields can also require explicit type information or a copied value, as described in the companion article.

Another call-site difference is that the literal `0` can act as a null pointer constant in a direct call, but the forwarded `int` expression loses that property. Use `nullptr` instead. Perfect forwarding does not guarantee that every direct call can be reproduced through a wrapper.

### Forwarding the same argument multiple times

Forwarding an rvalue can allow the receiving function to move from it. A second forwarding operation can therefore pass along an object whose resources have already been consumed.

```cpp
#include <iostream>
#include <memory>
#include <utility>

void consume(std::unique_ptr<int> value) {
    if (value) {
        std::cout << *value << '\n';
    } else {
        std::cout << "empty\n";
    }
}

template <typename T>
void relay_twice(T&& arg) {
    consume(std::forward<T>(arg));
    consume(std::forward<T>(arg));
}

int main() {
    relay_twice(std::make_unique<int>(42));
}
```

Output:

```text
42
empty
```


The first call transfers ownership into `consume`. The second moves from an empty `std::unique_ptr`, so it prints `empty`. The guarantee that a moved-from `std::unique_ptr` is empty makes this output predictable. For most standard-library types, the moved-from state is valid but unspecified. Check the preconditions of any operation you perform afterward.

!!! warning "Forward at the consumption boundary"

    Use the named argument for non-consuming inspection before forwarding it to an operation that may consume it. Multiple forwarding expressions are not inherently invalid, but repeated consumption is usually a bug unless the callee's contract makes it safe.

### Forwarding does not extend lifetimes

If a function returns a reference to a temporary passed as an argument, the reference can dangle as soon as the full-expression containing the call ends.

```cpp
#include <string>
#include <utility>

template <typename T>
decltype(auto) identity(T&& arg) {
    return std::forward<T>(arg);
}

int main() {
    std::string text = "persistent";
    auto&& safe = identity(text);
    safe += " value";

    [[maybe_unused]] auto&& dangling = identity(std::string{"temporary"});
    // dangling.size();  // undefined behavior if evaluated here
}
```

Some compilers warn about the dangling reference in this example. The temporary string is destroyed at the semicolon ending the initialization of `dangling`. Returning a reference through a function does not extend that temporary's lifetime. The shown program does not access the dangling reference. Evaluating the commented member call would access a string whose lifetime has ended, causing undefined behavior.

[![After the semicolon, safe still refers to text. The temporary string has been destroyed, leaving dangling without a live target.][forwarded-reference-lifetime]][forwarded-reference-lifetime]

[forwarded-reference-lifetime]: ../../assets/figures/fundamentals/value-categories-and-move-semantics/forwarding-references-and-perfect-forwarding/forwarded-reference-lifetime.jpg

??? info "Mental model: forwarding vs. ownership"

    Forwarding answers how to pass an existing object to another operation. Ownership answers who keeps that object or its resources alive.

    A wrapper that immediately invokes another function can often forward its arguments without storing them. A wrapper that saves an argument for later use needs a separate lifetime contract: for example, it can copy or move the value into owned storage, or borrow an object that is guaranteed to outlive the stored reference.

    Returning a forwarded reference does not create a new object or extend the lifetime of the original one.

## Common pitfalls

- **Stripping references from `T`:** Pass the original deduced type to `std::forward`.
- **Using `decltype((arg))` in a generic lambda:** The extra parentheses make the result an lvalue reference even when the caller passed an rvalue. Use `decltype(arg)`.
- **Forwarding the same object twice:** Inspect it first, then forward it to the operation that may consume it.
- **Keeping a reference to a temporary:** Store an owning value when the result must outlive the argument.

## Self-check

### Exercise 1: Predict the selected overloads

```cpp
#include <iostream>
#include <utility>

void select(int&) { std::cout << "L\n"; }
void select(int&&) { std::cout << "R\n"; }

template <typename T>
void relay(T&& arg) {
    select(arg);
    select(std::forward<T>(arg));
    select(std::move(arg));
}

int main() {
    int value = 5;
    relay(value);
    relay(10);
}
```

??? note "Solution"

    Output:

    ```text
    L
    L
    R
    L
    R
    R
    ```

    The first expression is always an lvalue, the second preserves the lvalue / rvalue distinction, and the third unconditionally produces an xvalue. The overloads here only print messages, so no object is consumed.

### Exercise 2: Fix the initializer-list deduction failure

Uncommenting the call in `main` makes the program ill-formed.

```cpp
#include <initializer_list>
#include <utility>
#include <vector>

template <typename... Args>
std::vector<int> make_vector(Args&&... args) {
    return std::vector<int>(std::forward<Args>(args)...);
}

int main() {
    // auto values = make_vector({1, 2, 3});
}
```

How can you call `make_vector` to create a vector containing `1`, `2`, and `3` without changing the template?

??? note "Solution"

    Supply a typed initializer list: `make_vector(std::initializer_list<int>{1, 2, 3})`. This gives deduction a type and selects the vector's initializer-list constructor.

    Passing `make_vector(3, 1)` instead would select the count-and-value constructor and produce three copies of `1`, not the intended sequence.

### Exercise 3: Find the lifetime bug

Given the `identity` function from the lifetime section, why does `const auto& result = identity(std::string{"hello"});` leave a dangling reference? How can the caller fix it?

??? note "Solution"

    `identity` returns a reference to its argument, not a newly constructed string. The original temporary is destroyed at the end of the full-expression containing the call. Binding another reference to the returned xvalue does not extend its lifetime.

    Use `auto result = identity(std::string{"hello"});` to create an owned string while the temporary is still alive. Alternatively, bind a reference directly to the original temporary where lifetime-extension rules apply.

## Quick reference

For `relay(T&& arg)`, let `U` be a cv-unqualified object type. Assume `T` is deduced and the argument can bind to the parameter. In every row, `arg` is an lvalue. The last two columns describe `std::forward<T>(arg)`.

| Argument | Deduced `T` | Parameter type | Forwarded expression type | Value category |
| --- | --- | --- | --- | --- |
| `U` lvalue | `U&` | `U&` | `U` | lvalue |
| `const U` lvalue | `const U&` | `const U&` | `const U` | lvalue |
| `U` rvalue | `U` | `U&&` | `U` | xvalue |
| `const U` rvalue | `const U` | `const U&&` | `const U` | xvalue |

### Rules worth memorizing

- For a forwarding parameter `T&& arg`, write `std::forward<T>(arg)`.
- For a generic lambda parameter `auto&& arg`, write `std::forward<decltype(arg)>(arg)`.
- For a parameter pack `Args&&... args`, write `std::forward<Args>(args)...`.

In the opening example, `T` records how the caller passed the string. The name `arg` identifies the string inside the wrapper. Forwarding combines those two pieces of information so `consume` can select the intended overload.

## Further reading

- [Forward/move helpers (`[forward]`)](https://timsong-cpp.github.io/cppwp/n4861/forward) — Compare the overloads and return expressions of `std::forward` and `std::move`.
- [Deducing template arguments from a function call (`[temp.deduct.call]`)](https://timsong-cpp.github.io/cppwp/n4861/temp.deduct.call) — Review the special deduction rule for lvalue arguments.
- [References (`[dcl.ref]`)](https://timsong-cpp.github.io/cppwp/n4861/dcl.ref) — Check how reference collapsing determines the cast target.
- [Forwarding references](https://en.cppreference.com/cpp/language/reference#Forwarding_references) — Check the language rules and qualifying declarations.
- [`std::forward`](https://en.cppreference.com/cpp/utility/forward) — Review both overloads and forwarding of transformed arguments.
