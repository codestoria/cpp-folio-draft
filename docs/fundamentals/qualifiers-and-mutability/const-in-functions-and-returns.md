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
    - **Prerequisites:** Basic function declarations, overload resolution, [top-level and low-level `const`](top-level-and-low-level-const.md), and [const references and temporary lifetimes](const-references-and-temporary-lifetimes.md).

How many distinct functions do these four declarations introduce?

```cpp
void process(int);
void process(const int);

void inspect(int*);
void inspect(const int*);
```

There are three functions. The two declarations of `process` describe the same function. The two declarations of `inspect` introduce separate overloads.

The difference is where `const` applies. In `process`, it qualifies the local parameter object. In `inspect(const int*)`, it qualifies the integer the caller points to. That distinction also helps explain why a function might return `const T&` but usually returns plain `T` when it creates a new value.

## What you'll learn

- Identify which parameter qualifiers affect the function type.
- Predict overload resolution for mutable and read-only access paths.
- Explain how returning a `const` value affects move operations and copy elision.
- Design read-only reference and pointer return interfaces without introducing dangling references or pointers.

## Top-level `const` in function parameters

### Declarations and definitions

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

The reverse is also valid. A declaration can include top-level `const` while the definition omits it.

```cpp
void transform(const int value);  // Function type is still void(int).

void transform(int value) {
    ++value;  // Well-formed: the local parameter object is non-const.
}
```

If you call `transform(number)` with `number` equal to `42`, the local `value` becomes `43`. The caller's `number` remains `42`. The definition controls whether the function can change its parameter, and passing by value keeps that change local.

### Why can't top-level `const` create an overload?

The second definition below is intentionally ill-formed.

```cpp
void update(int value) {}
void update(const int value) {}  // Error: redefinition.
```

Both definitions declare the same `update(int)` function. Overload resolution has no second function to choose from. Providing a second body in the same translation unit causes a redefinition error. With the bodies replaced by semicolons, the two declarations would be legal.

The other two `static_assert` checks above show where the rule stops. Dropping the top-level `const` from `int* const` leaves `int*`. In `const int*`, the qualifier belongs to the integer, so it survives when the compiler forms the function type.

!!! tip "Header vs. implementation"

    Omit redundant top-level `const` from public by-value parameter declarations. In definitions, use it when preventing accidental reassignment improves clarity. It is an implementation choice, not an interface requirement.

## Low-level `const` and overload resolution

### Pointer and reference overloads

A pointer parameter is a separate object, but the function can still use it to modify the caller's integer if the pointed-to type allows it. The four overloads below print their signatures. Predict which two calls change `x` and what the last call prints.

[![Top-level vs. low-level const in C++ function parameters and overload resolution][const-param-overload-resolution]][const-param-overload-resolution]

[const-param-overload-resolution]: ../../assets/figures/fundamentals/qualifiers-and-mutability/const-in-functions-and-returns/const-param-overload-resolution.jpg

```cpp
#include <iostream>

// Both pointer overloads require a non-null pointer to a live integer.
void inspect(int* p) {
    std::cout << "inspect(int*)\n";
    ++*p;
}

void inspect(const int* p) {
    std::cout << "inspect(const int*): " << *p << '\n';
}

void inspect(int& value) {
    std::cout << "inspect(int&)\n";
    ++value;
}

void inspect(const int& value) {
    std::cout << "inspect(const int&): " << value << '\n';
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
inspect(int*)
inspect(const int*): 20
inspect(int&)
inspect(const int&): 20
inspect(const int&): 30
inspect(const int*): 12
```

Why does the last line say `inspect(const int*): 12`? Two earlier calls change `x`:

1. `inspect(&x)` selects `inspect(int*)`. Passing `&x` to that overload requires no qualification conversion. The expression `++*p` increments `x` from `10` to `11`.
2. `inspect(x)` selects `inspect(int&)`. Both reference overloads can bind to the mutable lvalue, but overload resolution prefers `int&`. The expression `++value` increments the same integer from `11` to `12`.

The calls involving `y` select the read-only overloads because `y` is const. The literal `30` cannot bind to `int&`, so `inspect(30)` also selects `inspect(const int&)`.

Finally, `view` points to `x`, but its static type is `const int*`. Passing it to `inspect(int*)` would discard low-level `const`, which an implicit conversion cannot do. The compiler selects `inspect(const int*)` based on the type of `view`. At runtime, `*view` reads the current value of `x`, which is `12`.

!!! warning "Null pointer ambiguity and safety"

    The literal `nullptr` can convert to either `int*` or `const int*`. Neither conversion ranks higher, so `inspect(nullptr)` is ambiguous.

    Adding `inspect(std::nullptr_t)` would resolve that call. But given `int* p = nullptr;`, the call `inspect(p)` still selects `inspect(int*)`. Dereferencing `p` would cause undefined behavior.

    If the interface permits null, check for it in both pointer overloads before dereferencing. Otherwise, document the non-null precondition.

