---
title: "Const Member Functions and Shallow Constness"
description: "Understand const member functions, shallow constness, and safe access to object state in C++."
tags:
  - const
  - functions
  - pointers
---

# Const Member Functions and Shallow Constness

!!! info "Before you begin"

    - **Standard baseline:** C++17 / C++20
    - **Prerequisites:** Classes, member functions, pointers, references, and top-level versus low-level `const`.

A function named `inspect()` should probably not change the value it inspects. Yet the following program compiles, and the value changes even though the object is declared `const`.

```cpp
#include <iostream>

class Inspector {
    int* value_;

public:
    explicit Inspector(int& value) : value_(&value) {}

    void inspect() const {
        *value_ = 42;
    }
};

int main() {
    int value = 10;
    const Inspector inspector(value);
    inspector.inspect();
    std::cout << value << '\n';
}
```

Output:

```text
42
```

No cast, compiler extension, or undefined behavior is involved. The function cannot change the stored pointer, but it can change the non-const object reached through that pointer.

By the end of this tutorial, you will be able to:

- Explain what a trailing `const` means for a member function and its `this` pointer.
- Predict which member function overload is selected for a const or non-const object.
- Distinguish shallow constness from logical constness.
- Design accessors that preserve read-only access across indirection.
- Reuse a const overload safely without duplicating lookup logic.

Focus on overload resolution and indirect mutation first. The `const_cast` reuse pattern is useful when maintaining existing classes, but it is not required for every accessor.

## What a Const Member Function Promises

A trailing `const` qualifies a non-static member function. It restricts how that function accesses the object on which it was called.

```cpp
#include <iostream>

class Counter {
    int count_ = 0;

public:
    int value() const {
        return count_;
    }

    void increment() {
        ++count_;
    }
};

int main() {
    Counter counter;
    counter.increment();
    std::cout << counter.value() << '\n';

    const Counter fixed;
    std::cout << fixed.value() << '\n';
    // fixed.increment();  // Error: non-const member function.
}
```

Output:

```text
1
0
```

The `const` after `value()` is unrelated to its return type. The function returns an ordinary `int` by value, but accesses its receiver through a const-qualified path.

### The Type of `this`

Inside an ordinary non-static member function of class `T`, the type of the expression `this` depends on the function's cv-qualification.

| Member function | Type of `this` | Type of `*this` as an expression | `decltype(*this)` |
| --- | --- | --- | --- |
| `void f()` | `T*` | `T` lvalue | `T&` |
| `void f() const` | `const T*` | `const T` lvalue | `const T&` |

The following compile-time checks verify these types.

```cpp
#include <type_traits>

class Example {
public:
    void check() {
        static_assert(std::is_same_v<decltype(this), Example*>);
        static_assert(std::is_same_v<decltype(*this), Example&>);
    }

    void check() const {
        static_assert(std::is_same_v<decltype(this), const Example*>);
        static_assert(std::is_same_v<decltype(*this), const Example&>);
    }
};

int main() {
    Example object;
    object.check();
    const Example fixed;
    fixed.check();
}
```

This program compiles and produces no output.

!!! note "`this` is not a const pointer variable"

    The type of `this` in a const member function is `const T*`, not `const T* const`. The expression `this` is a pointer prvalue, not a modifiable pointer variable. Assigning to `this` is ill-formed in either kind of member function.

### Which Operations Are Allowed?

Within a const member function, ordinary non-mutable data members cannot be modified through `this`. The same restriction applies when calling another non-static member function on the current object: that function must be callable on a const receiver.

A useful mental model is a read-only access path to the receiver. Its boundary matters: the restriction does not freeze all memory reachable from that receiver, nor does it prevent changes through other valid aliases.

| Operation inside a const member function | Allowed? |
| --- | --- |
| Read an ordinary data member | Yes |
| Assign to an ordinary non-mutable data member | No |
| Call a const member function on `*this` | Yes |
| Call a non-const member function on `*this` directly | No |
| Modify a `mutable` member | Yes |
| Modify a non-const pointee through an `int*` member | Yes, if the target is valid and writable |
| Modify a static data member that is not const | Yes |

A static member function cannot have a trailing `const`: it has no `this` pointer.

## Const and Non-Const Overloads

Two non-static member functions can have identical names and parameter lists but different const qualifications. This differs from top-level `const` on a by-value parameter, which does not distinguish overloads.

```cpp
#include <iostream>

class Slot {
    int value_ = 10;

public:
    int& value() {
        std::cout << "non-const overload\n";
        return value_;
    }

    const int& value() const {
        std::cout << "const overload\n";
        return value_;
    }
};

int main() {
    Slot slot;
    slot.value() = 25;

    const Slot& view = slot;
    std::cout << view.value() << '\n';

    const Slot fixed;
    std::cout << fixed.value() << '\n';
    // view.value() = 30;  // Error: assignment through const reference.
}
```

