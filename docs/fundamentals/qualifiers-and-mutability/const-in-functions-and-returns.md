---
title: "Const in Function Parameters and Return Types"
description: "Understand parameter constness, overload resolution, return types, move semantics, and read-only API contracts in modern C++."
tags:
  - const
  - functions
  - move semantics
---

# Const in Function Parameters and Return Types

!!! info "Before you begin"

    - **Standard baseline:** C++17 / C++20
    - **Prerequisites:** Pointers, references, overloads, and basic move semantics.

Why can you declare `void process(int)` and define it as `void process(const int)`, but overload `void process(int*)` with `void process(const int*)`? And why can adding `const` to a return type make an otherwise efficient move operation fall back to copying?

These puzzles share a theme: where you place `const` determines which operations are permitted, which types participate in overload resolution, and which guarantees an API communicates.

## What you'll learn

- Distinguish parameter constness from the function's parameter type list.
- Predict overload resolution for mutable and read-only access paths.
- Explain how returning a `const` value affects move operations and copy elision.
- Design read-only reference and pointer return interfaces without introducing dangling handles.

Focus on parameter rules and lifetime safety first. The finer details of copy elision become especially useful when reviewing resource-owning classes and performance-sensitive APIs.

## The mental model: local restrictions vs. interface contracts

Think of a by-value parameter as a local working copy. Marking that copy `const` is a restriction on the implementation, not a new way for callers to invoke the function. In contrast, a pointer or reference to `const` restricts access to an object through that handle.

The working-copy analogy has limits: a parameter may be initialized by moving or directly constructing an object rather than copying it. Copying a pointer also does not copy its pointee. These are compile-time type and access rules, not runtime memory protection.

| Parameter declaration | What the function cannot modify through this name | Affects function parameter type? |
| --- | --- | --- |
| `T value` | No additional restriction | Baseline |
| `const T value` | The local parameter object | No |
| `T* p` | No additional restriction | Baseline |
| `T* const p` | The local pointer value | No |
| `const T* p` | The pointee through `p` | Yes |
| `const T* const p` | Both the pointer and the pointee through it | Only pointee constness |
| `T& r` | No additional restriction | Baseline |
| `const T& r` | The referred-to object through `r` | Yes |

The table assumes an ordinary non-`const` object type `T`. A read-only access path does not imply that the underlying object is immutable; other valid aliases may still modify it. Class features such as `mutable` also permit certain changes through const-qualified access.

## Top-level const in function parameters

### Declarations and definitions describe the same function

When forming a function type, C++ removes top-level cv-qualifiers from parameter types. This does not remove the qualifiers from the actual parameter objects inside a function definition.

The following complete program demonstrates both rules.

```cpp
#include <iostream>
#include <type_traits>

void process(int value);

void process(const int value) {
    // ++value;  // Ill-formed: the local parameter is const.
    std::cout << value << '\n';
}

static_assert(std::is_same_v<void(int), void(const int)>);
static_assert(std::is_same_v<void(int*), void(int* const)>);
static_assert(!std::is_same_v<void(int*), void(const int*)>);

int main() {
    int number = 42;
    process(number);
    std::cout << number << '\n';
}
```

Output:

```text
42
42
```

The declaration and definition match. The caller's `number` is unaffected because `value` is a separate parameter object.

### Why top-level const cannot create an overload

This is an intentionally ill-formed, non-runnable excerpt:

```cpp
void update(int value) {}
void update(const int value) {}  // Error: redefinition.
```

Two declarations without bodies would be legal redeclarations. Two definitions in the same translation unit are not legal because they define the same function twice.

The same rule applies to `T*` and `T* const`. Making the local pointer non-reassignable does not create a new overload.

!!! tip "Header vs. implementation"

    Omit redundant top-level `const` from public by-value parameter declarations. In definitions, use it when preventing accidental reassignment improves clarity. It is an implementation choice, not an interface requirement.

## Low-level const and overload resolution

Unlike top-level parameter constness, the constness of a pointee or referred-to object remains part of the parameter type. This permits separate mutable and read-only overloads.

