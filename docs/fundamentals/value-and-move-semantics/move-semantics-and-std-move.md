---
title: "Move Semantics and std::move"
description: "Understand rvalue references, resource transfer, and what std::move actually does in modern C++."
tags:
  - references
  - move-semantics
---

# Move Semantics and `std::move`

!!! info "Before you begin"

    - **Standard baseline:** C++17 / C++20
    - **Prerequisites:** Lvalues, rvalues, references, constructors, and basic RAII.
    - **Scope:** This tutorial focuses on non-const rvalue references and `std::move`. Template argument deduction and forwarding references are a separate topic.

Why does this line compile, and what happens to `source` afterward?

```cpp
#include <iostream>
#include <string>
#include <utility>

int main() {
    std::string source = "Ada";
    std::string destination = std::move(source);

    std::cout << destination << '\n';
}
```

The destination receives the string's value. A move can transfer an allocated buffer instead of copying every character, although small-string optimizations and implementation details mean the exact mechanism can vary. The source object still exists, but its value is not guaranteed to be empty.

That distinction is the heart of move semantics: **the resource can change owners while the original object remains alive.**

## What you'll learn

- Understand what a non-const rvalue reference (`T&&`) can bind to.
- Distinguish a move constructor from a move assignment operator.
- Explain why `std::move` is a cast, not a resource-transfer operation.
- Predict when moving is possible, when copying is selected, and what state the source is left in.
- Avoid moving from `const` objects and writing unnecessary `std::move` in return statements.

## The mental model: transfer ownership, not object existence

A resource-owning object often manages something more expensive or constrained than the object itself:

- Dynamically allocated memory.
- A file descriptor or socket handle.
- A lock or another exclusive system resource.
- A resource managed by a library handle.

Copying such an object may require duplicating the resource. Moving can instead transfer ownership to another object.

Think of a resource as having an owner. A move operation changes which object owns it; it does not automatically destroy the source object or relocate the source object's identity. The source remains a live C++ object and must still be safe to destroy.

!!! note "Where the ownership analogy stops"

    The C++ language does not automatically transfer every resource when an object is moved. The type's move constructor or move assignment operator defines what happens. A move may transfer a handle, copy a few scalar fields, or perform some other operation. `std::move` itself does not execute that transfer.

## Non-const rvalue references

### What `T&&` means

For an ordinary, non-template declaration such as:

```cpp
void consume(std::string&& value);
```

`std::string&&` is a non-const rvalue reference. It can bind to an rvalue expression, which means an xvalue or a prvalue. It cannot bind directly to an ordinary lvalue.

| Expression | Value category | Binds to `T&&`? |
| --- | --- | --- |
| `name`, where `name` is a named `std::string` | lvalue | No |
| `std::move(name)` | xvalue | Yes |
| `std::string{"Ada"}` | prvalue | Yes |
| `make_string()`, where the function returns `std::string` by value | prvalue | Yes |

The distinction is about the expression, not whether the object has a name somewhere in the program.

```cpp
#include <iostream>
#include <string>
#include <utility>

void consume(std::string&& value) {
    std::cout << "Received an rvalue reference\n";
}

int main() {
    std::string name = "Ada";

    // consume(name);                 // Compile-time error: name is an lvalue.
    consume(std::move(name));         // OK: std::move(name) is an xvalue.
    consume(std::string{"Grace"});    // OK: the temporary is a prvalue.
}
```

A template parameter written as `T&&` can follow different deduction rules and may be a forwarding reference. That topic is separate from the ordinary rvalue-reference parameter discussed here.

### Move construction and move assignment

A class commonly provides two operations for taking resources from an rvalue:

```cpp
// Declaration excerpt; not a standalone program.
class T {
public:
    T(T&& other);             // Move constructor
    T& operator=(T&& other);  // Move assignment operator
};
```

They serve different situations:

- **Move construction** creates a new object using resources owned by another object.
- **Move assignment** transfers resources into an object that already exists. The destination must also deal correctly with any resource it already owns.

A typical move operation transfers the resource and leaves the source in a **valid but unspecified state**.

That phrase has two parts:

- **Valid:** The object still satisfies its type's invariants. It can be destroyed and can be assigned a new value.
- **Unspecified:** The type does not promise a particular value for the object's observable state after the move.

Do not assume that every moved-from object is empty, null, or equal to its default-constructed state. Those guarantees depend on the specific type.

!!! tip "A practical rule"

    After moving from an object, destroy it or assign it a new value before relying on its previous contents. If you need to inspect it, use only operations that are valid for the type's moved-from state; do not assume its old value survived.

## What `std::move` actually does

### It casts; it does not move

`std::move` is a standard-library utility declared in `<utility>`. Its job is to make an expression usable as an rvalue for overload resolution.

