---
title: "Move Semantics and std::move"
description: "Trace ownership through move construction and move assignment, reuse moved-from objects safely, and decide when a class needs custom move operations."
tags:
  - references
  - move semantics
---

# Move Semantics and `std::move`

!!! info "Before you begin"

    - **Standard baseline:** C++17 / C++20
    - **Prerequisites:** References, constructors, and basic RAII. For a refresher on xvalues and named references, see [Value Categories and Value Semantics](value-categories-and-value-semantics.md).

Both lines marked below use `std::move`. Which one leaves `source` empty?

```cpp
#include <cassert>
#include <memory>
#include <utility>

int main() {
    auto source = std::make_unique<int>(42);
    int* original = source.get();

    auto&& alias = std::move(source);       // A
    assert(source.get() == original);

    auto owner = std::move(alias);          // B
    assert(source == nullptr);
    assert(owner.get() == original);
    assert(*owner == 42);
}
```

**Line B transfers ownership.** The same `int` still lives at the same address. What changed is which `std::unique_ptr` will delete it.

## What `std::move` enables

`std::move` is a cast provided by `<utility>`. Applied to an object, it produces an xvalue referring to that object. The operation that receives the xvalue determines what happens next.

- **Line A** binds a reference. `alias` and `source` name the same smart pointer. No second smart pointer exists yet.
- **Line B** constructs a new smart pointer. The expression `alias` is an lvalue, so `std::move(alias)` lets the constructor take ownership. The move constructor of `std::unique_ptr` leaves the original pointer null.

If you replace line B with `auto owner = alias;`, the compiler tries to copy the smart pointer. That fails because `std::unique_ptr` prohibits copying. With a copyable type such as `std::string`, the same omission can silently produce a copy.

## Move construction and move assignment

The destination's lifetime determines which operation runs. Even when a declaration uses `=`, it initializes a new object.

```cpp
#include <cassert>
#include <memory>
#include <utility>

int main() {
    auto source = std::make_unique<int>(42);
    auto first = std::move(source);          // Move construction

    auto second = std::make_unique<int>(7);
    second = std::move(first);               // Move assignment

    assert(!source && !first);
    assert(*second == 42);
}
```

| After this step | Owner of `42` | What happened to `7`? |
| --- | --- | --- |
| Construct `first` | `first` | It has yet to be allocated. |
| Construct `second` | `first` | `second` owns it. |
| Assign to `second` | `second` | `second` deleted it during assignment. |

A move constructor such as `T(T&&)` starts with a new destination. A move assignment operator such as `T& operator=(T&&)` must also account for the destination's existing resources. Here, `std::unique_ptr` handles that cleanup automatically.

## What can you do with the source?

The source object remains alive. **Its type determines what you can rely on after the move.** Unless specified otherwise, moved-from standard-library objects are in a *valid but unspecified state*. Their invariants still hold, and you can call operations whose preconditions are satisfied.

| Source after a move to a distinct object | What you can rely on | Safe next step |
| --- | --- | --- |
| `std::unique_ptr<int> p` | `p.get() == nullptr` | Assign a new pointer before dereferencing it. |
| `std::string s` | Its contents are unspecified. | Call `s.empty()` before using `s.front()`, or assign a new value. |
| A user-defined type | Its own documented guarantees | Check the type's contract before reusing it. |

If you still need the original value, finish using it before the move or make a copy when the type permits one. For example, log a message before moving it into a queue. Checking that the source string is nonempty afterward cannot tell you whether it still holds the original message.

## When does a class need custom move operations?

Start with the compiler-generated operations when each member can manage its own state independently. A class that stores its elements in a single `std::vector<int>` can get its size from the vector, so there is no separate count to maintain.

Now consider a `Buffer` that stores an owning pointer and a separate count. Its contract promises that every index below `size()` refers to an accessible element. A defaulted move handles the members independently.

| Member | Effect of a defaulted move | Source after moving a three-element buffer |
| --- | --- | --- |
| `std::unique_ptr<int[]> data_` | Transfers the array | Null |
| `std::size_t size_` | Copies the count | `3` |

The source would report three accessible elements despite having no storage. To preserve the contract, this implementation gives the source a size of zero whenever it transfers the array.

```cpp
#include <cassert>
#include <cstddef>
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

    std::size_t size() const noexcept { return size_; }

    int& operator[](std::size_t index) noexcept {
        return data_[index];
    }

private:
    std::unique_ptr<int[]> data_;
    std::size_t size_;
};

int main() {
    Buffer source(3);
    source[0] = 42;

    Buffer first(std::move(source));
    assert(source.size() == 0);
    assert(first.size() == 3 && first[0] == 42);

    Buffer second(1);
    second = std::move(first);
    assert(first.size() == 0);
    assert(second.size() == 3 && second[0] == 42);
}
```

The two member operations serve different purposes. `std::move(other.data_)` lets the destination's smart pointer take the array. `std::exchange(other.size_, 0)` returns the old count and writes zero into the source. Writing `std::move(other.size_)` would leave that count unchanged.

During assignment, the smart pointer releases the destination's previous array. The `this != &other` check makes self-move assignment a no-op for this class. Both move operations are `noexcept` because the smart pointer transfer and the integer operations used here cannot throw.

## Self-check

### Exercise 1: Does the caller lose ownership?

```cpp
#include <memory>
#include <utility>

void save_if_ready(std::unique_ptr<int>&& incoming, bool ready,
                   std::unique_ptr<int>& slot) {
    if (ready) {
        slot = std::move(incoming);
    }
}

int main() {
    auto job = std::make_unique<int>(42);
    std::unique_ptr<int> slot;
    save_if_ready(std::move(job), false, slot);
}
```

Who owns the integer after the call? What changes if `incoming` is passed by value instead?

??? note "Solution"

    With the reference parameter, `job` still owns the integer. The call binds `incoming` to `job`, and the false branch skips the assignment.

    With a by-value parameter, the move constructor transfers ownership from `job` to `incoming` before the function body runs. When `ready` is false, the parameter deletes the integer on destruction. In both versions, `slot` stays empty.

### Exercise 2: Which assertion catches the bug?

Suppose only the move assignment operator of `Buffer` changes. It now uses `size_ = std::move(other.size_);`. Which assertion in the example fails, and why might a test that checks only the destination miss the bug?

??? note "Solution"

    `assert(first.size() == 0)` fails. The destination receives the correct count of three, but the source retains the same count after giving up its array. A test of `second` alone would pass.

## Quick reference

| Situation | What to do |
| --- | --- |
| A destination can take a named object's value | Use `std::move(value)` at the point where you can give up that value. |
| The source is `const` | Expect a copy or a compile error with conventional move operations. `std::move` preserves `const`. |
| Returning an eligible local by value | Write `return local;` to allow NRVO or implicit move. |
| Reusing a moved-from object | Rely on the type's guarantees or assign a fresh value first. |
| Implementing a move | Check the invariants of both objects and account for any resource the destination already owns. |

For examples of how `const` and return-value optimization affect constructor selection, see [Const in Function Parameters and Return Types](../qualifiers-and-mutability/const-in-functions-and-returns.md#returning-const-by-value).
