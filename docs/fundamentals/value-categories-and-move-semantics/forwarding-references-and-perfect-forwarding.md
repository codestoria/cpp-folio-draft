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

At the end of the [previous article](reference-collapsing-and-template-deduction.md#quick-reference), we saw that `inspect(T&& arg)` accepts both lvalues and rvalues. Yet `consume(arg)` always receives an lvalue. What difference does that make when `consume` is overloaded?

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

## What you'll learn

- Recognize a forwarding reference and determine when the special deduction rule applies.
- Predict which overload `arg`, `std::move(arg)`, and `std::forward<T>(arg)` select.
- Forward arguments through generic lambdas, factories, and callable wrappers.
- Recognize when forwarding can change a call, consume an object twice, or leave a dangling reference.

## Recognizing forwarding references

### Which declarations use forwarding references?

Consider the following two functions. Both declare their parameters using `&&`. Can both accept an lvalue?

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

As discussed in [Reference Collapsing and Template Argument Deduction](reference-collapsing-and-template-deduction.md#how-function-template-argument-deduction-works), an lvalue argument causes `T` to be deduced as an lvalue reference type. Reference collapsing then produces an lvalue reference parameter.

This special deduction rule applies to a **forwarding reference**.

#### What makes `T&&` a forwarding reference?

In a function template, a forwarding reference is an rvalue reference to a cv-unqualified type parameter of that function template.

Consider the following declaration.

```cpp
template <typename T>
void f(T&& arg);
```

Notice three properties of the declaration.

- The parameter is declared using `&&`.
- The referred-to type is the template type parameter `T` itself.
- The parameter pattern adds neither `const` nor `volatile` to `T`.

Changing any of these properties can change how deduction works. Let's examine two common cases.

#### Why doesn't `const T&&` qualify?

Compare the following declarations.

```cpp
template <typename T>
void f(T&& arg);

template <typename T>
void g(const T&& arg);
```

Both functions deduce `T` from their arguments. However, only `f` has a forwarding reference.

In `g`, the parameter pattern explicitly adds `const` to `T`. The referred-to type is therefore `const T`, so the special deduction rule for forwarding references does not apply.

Suppose we have the following variables.

```cpp
int x = 10;
const int cx = 20;
```

Consider what happens when each function receives `cx`.

For `f(cx)`:

1. `cx` is an lvalue of type `const int`.
2. The special deduction rule gives `T = const int&`.
3. Substituting `T` into `T&&` produces `const int&` after reference collapsing.
4. The resulting reference binds directly to `cx`.

For `g(cx)`:

1. `cx` is an lvalue of type `const int`.
2. Ordinary deduction gives `T = int`.
3. Substituting `T` into `const T&&` produces `const int&&`.
4. The resulting rvalue reference cannot bind to the lvalue `cx`.

!!! note "The cv-unqualified requirement applies to the pattern"

    The declaration `T&&` can be a forwarding reference even when the argument refers to a const object.

    In `f(cx)`, the `const` qualification comes from the argument and is preserved during deduction. In `g(cx)`, the parameter pattern itself contains `const`, which prevents the special deduction rule from applying.

    The same restriction applies to `volatile T&&` and `const volatile T&&`.

#### Why doesn't `std::vector<T>&&` qualify?

A parameter can contain a deduced template parameter without being a forwarding reference.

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

In `accept`, the reference is formed directly from `T`. The compiler deduces `T` from the entire argument, and the special deduction rule applies when the argument is an lvalue.

In `accept_vector`, the reference is formed from `std::vector<T>`. The compiler deduces `T` as the vector's element type. The surrounding `std::vector<...>&&` remains part of the parameter pattern.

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

#### What if the caller specifies `T` explicitly?

A forwarding reference supports a special deduction rule, but the caller can also supply the template argument explicitly.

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

Why do these calls behave differently even though they use the same function template and the same argument?

| Call | How `T` is determined | Parameter type | Well-formed? |
| --- | --- | --- | --- |
| `f(x)` | Deduced as `int&` | `int&` | Yes |
| `f<int>(x)` | Specified as `int` | `int&&` | No |
| `f<int&>(x)` | Specified as `int&` | `int&` | Yes |

In `f(x)`, the compiler deduces `T` from the lvalue argument.

In `f<int>(x)`, the caller has already chosen `int`. Substitution produces `int&&`, which cannot bind to `x`.

In `f<int&>(x)`, the caller supplies an lvalue reference type directly. Reference collapsing produces `int&`, which can bind to `x`.

!!! tip "Distinguish the declaration from the call"

    The declaration determines whether a parameter is a forwarding reference. The call determines whether the compiler needs to deduce its template argument.

    Explicitly specifying a template argument skips deduction for that argument. Substitution, reference collapsing, and reference binding still apply.

#### What about `auto&&`?

Forwarding references can also arise during `auto` deduction.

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

We will use `auto&&` again when forwarding arguments in generic lambdas.

#### Recognizing forwarding references at a glance

| Declaration | Forwarding reference? | Reason |
| --- | --- | --- |
| `template <typename T> void f(T&&);` | Yes | The reference is formed directly from the function template's cv-unqualified type parameter. |
| `template <typename T> void f(const T&&);` | No | The pattern adds `const`. |
| `template <typename T> void f(volatile T&&);` | No | The pattern adds `volatile`. |
| `void f(int&&);` | No | The referred-to type is fixed. |
| `template <typename T> void f(std::vector<T>&&);` | No | The reference is formed from `std::vector<T>`, while `T` represents the element type. |
| `auto&& arg = x;` | Yes | The initializer is an ordinary expression. |
| `auto&& arg = {1, 2, 3};` | No | Copy-list-initialization with `auto` follows a separate deduction rule. |

So far, the function templates in our examples have declared their own type parameters. What happens when a member function uses a type parameter declared by its enclosing class template?

### Class template parameters vs. function template parameters

Consider the following class template. Both member functions declare their parameters using `&&`. Are both parameters forwarding references?

```cpp
// Declaration excerpt.
template <typename T>
struct Box {
    void set(T&& value);

    template <typename U>
    void accept(U&& value);
};
```

The answer depends on **which template declares the type parameter and when that parameter is determined**.

- `T` belongs to the class template `Box`.
- `U` belongs to the member function template `accept`.

Suppose we create an object of type `Box<int>`.

```cpp
Box<int> box;
```

At this point, `T` is already fixed as `int`. The member function template parameter `U`, however, remains available for deduction when `accept` is called.

For the purpose of understanding the parameter types, you can think of the resulting interface as follows.

```cpp
// Simplified view of the interface of Box<int>.
struct IntBox {
    void set(int&& value);

    template <typename U>
    void accept(U&& value);
};
```

The difference is now easier to see.

- **`set`** takes an ordinary rvalue reference of type `int&&`. Calling `set` does not trigger another deduction of `T`.
- **`accept`** takes a forwarding reference of type `U&&`. Each call can deduce a different `U` from its argument.

Consider the following calls.

```cpp
// Usage excerpt.
int value = 10;

// box.set(value);  // Error: int&& cannot bind to an int lvalue.
box.set(20);        // OK

box.accept(value);  // OK: U = int&
box.accept(20);     // OK: U = int
```

| Call | Template argument | Parameter type | Well-formed? |
| --- | --- | --- | --- |
| `box.set(value)` | `T = int` (fixed) | `int&&` | No |
| `box.set(20)` | `T = int` (fixed) | `int&&` | Yes |
| `box.accept(value)` | `U = int&` (deduced) | `int&` | Yes |
| `box.accept(20)` | `U = int` (deduced) | `int&&` | Yes |

For `box.accept(value)`, the special deduction rule for lvalues gives `U = int&`. Substituting `U` into `U&&` produces `int&` after reference collapsing. For `box.accept(20)`, deduction gives `U = int`, so the parameter type is `int&&`.

!!! tip "Check which template owns the type parameter"

    In a member function of a class template, a parameter written as `T&&` is not automatically a forwarding reference.

    Check whether `T` belongs to the enclosing class template or to the member function template itself. A class template argument is already fixed when you call a member function on an existing object.

## How `std::forward` works

### Why a named parameter is an lvalue

Compare two calls from the opening example. Let `S` stand for `std::string`.

| Call | Deduced `T` | `decltype(arg)` | `decltype((arg))` |
| --- | --- | --- | --- |
| `relay(text)` | `S&` | `S&` | `S&` |
| `relay(std::move(text))` | `S` | `S&&` | `S&` |

The declared parameter types differ. In both calls, the expression `arg` names the same object, `text`, and is an lvalue of type `S`. That is why `consume(arg)` selects `consume(S&)` both times.

### Why `std::move` is not enough

We have seen that passing `arg` directly always passes an lvalue, even when the caller supplies an rvalue.

Since `std::move` converts an object expression into an xvalue, could we use it to fix the wrapper?

```cpp
template <typename T>
void relay(T&& arg) {
    consume(std::move(arg));
}
```

Consider the same two calls again.

```cpp
std::string text = "hello";

relay(text);             // The caller passes an lvalue.
relay(std::move(text));  // The caller passes an rvalue.
```

In both calls, `std::move(arg)` produces an xvalue of type `std::string`. As a result, both calls select the `consume(std::string&&)` overload.

Compare the behavior of the two implementations.

| Call | `consume(arg)` | `consume(std::move(arg))` | Desired overload |
| --- | --- | --- | --- |
| `relay(text)` | `S&` | `S&&` | `S&` |
| `relay(std::move(text))` | `S&` | `S&&` | `S&&` |

Here, `S` stands for `std::string`.

Using `std::move` fixes the second call but introduces a problem in the first. The caller passes `text` as an lvalue, yet the wrapper passes it to `consume` as an rvalue. If the selected overload moves from the string, the caller may unexpectedly lose its original value.

The overloads in our example only print their parameter types, so no resources are actually transferred.

The wrapper needs to preserve the caller's choice:

- If the caller passes an lvalue, pass an lvalue to `consume`.
- If the caller passes an rvalue, pass an rvalue to `consume`.

Recall that this distinction is already encoded in the deduced type `T`. Can we use that information to determine which cast to perform?

That is exactly what `std::forward<T>(arg)` does.

### How the deduced type determines the cast

For the named parameter in `relay`, `std::forward<T>(arg)` has the effect of `static_cast<T&&>(arg)`. Substitute the deduced `T` and apply the same reference collapsing rules that formed the parameter type.

- For `relay(text)`, `T` is `S&`. The cast becomes `static_cast<S&>(arg)`, which yields an lvalue.
- For `relay(std::move(text))`, `T` is `S`. The cast becomes `static_cast<S&&>(arg)`, which yields an xvalue.

[![Forwarding text selects consume(S&). Forwarding std::move(text) yields an xvalue and selects consume(S&&).][perfect-forwarding-mechanism]][perfect-forwarding-mechanism]

[perfect-forwarding-mechanism]: ../../assets/figures/fundamentals/value-categories-and-move-semantics/forwarding-references-and-perfect-forwarding/perfect-forwarding-mechanism.jpg

Let `U` be a cv-unqualified object type. The cast target is a reference type. The resulting expression has the type of the referred-to object.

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

??? info "Can perfect forwarding introduce an extra move?"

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

### Fixing the original wrapper

Keep all three overloads and all five calls unchanged. Replace only `consume(arg)` with `consume(std::forward<T>(arg))`.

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
string&
const string&
string&&
string&&
const string&
```

Only the third and fourth lines change. All five calls now select the same overloads as direct calls.

In the last call, `std::forward<T>(arg)` produces an xvalue of type `const std::string`. The `std::string&&` parameter cannot bind to this const object, so overload resolution selects `consume(const std::string&)`.

### How the standard-library overloads work

If `arg` is always an lvalue here, why does `std::forward` have two overloads? The following simplified implementation shows where the argument expression and the explicit template argument each matter.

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

In `relay`, the **first overload** handles all five calls because its argument is the named lvalue `arg`. Even when `T` is `std::string`, the first overload accepts a `std::string&` and returns `std::string&&`. The return type explains how an lvalue argument to `std::forward` can produce an xvalue.

The **second overload** accepts an rvalue expression, such as the result of a call that returns an object by value. Its restriction prevents a caller from using an lvalue reference type for `T` in that overload.

In both parameter types, `T` appears in a non-deduced context inside `std::remove_reference_t<T>`. The wrapper supplies `T` explicitly so the cast uses the type deduced at the outer call. Use `std::forward` from `<utility>` in application code.

### `std::move` vs. `std::forward`

For `int x = 10;` and `const int cx = 20;`, compare the value categories inside `relay(T&& arg)`.

| Argument | Deduced `T` | `arg` | `std::move(arg)` | `std::forward<T>(arg)` |
| --- | --- | --- | --- | --- |
| `x` | `int&` | lvalue | xvalue | lvalue |
| `cx` | `const int&` | lvalue | xvalue | lvalue |
| `42` | `int` | lvalue | xvalue | xvalue |
| `std::move(x)` | `int` | lvalue | xvalue | xvalue |

Use `arg` to inspect the object. Use `std::move(arg)` when you have decided to offer the object for consumption. Use `std::forward<T>(arg)` when the caller's choice should carry through to the next call. Both casts preserve `const`. The receiving operation determines whether any resources move.

!!! tip "Forward with the original deduced type"

    If `T` is `int&`, then `std::forward<std::remove_reference_t<T>>(arg)` becomes `std::forward<int>(arg)`. That turns the caller's lvalue into an xvalue. Keep the reference information by writing `std::forward<T>(arg)`.

## Perfect forwarding in everyday C++

### Forwarding arguments in generic lambdas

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

### Forwarding constructor arguments in a factory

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
std::unique_ptr<T> make_object(Args&&... args) {
    return std::unique_ptr<T>(new T(std::forward<Args>(args)...));
}

int main() {
    std::string name = "Ada";

    auto first = make_object<Record>(1, name);
    auto second = make_object<Record>(2, std::string{"Grace"});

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

This example wraps the result of `new` in `std::unique_ptr` so you can see the constructor call. In application code, prefer `std::make_unique<T>(std::forward<Args>(args)...)` instead of recreating the standard factory.

### Constructing container elements with `emplace`

`emplace_back` can accept constructor arguments and construct an element in the container's storage. For object arguments, forwarding preserves cv-qualification and the lvalue/rvalue distinction.

```cpp
#include <iostream>
#include <string>
#include <vector>

struct Entry {
    explicit Entry(const std::string&) {
        std::cout << "Entry(const std::string&)\n";
    }

    explicit Entry(std::string&&) {
        std::cout << "Entry(std::string&&)\n";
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
Entry(const std::string&)
Entry(std::string&&)
```

The lvalue/rvalue distinction reaches the selected `Entry` constructor. Reserving storage isolates the insertion behavior from any relocation of existing elements.

!!! note "Emplacement and copy elision are different mechanisms"

    `entries.emplace_back(constructor_args...)` constructs an element from its constructor arguments. Passing an already constructed `Entry` temporary to `emplace_back` can still require a move. A vector reallocation can also relocate existing elements independently of how the new element is constructed. For more on direct initialization from a prvalue, see [Move Semantics and `std::move`](move-semantics-and-std-move.md).

### Forwarding callables and preserving return types

A wrapper can also change the behavior of the callable itself. For example, a function object may have different `&`- and `&&`-qualified call operators, or a member function may return a reference that the caller needs to modify. Forwarding `function` lets overload resolution use the appropriate call operator. The return type `decltype(auto)` preserves a reference returned by the invocation.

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

[![Forwarding task calls the & overload and returns 1. Forwarding Task{} calls the && overload and returns 2.][forwarding-callable-overloads]][forwarding-callable-overloads]

[forwarding-callable-overloads]: ../../assets/figures/fundamentals/value-categories-and-move-semantics/forwarding-references-and-perfect-forwarding/forwarding-callable-overloads.jpg

The conditional `noexcept` uses `std::is_nothrow_invocable_v` to reflect whether the underlying invocation can throw. `std::invoke` and this type trait are available from C++17.

This is an immediate-call wrapper, not a deferred task or ownership mechanism. If the callable returns a reference to a temporary or a short-lived object, the wrapper does not make that reference safe.

## Limitations of perfect forwarding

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

    The first expression is always an lvalue, the second preserves the lvalue/rvalue distinction, and the third unconditionally produces an xvalue. The overloads here only print messages, so no object is consumed.

### Exercise 2: Fix the initializer-list deduction failure

Consider this exercise excerpt. Uncommenting the call makes the program ill-formed.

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

    `identity` returns a reference to its argument, not a newly constructed string. The original temporary is destroyed at the end of the full-expression containing the call; binding another reference to the returned xvalue does not extend its lifetime.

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
- [`std::invoke`](https://en.cppreference.com/cpp/utility/functional/invoke) — Explore generic callable invocation.