Output:

```text
non-const overload
const overload
25
const overload
10
```

Overload resolution considers the implicit object argument as well as the explicit arguments. For these overloads, a non-const lvalue prefers the non-const version; a const lvalue can use only the const version.

| Receiver | Selected overload | Returned access |
| --- | --- | --- |
| `Slot slot` | `value()` | `int&` |
| `const Slot slot` | `value() const` | `const int&` |
| `const Slot& view = slot` | `value() const` | `const int&` |

The return types express the desired access policy, but they are not what makes the overloads distinct. The trailing `const` does that.

!!! tip "A const view is not a frozen snapshot"

    `view` refers to the same object as `slot`. Changes made through `slot` remain visible through `view`. Const qualification restricts the access path, not every alias to the object.

## Shallow Constness Across Indirection

Consider a class with an ordinary integer, a pointer, and a reference member. A const receiver restricts direct modification of its ordinary subobjects, but pointer and reference members can lead to other objects.

```cpp
#include <iostream>

class View {
    int local_ = 1;
    int* pointer_;
    int& reference_;

public:
    View(int& first, int& second)
        : pointer_(&first), reference_(second) {}

    void update() const {
        // local_ = 2;          // Error: const subobject.
        // pointer_ = nullptr;  // Error: const pointer subobject.
        *pointer_ = 20;         // OK: modifies the pointee.
        reference_ = 30;        // OK: modifies the referent.
    }
};

int main() {
    int first = 2;
    int second = 3;
    const View view(first, second);
    view.update();
    std::cout << first << ' ' << second << '\n';
}
```

Output:

```text
20 30
```

The distinction can be visualized as two separate objects connected by a pointer.

```text
const View object                 external int object
+----------------------+          +-----------------+
| pointer_ (read-only) |--------->| 20 (writable)   |
+----------------------+          +-----------------+
```

The pointer subobject is read-only through the const receiver. The pointee is not made const by that restriction.

A reference member is different from a pointer subobject: a reference is not an object and cannot be reseated in the first place. Const qualification of the containing object does not add const qualification to its referent.

### Compare Member Declarations

Assume each pointer is valid and each writable target is actually non-const.

| Member declaration | Reseat pointer through const receiver? | Write to target through const receiver? |
| --- | --- | --- |
| `int* p_` | No | Yes |
| `const int* p_` | No | No |
| `int* const p_` | No | Yes |
| `const int* const p_` | No | No |
| `int& r_` | Not applicable | Yes |
| `const int& r_` | Not applicable | No |

The first row is the classic shallow constness case. Through a const receiver, the stored `int*` behaves as a read-only pointer to a writable integer, not as a pointer to a const integer.

!!! warning "Constness does not establish lifetime or validity"

    A const member function can still dereference a null or dangling pointer. Such invalid accesses can cause undefined behavior. The examples use live external objects to isolate the constness rules.

### Smart Pointers Do Not Automatically Propagate Constness

Ownership and constness are separate concerns. A const `std::unique_ptr<int>` cannot transfer ownership or reset itself, but it can still provide writable access to its integer.

```cpp
#include <iostream>
#include <memory>

int main() {
    const auto owner = std::make_unique<int>(10);
    *owner = 50;
    std::cout << *owner << '\n';
    // owner.reset();  // Error: reset is non-const.
}
```

Output:

```text
50
```

`std::shared_ptr<T>` has a similar distinction. If the target must be read-only through the smart pointer, use an appropriate pointer-to-const type, such as `std::unique_ptr<const T>` or `std::shared_ptr<const T>`. Other writable aliases may still exist where the underlying object is non-const.

## Designing a Read-Only Interface

The compiler enforces language-level constness. The class designer decides what callers should be able to observe or modify.

Logical constness means that an operation preserves the object's abstract, externally meaningful state. For an owning container, changing an element usually changes that state. For a non-owning handle, modifying an external resource may be an intentional part of the contract.

### Avoid Leaking Writable Access

A const member function can legally return a writable reference to an external object. The following example demonstrates a potentially misleading interface.

```cpp
#include <iostream>

class Handle {
    int* value_;

public:
    explicit Handle(int& value) : value_(&value) {}

    int& get() const {
        return *value_;
    }
};

int main() {
    int value = 10;
    const Handle handle(value);
    handle.get() = 99;
    std::cout << value << '\n';
}
```

Output:

```text
99
```

This is well-defined. Whether it is a bug depends on whether a const `Handle` is intended to provide read-only access to the target.

### Propagate Constness at the Interface

If read-only access is part of the contract, provide paired accessors.