## Returning `const` by value

### Scalar and class prvalues

A function's declared return type and the type of its call expression can differ. Predict which qualifier survives in each of the following checks.

```cpp
#include <type_traits>

struct Widget {};

const int make_number();
const Widget make_widget();

static_assert(std::is_same_v<decltype(make_number()), int>);
static_assert(std::is_same_v<decltype(make_widget()), const Widget>);

int main() {}
```

The call `make_number()` is an `int` prvalue. A scalar prvalue loses top-level cv-qualification. The call `make_widget()` is a `const Widget` prvalue, so its qualification can affect which overload accepts it. Neither function needs a definition here because the operands of `decltype` are unevaluated.

!!! note "An expected compiler warning"

    GCC may report `-Wignored-qualifiers` for `const int make_number();`. The example deliberately includes the redundant qualifier to show how the call expression's type is determined. In an ordinary interface, write `int make_number();`.

See [Expression Types and Value Categories](../value-categories-and-move-semantics/expression-types-and-value-categories.md) for the rules governing expression types.

### How `const` affects overload resolution

A conventional move constructor `T(T&&)` can modify its source, for example by taking ownership of a buffer and clearing the source pointer. Binding its `T&&` parameter to a `const T` rvalue would allow those writes through a non-const reference. C++ rejects that binding.

For a `const T` object `x`, the selected specialization of `std::move` returns `const T&&`. The call expression is an xvalue of type `const T`. The parameter of a copy constructor such as `T(const T&)` can bind to it. The same reasoning applies to assignment. If no suitable operation is available, the code fails to compile.

[![Both Buffer results initialize objects directly. Assignment moves from the ordinary result and copies from the const result.][const-return-value-blocks-move]][const-return-value-blocks-move]

[const-return-value-blocks-move]: ../../assets/figures/fundamentals/qualifiers-and-mutability/const-in-functions-and-returns/const-return-value-blocks-move.jpg

### Initialization vs. assignment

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

| Operation | `make_buffer()` | `make_const_buffer()` |
| --- | --- | --- |
| Initialize a new `Buffer` from the call | No copy or move | No copy or move |
| Assign to an existing `Buffer` | Move assignment | Copy assignment |
| Construct from `std::move` applied to the named reference | Move construction | Copy construction |

**Initialization from prvalues.** There is no message between the first two headings. Since C++17, the prvalues in `Buffer a = make_buffer();` and `Buffer b = make_const_buffer();` initialize their destination objects directly. The class types match after ignoring top-level `const`, so neither initialization calls a copy or move constructor.

**Assignment.** Now `a` and `b` already exist. In `a = make_buffer();`, the `Buffer` rvalue can bind to both assignment overloads, and the compiler prefers `Buffer&&`. In `b = make_const_buffer();`, the `const Buffer` rvalue cannot bind to `Buffer&&`. The overload taking `const Buffer&` performs copy assignment.

**Construction from named references.** The declarations deduce `Buffer&&` for `movable` and `const Buffer&&` for `read_only`. Both references extend the lifetimes of their temporary objects to the end of the scope. Using either name by itself gives an lvalue, so the example applies `std::move` to each. The resulting xvalues differ in one crucial respect:

- `std::move(movable)` can bind to `Buffer&&`, so `c` is move-constructed.
- `std::move(read_only)` preserves `const`, so `d` is copy-constructed via `Buffer(const Buffer&)`.

??? info "Why might GCC flag the second call to `std::move`?"

    In `Buffer d(std::move(read_only));`, the cast changes the expression's value category but preserves `const`. The copy constructor would also be selected for `Buffer d(read_only);`. GCC may report `-Wredundant-move` here. The example keeps the cast so you can compare the two calls side by side.

For a closer look at what the selected operation does, see [Move Semantics and `std::move`](../value-categories-and-move-semantics/move-semantics-and-std-move.md).

### A `const` return type vs. a `const` local variable

The previous factories use the prvalue `Buffer{}` in their return statements. What changes if a factory returns a named local? The compiler may construct an eligible local directly in the result object's storage. This is **named return value optimization (NRVO)**.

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
    [[maybe_unused]] Item a = make_item();
    std::cout << "Const local:\n";
    [[maybe_unused]] Item b = make_from_const_local();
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

## Returning references and pointers to `const`

### Read-only access to an existing object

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

??? info "How do member function ref-qualifiers affect overload resolution?"

    For overload resolution, think of `const &` and `const &&` as specifying implicit object parameters of type `const Profile&` and `const Profile&&`, respectively. The expression `profile` is an lvalue, so only the first can bind to it.

    A temporary can bind to either parameter. The compiler prefers `const Profile&&` for that argument, then rejects the call because the selected function is deleted.

