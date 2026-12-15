---
title: "Reference Collapsing and Perfect Forwarding"
description: "Understand reference collapsing, forwarding references, std::forward, and how to preserve argument categories in generic C++ code."
tags:
  - references
  - reference collapsing
  - forwarding references
  - perfect forwarding
  - move semantics
  - templates
---

# Reference Collapsing and Perfect Forwarding

!!! info "Before you begin"

    - **Standard baseline:** C++17 / C++20
    - **Prerequisites:** Lvalue and rvalue references, expression value categories, `std::move`, and basic function template deduction.

Why does a function parameter declared as `T&&` accept an rvalue, yet pass it to another function as an lvalue?

Suppose you want a generic wrapper to call the same overload that the caller would select directly. Predict the output of the following program:

```cpp
#include <iostream>
#include <string>

void consume(const std::string&) {
    std::cout << "lvalue-compatible overload\n";
}

void consume(std::string&&) {
    std::cout << "rvalue overload\n";
}

template <typename T>
void relay(T&& arg) {
    consume(arg);
}

int main() {
    std::string text = "hello";

    relay(text);
    relay(std::string{"temporary"});
}
```

Output:

```text
lvalue-compatible overload
lvalue-compatible overload
```

Why does the second call select the lvalue-compatible overload? After all, the argument at the call site is an rvalue, and the parameter is spelled `T&&`.

Look at the expression passed to `consume`, rather than just the declaration of `arg`. In both calls, that expression is the name `arg`, which is an lvalue. The second call therefore selects the same overload as the first, even though the caller supplied a temporary string.

The information about the original argument is still available in the deduced type `T`. Reference collapsing determines the parameter type, and `std::forward<T>` uses that deduced type to recover the caller's lvalue/rvalue distinction.

??? info "Mental model: declared types vs. expression categories"

    A reference declaration tells you what the reference can bind to. The value category of an expression tells you how that expression participates in operations such as overload resolution. These are separate properties.

    In the opening example, the second call gives `arg` the declared type `std::string&&`. Using the name `arg` nevertheless produces an lvalue expression referring to the same string.

    To understand a forwarding wrapper, trace three steps: deduce `T` from the caller's argument, form the parameter type through reference collapsing, and classify the expression passed to the next function.

## What you'll learn

- Apply the four reference collapsing rules to aliases, template instantiations, and deduced types.
- Recognize a forwarding reference and distinguish it from an ordinary rvalue reference.
- Explain how template argument deduction records the caller's argument category and how `std::forward<T>` uses that information.
- Implement generic factories, emplacement-style interfaces, and callable wrappers without unnecessary copies.
- Avoid deduction failures with brace-enclosed initializer lists, accidental moves from lvalues, and lifetime errors.

## What exactly is reference collapsing?

### Combining reference types

Consider a type alias `L` that already denotes `int&`. What type does `L&&` represent?

C++ does not allow references to references: writing `int& &` directly is ill-formed. But when a type alias or a template substitution introduces another reference qualifier, the language combines the two into a single reference type. This compile-time rule is called **reference collapsing**.

```cpp
#include <type_traits>

int main() {
    using L = int&;
    using R = int&&;

    using LL = L&;
    using LR = L&&;
    using RL = R&;
    using RR = R&&;

    static_assert(std::is_same_v<LL, int&>);
    static_assert(std::is_same_v<LR, int&>);
    static_assert(std::is_same_v<RL, int&>);
    static_assert(std::is_same_v<RR, int&&>);
}
```

All four assertions pass. Notice that `L&&` is still `int&`: adding an rvalue reference qualifier to an existing lvalue reference does not turn it into an rvalue reference.

### The four collapsing rules

Let `U` denote a non-reference type. If an alias or a template parameter already denotes a reference to `U`, applying another reference qualifier gives the following results:

| Existing reference type | Added qualifier | Resulting type |
| --- | --- | --- |
| `U&` | `&` | `U&` |
| `U&` | `&&` | `U&` |
| `U&&` | `&` | `U&` |
| `U&&` | `&&` | `U&&` |

Read each row by starting with the existing type and applying the added qualifier. **If either reference qualifier is `&`, the result is `&`. Only two `&&` qualifiers produce `&&`.**

![C++ Reference Collapsing Rules](../../assets/figures/fundamentals/value-and-move-semantics/reference-collapsing-and-forwarding/reference-collapsing-rules.jpg)