```cpp
#include <iostream>

void inspect(int* p) {
    std::cout << "mutable pointer\n";
    ++*p;
}

void inspect(const int* p) {
    std::cout << "read-only pointer: " << *p << '\n';
}

void inspect(int& value) {
    std::cout << "mutable reference\n";
    ++value;
}

void inspect(const int& value) {
    std::cout << "read-only reference: " << value << '\n';
}

int main() {
    int x = 10;
    const int y = 20;

    inspect(&x);
    inspect(&y);
    inspect(x);
    inspect(y);
    inspect(30);

    const int* view = &x;
    inspect(view);
}
```

Output:

```text
mutable pointer
read-only pointer: 20
mutable reference
read-only reference: 20
read-only reference: 30
read-only pointer: 12
```

For `&x`, the mutable pointer overload requires no qualification conversion and wins over the read-only overload. For `&y`, removing pointee constness is not an implicit conversion, so only the read-only overload is viable.

For a mutable `int` lvalue, both reference overloads can bind, but overload ranking prefers `int&`. A const lvalue or an integer temporary cannot bind to `int&`, so `const int&` is selected in this overload set.

The final call selects the read-only pointer overload even though `x` itself is mutable. Overload resolution uses the static argument type, not the mutability of the underlying object discovered at runtime.

!!! warning "Null pointer ambiguity"

    With both `inspect(int*)` and `inspect(const int*)` available, `inspect(nullptr)` is ambiguous: neither null pointer conversion is better. If null is meaningful, design an explicit null-handling policy or provide an appropriate overload. The example above requires non-null pointers.

## Returning const by value

### Why const can interfere with moving

A conventional move constructor accepts `T&&`, and a conventional move assignment operator accepts `T&&`. Neither can bind to a `const T` rvalue because that would discard constness.

`std::move` does not remove `const`. It casts its argument to an rvalue reference type, preserving cv-qualification. A `const T` object therefore becomes `const T&&` when passed to `std::move`.

A copy operation accepting `const T&` may remain viable. If no suitable copy or other overload exists, the operation may fail to compile instead.

### A reproducible copy and move experiment

This program deliberately separates direct initialization from assignment and construction through an existing reference. That distinction matters because C++17 guaranteed copy elision can hide the cost of a const-qualified return value in direct initialization.

```cpp
#include <iostream>
#include <utility>

struct Buffer {
    Buffer() = default;

    Buffer(const Buffer&) {
        std::cout << "copy construction\n";
    }

    Buffer(Buffer&&) noexcept {
        std::cout << "move construction\n";
    }

    Buffer& operator=(const Buffer&) {
        std::cout << "copy assignment\n";
        return *this;
    }

    Buffer& operator=(Buffer&&) noexcept {
        std::cout << "move assignment\n";
        return *this;
    }
};

Buffer make_buffer() {
    return Buffer{};
}

const Buffer make_const_buffer() {
    return Buffer{};
}

int main() {
    std::cout << "Direct initialization:\n";
    Buffer a = make_buffer();
    Buffer b = make_const_buffer();

    std::cout << "Assignment:\n";
    a = make_buffer();
    b = make_const_buffer();

    std::cout << "Construction from named references:\n";
    auto&& movable = make_buffer();
    auto&& read_only = make_const_buffer();

    Buffer c(std::move(movable));
    Buffer d(std::move(read_only));
}
```

Expected output under C++17 and C++20:

```text
Direct initialization:
Assignment:
move assignment
copy assignment
Construction from named references:
move construction
copy construction
```

`Buffer` is an instrumented teaching type rather than a real resource-owning buffer. Its operations print which overload was selected; they do not allocate or transfer resources.

The two named rvalue references extend the lifetimes of their respective temporary objects to the end of their scope. Named references are lvalue expressions, which is why the final two constructions explicitly use `std::move`.

### Guaranteed copy elision vs. NRVO

These mechanisms are related but distinct.

| Mechanism | Example return statement | C++17 / C++20 behavior |
| --- | --- | --- |
| Direct prvalue construction | `return T{};` | Direct construction when the cv-unqualified types match |
| Named return value optimization (NRVO) | `return local;` | Permitted, not guaranteed, for an eligible named local |
| Implicit move on return | `return local;` when NRVO is not performed | Move-aware overload resolution for eligible local variables |

