---
title: "Forwarding References and Perfect Forwarding"
description: "Recognize forwarding references, understand std::forward, and use perfect forwarding safely in generic C++ interfaces."
tags:
  - references
  - forwarding references
  - perfect forwarding
  - move semantics
  - templates
  - std::forward
---

# Forwarding References and Perfect Forwarding

!!! info "Before you begin"

    - **Standard baseline:** C++17 / C++20
    - **Prerequisites:** [Reference Collapsing and Template Argument Deduction](reference-collapsing-and-template-deduction.md), expression value categories, `std::move`, and basic function templates.

## Why do we need perfect forwarding?

Why does a function parameter declared as `T&&` accept an rvalue, yet pass it to another function as an lvalue?

Suppose a generic wrapper needs to select the same overload that the caller would select directly:

```cpp
// Declaration and implementation excerpt.
#include <string>

void consume(const std::string&);
void consume(std::string&&);

template <typename T>
void relay(T&& arg) {
    consume(arg);
}
```

Both `relay(text)` for a mutable string `text` and `relay(std::string{"temporary"})` select `consume(const std::string&)`. In both calls, the name `arg` is an lvalue expression, even when its declared type is `std::string&&`.

The original argument's lvalue/rvalue distinction is still recorded in the deduced `T`. This article explains how to use that information rather than passing the named parameter directly.

## What you'll learn

- Recognize forwarding references and distinguish them from ordinary rvalue references.
- Explain why `std::forward<T>` preserves the lvalue/rvalue distinction of object arguments.
- Forward parameter packs, construct objects, and wrap callables without unnecessary copies.
- Avoid accidental moves, deduction failures, repeated consumption, and dangling references.

## Forwarding references

A **forwarding reference** is an rvalue reference to a cv-unqualified type template parameter of a function template (excluding a class template parameter during class template argument deduction), or an `auto&&` reference satisfying the corresponding deduction rules.

In `template <typename T> void f(T&& arg);`, an lvalue of type `U` deduces `T = U&`, while an rvalue of type `U` deduces `T = U`. Reference collapsing then forms `U&` or `U&&`, respectively. In either case the name `arg` is an lvalue expression. See the [deduction and collapsing rules](reference-collapsing-and-template-deduction.md) for the full derivation.

### Not every `T&&` is a forwarding reference

Start with two questions whenever you encounter a parameter written as `T&&`:

1. Does the parameter refer directly to a cv-unqualified type parameter of the function template?
2. Is that type parameter deduced from this argument?

The first question identifies the usual function-template forwarding-reference form. The second tells you whether the special deduction rule actually applies at this call site. `auto&&` has a related deduction rule, with an exception for brace-enclosed initializer lists.

| Declaration or context | Forwarding behavior? | Reason |
| --- | --- | --- |
| `template <typename T> void f(T&&);` | Yes, when `T` is deduced | Unqualified function template parameter |
| `template <typename T> void f(const T&&);` | No | Referred-to type has explicit `const` |
| `template <typename T> void f(volatile T&&);` | No | Referred-to type has explicit `volatile` |
| `void f(int&&);` | No | Fixed type, not deduced |
| `template <typename T> void f(std::vector<T>&&);` | No | Refers to a specialization, not directly to `T` |
| `T&&` in a member of an already instantiated `Box<T>` | No | The class template argument is already fixed |
| `template <typename U> void put(U&&);` in a class | Yes, when `U` is deduced | Independent member function template parameter |
| `auto&& arg = expression;` | Yes, for ordinary expression deduction | Forwarding-style deduction for ordinary expression initializers |
| `auto&& arg = {1, 2, 3};` | No | Special initializer-list deduction rule |

A class template argument is fixed when an ordinary member function is called; an independent member function template can deduce its own parameter:

```cpp
// Declaration excerpt.
template <typename T>
struct Box {
    void set(T&& value);

    template <typename U>
    void accept(U&& value);
};
```

