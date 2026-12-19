---
title: "Reference Collapsing and Template Argument Deduction"
description: "Trace how C++ deduces T, forms a reference parameter, and treats its name as an expression. Check your reasoning with decltype and static_assert."
tags:
  - type deduction
  - templates
  - reference collapsing
---

# Reference Collapsing and Template Argument Deduction

!!! info "Before you begin"

    - **Standard baseline:** C++17 / C++20. Reference collapsing and the special deduction rule for forwarding references date to C++11. The examples use C++17 type traits such as `std::is_same_v`.
    - **Prerequisites:** Lvalue and rvalue references, basic function templates, [Expression Types and Value Categories](expression-types-and-value-categories.md), and [Move Semantics and `std::move`](move-semantics-and-std-move.md).

In the [previous article](move-semantics-and-std-move.md#what-exactly-does-stdmove-do), the simplified implementation of `std::move` used a parameter of type `T&&`. How could it accept an lvalue when an `int&&` parameter cannot bind directly to an `int` lvalue?

The same question comes up in this smaller example. What is the parameter type in each call?

```cpp
#include <utility>

template <typename T>
void inspect([[maybe_unused]] T&& arg) {}

int main() {
    int x = 10;

    inspect(x);             // A
    inspect(std::move(x));  // B
    inspect(42);            // C
}
```

All three calls are well-formed. To see why, keep two questions separate:

- **Template argument deduction** tells us what `T` stands for in each call.
- **Reference collapsing** tells us what happens when substituting that type into `T&&` combines two references.

## What you'll learn

- Apply the four reference collapsing rules to aliases and template parameters.
- Compare how `T`, `T&`, `const T&`, and `T&&` affect deduction.
- Distinguish the deduced template argument, the resulting parameter type, and the value category of the parameter name.
- Predict the type of an `auto&&` variable and check your predictions with `decltype`.
- Tell a deduction failure from a reference binding failure.

## What exactly is reference collapsing?

### Combining reference types

Suppose `L` is an alias for `int&`. Does writing `L&&` turn it into an rvalue reference?

C++ prohibits references to references. Writing `int& &` directly is ill-formed. When you apply `&` or `&&` to an alias that already denotes a reference, C++ combines the two to form a single reference type. This rule is called **reference collapsing**.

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

All four assertions pass. In particular, `L&&` still denotes `int&`.

### The four collapsing rules

Let `U` be a non-reference type and `R` a type alias for either `U&` or `U&&`.

| Reference type `R` | Written form | Resulting type |
| --- | --- | --- |
| `U&` | `R&` | `U&` |
| `U&` | `R&&` | `U&` |
| `U&&` | `R&` | `U&` |
| `U&&` | `R&&` | `U&&` |

**If either reference is an lvalue reference, the result is an lvalue reference.** Only two rvalue references collapse to an rvalue reference.

!!! note "Reference collapsing happens at compile time"

    Collapsing determines a type. It creates no additional reference layer, transfers no resources, and has no effect on an object's lifetime.

    The referred-to type keeps its cv-qualification. If `L` denotes `const int&`, then `L&&` also denotes `const int&`.

### Reference collapsing during template substitution

The same rules apply when you substitute a template argument for a type parameter. The following alias template applies `&&` to a referenceable type.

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

In `AddRvalueRef<int&>`, you supply `int&` explicitly. There is nothing to deduce. Substituting `int&` for `T` combines an lvalue reference with an rvalue reference, so the result is `int&`.

In `AddRvalueRef<int>`, `T` is an object type. Applying `&&` forms `int&&` directly. There is no second reference to collapse.

[![Only two rvalue references collapse to an rvalue reference. The other three combinations yield an lvalue reference.][reference-collapsing-rules]][reference-collapsing-rules]

[reference-collapsing-rules]: ../../assets/figures/fundamentals/value-categories-and-move-semantics/reference-collapsing-and-template-deduction/reference-collapsing-rules.jpg

## How function template argument deduction works

In the opening example, the caller never specifies `T`. For each call, the compiler compares the parameter pattern with the corresponding argument to deduce `T`. The pattern determines which parts of the argument's type participate in deduction.

### Comparing `T`, `T&`, `const T&`, and `T&&`

For the following declarations, assume each call deduces `T` independently:

```cpp
// Declaration excerpt.
template <typename T> void by_value(T arg);
template <typename T> void by_ref(T& arg);
template <typename T> void by_const_ref(const T& arg);
template <typename T> void by_forward_ref(T&& arg);
```

Assume `int x = 10;` and `const int cx = 20;`. Read each cell as **deduced `T` → resulting parameter type**. Here `T&&` is a *forwarding reference*, a parameter form with a special deduction rule for lvalues.

| Parameter form | Argument `x` | Argument `cx` | Argument `42` |
| --- | --- | --- | --- |
| `T` | `int` → `int` | `int` → `int` | `int` → `int` |
| `T&` | `int` → `int&` | `const int` → `const int&` | `int` → `int&` (cannot bind) |
| `const T&` | `int` → `const int&` | `int` → `const int&` | `int` → `const int&` |
| `T&&` (forwarding reference) | `int&` → `int&` | `const int&` → `const int&` | `int` → `int&&` |

Compare the four calls with `cx`.

- **`by_value(cx)`** deduces `T = int`. By-value deduction drops top-level cv-qualification.
- **`by_ref(cx)`** deduces `T = const int`. The pattern supplies `&` and preserves the qualification of the referred-to type.
- **`by_const_ref(cx)`** deduces `T = int`. The pattern already supplies `const`, so both `x` and `cx` produce a `const int&` parameter. Other qualifiers, such as `volatile`, can still be part of `T`.
- **`by_forward_ref(cx)`** deduces `T = const int&`. The lvalue reference is part of `T` itself.

The last three calls all produce a `const int&` parameter, yet each deduces a different `T`. That difference matters wherever the function uses `T` again, including in its return type.

??? info "What happens when the argument is an array?"

    Recall that `"hello"` is an lvalue of type `const char[6]`. The sixth element is the terminating null character. For a by-value parameter, deduction uses the pointer type obtained from the array-to-pointer conversion. For a reference parameter, deduction preserves the array type and its bound.

    ```cpp
    #include <type_traits>

    template <typename T>
    void by_value(T) {
        static_assert(std::is_same_v<T, const char*>);
    }

    template <typename T>
    void by_ref(T&) {
        static_assert(std::is_same_v<T, const char[6]>);
    }

    template <typename T>
    void by_forward_ref(T&&) {
        static_assert(std::is_same_v<T, const char (&)[6]>);
    }

    int main() {
        by_value("hello");
        by_ref("hello");
        by_forward_ref("hello");
    }
    ```

    A similar adjustment applies to functions. By-value deduction uses a function pointer type, while a reference parameter can preserve the function type.

### Deduction and reference binding

Why does the table show a type for `by_ref(42)` even though the call is ill-formed?

Matching `T&` against the argument gives `T = int`. Substitution produces `int&`. That non-const lvalue reference cannot bind to the prvalue `42`, so the function is not viable for this call. By contrast, `by_const_ref(42)` also deduces `T = int`, but the resulting `const int&` can bind to the materialized temporary.

## How `T&&` accepts both lvalues and rvalues

### The special deduction rule for forwarding references

In the function templates below, only the first parameter pattern is a **forwarding reference**.

```cpp
// Declaration excerpt.
template <typename T> void inspect(T&& arg);
template <typename T> void inspect_const(const T&& arg);
```

In `inspect`, the parameter is an rvalue reference to the function template's own cv-unqualified type parameter. In `inspect_const`, the pattern adds `const` to `T`, so the special deduction rule does not apply.

The restriction concerns the **pattern**. The type deduced for `T` can still contain `const`. For example, `inspect(cx)` deduces `T = const int&`, whereas `inspect_const(cx)` cannot bind its rvalue reference to the lvalue `cx`.

### From the argument to the parameter type

For an object expression of type `U`, including any cv-qualification, use these rules when deducing `T` for `inspect(T&&)`.

- An lvalue argument gives `T = U&`.
- An rvalue argument gives `T = U`.

Once you know `T`, substitute it into `T&&`. Apply reference collapsing if `T` is already a reference type.

#### Call A — `inspect(x)`

1. The expression `x` has type `int` and is an lvalue.
2. The special rule for lvalues gives `T = int&`.
3. Substituting `int&` into `T&&` combines two references. They collapse to `int&`.

Compare this with `by_ref(x)`. Both functions have an `int&` parameter for this call. In `by_ref(x)`, the pattern supplies the lvalue reference. In `inspect(x)`, deduction puts it in `T`.

#### Call B — `inspect(std::move(x))`

1. The expression `std::move(x)` has type `int` and is an xvalue.
2. An xvalue is an rvalue, so deduction gives `T = int`.
3. Substitution forms `int&&` directly. No reference collapsing is needed.

#### Call C — `inspect(42)`

The expression `42` is a prvalue of type `int`. Like the xvalue in call B, it gives `T = int` and an `int&&` parameter. For arguments of the same object type, deduction distinguishes lvalues from rvalues but does not distinguish prvalues from xvalues.

| Argument | Expression type | Value category | Deduced `T` | Parameter type |
| --- | --- | --- | --- | --- |
| `x` | `int` | lvalue | `int&` | `int&` |
| `std::move(x)` | `int` | xvalue | `int` | `int&&` |
| `42` | `int` | prvalue | `int` | `int&&` |
| `cx` | `const int` | lvalue | `const int&` | `const int&` |
| `std::move(cx)` | `const int` | xvalue | `const int` | `const int&&` |

In the following diagram, `int& &&` is explanatory notation for the two references before collapsing. You cannot write `int& &&` directly in C++ source. For this call, the compiler deduces `T = int&` and
substitutes it into `T&&`, which collapses to `int&`.

[![For inspect(x), T is int& and the parameter collapses to int&. For inspect(42), T is int and the parameter is int&&.][forwarding-reference-deduction]][forwarding-reference-deduction]

[forwarding-reference-deduction]: ../../assets/figures/fundamentals/value-categories-and-move-semantics/reference-collapsing-and-template-deduction/forwarding-reference-deduction.jpg

These results also explain the return type of `move_cast` in the [previous article](move-semantics-and-std-move.md#what-exactly-does-stdmove-do). For `move_cast(x)`, `T` is `int&`. A return type of `T&&` would collapse to `int&`. Removing the reference first lets `std::remove_reference_t<T>&&` form `int&&` while preserving any `const` or `volatile` qualification on the object type.

### Verifying the deduced types

The following program checks three separate properties. Each call specifies `Expected` explicitly and leaves `T` for the compiler to deduce.

- `T` is the deduced template argument.
- `decltype(arg)` gives the declared type of the parameter.
- `decltype((arg))` uses the expression's type and value category. For an lvalue of type `U`, it yields `U&`.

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

All three assertions pass for every call. In `verify<int>(42)`, for instance, `decltype(arg)` is `int&&`, but `decltype((arg))` is `int&`. The expression `arg` has type `int` and is an lvalue.

### What changes when `T` is specified explicitly?

Return to `inspect(T&&)`. If you supply `T` yourself, the compiler skips deduction for that parameter. Substitution, reference collapsing, and reference binding still apply.

| Call | How `T` is determined | Parameter type | Well-formed? |
| --- | --- | --- | --- |
| `inspect(x)` | Deduced as `int&` | `int&` | Yes |
| `inspect<int>(x)` | Specified as `int` | `int&&` | No |
| `inspect<int&>(x)` | Specified as `int&` | `int&` | Yes |

In the middle row, the compiler cannot change your choice of `T` to accommodate the lvalue `x`. In the last row, you supply the reference type yourself.

## Reference collapsing with `decltype` and `auto`

### Declared types and expression categories

What happens if you use the result of `decltype` to form another reference? The extra parentheses in `decltype((named))` change which rule applies.

```cpp
#include <type_traits>
#include <utility>

int main() {
    int value = 10;
    int&& named = std::move(value);

    static_assert(std::is_same_v<decltype(named), int&&>);
    static_assert(std::is_same_v<decltype((named)), int&>);

    using DeclaredType = decltype(named);
    using ParenthesizedType = decltype((named));

    static_assert(std::is_same_v<DeclaredType&&, int&&>);
    static_assert(std::is_same_v<ParenthesizedType&&, int&>);
}
```

The declaration gives `named` the type `int&&`. As an expression, `named` is an lvalue of type `int`. That is why `decltype((named))` yields `int&`. Applying `&&` to the two aliases preserves the difference.

[![decltype(named) gives int&&, while decltype((named)) gives int&. Adding && to each alias preserves its reference type.][decltype-reference-collapsing]][decltype-reference-collapsing]

[decltype-reference-collapsing]: ../../assets/figures/fundamentals/value-categories-and-move-semantics/reference-collapsing-and-template-deduction/decltype-reference-collapsing.jpg

### How `auto&&` deduces a reference type

For ordinary expression initializers, you can reason about `auto&&` the same way you reason about `T&&` in `inspect`. First deduce the type that takes the place of `auto`, then form the declared type.

```cpp
#include <type_traits>
#include <utility>

int main() {
    int value = 10;
    int&& named = std::move(value);

    auto a = value;
    auto& b = value;
    auto&& c = value;
    auto&& d = 42;
    auto&& e = named;
    auto&& f = std::move(named);

    static_assert(std::is_same_v<decltype(a), int>);
    static_assert(std::is_same_v<decltype(b), int&>);
    static_assert(std::is_same_v<decltype(c), int&>);
    static_assert(std::is_same_v<decltype(d), int&&>);
    static_assert(std::is_same_v<decltype(e), int&>);
    static_assert(std::is_same_v<decltype(f), int&&>);
}
```

| Declaration | Deduced `auto` | Declared type |
| --- | --- | --- |
| `auto a = value;` | `int` | `int` |
| `auto& b = value;` | `int` | `int&` |
| `auto&& c = value;` | `int&` | `int&` |
| `auto&& d = 42;` | `int` | `int&&` |
| `auto&& e = named;` | `int&` | `int&` |
| `auto&& f = std::move(named);` | `int` | `int&&` |

Compare `e` and `f`. Both refer to `value`. The initializer `named` is an lvalue, while `std::move(named)` is an xvalue. That difference determines the declared reference type. Once declared, the names `e` and `f` are both lvalue expressions.

## When deduction or reference binding fails

### Brace-enclosed initializer lists

A *braced-init-list* is not an expression. It has no type or value category of its own. In `inspect({1, 2, 3})`, the compiler has no argument type from which to deduce `T` for `T&&`.

```cpp
#include <initializer_list>
#include <type_traits>
#include <vector>

template <typename T>
void inspect(T&&) {}

template <typename T>
void inspect_list(std::initializer_list<T>) {
    static_assert(std::is_same_v<T, int>);
}

int main() {
    // inspect({1, 2, 3});  // ill-formed: cannot deduce T
    inspect(std::vector<int>{1, 2, 3});
    inspect<std::vector<int>>({1, 2, 3});
    inspect_list({1, 2, 3});

    auto&& list = {1, 2, 3};
    static_assert(std::is_same_v<decltype(list), std::initializer_list<int>&&>);
}
```

The three successful calls solve different problems.

- `inspect(std::vector<int>{1, 2, 3})` supplies a typed expression, so deduction gives `T = std::vector<int>`.
- `inspect<std::vector<int>>({1, 2, 3})` specifies `T` explicitly. The list initializes a temporary vector of the known type.
- `inspect_list({1, 2, 3})` uses a parameter pattern that supports deduction from the individual elements. Each element gives `T = int`.

The declaration `auto&& list = {1, 2, 3};` follows a separate rule for copy-list-initialization with `auto`. Here `list` is an rvalue reference to `std::initializer_list<int>`. This use of `auto&&` is not a forwarding reference.

### Overloaded functions and bit-fields

An overloaded function name can leave the compiler without a unique type for deduction.

??? info "Why does an overloaded function name need a target type here?"

    ```cpp
    template <typename T>
    void inspect(T&&) {}

    void process(int) {}
    void process(double) {}

    int main() {
        // inspect(process);  // Cannot deduce T.
        inspect(static_cast<void (*)(int)>(process));
    }
    ```

    The cast selects the overload that takes an `int`. The resulting function pointer has a single type from which `inspect` can deduce `T`.

A bit-field can cause a different problem even when the compiler can determine the parameter type.

??? info "Why can't the reference bind to a bit-field?"

    ```cpp
    struct Flags {
        unsigned int ready : 1;
    };

    template <typename T>
    void inspect(T&&) {}

    int main() {
        Flags flags{1};

        // inspect(flags.ready);  // Cannot bind unsigned int& to a bit-field.
        auto value = flags.ready;
        inspect(value);
    }
    ```

    The expression `flags.ready` is an lvalue. Deduction and collapsing give `unsigned int&`, which cannot bind to the bit-field. Copying the value into an ordinary variable works when the function only needs the value. Changes to the copy do not update the original bit-field.

## Common pitfalls

- **Confusing deduction with reference collapsing:** Determine `T` first. Apply the collapsing rules only when forming a reference to an existing reference type.
- **Assuming every parameter ending in `&&` is a forwarding reference:** Check the parameter pattern. Neither `int&&` nor `const T&&` uses the special lvalue deduction rule.
- **Inferring `T` from the final parameter type alone:** Both `T&` and `T&&` can produce `int&` for the same argument while deducing different types for `T`.
- **Confusing the parameter with the argument:** Even when the caller passes an rvalue, the name `arg` in `inspect` is an lvalue expression.
- **Overlooking explicit template arguments:** Check which template arguments the caller has supplied before applying deduction rules.
- **Assuming `auto&&` and `T&&` treat braces alike:** The special rule for `auto&& list = {1, 2, 3};` does not apply to `inspect({1, 2, 3})`.

## Self-check

### Exercise 1: Apply the collapsing rules

Given `using L = const int&;` and `using R = int&&;`, determine the types of `L&&`, `R&`, and `R&&`.

??? note "Solution"

    `L&&` is `const int&`, `R&` is `int&`, and `R&&` is `int&&`. The cv-qualification of the referred-to type is preserved.

### Exercise 2: Compare parameter forms

For the four parameter patterns in the deduction table, determine `T` when the argument is a `const int` lvalue. Which pattern retains a reference type in `T` itself?

??? note "Solution"

    For `T`, `T&`, `const T&`, and `T&&`, respectively, the compiler deduces `int`, `const int`, `int`, and `const int&`. Only the forwarding reference retains a reference in `T` itself.

### Exercise 3: Determine the deduced types

For each call, determine `T`, `decltype(arg)`, and `decltype((arg))`. Which two calls pass arguments of different value categories but deduce the same `T`?

```cpp
#include <utility>

template <typename T>
void inspect([[maybe_unused]] T&& arg) {}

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

    The name `alias` is an lvalue expression, just like `x`. The last two calls pass an xvalue and a prvalue, respectively. Both deduce `T = int`. In every call, the name `arg` is an lvalue expression.

## Quick reference

For `inspect(T&& arg)`, let `U` denote an unqualified, non-reference object type. Assume the call deduces `T` and the resulting reference can bind to the argument.

| Argument | Deduced `T` | Parameter type | Category of `arg` |
| --- | --- | --- | --- |
| `U` lvalue | `U&` | `U&` | lvalue |
| `const U` lvalue | `const U&` | `const U&` | lvalue |
| `U` rvalue | `U` | `U&&` | lvalue |
| `const U` rvalue | `const U` | `const U&&` | lvalue |

To analyze a call, identify the argument's type and value category. Determine `T`, substitute it into the parameter pattern, and collapse any combined references. Then check whether the resulting reference can bind to the argument.

Return to the opening example. Call A gives an `int&` parameter. Calls B and C both give an `int&&` parameter. Yet if the body of `inspect` calls `consume(arg)`, then `consume` receives an lvalue argument in all three cases.

How can `inspect` pass an lvalue for A and an rvalue for B and C? [Forwarding References and Perfect Forwarding](forwarding-references-and-perfect-forwarding.md) shows how `std::forward` uses the deduced `T` to make that choice.

## Further reading

- [References (`[dcl.ref]`)](https://timsong-cpp.github.io/cppwp/n4861/dcl.ref) — Review how references combine during type formation.
- [Deducing template arguments from a function call (`[temp.deduct.call]`)](https://timsong-cpp.github.io/cppwp/n4861/temp.deduct.call) — Check the adjustments for by-value parameters and the special rule for forwarding references.
- [Placeholder type specifiers (`[dcl.spec.auto]`)](https://timsong-cpp.github.io/cppwp/n4861/dcl.spec.auto) — Review the rules for declarations that use `auto`.
- [`decltype` (`[dcl.type.decltype]`)](https://timsong-cpp.github.io/cppwp/n4861/dcl.type.decltype) — Compare the declared-type and expression-category rules.
- [References](https://en.cppreference.com/cpp/language/reference) — Review examples of reference collapsing and forwarding references.
- [Template argument deduction](https://en.cppreference.com/cpp/language/template_argument_deduction) — Explore deduction adjustments and non-deduced contexts.
- [`auto`](https://en.cppreference.com/cpp/language/auto) — Compare expression initializers and braced-init-lists.
- [`decltype`](https://en.cppreference.com/cpp/language/decltype) — Check how parentheses affect the resulting type.
