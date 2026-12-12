---
title: "Value Categories and Value Semantics"
description: "Understand value semantics, the five C++ value categories, and how to classify common expressions."
tags:
- value-categories
- value-semantics
- move-semantics
---

# Value Categories and Value Semantics

!!! info "Before you begin"

    - **Standard baseline:** C++17. The core value-category rules date back to C++11; the examples use the C++17 object model.
    - **Prerequisites:** Basic objects, references, function calls, and overloads.

A line of C++ can look as though it refers to an object and still behave differently depending on the expression category:

```cpp
#include <type_traits>

int main() {
    int value = 10;
    int&& ref = 20;

    static_assert(std::is_same_v<decltype((++value)), int&>);
    static_assert(std::is_same_v<decltype((value++)), int>);
    static_assert(std::is_same_v<decltype((ref)), int&>);
}
```

That last line catches many experienced programmers. The type of a variable does not, by itself, tell you the value category of an expression that names it.

This distinction matters when you read overload sets, understand move-enabled APIs, inspect `decltype`, or debug code that unexpectedly selects a copy-oriented overload.

## What you’ll get

By the end of this tutorial, you should be able to:

- Explain how value semantics and move semantics fit together without treating them as the same concept.
- Distinguish `lvalue`, `xvalue`, and `prvalue`, and understand the aggregate categories `glvalue` and `rvalue`.
- Classify common expressions involving variables, references, literals, operators, and function calls.
- Use `decltype((expression))` as a practical value-category probe.
- Avoid the common mistake of assuming that a variable declared as `T&&` is itself an rvalue expression.

**Focus on this now** if you are learning references, overload resolution, or move semantics. You can postpone the more involved rules for template deduction and reference collapsing; those belong in a separate topic.

## Value semantics and move semantics

### Value semantics describes behavior, not syntax

An object has value semantics when clients can use it much like an independent value:

- Copying it produces another value whose observable state can be changed independently.
- Assigning to it replaces its value without unexpectedly changing another independent value.
- Its behavior is understood primarily through the value it represents, rather than through shared identity.

For example:

```cpp
#include <iostream>
#include <string>

int main() {
    std::string first = "draft";
    std::string second = first;

    second += " revised";

    std::cout << first << '\n';
    std::cout << second << '\n';
}
```

Output:

```text
draft
draft revised
```

Changing `second` does not change the value observed through `first`. That is the value-oriented behavior a caller expects from `std::string`.

Value semantics does **not** require every copy to duplicate every byte of storage. An implementation may share internal representation when that sharing is invisible to callers. The contract is about observable behavior, not a particular memory layout.

It is also not a property of every C++ class. Copying a `std::shared_ptr<T>`, for example, creates another handle that shares ownership of the same pointee. The copied handles are distinct objects, but mutations through one can be observed through the other.

### Move semantics makes value-oriented code cheaper

A value-oriented interface can be convenient but expensive if every transfer requires a deep copy. Move semantics gives a type a way to transfer resources from an object that the caller is willing to leave in a different state.

Conceptually:

```cpp
#include <string>
#include <utility>

int main() {
    std::string source = "a large report";
    std::string destination = std::move(source);
}
```

This example requests initialization from an rvalue expression. For a type such as `std::string`, the selected operation can transfer ownership of its internal resources instead of copying the character sequence.

The important relationship is:

- **Value semantics** describes the behavior and expectations exposed by an interface.
- **Move semantics** provides an efficient way to transfer resources while supporting those expectations.

A move does not mean that the source object ceases to exist. Standard-library objects are generally left in a valid but unspecified state after being moved from, unless their specification says otherwise. For a user-defined type, the type’s documented contract determines the post-move state.

Also, an expression being an rvalue does not guarantee that a move constructor will run. The type must provide a suitable operation, the source must have compatible cv-qualification, and overload resolution must select it. C++17 guaranteed copy elision can also construct an object directly without moving from an intermediate temporary.