For `Box<int> box;` and `int value = 10;`, `box.set(value)` is ill-formed because `int&&` cannot bind to an lvalue. `box.accept(value)` deduces `U = int&`, while `box.accept(20)` deduces `U = int`. Both calls to `accept` are valid.

??? note "Class template argument deduction (CTAD)"

    During CTAD, an rvalue reference to a class template's type parameter is not a forwarding reference merely because it appears as `T&&` in a constructor's implicit deduction guide. An independent type parameter in a suitable deduction guide can still support forwarding-reference deduction.

Explicitly supplying `T` does not invoke the special deduction rule for that parameter. For example, `f<int>(x)` cannot bind an `int` lvalue, whereas `f<int&>(x)` can bind through reference collapsing.

## How `std::forward` works

### A named parameter loses the rvalue expression category

Return to the opening example. Passing `arg` directly gives `consume` an lvalue in both calls. Would replacing it with `std::move(arg)` fix the wrapper?

That would fix the rvalue case, but it would also pass the original lvalue as an xvalue. A receiving function could then move from an object that the caller had not offered for consumption.

The wrapper needs a cast that depends on the original deduction. `std::forward<T>(arg)` provides that cast.

### A conditional cast based on the deduced type

For a named forwarding parameter, the essential operation is `static_cast<T&&>(arg)`. The resulting reference type depends on `T`, just as the parameter type does.

The following teaching implementation models the two C++14-and-later overloads of `std::forward` (using C++17 type traits):

```cpp
// Implementation excerpt (not a standalone program).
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

The first overload accepts the named lvalue expression `arg`; the second accepts an rvalue expression, for example the result of a member call. Its restriction prevents forwarding an rvalue expression as an lvalue. `T` appears in a non-deduced context in these parameter types, so it is supplied explicitly rather than deduced again from the expression. Both return statements use the original type information to choose the cast. Use the actual `std::forward` from `<utility>` in application code.

For example, if `T = int&`, the cast is `static_cast<int&>(arg)`. If `T = int`, it is `static_cast<int&&>(arg)`.

![Perfect Forwarding Mechanism with std::forward](../../assets/figures/fundamentals/value-and-move-semantics/forwarding-references-and-perfect-forwarding/perfect-forwarding-mechanism.jpg)

| Deduced `T` | Cast after collapsing | Result for object arguments |
| --- | --- | --- |
| `U&` | `static_cast<U&>(arg)` | `lvalue` |
| `const U&` | `static_cast<const U&>(arg)` | `const lvalue` |
| `U` | `static_cast<U&&>(arg)` | `xvalue` |
| `const U` | `static_cast<const U&&>(arg)` | `const xvalue` |

!!! note "Forwarding does not recreate a prvalue"

    For object arguments, a forwarded rvalue is an xvalue, even if the caller originally supplied a prvalue. Perfect forwarding preserves the lvalue/rvalue distinction and cv-qualification, not all five expression categories or every opportunity for copy elision.

### Fixing the original wrapper

```cpp
#include <iostream>
#include <string>
#include <utility>

void consume(std::string&) {
    std::cout << "mutable lvalue\n";
}

void consume(const std::string&) {
    std::cout << "const lvalue-compatible\n";
}

void consume(std::string&&) {
    std::cout << "mutable rvalue\n";
}

