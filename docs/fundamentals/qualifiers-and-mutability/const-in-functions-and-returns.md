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

Why can you declare `void process(int)` and define it as `void process(const int)`? Why do `void process(int*)` and `void process(const int*)` declare two overloads? And how can adding `const` to a return type turn a move into a copy?

In each case, start by asking what `const` qualifies. It can restrict a local parameter, limit access to an object in the caller, or affect what the caller can do with a returned value.

## What you'll learn

- Distinguish parameter constness from the function's parameter type list.
- Predict overload resolution for mutable and read-only access paths.
- Explain how returning a `const` value affects move operations and copy elision.
- Design read-only reference and pointer return interfaces without introducing dangling handles.

## Recall: const at the function boundary

The earlier articles distinguish [top-level and low-level `const`](top-level-and-low-level-const.md) and explain [reference binding and temporary lifetimes](const-references-and-temporary-lifetimes.md).

A by-value parameter is a separate object initialized from the argument. When you pass an `int`, incrementing the parameter leaves the caller's integer unchanged. When you pass a pointer to that integer, the function gets its own pointer, but both pointers still designate the same integer. Reassigning the local pointer and writing through it have different effects.

That distinction explains why `int* const p` prevents the function from reassigning `p`, while `const int* p` prevents it from modifying the integer through `p`. Only `const int*` gives you a distinct overload alongside `int*`.

## Top-level const in function parameters

!!! info "Why does distinguishing top-level from low-level const matter here?"

    A function type describes **how a caller invokes the function** (its parameter types and return type), not how the function is implemented inside its body.

    - **Top-level `const` on a by-value parameter:** Does not change how callers invoke the function or alter the parameter type list. It only restricts that local parameter copy inside the function body.
    - **Low-level `const` on a pointee or referent:** In `const int*`, the `const` qualifies the pointed-to integer rather than the local pointer copy itself. Because it stays part of the parameter type, it participates in overload resolution.

### Declarations and definitions describe the same function

When forming a function type, C++ drops top-level `const` and `volatile` from each parameter type. Inside the function body, the parameter keeps the qualifiers written in the definition.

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

The first `static_assert` confirms that `void(int)` and `void(const int)` are the same function type. The declaration tells the caller that `process` takes an integer by value. The definition makes its local copy read-only, so uncommenting `++value;` would cause a compile-time error.

The reverse is also valid: a declaration can include top-level `const` while the definition omits it. This non-runnable excerpt illustrates the difference:

```cpp
void transform(const int value);  // Function type is still void(int).

void transform(int value) {
    ++value;  // Well-formed: the local parameter object is non-const.
}
```

If you call `transform(number)` with `number` equal to `42`, the local `value` becomes `43`. The caller's `number` remains `42`. The definition controls whether the function can change its parameter, and passing by value keeps that change local.

### Why can't top-level const create an overload?

This is an intentionally ill-formed, non-runnable excerpt:

```cpp
void update(int value) {}
void update(const int value) {}  // Error: redefinition.
```

Both definitions declare the same `update(int)` function. Overload resolution has no second function to choose from. Providing a second body in the same translation unit causes a redefinition error. With the bodies replaced by semicolons, the two declarations would be legal.

The other two `static_assert` checks above show where the rule stops. Dropping the top-level `const` from `int* const` leaves `int*`. In `const int*`, the qualifier belongs to the integer, so it survives when the compiler forms the function type.

!!! tip "Header vs. implementation"

    Omit redundant top-level `const` from public by-value parameter declarations. In definitions, use it when preventing accidental reassignment improves clarity. It is an implementation choice, not an interface requirement.

## Low-level const and overload resolution

Just as `int*` and `const int*` designate different pointer types, `int&` and `const int&` designate different reference types. The four overloads below use that distinction to decide when to increment an integer and when to simply read it.

[![Top-level vs. low-level const in C++ function parameters and overload resolution][const-param-overload-resolution]][const-param-overload-resolution]

[const-param-overload-resolution]: ../../assets/figures/fundamentals/qualifiers-and-mutability/const-in-functions-and-returns/const-param-overload-resolution.jpg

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