Conceptually, it casts its argument to an rvalue reference to the same underlying type. For a non-const object, the result is an xvalue. It does not allocate memory, copy bytes, transfer a file descriptor, or call a move constructor by itself.

The actual resource transfer happens only if the selected constructor or assignment operator implements it.

```cpp
#include <iostream>
#include <string>
#include <utility>

void inspect(const std::string&) {
    std::cout << "const lvalue-reference overload\n";
}

void inspect(std::string&&) {
    std::cout << "rvalue-reference overload\n";
}

int main() {
    std::string name = "Ada";

    inspect(name);
    inspect(std::move(name));
    inspect(std::string{"Grace"});
}
```

Expected output:

```text
const lvalue-reference overload
rvalue-reference overload
rvalue-reference overload
```

The first call passes an lvalue, so the `const std::string&` overload is selected. The second call turns the expression into an xvalue, making the `std::string&&` overload viable. The third call passes a prvalue, which can also bind to `std::string&&`.

This example demonstrates overload selection; it does not transfer a resource because neither overload performs a move.

### A named rvalue-reference variable is an lvalue expression

A subtle rule catches many developers: **a named variable is an lvalue expression, even when its declared type is `T&&`.**

```cpp
// Function excerpt; not a standalone program.
#include <string>
#include <utility>

void consume(std::string&& incoming) {
    std::string owned = std::move(incoming);
}
```

Inside `consume`, the expression `incoming` is an lvalue because it is a named variable. The second `std::move` is what allows `owned` to be initialized through the move constructor.

This is why move constructors and move assignment operators commonly apply `std::move` to their named rvalue-reference parameters when transferring their members.

## A move-only resource-owning type

The following `Buffer` owns a dynamically allocated integer array. Its move operations transfer the `std::unique_ptr` and reset the source size to zero.

```cpp
#include <cstddef>
#include <iostream>
#include <memory>
#include <utility>

class Buffer {
public:
    explicit Buffer(std::size_t size)
        : data_(std::make_unique<int[]>(size)), size_(size) {}

    Buffer(const Buffer&) = delete;
    Buffer& operator=(const Buffer&) = delete;

    Buffer(Buffer&& other) noexcept
        : data_(std::move(other.data_)),
          size_(std::exchange(other.size_, 0)) {}

    Buffer& operator=(Buffer&& other) noexcept {
        if (this != &other) {
            data_ = std::move(other.data_);
            size_ = std::exchange(other.size_, 0);
        }

        return *this;
    }

    std::size_t size() const noexcept {
        return size_;
    }

    int& operator[](std::size_t index) noexcept {
        return data_[index];
    }

private:
    std::unique_ptr<int[]> data_;
    std::size_t size_;
};

int main() {
    Buffer source(3);
    source[0] = 10;
    source[1] = 20;
    source[2] = 30;

    Buffer destination(std::move(source));

    std::cout << destination.size() << ' '
              << destination[0] << '\n';
    std::cout << source.size() << '\n';

    Buffer another(1);
    another[0] = 99;
    another = std::move(destination);

    std::cout << another.size() << ' '
              << another[0] << '\n';
    std::cout << destination.size() << '\n';
}
```

Expected output:

```text
3 10
0
3 10
0
```

Follow the two operations:

1. `Buffer destination(std::move(source));` invokes the move constructor. The `unique_ptr` transfers ownership of the array, and `std::exchange` gives `source.size_` the value `0`.
2. `another = std::move(destination);` invokes move assignment. The destination's previous array is released by `unique_ptr` assignment, then it takes ownership of the array from `destination`.

This class deliberately chooses an empty moved-from state (`size() == 0`). That is a guarantee made by this `Buffer` implementation, not a universal guarantee of move semantics.

The self-assignment check also prevents the operation from resetting the size when an object is move-assigned to itself. A type's move assignment operator must preserve its invariants even in that case.

!!! note "Why the operations are `noexcept`"

    These move operations use `std::unique_ptr` with its default deleter and a scalar size. Those transfers do not throw, so the operations can be declared `noexcept`. Only mark move operations `noexcept` when that promise is true. Some standard-library operations can prefer copying over a potentially throwing move when copying is available and needed to preserve an exception guarantee.

## Common edge cases

### Moving from a `const` object usually copies

`std::move` does not remove `const`. Moving a const lvalue produces a `const T&&`, not a mutable `T&&`.

A conventional move constructor has the signature `T(T&&)`. It cannot bind to `const T&&`, because doing so would discard `const`. If a copy constructor taking `const T&` is available, it can bind to the expression instead.

```cpp
#include <iostream>
#include <string>
#include <utility>

int main() {
    const std::string source = "Ada";
    std::string destination = std::move(source);

    std::cout << destination << '\n';
}
```