template <typename T>
void relay(T&& arg) {
    consume(std::forward<T>(arg));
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
mutable lvalue
const lvalue-compatible
mutable rvalue
mutable rvalue
const lvalue-compatible
```

The last call forwards a `const std::string&&`. It cannot bind to the mutable rvalue overload, so the `const std::string&` overload is selected. Forwarding preserves `const`; it does not grant permission to move resources out of a const object.

### `std::move` versus `std::forward`

| Expression in a wrapper | Behavior for object arguments | Typical purpose |
| --- | --- | --- |
| `arg` | Always an lvalue when `arg` is named | Inspect or reuse the argument |
| `std::move(arg)` | Unconditionally casts to an xvalue | Offer a known object for consumption |
| `std::forward<T>(arg)` | Lvalue or xvalue according to `T` | Pass a deduced argument onward |

??? info "Mental model: preserving intent vs. consuming resources"

    Both `std::move` and `std::forward` are casts. Neither checks at runtime whether an object is about to expire, and neither transfers resources by itself.

    Use `std::move` when you have decided that an object may be consumed. Use `std::forward<T>` when the caller's argument category should determine that decision. In either case, it is the receiving operation that may actually move from the object.

!!! tip "Forward with the original deduced type"

    Write `std::forward<T>(arg)` when the parameter is `T&&`. Avoid `std::forward<std::remove_reference_t<T>>(arg)`, which discards the very reference information needed to distinguish an lvalue from an rvalue.

## Perfect forwarding in everyday C++

### Forwarding references in generic lambdas

A generic lambda with an `auto&&` parameter behaves like a function template with a forwarding reference. Since the implicit template parameter has no name in a C++14-style lambda, use `decltype(arg)` to obtain the declared parameter type when forwarding it.

```cpp
#include <iostream>
#include <utility>

void inspect(int&) {
    std::cout << "lvalue\n";
}

void inspect(int&&) {
    std::cout << "rvalue\n";
}

int main() {
    auto relay = [](auto&& arg) {
        inspect(std::forward<decltype(arg)>(arg));
    };

    int value = 10;
    relay(value);
    relay(42);
}
```

Output:

```text
lvalue
rvalue
```

Use `decltype(arg)`, not `decltype((arg))`. The latter describes the named lvalue expression and would make every argument forward as an lvalue. C++20 abbreviated function templates such as `void relay(auto&& arg)` use the same deduction principle.

### Generic factory functions

Suppose a factory knows the type it needs to construct, but not how many arguments its constructor takes or whether they are lvalues or rvalues. A variadic template lets the factory deduce each argument independently and pass it to the constructor.

```cpp
#include <iostream>
#include <memory>
#include <string>
#include <utility>

struct Record {
    int id;
    std::string name;

    Record(int record_id, std::string label)
        : id(record_id), name(std::move(label)) {}
};

template <typename T, typename... Args>
std::unique_ptr<T> make_record(Args&&... args) {
    return std::unique_ptr<T>(new T(std::forward<Args>(args)...));
}

int main() {
    std::string name = "Ada";

    auto first = make_record<Record>(1, name);
    auto second = make_record<Record>(2, std::string{"Grace"});

    std::cout << first->id << ' ' << first->name << '\n';
    std::cout << second->id << ' ' << second->name << '\n';
    std::cout << name << '\n';
}
```

Output:

```text
1 Ada
2 Grace
Ada
```

`Args&&...` declares a pack of forwarding-reference parameters, and `std::forward<Args>(args)...` expands into one forwarding expression per argument. In the first call, `name` is forwarded as an lvalue, so the by-value parameter `label` is copy-constructed. In the second call, the temporary string is forwarded as an xvalue, so `label` is move-constructed. In both cases, the constructor then moves from its own `label` into the member. This explains why the original `name` still prints `Ada`.

The raw `new` here is immediately wrapped in `std::unique_ptr` to show the constructor boundary. In application code, prefer `std::make_unique<T>(std::forward<Args>(args)...)` instead of recreating the standard factory.

### Constructing container elements with `emplace`

`emplace_back` can accept constructor arguments and construct an element in the container's storage. Its forwarding-reference interface preserves the categories of those arguments.

```cpp
#include <iostream>
#include <string>
#include <vector>

struct Entry {
    explicit Entry(const std::string&) {
        std::cout << "construct from lvalue-compatible argument\n";
    }

    explicit Entry(std::string&&) {
        std::cout << "construct from rvalue argument\n";
    }
};

int main() {
    std::vector<Entry> entries;
    entries.reserve(2);

    std::string name = "Ada";
    entries.emplace_back(name);
    entries.emplace_back(std::string{"Grace"});
}
```

Output:

```text
construct from lvalue-compatible argument
construct from rvalue argument
```

The lvalue/rvalue distinction reaches the selected `Entry` constructor. Reserving storage isolates the insertion behavior from any relocation of existing elements.

!!! note "Emplacement and copy elision are different mechanisms"

    `entries.emplace_back(constructor_args...)` constructs an element from its constructor arguments. Passing an already constructed `Entry` temporary to `emplace_back` can still require a move. A vector reallocation can also relocate existing elements independently of how the new element is constructed. See the copy-elision topic for the C++17 prvalue boundary.

### Wrapping a callable without changing its interface

A wrapper can also change the behavior of the callable itself. For example, a function object may have different `&`- and `&&`-qualified call operators, or a member function may return a reference that the caller needs to modify. The following wrapper preserves these properties as well as the argument categories:

```cpp
#include <functional>
#include <iostream>
#include <type_traits>
#include <utility>

template <typename F, typename... Args>
decltype(auto) invoke_forwarded(F&& function, Args&&... args)
    noexcept(std::is_nothrow_invocable_v<F, Args...>) {
    return std::invoke(std::forward<F>(function),
                       std::forward<Args>(args)...);
}

struct Counter {
    int value = 0;

    int& get() noexcept {
        return value;
    }
};

struct Task {
    int operator()() & { return 1; }
    int operator()() && { return 2; }
};

int main() {
    Counter counter;
    invoke_forwarded(&Counter::get, counter) = 42;

    static_assert(noexcept(invoke_forwarded(&Counter::get, counter)));

    Task task;
    std::cout << counter.value << '\n';
    std::cout << invoke_forwarded(task) << '\n';
    std::cout << invoke_forwarded(Task{}) << '\n';
}
```

Output:

```text
42
1
2
```

Read the three lines of output independently:

- **`42`.** `std::invoke` calls `Counter::get` on `counter`. The wrapper's `decltype(auto)` return type preserves the returned `int&`, so assignment changes the original member. Plain `auto` would return an independent value instead.
- **`1`.** The lvalue `task` reaches the `&`-qualified call operator.
- **`2`.** The temporary `Task{}` reaches the `&&`-qualified call operator.

The conditional `noexcept` uses `std::is_nothrow_invocable_v` to reflect whether the underlying invocation can throw. `std::invoke` and this type trait are available from C++17.

This is an immediate-call wrapper, not a deferred task or ownership mechanism. If the callable returns a reference to a temporary or a short-lived object, the wrapper does not make that reference safe.

## Where does perfect forwarding need extra care?

### Deduction failures and call-site differences

As discussed in [Reference Collapsing and Template Argument Deduction](reference-collapsing-and-template-deduction.md), raw braces have no ordinary expression type from which a general `T&&` can deduce `T`. This affects forwarding wrappers and standard factories alike:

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

The first call transfers ownership into `consume`. The second call moves from the now-empty `std::unique_ptr`. This example has defined behavior because a moved-from `std::unique_ptr` is guaranteed to be empty; most standard-library types provide only a valid but unspecified moved-from value unless their contracts say otherwise.

!!! warning "Forward at the consumption boundary"

    Use the named argument for non-consuming inspection before forwarding it to an operation that may consume it. Multiple forwarding expressions are not inherently invalid, but repeated consumption is usually a bug unless the callee's contract makes it safe.

### Forwarding does not extend lifetimes

Returning a forwarding reference can expose a reference to an object that no longer exists after the calling full-expression ends.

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

    auto&& dangling = identity(std::string{"temporary"});
    // dangling.size();  // undefined behavior if evaluated here
}
```

The temporary string is destroyed at the semicolon ending the initialization of `dangling`. Returning a reference through a function does not extend that temporary's lifetime. The shown program does not access the dangling reference. Evaluating the commented member call would access a string whose lifetime has ended, causing undefined behavior.

??? info "Mental model: forwarding vs. ownership"

    Forwarding answers how to pass an existing object to another operation. Ownership answers who keeps that object or its resources alive.

    A wrapper that immediately invokes another function can often forward its arguments without storing them. A wrapper that saves an argument for later use needs a separate lifetime contract: for example, it can copy or move the value into owned storage, or borrow an object that is guaranteed to outlive the stored reference.

    Returning a forwarded reference does not create a new object or extend the lifetime of the original one.

## Common pitfalls and engineering habits

- **Forward using the original deduced type:** never strip the reference from `T` before passing it to `std::forward<T>`.
- **Inspect before forwarding:** use the named argument for non-consuming work, then forward it at the consumption boundary.
- **Distinguish forwarding from ownership:** if an argument must survive beyond the call, establish a lifetime contract or store an owning value.
- **Check the parameter pattern:** not every `T&&` is a forwarding reference; in a generic lambda, use `decltype(arg)`, not `decltype((arg))`.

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

    The first expression is always an lvalue, the second preserves the caller's category, and the third unconditionally produces an xvalue. The overloads here only print messages, so no object is consumed.

### Exercise 2: Fix the initializer-list deduction failure

Consider this exercise excerpt. The first call is intentionally ill-formed; uncommenting it prevents compilation.

```cpp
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

    Supply a typed initializer list: `make_vector(std::initializer_list<int>{1, 2, 3})` (include `<initializer_list>`). This gives deduction a type and selects the vector's initializer-list constructor.

    Passing `make_vector(3, 1)` instead would select the count-and-value constructor and produce three copies of `1`, not the intended sequence.

### Exercise 3: Find the lifetime bug

Given the `identity` function from the lifetime section, why does `const auto& result = identity(std::string{"hello"});` leave a dangling reference? How can the caller fix it?

??? note "Solution"

    `identity` returns a reference to its argument, not a newly constructed string. The original temporary is destroyed at the end of the full-expression containing the call; binding another reference to the returned xvalue does not extend its lifetime.

    Use `auto result = identity(std::string{"hello"});` to create an owned string while the temporary is still alive. Alternatively, bind a reference directly to the original temporary where lifetime-extension rules apply.

## Quick reference

### Forwarding at a glance (object arguments)

| Caller passes | Deduced `T` | `T&&` after collapsing | `arg` | `std::forward<T>(arg)` |
| --- | --- | --- | --- | --- |
| `U` lvalue | `U&` | `U&` | `lvalue` | `lvalue` |
| `const U` lvalue | `const U&` | `const U&` | `lvalue` | `const lvalue` |
| `U` rvalue | `U` | `U&&` | `lvalue` | `xvalue` |
| `const U` rvalue | `const U` | `const U&&` | `lvalue` | `const xvalue` |

### Rules worth memorizing

- `std::forward<T>(arg)` uses the original deduced type; `std::move(arg)` unconditionally casts object arguments to xvalues.
- Use `std::forward<decltype(arg)>(arg)` for generic lambda parameters and `std::forward<Args>(args)...` for parameter packs.
- Forwarding preserves cv-qualification and the lvalue/rvalue distinction for object arguments, but does not guarantee a move, a copy-free construction path, or a longer lifetime.

## Further reading

Forwarding references and `std::forward` date to C++11. Generic lambdas were introduced in C++14, `std::invoke` in C++17, and abbreviated function templates in C++20.

- [Reference Collapsing and Template Argument Deduction](reference-collapsing-and-template-deduction.md) — Review the deduction rules behind forwarding.
- [Forwarding references](https://en.cppreference.com/w/cpp/language/reference.html#Forwarding_references) — Check the language rules and qualifying declarations.
- [`std::forward`](https://en.cppreference.com/w/cpp/utility/forward.html) — Review both overloads and forwarding of transformed arguments.
- [`std::invoke`](https://en.cppreference.com/w/cpp/utility/functional/invoke.html) — Explore generic callable invocation.
- [RVO, NRVO, and Copy Elision](rvo-nrvo-and-copy-elision.md) — Explore why forwarding a prvalue through a wrapper can introduce a move.