> **Keep the concepts separate:** value semantics is an API and design concept; value categories are a language classification for expressions. Move semantics connects to both, but the terms are not interchangeable.

## The C++ value-category model

C++ classifies expressions along two useful conceptual dimensions:

- **Has identity:** Does the expression identify a particular object whose identity can be observed, for example by taking its address?
- **Rvalue-oriented:** Is the expression an rvalue, making it eligible for overloads that accept rvalues?

These dimensions are a mental model, not two literal properties stored in an expression. In particular, “rvalue-oriented” does not promise that a resource will be moved. `const` qualification, the available overloads, and the type’s semantics still matter.

### The three primary categories

C++ has three primary value categories:

- `lvalue`
- `xvalue`
- `prvalue`

The two aggregate categories are:

- `glvalue` (generalized lvalue) = `lvalue` + `xvalue`
- `rvalue` = `xvalue` + `prvalue`

The relationships can be pictured as a small hierarchy:

```text
                  expressions
                       |
             +---------+---------+
             |                   |
          glvalue              rvalue
             |                   |
       +-----+-----+        +----+----+
       |           |        |         |
     lvalue      xvalue   xvalue    prvalue
```

`xvalue` belongs to both aggregate categories. It is a `glvalue` because it has identity, and an `rvalue` because it is an rvalue expression.

### What each category means

| Category  | Has identity? | Rvalue expression? | Practical interpretation                                                                                            |
|:----------|--------------:|-------------------:|:--------------------------------------------------------------------------------------------------------------------|
| `lvalue`  |           Yes |                 No | Identifies an object or function; its identity can be observed.                                                     |
| `xvalue`  |           Yes |                Yes | Identifies an object whose resources may be reused or transferred.                                                  |
| `prvalue` |            No |                Yes | Computes a value or initializes a result object; it does not identify an existing object in the way a glvalue does. |

A few qualifications make this model safer to use:

- An `lvalue` can still be moved from after an explicit conversion to an xvalue. The table describes the expression as written, not every operation a programmer could apply to it.
- An `xvalue` is not necessarily movable in practice. A `const` xvalue, for example, usually cannot bind to a conventional `T&&` move overload.
- A `prvalue` can initialize an object or bind to an rvalue reference, but there may be no separate source object to move from. In C++17, class prvalues often initialize their destination directly.

### Do not equate “rvalue” with “temporary object”

It is tempting to think that every rvalue is a temporary object and every lvalue is a named variable. Neither statement is a reliable rule.

An xvalue can identify an existing object, such as the result of a function returning `T&&`. Conversely, a prvalue does not necessarily create a separate temporary object before initializing its destination.

Use the language categories to classify expressions. Do not infer object lifetime or storage layout from the category alone.

## Classifying common expressions

### Variables and named references

A variable name used as an expression is an lvalue, regardless of whether the variable was declared as `T`, `T&`, or `T&&`.

```cpp
#include <type_traits>

int main() {
    int value = 10;
    int& lvalue_ref = value;
    int&& rvalue_ref = 20;

    static_assert(std::is_same_v<decltype((value)), int&>);
    static_assert(std::is_same_v<decltype((lvalue_ref)), int&>);
    static_assert(std::is_same_v<decltype((rvalue_ref)), int&>);
}
```

All three names are lvalue expressions.

The declaration `int&& rvalue_ref` says that `rvalue_ref` is an rvalue reference variable. It does **not** make every expression that names `rvalue_ref` an rvalue. Once a reference has a name, that name is an lvalue expression.

This is why a named `T&&` parameter is treated as an lvalue inside the function body. The reference’s declared type and the expression category of its name answer different questions.

### Literals

The most common literal categories are:

| Expression | Type            | Value category |
|:-----------|:----------------|:---------------|
| `42`       | `int`           | `prvalue`      |
| `3.14`     | `double`        | `prvalue`      |
| `true`     | `bool`          | `prvalue`      |
| `"hello"`  | `const char[6]` | `lvalue`       |