### Preventing dangling results from temporary owners

**The `const &` overload alone would allow `Profile{}.name()`.** Deleting the `const &&` overload prevents that call. The same protection applies to `name_ptr()`.

Without the deleted overload, `const auto& saved = Profile{}.name();` would bind `saved` to the temporary profile's `name_` member. The temporary and its member would be destroyed at the semicolon, leaving `saved` dangling. Returning a pointer to the member would have the same lifetime problem.

### Documenting lifetime and invalidation

As discussed in [Const References and Temporary Lifetimes](const-references-and-temporary-lifetimes.md), returning a reference does not extend the referent's lifetime.

For a function returning `const T&` or `const T*`, document which object owns the result and which operations invalidate it. For example, destroying the owner or reallocating a container can invalidate a previously returned handle. `const` restricts access through the handle; it does not keep the object alive.

The example reads both `name` and `*ptr` while `profile` is alive. Suppose a caller kept a reference beyond the owner's lifetime. The reference would become dangling when the string was destroyed. That event alone does not cause undefined behavior. Reading the destroyed string or calling `name.size()` afterward would. A caller must likewise stop accessing the string through `ptr` once the owner is gone.

[![Profile::name() returns a reference to name_. The reference dangles once the profile is destroyed.][const-ref-return-lifetime-safety]][const-ref-return-lifetime-safety]

[const-ref-return-lifetime-safety]: ../../assets/figures/fundamentals/qualifiers-and-mutability/const-in-functions-and-returns/const-ref-return-lifetime-safety.jpg

## Choosing a return type

| Return type | Typical contract | Main consideration |
| --- | --- | --- |
| `T` | A value returned to the caller | Usually the best default for computed results |
| `const T` | Const-qualified value | Can inhibit downstream moves for class types |
| `T&` | Mutable borrowed object | Lifetime and mutation permissions |
| `const T&` | Read-only borrowed object | Lifetime and invalidation |
| `T*` | Mutable object access | Nullability, ownership, and lifetime |
| `const T*` | Read-only object access | Nullability, ownership, and lifetime |

!!! note "Returning by value and ownership"

    Returning by value does not necessarily give the caller ownership of the underlying data. The return type determines what the result owns.

    For example, a `std::string` owns its character sequence, while a `std::string_view` (C++17) provides a non-owning view of a character sequence. Similarly, `std::span` (C++20) provides a non-owning view of a contiguous sequence of objects.

    Returning a view by value does not copy the underlying data. The caller must ensure that the underlying sequence remains valid for as long as the view is used.

For a borrowed result, ask whether the lookup can fail. Every `Profile` contains a string, even if the string is empty, so `const std::string&` fits `name()`. A lookup such as `find_profile(id)` may find no match. Returning `const Profile*` lets it signal that outcome with `nullptr`, which callers must check before dereferencing.

Neither borrowed result transfers ownership. Document how long the result stays valid and what can invalidate it. If the caller needs an independent result, return an owning value such as `std::string`. To transfer exclusive ownership of a dynamically allocated object, consider `std::unique_ptr<T>`.

## Common pitfalls

- **Overloading on top-level `const`.** For a by-value parameter, the qualifier can restrict the local parameter object without changing the function type.
- **Assuming a pointer to const must be non-null.** Both `T*` and `const T*` can hold a null pointer value. State how the function handles it.
- **Expecting `std::move` to remove `const`.** For an object argument, the cast produces an xvalue and preserves cv-qualification. A conventional `T&&` move parameter cannot bind to a `const T` xvalue.
- **Returning `const T` to protect the caller's object.** The caller chooses the destination's qualification. A const-qualified class result can block move assignment.
- **Forcing a move on return.** Return an eligible local by name to preserve the opportunity for NRVO and implicit move.
- **Assuming a read-only result stays valid.** Document the owner and the operations that invalidate borrowed results. Read-only access alone guarantees neither ownership nor thread safety.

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

    The mutable lvalue selects `int&`. The const lvalue and the prvalue `3` select `const int&`.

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

## Quick reference

Assume `T` is an unqualified, non-array object type and the declarations refer to ordinary non-template functions.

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
- [`[dcl.fct]`](https://timsong-cpp.github.io/cppwp/n4861/dcl.fct) — Review how parameter types are adjusted when forming a function type.
- [`[over.ics.rank]`](https://timsong-cpp.github.io/cppwp/n4861/over.ics.rank) — Compare conversion sequences when more than one overload is viable.
- [`[class.copy.elision]`](https://timsong-cpp.github.io/cppwp/n4861/class.copy.elision) — Check when a named local is eligible for NRVO or implicit move.
- [`[expr.type]`](https://timsong-cpp.github.io/cppwp/n4861/expr.type) — Review cv-qualification adjustments for prvalues.