The direct initialization of `a` and `b` in the experiment does not invoke a copy or move constructor. The class prvalues initialize the destination objects directly, even when the return type is `const Buffer`.

A const-qualified return type does not inherently disable NRVO. A separate issue arises when the local object itself is `const`: if NRVO is not performed, a conventional move constructor cannot move from that const source.

The following complete example illustrates the distinction. Constructor logging may differ depending on whether the compiler performs NRVO.

```cpp
#include <iostream>

struct Item {
    Item() = default;
    Item(const Item&) { std::cout << "copy\n"; }
    Item(Item&&) noexcept { std::cout << "move\n"; }
};

const Item make_item() {
    Item local;
    return local;
}

Item make_from_const_local() {
    const Item local;
    return local;
}

int main() {
    std::cout << "Mutable local:\n";
    Item a = make_item();
    std::cout << "Const local:\n";
    Item b = make_from_const_local();
}
```

With NRVO, neither function needs to print a constructor message. Without NRVO, the first function moves and the second copies. The return type's constness and the source object's constness are separate concerns.

!!! tip "Keep value returns movable"

    Prefer `T make_value()` over `const T make_value()`. Returning an ordinary value allows callers to choose whether their own object should be const. For move-only types, returning a const value can make downstream operations ill-formed.

For scalar prvalues such as `int`, top-level constness is discarded from the expression type. Returning `const int` provides no useful read-only contract to callers. Class prvalues, in contrast, can retain constness.

Functions also cannot be overloaded solely by return type, whether the difference is constness or an entirely different type.

## Returning const references and pointers

Returning `const T&` or `const T*` is useful when a function exposes an existing object without granting ordinary mutable access through the returned handle. Unlike returning `const T` by value, this expresses a meaningful access contract.

```cpp
#include <iostream>
#include <string>

class Profile {
public:
    const std::string& name() const & noexcept {
        return name_;
    }

    const std::string* name_ptr() const & noexcept {
        return &name_;
    }

    const std::string& name() const && = delete;
    const std::string* name_ptr() const && = delete;

private:
    std::string name_ = "Ada";
};

int main() {
    Profile profile;
    const std::string& name = profile.name();
    const std::string* ptr = profile.name_ptr();

    std::cout << name << '\n';
    std::cout << *ptr << '\n';

    // name += "!";       // Ill-formed: read-only access.
    // *ptr = "Grace";    // Ill-formed: read-only access.
    // Profile{}.name();  // Ill-formed: deleted rvalue overload.
}
```

Output:

```text
Ada
Ada
```

The leading `const` qualifies the returned access path. The trailing `const` qualifies the member function's implicit object access. The `&` and `&&` ref-qualifiers constrain calls according to the value category of the receiver; the deleted rvalue overloads prevent this particular API from lending references or pointers directly from temporary profiles.

Member function cv- and ref-qualification deserves its own treatment; here it serves to make the lifetime contract explicit.

### Const does not extend the owner's lifetime

Consider this intentionally unsafe, non-runnable excerpt:

```cpp
#include <string>

const std::string& bad_name() {
    std::string local = "Ada";
    return local;
}

const int* bad_pointer() {
    int local = 42;
    return &local;
}
```

Both functions return handles to objects whose lifetimes end when the functions return. Compilers may diagnose these mistakes, but constness does not make the returned handles safe. Accessing the destroyed objects through those handles is undefined behavior.

Binding a caller-side reference to the result of `bad_name()` does not extend the local object's lifetime. Lifetime extension is not transitive through a function returning a reference.

!!! danger "Read-only is not lifetime-safe"

    A borrowed handle must not outlive its referent. Destruction of the owner, container reallocation, or other invalidating operations can make a const reference or pointer unusable. Document invalidation rules alongside read-only access guarantees.

### Choosing a return type

| Return type | Typical contract | Main consideration |
| --- | --- | --- |
| `T` | Independent value | Usually the best default for computed results |
| `const T` | Const-qualified value | Can inhibit downstream moves for class types |
| `T&` | Mutable borrowed object | Lifetime and mutation permissions |
| `const T&` | Read-only borrowed object | Lifetime and invalidation |
| `T*` | Mutable object access | Nullability, ownership, and lifetime |
| `const T*` | Read-only object access | Nullability, ownership, and lifetime |