```cpp
#include <iostream>
#include <memory>

class Box {
    std::unique_ptr<int> value_ = std::make_unique<int>(10);

public:
    int& get() {
        return *value_;
    }

    const int& get() const {
        return *value_;
    }
};

int main() {
    Box box;
    box.get() = 25;

    const Box& view = box;
    std::cout << view.get() << '\n';
    // view.get() = 50;  // Error: read-only access.
}
```

Output:

```text
25
```

The smart pointer manages ownership, while the accessor overloads enforce the public access policy. The returned references remain valid only while the referred-to integer is alive.

If an interface should never provide writable access, a single const accessor returning `const T&` or `const T*` may be sufficient. Returning by value is another option when copying is appropriate and the returned value does not itself expose shared mutable state.

### `mutable` and Logical Constness

Sometimes a read-only operation needs to update implementation details, such as a cache. The `mutable` specifier permits a non-static data member to be modified even through a genuinely const object.

```cpp
#include <iostream>
#include <optional>

class Measurement {
    int value_;
    mutable std::optional<int> cached_double_;

public:
    explicit Measurement(int value) : value_(value) {}

    int doubled() const {
        if (!cached_double_) {
            cached_double_ = value_ * 2;
        }
        return *cached_double_;
    }
};

int main() {
    const Measurement measurement(21);
    std::cout << measurement.doubled() << '\n';
    std::cout << measurement.doubled() << '\n';
}
```

Output:

```text
42
42
```

For the demonstrated input, the cache changes but the logical measurement does not. In production, arithmetic range constraints and cache invalidation also need consideration.

!!! warning "Const does not mean thread-safe"

    Concurrent calls to `doubled()` on the same object can race when initializing the cache. Use appropriate synchronization when sharing mutable state across threads. A trailing `const` provides no automatic synchronization.

## Reusing the Const Overload

Paired accessors often need identical bounds checks, searches, or validation. Duplicating that logic creates a maintenance risk: one version may be fixed while the other retains a bug.

A common pattern is to implement the lookup in the const overload, then have the non-const overload delegate to it.

### Delegate with `std::as_const` and `const_cast`

```cpp
#include <array>
#include <cstddef>
#include <iostream>
#include <stdexcept>
#include <utility>

class Buffer {
    std::array<int, 3> data_{10, 20, 30};

public:
    const int& at(std::size_t index) const {
        if (index >= data_.size()) {
            throw std::out_of_range("Buffer index");
        }
        return data_[index];
    }

    int& at(std::size_t index) {
        return const_cast<int&>(std::as_const(*this).at(index));
    }
};

int main() {
    Buffer buffer;
    buffer.at(1) = 99;

    const Buffer& view = buffer;
    std::cout << view.at(1) << '\n';

    try {
        buffer.at(3);
    } catch (const std::out_of_range&) {
        std::cout << "Index out of range\n";
    }
}
```

Output:

```text
99
Index out of range
```

The delegation works in three steps:

1. `std::as_const(*this)` produces a const lvalue reference to the same `Buffer`; it does not copy the object.
2. `.at(index)` selects the const overload and performs the bounds check.
3. `const_cast<int&>` removes const qualification from the returned reference.

For an ordinary call on a non-const `Buffer`, the returned reference identifies an actual non-const element of `data_`. Restoring writable access is therefore valid.

### When Is the Cast Safe?

The non-const overload alone is not proof that the returned object is writable. The const overload must return a reference to an underlying object that is actually non-const whenever the writable accessor is used.

For example, the following non-runnable excerpt is a broken implementation:

```cpp
class Broken {
public:
    const int& get() const {
        static const int fallback = 0;
        return fallback;
    }

    int& get() {
        return const_cast<int&>(static_cast<const Broken&>(*this).get());
    }
};
```

The class definition is well-formed, but writing through the non-const overload's returned reference would modify a genuinely const object and cause undefined behavior. The cast itself is not the undefined behavior; the attempted modification is.

!!! danger "Do not reverse the delegation blindly"

    Having the const overload cast away the receiver's constness and invoke a mutating non-const implementation risks undefined behavior when the receiver is genuinely const. Prefer const-to-read-only lookup logic, and restore writable access only where the underlying object permits it.

### A Cast-Free Alternative

When the shared logic can be separated from the final access, a private helper is often easier to review.

```cpp
#include <array>
#include <cstddef>
#include <iostream>
#include <stdexcept>

class Buffer {
    std::array<int, 3> data_{10, 20, 30};

    std::size_t checked_index(std::size_t index) const {
        if (index >= data_.size()) {
            throw std::out_of_range("Buffer index");
        }
        return index;
    }

public:
    int& at(std::size_t index) {
        return data_[checked_index(index)];
    }

    const int& at(std::size_t index) const {
        return data_[checked_index(index)];
    }
};

int main() {
    Buffer buffer;
    buffer.at(0) = 80;
    const Buffer& view = buffer;
    std::cout << view.at(0) << '\n';
}
```

