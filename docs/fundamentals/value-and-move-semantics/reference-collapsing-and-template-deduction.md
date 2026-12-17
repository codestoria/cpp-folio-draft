---
title: "Reference Collapsing and Template Argument Deduction"
description: "Understand how reference types are formed, how function template arguments are deduced, and how to reason about T&&, auto&&, and decltype."
tags:
  - references
  - reference collapsing
  - templates
  - type deduction
  - decltype
---

# Reference Collapsing and Template Argument Deduction

!!! info "Before you begin"

    - **Standard baseline:** C++17 / C++20
    - **Prerequisites:** [Expression Types and Value Categories](expression-types-and-value-categories.md), lvalue and rvalue references, [Move Semantics and std::move](move-semantics-and-std-move.md), and basic function templates.

Consider this alias template: `template <typename T> using Ref = T&&;`. What happens when `T` is already `int&`? Does `Ref<int&>` denote an rvalue reference, a reference to a reference, or something else?

The answer is `int&`. To explain why, separate two compile-time mechanisms: **template argument deduction**, which determines the template argument when it is not explicitly supplied, and **reference collapsing**, which determines the resulting reference type when reference qualifiers combine.

## What you'll learn

- Apply the four reference collapsing rules to aliases and template substitutions.
- Compare deduction for by-value, lvalue-reference, const-reference, and forwarding-reference parameters.
- Trace the deduced type, the final parameter type, and the value category of a named parameter separately.
- Use `decltype`, `auto`, and compile-time type checks to verify your reasoning.
- Recognize common deduction and reference-binding boundaries.

This article focuses on type formation and deduction. The companion article, [Forwarding References and Perfect Forwarding](forwarding-references-and-perfect-forwarding.md), explains how to use the resulting type information to forward arguments.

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

[![C++ Reference Collapsing Rules][reference-collapsing-rules]][reference-collapsing-rules]

[reference-collapsing-rules]: ../../assets/figures/fundamentals/value-and-move-semantics/reference-collapsing-and-template-deduction/reference-collapsing-rules.jpg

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

## Template argument deduction for common parameter forms

### Comparing `T`, `T&`, `const T&`, and `T&&`

For the following declarations, assume each call deduces `T` independently:

```cpp
// Declaration excerpt.
template <typename T> void by_value(T arg);
template <typename T> void by_ref(T& arg);
template <typename T> void by_const_ref(const T& arg);
template <typename T> void by_forward_ref(T&& arg);
```

Given `int x = 10;` and `const int cx = 20;`, the following table shows the deduced `T` and the resulting parameter type, in that order.

| Parameter form | Argument `x` | Argument `cx` | Argument `42` |
| --- | --- | --- | --- |
| `T` | `int` → `int` | `int` → `int` | `int` → `int` |
| `T&` | `int` → `int&` | `const int` → `const int&` | `int` → `int&` (cannot bind) |
| `const T&` | `int` → `const int&` | `int` → `const int&` | `int` → `const int&` |
| `T&&` (forwarding reference) | `int&` → `int&` | `const int&` → `const int&` | `int` → `int&&` |

For these ordinary object arguments:

- **`T`**: by-value deduction discards top-level cv-qualification; array and function arguments also undergo the corresponding pointer adjustments during deduction.
- **`T&`**: deduction uses the referred-to type and preserves its cv-qualification. A resulting non-const lvalue reference cannot bind to an rvalue.
- **`const T&`**: the `const` in the parameter pattern accounts for the argument's const qualification; other qualifications, such as `volatile`, may still be part of `T`.
- **`T&&`**: when it is a forwarding reference, a special deduction rule records whether the argument was an lvalue.

Deduction and reference binding are distinct. For example, `by_ref(42)` cannot be called: even though matching the type gives `T = int`, the resulting `int&` cannot bind to the rvalue.

!!! note "Scope of these rules"

    The table covers ordinary function template calls with a single object argument. It is not a complete treatment of template deduction, overload sets, non-deduced contexts, or class template argument deduction.

### Deduction before collapsing

A **forwarding reference** (historically also called a *universal reference*) allows a single parameter pattern to accept lvalues and rvalues through a special deduction rule. This section focuses on that rule; the companion article covers the full set of qualifying declarations and their use.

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

[![Forwarding Reference Deduction and Collapsing Flow][forwarding-reference-deduction]][forwarding-reference-deduction]