Why does the last line say `read-only pointer: 12`? Two earlier calls change `x`:

1. `inspect(&x)` selects `inspect(int*)`. Passing `&x` to that overload requires no qualification conversion. The expression `++*p` increments `x` from `10` to `11`.
2. `inspect(x)` selects `inspect(int&)`. Both reference overloads can bind to the mutable lvalue, but overload resolution prefers `int&`. The expression `++value` increments the same integer from `11` to `12`.

The calls involving `y` select the read-only overloads because `y` is const. The literal `30` cannot bind to `int&`, so `inspect(30)` also selects `inspect(const int&)`.

Finally, `view` points to `x`, but its static type is `const int*`. Passing it to `inspect(int*)` would discard low-level `const`, which an implicit conversion cannot do. The compiler selects `inspect(const int*)` based on the type of `view`. At runtime, `*view` reads the current value of `x`, which is `12`.

!!! warning "Null pointer ambiguity"

    The literal `nullptr` has type `std::nullptr_t`. It can convert directly to either `int*` or `const int*` by a standard null pointer conversion. Neither conversion ranks higher, so `inspect(nullptr)` is ambiguous.

    Both pointer overloads dereference their arguments. If the API should accept null, give it explicit behavior, for example with an `inspect(std::nullptr_t)` overload.

## Returning const by value

### Why const can interfere with moving

A conventional move constructor `T(T&&)` can modify its source, for example by taking ownership of a buffer and clearing the source pointer. Binding its `T&&` parameter to a `const T` rvalue would allow those writes through a non-const reference. C++ rejects that binding.

For a `const T` object `x`, `std::move(x)` returns `const T&&`. The expression is an xvalue, but it still designates a const object. A copy constructor `T(const T&)` can bind to it. The same reasoning applies to assignment. If no suitable operation is available, the code fails to compile.

[![Both Buffer results initialize objects directly. Assignment moves from the ordinary result and copies from the const result.][const-return-value-blocks-move]][const-return-value-blocks-move]

[const-return-value-blocks-move]: ../../assets/figures/fundamentals/qualifiers-and-mutability/const-in-functions-and-returns/const-return-value-blocks-move.jpg

### A reproducible copy and move experiment