!!! note "A compile-time rule, not a runtime operation"

    Reference collapsing determines a type at compile time. It creates no additional reference layer, transfers no resources, and does not extend an object's lifetime.

    The qualification of the referred-to type is preserved. For example, if `L` denotes `const int&`, then `L&&` denotes `const int&`, not `int&`.

### Collapsing during template instantiation

A template argument can itself be a reference type. The following alias template makes the resulting type easy to inspect:

```cpp
#include <type_traits>

template <typename T>
using AddRvalueRef = T&&;

int main() {
    static_assert(std::is_same_v<AddRvalueRef<int>, int&&>);
    static_assert(std::is_same_v<AddRvalueRef<int&>, int&>);
    static_assert(std::is_same_v<AddRvalueRef<int&&>, int&&>);
    static_assert(std::is_same_v<AddRvalueRef<const int&>, const int&>);
}
```

In `AddRvalueRef<int&>`, substituting `int&` for `T` and applying `&&` yields `int&`, not `int&&`. The same type formation occurs when a function template's parameter is declared as `T&&`.

### Collapsing with `decltype` and `auto`

Recall the distinction between a reference declaration and an expression. `decltype(named)` reports the declared type of the ordinary variable `named`, while `decltype((named))` follows the expression-category rules. Try both forms before applying another reference qualifier:

```cpp
#include <type_traits>
#include <utility>

int main() {
    int value = 10;
    int&& named = std::move(value);

    static_assert(std::is_same_v<decltype(named), int&&>);
    static_assert(std::is_same_v<decltype((named)), int&>);

    using Declared = decltype(named);
    using Expression = decltype((named));

    static_assert(std::is_same_v<Declared&&, int&&>);
    static_assert(std::is_same_v<Expression&&, int&>);

    auto&& first = value;
    auto&& second = 42;
    auto&& third = named;

    static_assert(std::is_same_v<decltype(first), int&>);
    static_assert(std::is_same_v<decltype(second), int&&>);
    static_assert(std::is_same_v<decltype(third), int&>);
}
```

The first two assertions explain the next two. `decltype(named)` gives `int&&`, so applying `&&` again produces `int&&`. But `decltype((named))` gives `int&` because the expression `named` is an lvalue. Applying `&&` to that type still produces `int&`.

The final three assertions show a related distinction: `auto&& first` binds to the lvalue `value`, `auto&& second` binds to the temporary integer, and `auto&& third` binds to the lvalue expression `named`.

`auto&&` follows the forwarding-style deduction rule for ordinary expression initializers. It is not equivalent to plain `auto`, which generally drops reference information. The next section explains why these deductions work.

## When is `T&&` a forwarding reference?

### Deduction before collapsing

A **forwarding reference** (historically also called a *universal reference*) is a reference that can bind to either an lvalue or an rvalue through a special deduction rule.

For the common function template form, the parameter must be an rvalue reference to a cv-unqualified type template parameter of that function template:

```cpp
// Declaration excerpt.
template <typename T>
void inspect(T&& arg);
```

When `T` is deduced from the argument, the caller's value category affects the deduced type:

- For an lvalue of type `U`, deduction produces `T = U&`.
- For an rvalue of type `U`, deduction produces `T = U` (with relevant cv-qualification preserved).

After deduction, substitution forms `T&&`, and reference collapsing determines the final parameter type.

| Argument expression | Deduced `T` | Parameter type after collapsing |
| --- | --- | --- |
| Mutable `int` lvalue | `int&` | `int&` |
| `const int` lvalue | `const int&` | `const int&` |
| `volatile int` lvalue | `volatile int&` | `volatile int&` |
| `42` | `int` | `int&&` |
| `std::move(x)` for mutable `int x` | `int` | `int&&` |
| `std::move(cx)` for `const int cx` | `const int` | `const int&&` |

Compare the first and fourth rows. Passing an `int` lvalue gives `T = int&`, which makes `T&&` collapse to `int&`. Passing `42` gives `T = int`, so the parameter is `int&&`. Deduction does not add an rvalue reference to `T` in this second case.

