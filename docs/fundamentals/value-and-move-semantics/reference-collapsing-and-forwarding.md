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

    - **Standard baseline:** C++17 / C++20. Reference collapsing, forwarding references, and `std::forward` were introduced in C++11. Generic lambdas require C++14, and `std::invoke` requires C++17.
    - **Prerequisites:** Lvalue and rvalue references, expression value categories, `std::move`, and basic function template deduction.

Suppose you are writing a generic wrapper around an existing function. The wrapper should accept both lvalues and rvalues and pass them to the original function without changing which overload is selected.

The following implementation looks reasonable, but it loses information about its arguments:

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

Two rules are involved. First, template deduction and **reference collapsing** determine the actual parameter type. Second, the expression `arg` inside `relay` is a named variable and therefore an lvalue. **Perfect forwarding** connects these rules so that a wrapper can recover the caller's lvalue/rvalue distinction when passing the argument onward.

## What you'll learn

- Apply the four reference collapsing rules to aliases, template instantiations, and deduced types.
- Recognize a forwarding reference and distinguish it from an ordinary rvalue reference.
- Explain how template argument deduction records the caller's argument category and how `std::forward<T>` uses that information.
- Implement generic factories, emplacement-style interfaces, and callable wrappers without unnecessary copies.
- Avoid deduction failures with brace-enclosed initializer lists, accidental moves from lvalues, and lifetime errors.

## Reference collapsing

### Why references can appear to refer to references

C++ does not allow an ordinary reference declaration to create a reference to another reference. For example, directly writing `int& &` as a type is ill-formed.

However, a template or type alias can already represent a reference type before another reference qualifier is applied. Rather than reject such type computations, C++ normalizes the result to a single reference type. This process is called **reference collapsing**.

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

The program compiles without producing output. Each assertion verifies the type formed after collapsing.

### The four collapsing rules

Let `U` denote a non-reference type. If an alias or a template parameter already denotes a reference to `U`, applying another reference qualifier gives the following results:

| Existing reference type | Added qualifier | Resulting type |
| --- | --- | --- |
| `U&` | `&` | `U&` |
| `U&` | `&&` | `U&` |
| `U&&` | `&` | `U&` |
| `U&&` | `&&` | `U&&` |

A compact way to remember the table is **an lvalue reference wins; two rvalue references produce an rvalue reference**.

```text
&  + &  -> &
&  + && -> &
&& + &  -> &
&& + && -> &&
```

Here, `+` is informal notation for combining reference qualifiers during type formation, not a C++ operator.

!!! note "A compile-time rule, not a runtime operation"

    Reference collapsing does not create a chain of aliases in memory, change the lifetime of an object, or move resources. It determines the resulting reference type during compilation. The cv-qualification of the referred-to type is preserved; for example, applying `&&` to an alias for `const int&` produces `const int&`.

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

`decltype` can produce reference types. For an unparenthesized variable name, it normally reports the declared type; for a general expression, it encodes the expression's value category in the result type.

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

The parentheses in `decltype((named))` make it use the expression-category rule. Although `named` is declared as an rvalue reference, the expression `named` is an lvalue.

`auto&&` follows the forwarding-style deduction rule for ordinary expression initializers. It is not equivalent to plain `auto`, which generally drops reference information. The next section explains why these deductions work.

## Forwarding references

### The special deduction rule

A **forwarding reference** (historically also called a *universal reference*) is a reference that can bind to either an lvalue or an rvalue through a special deduction rule.

For the common function template form, the parameter must be an rvalue reference to a cv-unqualified type template parameter of that function template:

```cpp
template <typename T>
void inspect(T&& arg);
```

This is a declaration excerpt, not a standalone program. When `T` is deduced from the argument:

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

The deduced type `T` retains the information needed to distinguish lvalues from rvalues. In particular, deduction does **not** usually produce `T = U&&` for an rvalue argument.

```text
Call with an lvalue                 Call with an rvalue
        |                                   |
        v                                   v
    T = U&                               T = U
        |                                   |
        v                                   v
    T&& = U& &&                          T&& = U&&
        |                                   |
        v                                   v
    Parameter: U&                        Parameter: U&&
```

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

The spelling alone is not enough. Check which template parameter is involved, whether the type has additional cv-qualification, and whether the relevant call actually deduces the type.

| Declaration or context | Forwarding behavior? | Reason |
| --- | --- | --- |
| `template <typename T> void f(T&&);` | Yes, when `T` is deduced | Unqualified function template parameter |
| `template <typename T> void f(const T&&);` | No | Referred-to type has explicit `const` |
| `template <typename T> void f(volatile T&&);` | No | Referred-to type has explicit `volatile` |
| `void f(int&&);` | No | Fixed type, not deduced |
| `template <typename T> void f(std::vector<T>&&);` | No | Refers to a specialization, not directly to `T` |
| `T&&` in a member of an already instantiated `Box<T>` | No | The class template argument is already fixed |
| `template <typename U> void put(U&&);` in a class | Yes, when `U` is deduced | Independent member function template parameter |
| `auto&& arg = expression;` | Usually yes | Forwarding-style deduction from an expression |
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

For `Box<int>`, `set` has a fixed `int&&` parameter. By contrast, `accept` deduces `U` separately for every call. Class template argument deduction (CTAD) has its own rules: a class template parameter in a constructor's implicit deduction guide does not become a forwarding reference merely because it is written as `T&&`.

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

A reference type and the value category of an expression are different properties. A forwarding parameter may have type `U&&`, but every ordinary use of its name in the function body is an lvalue expression.

Passing `arg` directly therefore always presents an lvalue to the next function. Using `std::move(arg)` instead would unconditionally present an object argument as an xvalue, including when the caller passed an lvalue that should remain available.