The two factories below differ only in the top-level `const` on their return types. Each copy or move operation prints a message so you can see which overload runs. The default constructor is silent.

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
    std::cout << "Initialization from prvalues:\n";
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
Initialization from prvalues:
Assignment:
move assignment
copy assignment
Construction from named references:
move construction
copy construction
```

**Initialization from prvalues.** There is no message between the first two headings. Since C++17, the prvalues in `Buffer a = make_buffer();` and `Buffer b = make_const_buffer();` initialize their destination objects directly. The class types match after ignoring top-level `const`, so neither initialization calls a copy or move constructor.

**Assignment.** Now `a` and `b` already exist. In `a = make_buffer();`, the `Buffer` rvalue can bind to both assignment overloads, and the compiler prefers `Buffer&&`. In `b = make_const_buffer();`, the `const Buffer` rvalue cannot bind to `Buffer&&`. The overload taking `const Buffer&` performs copy assignment.

**Construction from named references.** The declarations deduce `Buffer&&` for `movable` and `const Buffer&&` for `read_only`. Both references extend the lifetimes of their temporary objects to the end of the scope. Using either name by itself gives an lvalue, so the example applies `std::move` to each. The resulting xvalues differ in one crucial respect:

- `std::move(movable)` can bind to `Buffer&&`, so `c` is move-constructed.
- `std::move(read_only)` preserves `const`, so `d` is copy-constructed via `Buffer(const Buffer&)`.

### Guaranteed copy elision vs. NRVO

What changes if the factory creates a named local variable and returns it? In that case, constructing the local directly in the result object is an optional optimization.

| Mechanism | Example return statement | C++17 / C++20 behavior |
| --- | --- | --- |
| Direct prvalue construction | `return T{};` | Direct construction when the cv-unqualified types match |
| Named return value optimization (NRVO) | `return local;` | Permitted, not guaranteed, for an eligible named local |
| Implicit move on return | `return local;` when NRVO is not performed | Move-aware overload resolution for eligible local variables |

The next example puts `const` on the return type in one function and on the local variable in the other. Predict which constructor each function will use if the compiler skips NRVO.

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

Both functions qualify for NRVO. If the compiler applies it to both, the program prints just the two headings. To see the alternative with GCC, compile this example with `-fno-elide-constructors`. This disables optional elision while preserving C++17's guaranteed prvalue behavior. Without NRVO, the output is:

```text
Mutable local:
move
Const local:
copy
```

In `make_item()`, the source `local` is mutable. Without NRVO, `return local;` can use `Item(Item&&)` to construct the result. The return type makes the call expression a `const Item` prvalue, which can restrict what the **caller** does with that result.

In `make_from_const_local()`, the caller receives an ordinary `Item` prvalue. Inside the **function**, however, `local` is const. Without NRVO, the implicit move rules still preserve that qualification. The source cannot bind to `Item&&`, so the copy constructor runs.

!!! tip "Why an explicit move can cost more"

    In C++17 and C++20, `return local;` lets the compiler construct an eligible local directly in the result object. If it skips NRVO, a mutable local can still move implicitly. In `return std::move(local);`, the operand is a function call that produces an xvalue. It no longer names the local directly, so it is ineligible for NRVO. In `make_item()`, that change can turn zero moves into one.

### Scalar and class return values

The declared return type and the type of the call expression can differ. C++ drops top-level cv-qualifiers from scalar prvalues such as `int`. A class prvalue can retain them. The two `static_assert` checks below show the difference before any variable is initialized.

```cpp
#include <iostream>
#include <type_traits>
#include <utility>

const int make_const_scalar() {
    return 42;
}

struct Widget {
    Widget() = default;
    Widget(const Widget&) { std::cout << "Widget copy ctor\n"; }
    Widget(Widget&&) noexcept { std::cout << "Widget move ctor\n"; }
    Widget& operator=(const Widget&) {
        std::cout << "Widget copy assign\n";
        return *this;
    }
    Widget& operator=(Widget&&) noexcept {
        std::cout << "Widget move assign\n";
        return *this;
    }
};

const Widget make_const_widget() {
    return Widget{};
}

static_assert(std::is_same_v<decltype(make_const_scalar()), int>);
static_assert(std::is_same_v<decltype(make_const_widget()), const Widget>);