??? info "Mental model: deduction vs. reference collapsing"

    Deduction and collapsing answer different questions. Deduction chooses the type represented by `T`; collapsing determines the type formed by `T&&` after substitution.

    Reference collapsing alone cannot tell whether the caller supplied an lvalue. That information comes from the special deduction rule for forwarding references. Conversely, deduction alone does not determine the final parameter type until the reference qualifiers have been combined.

    For example, with `inspect(x)` where `x` is an `int` lvalue, deduction gives `T = int&`, and collapsing gives `T&& = int&`. The deduced `T` also retains the information needed to forward `x` later.

    ![Forwarding Reference Deduction and Collapsing Flow](../../assets/figures/fundamentals/value-and-move-semantics/reference-collapsing-and-forwarding/forwarding-reference-deduction.jpg)

### Verifying the deduced types

The following example uses compile-time checks instead of implementation-dependent type-name strings:

```cpp
#include <type_traits>
#include <utility>

template <typename Expected, typename T>
void verify(T&& arg) {
    static_assert(std::is_same_v<T, Expected>);
    static_assert(std::is_same_v<decltype(arg), Expected&&>);
    static_assert(std::is_lvalue_reference_v<decltype((arg))>);
}

int main() {
    int value = 10;
    const int fixed = 20;

    verify<int&>(value);
    verify<const int&>(fixed);
    verify<int>(42);
    verify<int>(std::move(value));
    verify<const int>(std::move(fixed));
}
```

All assertions pass. The final assertion inside `verify` is the key: regardless of the deduced parameter type, the expression `arg` is an lvalue in the function body.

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
| `auto&& arg = expression;` | Yes, for ordinary expression deduction | Forwarding-style deduction (subject to the CTAD exception) |
| `auto&& arg = {1, 2, 3};` | No | Special initializer-list deduction rule |

Consider a class that has both an ordinary member function and a member function template:

```cpp
#include <iostream>
#include <utility>

template <typename T>
struct Box {
    void set(T&& value) {
        std::cout << "set: " << value << '\n';
    }

    template <typename U>
    void accept(U&& value) {
        std::cout << "accept: " << value << '\n';
    }
};

int main() {
    Box<int> box;
    int value = 10;

    // box.set(value);  // ill-formed: int&& cannot bind to an lvalue
    box.set(std::move(value));
    box.accept(value);
    box.accept(20);
}
```

Output:

```text
set: 10
accept: 10
accept: 20
```

For `Box<int>`, the class has already fixed `T` as `int`. The parameter of `set` is therefore `int&&`, and the commented call cannot bind to it. In `accept`, the independent type parameter `U` is deduced anew: it is `int&` for `value` and `int` for `20`.

??? note "Class template argument deduction (CTAD)"

    During CTAD, an rvalue reference to a class template's type parameter is not a forwarding reference merely because it appears as `T&&` in a constructor's implicit deduction guide. An independent type parameter in a suitable deduction guide can still support forwarding-reference deduction.

!!! note "Explicit template arguments bypass the special deduction step"

    In a call such as `f<int>(value)`, `T` has already been specified. The parameter is `int&&`, so an `int` lvalue cannot bind to it. `f<int&>(value)` can bind because the parameter type collapses to `int&`. This is ordinary substitution and collapsing, not deduction from `value`.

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

## How `std::forward` works

### A named parameter loses the rvalue expression category

Return to the opening example. Passing `arg` directly gives `consume` an lvalue in both calls. Would replacing it with `std::move(arg)` fix the wrapper?

That would fix the rvalue case, but it would also pass the original lvalue as an xvalue. A receiving function could then move from an object that the caller had not offered for consumption.

The wrapper needs a cast that depends on the original deduction. `std::forward<T>(arg)` provides that cast.

### A conditional cast based on the deduced type

For a named forwarding parameter, the essential operation is `static_cast<T&&>(arg)`. The resulting reference type depends on `T`, just as the parameter type does.

The following simplified version of the first `std::forward` overload makes that relationship visible:

```cpp
// Implementation excerpt (not a standalone program).
#include <type_traits>

template <typename T>
constexpr T&& forward_like_std(std::remove_reference_t<T>& arg) noexcept {
    return static_cast<T&&>(arg);
}
```

The parameter type `std::remove_reference_t<T>&` lets the helper accept the named lvalue expression `arg`. The template argument `T` is supplied explicitly, rather than deduced again from that expression. The return statement then uses the original type information to choose the cast.

For example, if `T = int&`, the cast is `static_cast<int&>(arg)`. If `T = int`, it is `static_cast<int&&>(arg)`.