`std::forward<T>(arg)` solves this problem by using the type information captured during deduction.

### A conditional cast based on the deduced type

For a named forwarding parameter, the essential operation is:

```cpp
static_cast<T&&>(arg)
```

This is an expression excerpt. A simplified implementation of the standard utility's first overload is shown below (declaration excerpt with its implementation, not a standalone program):

```cpp
#include <type_traits>

template <typename T>
constexpr T&& forward_like_std(std::remove_reference_t<T>& arg) noexcept {
    return static_cast<T&&>(arg);
}
```

`std::remove_reference_t<T>&` accepts the named lvalue expression without losing the explicitly supplied `T`. The standard utility also has an rvalue-parameter overload for forwarding other expressions; it must not be used to forward an rvalue as an lvalue. Use the real `std::forward` from `<utility>` in production code.

| Deduced `T` | Cast after collapsing | Result for object arguments |
| --- | --- | --- |
| `U&` | `static_cast<U&>(arg)` | `lvalue` |
| `const U&` | `static_cast<const U&>(arg)` | `const lvalue` |
| `U` | `static_cast<U&&>(arg)` | `xvalue` |
| `const U` | `static_cast<const U&&>(arg)` | `const xvalue` |

A forwarded rvalue is an xvalue for ordinary object arguments, even when the original argument was a prvalue. Perfect forwarding preserves the lvalue/rvalue distinction and cv-qualification; it does not reconstruct a prvalue or guarantee the same object construction path.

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

Neither utility transfers resources on its own. A subsequent constructor, assignment operator, or function may perform the transfer. Both utilities are compile-time-directed casts, not runtime tests of whether an object is about to expire.

!!! tip "Forward with the original deduced type"

    Write `std::forward<T>(arg)` when the parameter is `T&&`. Avoid `std::forward<std::remove_reference_t<T>>(arg)`, which discards the very reference information needed to distinguish an lvalue from an rvalue.

## Perfect forwarding in everyday C++

### Generic factory functions

A factory often knows which type to create but cannot predict the number or categories of its constructor arguments. A variadic template can deduce them independently and forward them into the constructor.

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

`Args&&...` declares a pack of forwarding-reference parameters, and `std::forward<Args>(args)...` expands into one forwarding expression per argument. The lvalue `name` is copied into the by-value constructor parameter, while the temporary can be moved. The constructor then moves from its own `label` parameter into the member.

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

A generic callback wrapper may need to preserve the value category of the callable itself, the categories of its arguments, and the result's reference type.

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

`std::invoke` handles ordinary callables and pointers to members. Forwarding `function` preserves whether an lvalue-qualified or rvalue-qualified call operator is selected. `decltype(auto)` preserves the `int&` returned by `Counter::get`; plain `auto` would return a value instead. The conditional `noexcept` reflects whether the underlying invocation can throw.

This is an immediate-call wrapper, not a deferred task or ownership mechanism. If the callable returns a reference to a temporary or a short-lived object, the wrapper does not make that reference safe.

## Where perfect forwarding breaks down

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

The temporary string is destroyed at the semicolon ending the initialization of `dangling`. Returning a reference through a function does not extend that temporary's lifetime. The shown program does not access the dangling reference, but uncommenting the final line would introduce undefined behavior.

If a wrapper needs to retain an argument after the current call, decide explicitly whether to copy or move it into owned storage. Forwarding alone does not provide ownership.

### Other deduction boundaries

Some arguments cannot be forwarded through a single unconstrained `T&&` parameter without extra information:

- An overloaded function name may not identify a unique type for deduction; an explicit function pointer type or a lambda can resolve the overload.
- A bit-field cannot bind to the mutable reference that forwarding deduction would normally produce for an lvalue bit-field; copy its value into an ordinary variable if value semantics are appropriate.
- The literal `0` can act as a null pointer constant at the original call site but forwarding it as an `int` expression loses that property. Use `nullptr` for a null pointer argument.

Perfect forwarding is a useful generic interface, not a guarantee that every direct call can be reproduced through a wrapper.

## Common pitfalls

- **Treating all `T&&` declarations as forwarding references:** check deduction, cv-qualification, and whether the parameter belongs to the function template itself.
- **Assuming the parameter name is an rvalue:** `arg` is an lvalue expression even if its declared type is `U&&`.
- **Using `std::move` instead of `std::forward<T>` in a generic wrapper:** this may consume an object passed by the caller as an lvalue.
- **Using `decltype((arg))` in a generic lambda:** the extra parentheses encode the lvalue expression category instead of the declared parameter type.
- **Forwarding untyped brace-enclosed lists:** supply a type or an appropriate initializer-list overload.
- **Repeatedly forwarding an argument into consuming operations:** the first operation may leave it moved from.
- **Returning or storing forwarded references without a lifetime contract:** perfect forwarding neither owns an object nor extends its lifetime.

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

The following program compiles. Its final statement has undefined behavior if executed.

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
    std::cout << result.size() << '\n';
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

The mental model is to separate three steps: deduce the template argument, collapse the reference type, and classify the forwarding expression. Once these steps are distinct, `T&&` stops looking like a special case that changes meaning unpredictably.

## Further reading

- [Reference declaration and forwarding references](https://en.cppreference.com/cpp/language/reference) — Check the collapsing rules and the cases where `auto&&` is a forwarding reference.
- [`std::forward`](https://en.cppreference.com/cpp/utility/forward) — Compare the two overloads when forwarding an argument or the result of a member call.
- [RVO, NRVO, and Copy Elision](rvo-nrvo-and-copy-elision.md) — Explore why forwarding a prvalue through a wrapper can introduce a move.