int main() {
    int a = make_const_scalar();
    const int& b = make_const_scalar();
    std::cout << a << ", " << b << '\n';

    Widget w;
    w = make_const_widget();

    auto&& r = make_const_widget();
    Widget copy(std::move(r));
}
```

Output:

```text
42, 42
Widget copy assign
Widget copy ctor
```

Both calls to `make_const_scalar()` produce an `int`. The caller chooses a mutable integer for `a` and a read-only reference for `b`. Returning `const int` adds no protection here.

The assignment to `w` uses a `const Widget` prvalue. The expression `std::move(r)` produces a `const Widget` xvalue. Neither can bind to `Widget&&`, so both operations copy. For a class that owns a large resource, those copies may be expensive. For a move-only class, the same operations may fail to compile.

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

The two occurrences of `const` in `const std::string& name() const &` serve different purposes. The first gives the caller read-only access to the string. The second qualifies the member function, so it can also be called on a const profile.

For overload resolution, think of the trailing `const &` and `const &&` as specifying an implicit object parameter of type `const Profile&` and `const Profile&&`, respectively. The expression `profile` is an lvalue, so only the first can bind to it.

### Why delete the `const &&` overload?

A `const Profile&` can also bind to a temporary. **The `const &` overload alone would allow `Profile{}.name()`.** When both overloads are present, the temporary is a better match for the `const &&` overload. The compiler selects it and then rejects the call because that overload is deleted. The same rule protects `name_ptr()`.

Without the deleted overload, `const auto& saved = Profile{}.name();` would bind `saved` to the temporary profile's `name_` member. The temporary and its member would be destroyed at the semicolon, leaving `saved` dangling. Returning a pointer to the member would have the same lifetime problem.

### Document the lifetime of a borrowed result

As discussed in [Const References and Temporary Lifetimes](const-references-and-temporary-lifetimes.md), returning a reference does not extend the referent's lifetime.

For a function returning `const T&` or `const T*`, document which object owns the result and which operations invalidate it. For example, destroying the owner or reallocating a container can invalidate a previously returned handle. `const` restricts access through the handle; it does not keep the object alive.

The example reads both `name` and `*ptr` while `profile` is alive. Suppose a caller kept a reference beyond the owner's lifetime. The reference would become dangling when the string was destroyed. That event alone does not cause undefined behavior. Reading the destroyed string or calling `name.size()` afterward would. A caller must likewise stop accessing the string through `ptr` once the owner is gone.

[![Profile::name() returns a reference to name_. The reference dangles once the profile is destroyed.][const-ref-return-lifetime-safety]][const-ref-return-lifetime-safety]

[const-ref-return-lifetime-safety]: ../../assets/figures/fundamentals/qualifiers-and-mutability/const-in-functions-and-returns/const-ref-return-lifetime-safety.jpg

### Choosing a return type

| Return type | Typical contract | Main consideration |
| --- | --- | --- |
| `T` | Independent value | Usually the best default for computed results |
| `const T` | Const-qualified value | Can inhibit downstream moves for class types |
| `T&` | Mutable borrowed object | Lifetime and mutation permissions |
| `const T&` | Read-only borrowed object | Lifetime and invalidation |
| `T*` | Mutable object access | Nullability, ownership, and lifetime |
| `const T*` | Read-only object access | Nullability, ownership, and lifetime |

For a borrowed result, ask whether the lookup can fail. Every `Profile` contains a string, even if the string is empty, so `const std::string&` fits `name()`. A lookup such as `find_profile(id)` may find no match. Returning `const Profile*` lets it signal that outcome with `nullptr`, which callers must check before dereferencing.

Neither borrowed result transfers ownership. Document how long the result stays valid and what can invalidate it. If the caller needs an independent result, return a value. To transfer exclusive ownership of a dynamically allocated object, consider `std::unique_ptr<T>`.

## Common pitfalls and code review guidelines

- Do not attempt to overload functions using only top-level parameter constness.
- Do not add `const` to a by-value return type to protect the caller's future object. The caller controls the destination object's constness.
- Avoid const-qualified local values when you intend to move from them. `std::move` preserves constness.
- Prefer `return local;` for an eligible named local so the compiler can use NRVO or implicit move.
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

### Exercise 4: Choose a return type

A function computes a new report. Another function exposes an existing report owned by a long-lived object. Which return type would you choose for each, and what lifetime contract should the second function document?

??? note "Solution"

    Return `std::string` for the newly computed report so the caller receives an independent value. A read-only accessor may return `const std::string&` for the existing report, provided the owner and report remain alive throughout its use. Document which operations can invalidate the reference.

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

When reviewing a function, decide who needs the restriction:

- **Inside the function**, add top-level `const` to a by-value parameter in the definition if it helps prevent accidental changes to the local copy.
- **When borrowing an object**, use `const T&` or `const T*` for read-only access. On a parameter, this limits what the function can do through that path. On a return type, it limits what the caller can do through it.
- **When returning a new value**, usually return plain `T`. The caller can still declare a const destination, and an ordinary class result remains eligible for conventional move operations.

## Further reading

- [Function declaration](https://en.cppreference.com/cpp/language/function) — Check which parameter qualifiers survive when the compiler forms a function type.
- [Overload resolution](https://en.cppreference.com/cpp/language/overload_resolution) — Compare how reference binding and qualification conversions affect candidate ranking.
- [Copy elision](https://en.cppreference.com/cpp/language/copy_elision) — Compare guaranteed prvalue construction with optional NRVO.