![Perfect Forwarding Mechanism with std::forward](../../assets/figures/fundamentals/value-and-move-semantics/reference-collapsing-and-forwarding/perfect-forwarding-mechanism.jpg)

| Deduced `T` | Cast after collapsing | Result for object arguments |
| --- | --- | --- |
| `U&` | `static_cast<U&>(arg)` | `lvalue` |
| `const U&` | `static_cast<const U&>(arg)` | `const lvalue` |
| `U` | `static_cast<U&&>(arg)` | `xvalue` |
| `const U` | `static_cast<const U&&>(arg)` | `const xvalue` |

??? note "What the simplified implementation leaves out"

    The standard utility also provides an overload taking `std::remove_reference_t<T>&&`. That overload accepts rvalue expressions and cannot be used to forward an rvalue as an lvalue. Use `std::forward` from `<utility>` rather than the teaching implementation above.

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

### Brace-enclosed initializer lists do not provide a deducible expression type

A brace-enclosed initializer list such as `{1, 2, 3}` is not an expression with a type and value category of its own. A general `T&&` parameter cannot deduce `T` from it without additional type information.

```cpp
#include <initializer_list>
#include <iostream>
#include <utility>
#include <vector>

void process(const std::vector<int>& values) {
    std::cout << values.size() << '\n';
}

template <typename T>
void relay(T&& arg) {
    process(std::forward<T>(arg));
}

int main() {
    // relay({1, 2, 3});  // ill-formed: cannot deduce T
    relay(std::vector<int>{1, 2, 3});
    relay<std::vector<int>>({1, 2, 3});

    auto&& list = {1, 2, 3};  // special deduction rule for auto
    relay(std::vector<int>(list));
}
```

Output:

```text
3
3
3
```

The first valid call supplies a typed prvalue. The second specifies the template argument explicitly, allowing the parameter's known type to guide list initialization. `auto&& list = {1, 2, 3}` uses a separate language rule that deduces `std::initializer_list<int>&&` as the declared type of `list`; it is not a forwarding reference.

When an interface is intended to accept brace-enclosed lists directly, give it a parameter type that supports deduction from them, such as `std::initializer_list<T>`:

```cpp
#include <initializer_list>
#include <iostream>

template <typename T>
void inspect_list(std::initializer_list<T> values) {
    std::cout << values.size() << '\n';
}

int main() {
    inspect_list({1, 2, 3});
}
```

Output:

```text
3
```

The same issue appears in `std::make_unique<std::vector<int>>({1, 2, 3})` and in generic emplacement calls with raw braces. Supply a typed initializer list or another suitable typed argument when the target constructor requires one.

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

### Other deduction boundaries

Some arguments cannot be forwarded through a single unconstrained `T&&` parameter without extra information:

- An overloaded function name may not identify a unique type for deduction; an explicit function pointer type or a lambda can resolve the overload.
- A bit-field cannot bind to the mutable reference that forwarding deduction would normally produce for an lvalue bit-field; copy its value into an ordinary variable if value semantics are appropriate.
- The literal `0` can act as a null pointer constant at the original call site but forwarding it as an `int` expression loses that property. Use `nullptr` for a null pointer argument.

Perfect forwarding is a useful generic interface, not a guarantee that every direct call can be reproduced through a wrapper.

## Common pitfalls and engineering habits

- **Treating all `T&&` declarations as forwarding references:** check deduction, cv-qualification, and whether the parameter belongs to the function template itself.
- **Assuming the parameter name is an rvalue:** `arg` is an lvalue expression even if its declared type is `U&&`.
- **Using `std::move` instead of `std::forward<T>` in a generic wrapper:** this may consume an object passed by the caller as an lvalue.
- **Using `decltype((arg))` in a generic lambda:** the extra parentheses encode the lvalue expression category instead of the declared parameter type.
- **Forwarding untyped brace-enclosed lists:** supply a type or an appropriate initializer-list overload.
- **Repeatedly forwarding an argument into consuming operations:** the first operation may leave it moved from.
- **Returning or storing forwarded references without a lifetime contract:** perfect forwarding neither owns an object nor extends its lifetime.

For a generic wrapper, keep the original deduced type next to its corresponding argument. Inspect the named argument before forwarding it into a potentially consuming operation, and use an owning value when the argument must survive beyond the call.