[forwarding-reference-deduction]: ../../assets/figures/fundamentals/value-and-move-semantics/reference-collapsing-and-template-deduction/forwarding-reference-deduction.jpg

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

!!! note "Explicit template arguments bypass the special deduction step"

    In a call such as `inspect<int>(value)`, `T` has already been specified. The parameter is `int&&`, so an `int` lvalue cannot bind to it. `inspect<int&>(value)` can bind because the parameter type collapses to `int&`. This is ordinary substitution and collapsing, not deduction from `value`.

## Reference collapsing with `decltype` and `auto`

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

`auto&&` follows the forwarding-style deduction rule for ordinary expression initializers. It is not equivalent to plain `auto`, which generally drops reference information. The same forwarding-style deduction rule explains these results: an lvalue initializer deduces a reference type, while an ordinary rvalue initializer deduces a non-reference type.

## Deduction and binding boundaries

### Brace-enclosed initializer lists

A brace-enclosed initializer list is not an expression with a type and value category of its own. A general `T&&` parameter therefore cannot deduce `T` from raw braces. An appropriate `std::initializer_list<T>` parameter can deduce the element type instead.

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

The explicit template argument gives the parameter a known type. The `auto&&` declaration follows a separate initializer-list deduction rule; it is not a forwarding reference.

### Overload sets and bit-fields

- An overloaded function name may fail to provide a unique type for deduction by a general `T&&` parameter. A suitable explicitly typed function pointer can resolve the overload.
- An lvalue bit-field can lead to a deduced reference type that cannot bind to the bit-field (for example, `unsigned int&`). If value semantics are appropriate, copy its value into an ordinary variable first.

These cases illustrate different failures: a type may be unavailable for deduction, or the resulting parameter type may be unable to bind to the argument.

## Common pitfalls

- **Treating reference collapsing as deduction:** collapsing combines qualifiers; it does not infer `T` from an argument.
- **Assuming `T&&` always forms an rvalue reference:** substituting an lvalue-reference type for `T` produces an lvalue reference.
- **Confusing declared types with expression categories:** a named reference parameter is an lvalue expression, even if declared as an rvalue reference.
- **Treating explicit template arguments as deduced types:** explicit arguments bypass deduction for the supplied template parameters.
- **Assuming raw braces have an ordinary expression type:** initializer-list deduction requires a suitable parameter pattern or an explicit type.

## Self-check

### Exercise 1: Apply the collapsing rules

Given `using L = const int&;` and `using R = int&&;`, determine the types of `L&&`, `R&`, and `R&&`.

??? note "Solution"

    `L&&` is `const int&`, `R&` is `int&`, and `R&&` is `int&&`. The cv-qualification of the referred-to type is preserved.

### Exercise 2: Compare parameter forms

For the four parameter patterns in the deduction table, determine `T` when the argument is a `const int` lvalue. Which pattern retains a reference type in `T` itself?

??? note "Solution"

    `T` deduces `int`; `T&` deduces `const int`; `const T&` deduces `int`; and the forwarding-reference pattern `T&&` deduces `const int&`. Only the last pattern retains a reference in `T` itself.

### Exercise 3: Determine the deduced types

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

## Quick reference

| Caller passes | Deduced `T` for a forwarding reference | `T&&` after collapsing | Named expression `arg` |
| --- | --- | --- | --- |
| `U` lvalue | `U&` | `U&` | lvalue |
| `const U` lvalue | `const U&` | `const U&` | lvalue |
| `U` rvalue | `U` | `U&&` | lvalue |
| `const U` rvalue | `const U` | `const U&&` | lvalue |

- If either reference qualifier is `&`, collapsing produces `&`. Only `&&` combined with `&&` produces `&&`.
- Deduce `T` first (unless it was supplied explicitly), substitute it into the parameter pattern, and apply reference collapsing where needed.
- For a named ordinary reference variable, `decltype(arg)` reports its declared type; `decltype((arg))` reflects the lvalue expression.

## Further reading

Reference collapsing and forwarding-reference deduction date to C++11. The examples use C++17 type-trait variable templates where convenient.

- [References and reference collapsing](https://en.cppreference.com/w/cpp/language/reference.html) — Review the language rules for reference formation.
- [Template argument deduction](https://en.cppreference.com/w/cpp/language/template_argument_deduction.html) — Explore deduction adjustments and non-deduced contexts.
- [decltype](https://en.cppreference.com/w/cpp/language/decltype.html) — Compare declared types and expression-based deduction.