This compiles, but `std::string` is copied here: its ordinary move constructor takes `std::string&&`, while the expression has type `const std::string&&`. The copy constructor taking `const std::string&` is viable.

A class could define an unusual `T(const T&&)` overload, but that is not the conventional resource-stealing move constructor. In most designs, moving from a const object does not provide the intended performance benefit.

### Do not keep relying on the old value

```cpp
#include <string>
#include <utility>

int main() {
    std::string source = "Ada";
    std::string destination = std::move(source);

    // source is valid, but its value is unspecified.
    source = "Grace";  // Safe: assign a new value before relying on it.
}
```

The move construction may leave `source` empty, but portable code must not depend on that unless the specific type documents it. The operation that may change the source is the selected move constructor or assignment operator—not the `std::move` cast itself.

### Do not write `return std::move(local)` by habit

When returning a local automatic variable by value, prefer the ordinary return statement:

```cpp
#include <string>

std::string make_name() {
    std::string local = "Ada";
    return local;
}
```

The compiler may apply named return value optimization (NRVO), constructing the result directly in the caller's destination. If NRVO is not performed, modern C++ rules allow an eligible local variable to be moved from.

Writing `return std::move(local);` changes the return expression into an xvalue rather than the name of the local variable. That generally prevents NRVO and is usually unnecessary; it can make the return less efficient.

## Common pitfalls and engineering habits

- **Treating `std::move` as an instruction to transfer bytes:** It is a cast. The selected operation determines whether and how resources are transferred.
- **Assuming every move is cheaper than a copy:** A move may copy scalar state, perform other work, or fall back to copying if no move operation is viable.
- **Using an object as though its old value survived:** A moved-from object is valid but has an unspecified state unless its type documents a stronger guarantee.
- **Moving from `const` and expecting the usual move constructor:** `std::move(const_object)` produces `const T&&`, which normally cannot bind to `T(T&&)`.
- **Moving too early:** If the current scope still needs an object's value, do not move from it until that use is complete.
- **Adding `std::move` to every return statement:** Return eligible local variables by name and let NRVO or implicit move rules do their work.
- **Forgetting that named rvalue-reference parameters are lvalues:** Use `std::move(parameter)` when the function intends to transfer from that parameter.

## Self-check

### Exercise 1: Which calls compile?

```cpp
#include <string>
#include <utility>

void consume(std::string&& value) {}

int main() {
    std::string name = "Ada";

    // A: consume(name);
    // B: consume(std::move(name));
    // C: consume(std::string{"Grace"});
}
```

??? note "Solution"

    - **A:** Does not compile. `name` is a named lvalue and cannot bind to `std::string&&`.
    - **B:** Compiles. `std::move(name)` is an xvalue.
    - **C:** Compiles. The temporary string is a prvalue and can bind to `std::string&&`.

### Exercise 2: Does this necessarily move the string?

```cpp
#include <string>
#include <utility>

int main() {
    const std::string source = "Ada";
    std::string destination = std::move(source);
}
```

??? note "Solution"

    No. The expression is a `const std::string&&`. The ordinary `std::string(std::string&&)` move constructor cannot bind to it, so the copy constructor taking `const std::string&` is selected.

### Exercise 3: Find the return-value problem

```cpp
#include <string>
#include <utility>

std::string make_name() {
    std::string local = "Ada";
    return std::move(local);
}
```

??? note "Solution"

    Return the local by name:

    ```cpp
    #include <string>

    std::string make_name() {
        std::string local = "Ada";
        return local;
    }
    ```

    `return local;` permits NRVO. If NRVO is not performed, the language can implicitly move from an eligible local variable. Adding `std::move` is usually redundant and can prevent NRVO.

## Quick reference

| Expression or operation | Meaning |
| --- | --- |
| `T&&` in an ordinary, non-template parameter | Non-const rvalue reference |
| `std::move(value)` | Casts `value` to an xvalue; does not itself transfer a resource |
| `T(T&&)` | Move constructor |
| `T& operator=(T&&)` | Move assignment operator |
| Moved-from standard-library object | Valid but generally in an unspecified state, unless otherwise specified |
| `std::move(const_value)` | Produces `const T&&`; usually selects copying rather than the conventional move operation |
| `return local;` | Allows NRVO and implicit move where applicable |

Keep these rules in mind when reviewing move-aware code:

- Check the value category of the expression, not only the declared type of the variable.
- Treat `std::move` as a cast that enables overload resolution, not as the operation that moves resources.
- Define and preserve a valid post-move state for every resource-owning type.
- Do not use a moved-from object's previous value unless the type explicitly guarantees it.
- Prefer `return local;` for eligible local variables returned by value.