Raw pointers do not encode ownership by themselves. For a borrowing API, document that the caller must not delete the pointee. Use a reference when the result must denote an existing object, or a pointer when absence is a meaningful result.

## Common pitfalls and code review guidelines

- Do not attempt to overload functions using only top-level parameter constness.
- Do not confuse `T* const` with `const T*`: the former restricts pointer reassignment, while the latter restricts pointee access.
- Do not add `const` to a by-value return type to protect the caller's future object. The caller controls the destination object's constness.
- Avoid const-qualified local values when you intend to move from them. `std::move` preserves constness.
- Do not use `return std::move(local);` as a routine optimization. For an eligible named local, `return local;` permits NRVO and implicit move; the explicit cast can prevent NRVO under the stated standards.
- Treat read-only access, ownership, lifetime, and thread safety as separate API properties. Constness alone does not guarantee any of the latter three.

## Self-check

### Exercise 1: Redeclaration or overload?

Classify each pair of declarations independently. These are declaration-only excerpts, not standalone programs.

```cpp
void f(int);
void f(const int);

void g(int*);
void g(int* const);

void h(int*);
void h(const int*);
```

??? note "Solution"

    The `f` declarations describe the same function, as do the `g` declarations. The `h` declarations describe distinct overloads because pointee constness remains part of the parameter type.

### Exercise 2: Predict the selected overload

```cpp
#include <iostream>

void select(int&) { std::cout << "A\n"; }
void select(const int&) { std::cout << "B\n"; }

int main() {
    int x = 1;
    const int y = 2;
    select(x);
    select(y);
    select(3);
}
```

??? note "Solution"

    ```text
    A
    B
    B
    ```

    The mutable lvalue selects `int&`. The const lvalue and temporary select `const int&`.

### Exercise 3: Diagnose the move-only return

The following complete program is intentionally ill-formed. Identify the failing statement and fix the API.

```cpp
#include <memory>

const std::unique_ptr<int> create() {
    return std::make_unique<int>(42);
}

int main() {
    auto first = create();
    first = create();
}
```

??? note "Solution"

    The initialization of `first` is valid in C++17 and C++20 because of guaranteed copy elision. The assignment fails because the const-qualified result cannot bind to the move assignment operator's non-const rvalue reference, and `std::unique_ptr` is not copyable.

    Return a non-const value instead:

    ```cpp
    #include <memory>

    std::unique_ptr<int> create() {
        return std::make_unique<int>(42);
    }

    int main() {
        auto first = create();
        first = create();
    }
    ```

### Exercise 4: Fix the dangling reference

This non-runnable excerpt has a lifetime bug:

```cpp
#include <string>

const std::string& greeting() {
    return std::string{"Hello"};
}
```

??? note "Solution"

    Under C++17 and C++20, the temporary in the return statement is destroyed at the end of the return expression. Returning a const reference does not extend its lifetime into the caller. Return an independent value instead:

    ```cpp
    #include <iostream>
    #include <string>

    std::string greeting() {
        return std::string{"Hello"};
    }

    int main() {
        std::cout << greeting() << '\n';
    }
    ```

## Quick reference

| Question | Rule |
| --- | --- |
| Does `void f(const T)` differ from `void f(T)`? | No, assuming ordinary by-value `T`. |
| Does `void f(T* const)` differ from `void f(T*)`? | No. |
| Can `T*` and `const T*` form overloads? | Yes. |
| Can `T&` and `const T&` form overloads? | Yes. |
| Does `std::move` remove constness? | No. |
| Does returning `const T` always cause a copy? | No; copy elision and the consuming operation matter. |
| Does a const return type disable NRVO? | No, not by itself. |
| Does returning `const T&` extend the referent's lifetime? | No. |
| Can return types alone distinguish overloads? | No. |

The guiding rule is to place `const` where it expresses a useful restriction: on local parameter objects when the implementation benefits, on borrowed access paths when the interface requires read-only access, and generally not on values returned to callers.