Output:

```text
80
```

Both overloads reuse the bounds check while allowing the compiler to enforce the correct reference type. Prefer this approach when the shared logic can be extracted cleanly. C++23 explicit object parameters offer another way to reduce overload duplication, but are outside this tutorial's baseline.

## Common Pitfalls

| Mistake | Consequence | Better approach |
| --- | --- | --- |
| Forgetting trailing `const` on an observer | Cannot call it on a const receiver | Qualify read-only member functions |
| Assuming const recursively freezes pointees | Unexpected indirect mutation | Specify target access explicitly |
| Returning `T&` from a const accessor unintentionally | Writable access escapes | Return `const T&` or a suitable value |
| Assuming smart pointers propagate constness | Writable owned data remains accessible | Use paired accessors or pointer-to-const types |
| Casting away constness without checking the target | Possible undefined behavior on modification | Verify the actual target or avoid the cast |
| Treating const as a lifetime or concurrency guarantee | Dangling references or data races | Manage lifetime and synchronization separately |

## Self-Check

### Exercise 1: Which Overload Wins?

Predict the output.

```cpp
#include <iostream>

struct Item {
    void show() { std::cout << "A\n"; }
    void show() const { std::cout << "B\n"; }
};

int main() {
    Item item;
    const Item& view = item;
    item.show();
    view.show();
}
```

??? note "Solution"

    ```text
    A
    B
    ```

    The first call uses a non-const receiver. The second uses a const reference, even though both calls refer to the same underlying object.

### Exercise 2: Compile or Not?

Which commented statements can be uncommented independently?

```cpp
struct State {
    int* p;
    int n;
    mutable int hits = 0;

    void test() const {
        // p = nullptr;  // A
        // *p = 7;       // B
        // n = 8;        // C
        // ++hits;       // D
    }
};

int main() {
    int target = 1;
    const State state{&target, 2};
    state.test();
}
```

??? note "Solution"

    B and D compile and execute with defined behavior for this program. B modifies the live external integer, and D modifies a `mutable` member. A and C are ill-formed because they attempt to modify ordinary subobjects through a const receiver.

### Exercise 3: Fix the Interface

The following runnable program allows modification through a const handle. Change the interface so that non-const handles provide writable access and const handles provide read-only access.

```cpp
struct Handle {
    int* p;
    int& get() const { return *p; }
};

int main() {
    int value = 1;
    const Handle handle{&value};
    handle.get() = 9;
}
```

??? note "Solution"

    ```cpp
    class Handle {
        int* p_;

    public:
        explicit Handle(int& value) : p_(&value) {}
        int& get() { return *p_; }
        const int& get() const { return *p_; }
    };

    int main() {
        int value = 1;
        Handle handle(value);
        handle.get() = 9;
        const Handle& view = handle;
        // view.get() = 10;  // Error: read-only reference.
    }
    ```

    Making the pointer private is also important: otherwise callers could bypass the accessor and write through the public pointer member. The external integer remains writable through its original name.

### Exercise 4: Is the Cast Safe?

Consider this non-runnable excerpt. What happens if a caller executes `object.get() = 2;` on a non-const `Example`?

```cpp
#include <utility>

class Example {
    const int value_ = 1;

public:
    const int& get() const { return value_; }
    int& get() {
        return const_cast<int&>(std::as_const(*this).get());
    }
};
```

??? note "Solution"

    The assignment is well-formed but causes undefined behavior. The member `value_` is declared const even when the enclosing `Example` is non-const. Remove the writable overload if the member must remain immutable, or change the member's declaration if writable access is genuinely part of the design.

## Takeaways and Cheat Sheet

- A trailing `const` restricts access through the implicit object argument.
- Constness does not automatically propagate through pointers, references, or smart pointers.
- A read-only interface should preserve the intended access policy, not merely compile.
- Reuse shared accessor logic without casts when practical; use `const_cast` only with a verified writable target.

| Syntax | Meaning |
| --- | --- |
| `T* this` (type notation) | Receiver access in a non-const member function |
| `const T* this` (type notation) | Receiver access in a const member function |
| `T& get()` | Writable reference accessor |
| `const T& get() const` | Read-only reference accessor |
| `std::as_const(obj)` | Const lvalue view of the same object |
| `mutable T member` | Member may be modified through a const receiver |
| `const_cast<T&>(ref)` | Removes const qualification; does not make a genuinely const object writable |

The key question in a code review is not merely whether a function is declared `const`. Ask which object is protected, which access paths remain writable, and whether those paths match the class's intended contract.