A string literal is an array, including its terminating null character. It is an lvalue, not a pointer prvalue. In many contexts, the array-to-pointer conversion turns it into a pointer to its first element, but that conversion does not change the category of the original string-literal expression.

### Built-in increment operators

For built-in increment on an integer:

- Prefix increment, `++value`, modifies the operand and produces an lvalue referring to that operand.
- Postfix increment, `value++`, produces a prvalue containing the operand’s old value.

```cpp
#include <type_traits>

int main() {
    int value = 5;

    static_assert(std::is_same_v<decltype((++value)), int&>);
    static_assert(std::is_same_v<decltype((value++)), int>);
}
```

This rule is about the **built-in** operators. A class can overload `operator++`; the overloaded function’s return type determines the category of the call expression. The conventional design is to return `T&` from prefix increment and `T` from postfix increment, but that convention is not enforced by the language.

### Function-call expressions

For a function returning a reference or a value, the return type determines the category of the call expression:

| Return type | Category of the call expression |
|:------------|:--------------------------------|
| `T&`        | `lvalue`                        |
| `T&&`       | `xvalue`                        |
| `T`         | `prvalue`                       |

The following declarations are sufficient to inspect the categories; the functions do not need definitions because they appear only inside `decltype`:

```cpp
#include <type_traits>

int& get_lvalue();
int&& get_xvalue();
int get_prvalue();

int main() {
    static_assert(std::is_same_v<decltype((get_lvalue())), int&>);
    static_assert(std::is_same_v<decltype((get_xvalue())), int&&>);
    static_assert(std::is_same_v<decltype((get_prvalue())), int>);
}
```

A function returning `T&&` produces an xvalue expression, but that return type does not make a dangling reference safe. The function must still ensure that the referred-to object remains alive when the caller uses it. Lifetime rules deserve separate treatment.

### Dereference and subscripting

Two useful everyday rules for built-in operations:

- If `pointer` points to an object, `*pointer` is an lvalue identifying that object.
- For a built-in array or pointer, `array[index]` is an lvalue identifying the selected element.

For example, assigning to `*pointer` or `array[index]` modifies the referred-to element. Overloaded operators can have different return types and therefore different expression categories.

## A practical value-category probe with `decltype`

When a category is not obvious, `decltype((expression))` is a useful compile-time check.

For an expression `expression` of type `T`:

| Value category | Type produced by `decltype((expression))` |
|:---------------|:------------------------------------------|
| `lvalue`       | `T&`                                      |
| `xvalue`       | `T&&`                                     |
| `prvalue`      | `T`                                       |

The extra parentheses matter. `decltype(name)` has a special rule for an unparenthesized id-expression: it yields the entity’s declared type. `decltype((name))` instead classifies the expression and yields a reference type for an lvalue.

Compare these declarations:

```cpp
#include <type_traits>

int main() {
    int value = 10;
    int&& ref = 20;

    static_assert(std::is_same_v<decltype(value), int>);
    static_assert(std::is_same_v<decltype((value)), int&>);

    static_assert(std::is_same_v<decltype(ref), int&&>);
    static_assert(std::is_same_v<decltype((ref)), int&>);
}
```

The first assertion in each pair asks for the declared type. The second asks what category the expression has when used in an expression.

> **Debugging habit:** When overload resolution surprises you, first inspect the expression category with `decltype((expr))`. Then inspect the type’s `const` qualification and the candidate overloads. Category alone does not determine which operation will be selected.

## Common pitfalls

### Pitfall 1: assuming a named `T&&` is an rvalue expression

```cpp
#include <string>

void process(std::string&& text) {
    std::string& alias = text;
    alias.clear();
}

int main() {
    process(std::string{"report"});
}
```

The parameter’s declared type is `std::string&&`, but the expression `text` is an lvalue because it is a named variable. The same rule applies to a local variable declared as `T&&`.

### Pitfall 2: treating every rvalue as something that must be moved