## Self-check

### Exercise 1: Determine the deduced types

For the following program, determine `T`, `decltype(arg)`, and `decltype((arg))` for each call:

```cpp
#include <utility>

template <typename T>
void inspect(T&& arg) {}

int main() {
    int x = 1;
    const int cx = 2;
    int&& alias = std::move(x);

    inspect(x);
    inspect(cx);
    inspect(alias);
    inspect(std::move(alias));
    inspect(10);
}
```

??? note "Solution"

    | Call | `T` | `decltype(arg)` | `decltype((arg))` |
    | --- | --- | --- | --- |
    | `inspect(x)` | `int&` | `int&` | `int&` |
    | `inspect(cx)` | `const int&` | `const int&` | `const int&` |
    | `inspect(alias)` | `int&` | `int&` | `int&` |
    | `inspect(std::move(alias))` | `int` | `int&&` | `int&` |
    | `inspect(10)` | `int` | `int&&` | `int&` |

    The name `alias` is an lvalue expression. In every instantiation, the named parameter `arg` is also an lvalue expression.

### Exercise 2: Predict the selected overloads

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

### Exercise 3: Fix the initializer-list deduction failure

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

### Exercise 4: Find the lifetime bug

The following program illustrates a lifetime bug. The commented statement would have undefined behavior if executed.

```cpp
#include <iostream>
#include <string>
#include <utility>

template <typename T>
decltype(auto) relay(T&& value) {
    return std::forward<T>(value);
}

int main() {
    const auto& result = relay(std::string{"hello"});
    // std::cout << result.size() << '\n';  // Undefined behavior if evaluated
}
```

Why does the `const` reference fail to keep the string alive, and how can the caller fix the code?

??? note "Solution"

    `relay` returns a reference to its argument, not a newly constructed string. The original temporary is destroyed at the end of the full-expression containing the call. Binding another reference to the returned xvalue does not extend its lifetime.

    Use `auto result = relay(std::string{"hello"});` to create an owned string while the temporary is still alive. Alternatively, bind a reference directly to the original temporary where the lifetime-extension rules apply.

## Quick reference

### Deduction and forwarding at a glance

| Caller passes | Deduced `T` | `T&&` after collapsing | `arg` | `std::forward<T>(arg)` |
| --- | --- | --- | --- | --- |
| `U` lvalue | `U&` | `U&` | `lvalue` | `lvalue` |
| `const U` lvalue | `const U&` | `const U&` | `lvalue` | `const lvalue` |
| `U` rvalue | `U` | `U&&` | `lvalue` | `xvalue` |
| `const U` rvalue | `const U` | `const U&&` | `lvalue` | `const xvalue` |

### Rules worth memorizing

- Reference collapsing produces `&` whenever either reference qualifier is `&`; only `&&` combined with `&&` produces `&&`.
- For a deduced forwarding reference, lvalues cause `T` to be a reference type; rvalues normally cause `T` to be a non-reference type.
- A named parameter is an lvalue expression, regardless of whether its declared type is `T&` or `T&&`.
- `std::forward<T>(arg)` uses the original deduced type to recover the lvalue/rvalue distinction; `std::move(arg)` does not make that distinction.
- For a generic lambda, the common idiom is `std::forward<decltype(arg)>(arg)`.
- Use `std::forward<Args>(args)...` to forward each argument in a parameter pack independently.
- Forwarding preserves cv-qualification but does not guarantee a move, a copy-free construction path, or a longer lifetime.

Keep three questions in mind during code review:

- What type did deduction choose for `T`?
- What reference type results after forming `T&&`?
- What expression reaches the receiving operation, and will the referred-to object still be alive when it is used?

## Further reading

Reference collapsing, forwarding references, and `std::forward` date to C++11. Generic lambdas were introduced in C++14, `std::invoke` in C++17, and abbreviated function templates in C++20.

- [Reference declaration and forwarding references](https://en.cppreference.com/cpp/language/reference) — Check the collapsing rules and the cases where `auto&&` is a forwarding reference.
- [`std::forward`](https://en.cppreference.com/cpp/utility/forward) — Compare the two overloads when forwarding an argument or the result of a member call.
- [RVO, NRVO, and Copy Elision](rvo-nrvo-and-copy-elision.md) — Explore why forwarding a prvalue through a wrapper can introduce a move.