An rvalue can initialize an object directly, bind to a reference, or be consumed by an overload. A move operation is not guaranteed. In particular, C++17 prvalue semantics can construct the destination directly without an intermediate move.

### Pitfall 3: treating a string literal as a pointer

`"hello"` is an lvalue array expression of type `const char[6]`. It often converts to `const char*` when passed to a function or used in another context that requires a pointer, but the literal itself is not a pointer.

### Pitfall 4: assuming overloaded operators follow built-in category rules

The built-in `++value` expression is an lvalue, and built-in `value++` is a prvalue. For a user-defined type, inspect the return type of the overloaded operator instead of assuming the built-in rule applies.

## Self-check

### Exercise 1: Classify a named reference

What is the category of `name`?

```cpp
int value = 1;
int&& name = 2;
```

??? note "Solution"

    `name` is an **lvalue expression**. Its declared type is `int&&`, but a named variable expression is an lvalue.

### Exercise 2: Classify increment expressions

What are the categories of the two increment expressions?

```cpp
int count = 0;
++count;
count++;
```

??? note "Solution"

    `++count` is an **lvalue** for the built-in prefix operator. `count++` is a **prvalue** for the built-in postfix operator.

### Exercise 3: Inspect `decltype`

What type does each `decltype` produce?

```cpp
int value = 1;
int&& ref = 2;

decltype(value) a = value;
decltype((value)) b = value;
decltype(ref) c = 3;
decltype((ref)) d = value;
```

??? note "Solution"

    | Declaration | Type |
    | --- | --- |
    | `decltype(value)` | `int` |
    | `decltype((value))` | `int&` |
    | `decltype(ref)` | `int&&` |
    | `decltype((ref))` | `int&` |

    `decltype(name)` uses the declared-type rule for an unparenthesized id-expression. `decltype((name))` uses the expression-category rule.

### Exercise 4: Classify function calls

Classify each function-call expression for these declarations:

```cpp
int& by_reference();
int&& by_rvalue_reference();
int by_value();
```

??? note "Solution"

    | Expression | Category |
    | --- | --- |
    | `by_reference()` | `lvalue` |
    | `by_rvalue_reference()` | `xvalue` |
    | `by_value()` | `prvalue` |

    A function call returning `T&` is an lvalue; one returning `T&&` is an xvalue; one returning `T` is a prvalue.

## Takeaways and quick reference

- Value semantics describes value-oriented behavior; value categories classify expressions.
- Move semantics can make value-oriented code more efficient by allowing resource transfer.
- The primary categories are `lvalue`, `xvalue`, and `prvalue`.
- `glvalue` groups `lvalue` and `xvalue`; `rvalue` groups `xvalue` and `prvalue`.
- A named variable is an lvalue expression, including a variable declared as `T&&`.
- String literals are lvalue arrays; ordinary numeric and Boolean literals are prvalues.
- Built-in `++x` is an lvalue; built-in `x++` is a prvalue.
- A call returning `T&` is an lvalue, `T&&` is an xvalue, and `T` is a prvalue.
- Use `decltype((expression))` to inspect an expression’s category at compile time.

## Quick reference

| If you see…                                    | Classify it as… |
|:-----------------------------------------------|:----------------|
| A named variable or named reference            | `lvalue`        |
| A string literal such as `"hello"`             | `lvalue`        |
| An integer, floating-point, or Boolean literal | `prvalue`       |
| Built-in prefix increment `++x`                | `lvalue`        |
| Built-in postfix increment `x++`               | `prvalue`       |
| A call returning `T&`                          | `lvalue`        |
| A call returning `T&&`                         | `xvalue`        |
| A call returning `T`                           | `prvalue`       |
| `*p` when `p` points to an object              | `lvalue`        |
| Built-in `a[i]` for an array or pointer        | `lvalue`        |

The next step is to connect these categories to `T&&`, `std::move`, and the mechanics of move construction.
Keep the distinction established here: **the category belongs to an expression, not to the variable’s name or declared type.**
