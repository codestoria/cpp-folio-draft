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
    - **Prerequisites:** References, constructors, and basic RAII. For a refresher on xvalues and named references, see [Expression Types and Value Categories](expression-types-and-value-categories.md).

Both marked lines use `std::move`. Which one leaves `source` empty?

```cpp
#include <cassert>
#include <memory>
#include <utility>

int main() {
    auto source = std::make_unique<int>(42);
    int* original = source.get();

    auto&& alias = std::move(source);  // A
    assert(source.get() == original);

    auto owner = std::move(alias);  // B
    assert(source == nullptr);
    assert(owner.get() == original);
    assert(*owner == 42);
}
```

Look at what each line creates.
Line A creates a reference to the existing smart pointer.
Line B initializes a separate smart pointer, transferring ownership from `source` to `owner`.

The integer itself stays at the same address throughout. What changes is which `std::unique_ptr` is responsible for deleting it.

[![Line A binds alias to source. Line B transfers ownership of the same integer to owner and leaves source null.][std-move-reference-cast-vs-transfer]][std-move-reference-cast-vs-transfer]

[std-move-reference-cast-vs-transfer]: ../../assets/figures/fundamentals/value-and-move-semantics/move-semantics-and-std-move/std-move-reference-cast-vs-transfer.jpg

??? info "Mental model: value categories vs. resource transfer"

    `std::move` changes only the value category of an expression. It does not alter the state of the object itself.

    Separate two questions:

    - Does the expression's value category allow a move overload to be chosen?
    - What does that chosen constructor or assignment operator actually do?

    In the opening example, line A only binds a reference to `source`, whereas line B runs `std::unique_ptr`'s move constructor to transfer ownership.

## What you'll learn

- Distinguish an rvalue cast from an actual move operation.
- Trace ownership through move construction and move assignment.
- Reuse moved-from objects without assuming their previous values.
- Decide when defaulted move operations preserve a class invariant.
- Explain how `noexcept` affects element relocation in `std::vector`.

## What exactly does `std::move` do?

`std::move` is a function template provided by `<utility>`.
For object arguments, it produces an xvalue that designates the same object, preserving its cv-qualification.
This allows overload resolution to consider operations that accept rvalue references.

Its essential implementation is equivalent to the following (under the C++17 / C++20 baseline):

```cpp
// Implementation excerpt (not a standalone program).
#include <type_traits>

template <typename T>
constexpr std::remove_reference_t<T>&& move_cast(T&& value) noexcept {
    return static_cast<std::remove_reference_t<T>&&>(value);
}
```

`std::remove_reference_t<T>` removes any reference from the deduced type before `&&` is added.
It does not remove `const`.
There is no resource-transfer logic in the function body.
The operation that receives the result determines whether anything is copied, moved, or left unchanged.

### Reference binding is not resource transfer

Return to the two lines in the opening example:

- **Line A** binds a reference. `alias` and `source` name the same smart pointer. No second smart pointer exists yet.
- **Line B** constructs a new smart pointer. The expression `alias` is an lvalue, so `std::move(alias)` lets the constructor take ownership. The move constructor of `std::unique_ptr` leaves `source` null. The raw pointer `original` still points to the integer.

If you replace line B with `auto owner = alias;`, the compiler tries to copy the smart pointer.
That fails because `std::unique_ptr` prohibits copying.
With a copyable type such as `std::string`, the same omission can silently produce a copy.

For a fixed, non-const object type `T`, an ordinary `T&&` can bind to an rvalue of type `T` but not directly to an lvalue of that type.
A `const T&` can bind to both.
In line A, you could spell out the reference type as `std::unique_ptr<int>&&`.

!!! note "A named rvalue reference used as an expression is an lvalue"

    The declared type of `alias` is `std::unique_ptr<int>&&`, but the expression `alias` is an lvalue.
    The same distinction applies to a named `T&&` function parameter. Use `std::move` when passing a named object to an operation that may consume it. When forwarding a deduced `T&&` parameter named `arg`, use `std::forward<T>(arg)` to preserve the caller's choice of lvalue or rvalue.

### Moving from a const object

```cpp
#include <iostream>
#include <utility>

struct Item {
    Item() = default;
    Item(const Item&) { std::cout << "copy\n"; }
    Item(Item&&) { std::cout << "move\n"; }
};

int main() {
    Item source;
    const Item fixed;

    Item first = std::move(source);
    Item second = std::move(fixed);
}
```

Output:

```text
move
copy
```

The first cast produces an `Item` xvalue, which can bind to `Item&&`.
The second produces a `const Item` xvalue, which cannot bind to a non-const `Item&&`.
The copy constructor accepts `const Item&`, so it is selected instead.

If copying is unavailable, as with `std::unique_ptr`, moving from a const source in this way can fail to compile.

!!! info "A move is not necessarily cheaper than a copy"

    Move operations are defined by the type.
    Transferring a smart pointer can be inexpensive because the owned allocation stays where it is.
    Moving a scalar such as `int` simply copies its value, and some class types also copy part or all of their state during a move.
    The cast itself guarantees neither a resource transfer nor a particular complexity.

## Move construction and move assignment

Start by asking whether the destination already exists. Initializing a new object and assigning to an existing object are different operations, even if both expressions contain `=`.

| Operation | Typical signature | Destination |
| --- | --- | --- |
| Move construction | `T(T&&)` | A new object being initialized |
| Move assignment | `T& operator=(T&&)` | An existing object whose state is replaced |

Trace the two allocations in the following example. Which smart pointer owns each integer after every step?

```cpp
#include <cassert>
#include <memory>
#include <utility>

int main() {
    auto source = std::make_unique<int>(42);
    auto first = std::move(source);  // Move construction

    auto second = std::make_unique<int>(7);
    second = std::move(first);  // Move assignment

    assert(!source && !first);
    assert(*second == 42);
}
```

| After this step | Owner of `42` | What happened to `7`? |
| --- | --- | --- |
| Construct `first` | `first` | It has yet to be allocated. |
| Construct `second` | `first` | `second` owns it. |
| Assign to `second` | `second` | `second` deleted it during assignment. |

The declaration `auto first = std::move(source);` invokes a move constructor, not a move assignment operator.
There is no previous resource in `first` to release.
By contrast, `second = std::move(first);` assigns to an existing owner, so its previous integer must be accounted for.
Here, `second` takes the pointer from `first` and deletes the integer that held `7`. The destination object itself stays alive.

[![Move construction transfers 42 to first. Move assignment transfers 42 to second and deletes the integer holding 7.][move-construction-vs-assignment]][move-construction-vs-assignment]

[move-construction-vs-assignment]: ../../assets/figures/fundamentals/value-and-move-semantics/move-semantics-and-std-move/move-construction-vs-assignment.jpg

!!! warning "Moving does not end the source object's lifetime"

    After both operations, `source` and `first` are still live smart pointer objects.
    They no longer own an integer, but their destructors will still run normally when they leave scope.

## What can you do with the source?

After a successful move, the source object remains alive. **Its type determines what you can rely on after the move.**
Unless specified otherwise, moved-from standard-library objects are in a *valid but unspecified state*.
Their invariants still hold, and you can call operations whose preconditions are satisfied.

| Source after a move to a distinct object | What you can rely on | Safe next step |
| --- | --- | --- |
| `std::unique_ptr<int> p` | `p.get() == nullptr` | Assign a new pointer before dereferencing it. |
| `std::string s` | Its contents are unspecified. | Use `s.front()` only if `!s.empty()`, or assign a new value. |
| A user-defined type | Its own documented guarantees | Check the type's contract before reusing it. |

??? info "Mental model: valid state vs. known value"

    A valid but unspecified state is not an invalid or dangling object.
    The object's invariants still hold, but its exact value need not be specified.

    A moved-from string may be empty or nonempty.
    You can query its size, clear it, or assign another string to it.
    You cannot assume that it still contains the original text, or call `front()` without establishing that it is nonempty.

    Some types provide stronger guarantees.
    A `std::unique_ptr` moved into a distinct owner is guaranteed to become null.
    Do not generalize that guarantee to every movable type.

### Finish reading before you move

Suppose a queue and an audit log both need the same message.
If you move the message into the queue first, you can no longer rely on its contents when you write the log.
Copy the message for the log while its contents are known, then move it into the queue.

```cpp
#include <cassert>
#include <string>
#include <utility>
#include <vector>

int main() {
    std::vector<std::string> audit, queue;
    std::string message = "ready";

    audit.push_back(message);
    queue.push_back(std::move(message));

    assert(audit.front() == "ready" && queue.front() == "ready");
}
```

## Returning local objects by value

### Return an eligible local by name

In a function returning `std::string` by value, return the local string by name.

```cpp
// Function excerpt.
#include <string>

std::string make_message() {
    std::string message = "ready";
    return message;
}
```

Here `return message;` permits **named return value optimization (NRVO)**.
The compiler can construct `message` directly in the result's storage.
If it skips NRVO, implicit move lets the string's move constructor take over.

In C++17 and C++20, `return std::move(message);` loses that opportunity because NRVO requires the operand to name the local variable directly.
If the local and return types differ beyond cv-qualification, NRVO is already unavailable.
An eligible local can still benefit from implicit move when constructing the result through a conversion.

| Return expression | C++17 / C++20 behavior for an eligible non-const local `T` |
| --- | --- |
| `return local;` | Permits NRVO; otherwise implicit move is considered. |
| `return std::move(local);` | Prevents NRVO; initialization proceeds from an xvalue. |
| `return T{};` | The prvalue initializes the result object directly when the cv-unqualified types match. |

!!! note "NRVO is not guaranteed copy elision"

    NRVO is optional, even in C++17 and C++20.
    Returning a matching prvalue such as `T{}` follows different rules: the result is constructed directly without requiring a separate temporary to be moved from.
    Do not add `std::move` merely to force a move that may not be needed.

## When does a class need custom move operations?

### Rule of Zero and Rule of Five

The **Rule of Zero** recommends letting members manage their own resources so the enclosing class needs no custom destructor, copy operations, or move operations.
For example, a class that stores its elements in a single `std::vector<int>` can query the vector's size directly.

The **Rule of Five** applies when a class needs to manage a resource or preserve an invariant itself.
Consider all five special member functions together. Decide which to implement, explicitly default, or delete.
A class that owns an exclusive handle might close it in the destructor, prohibit copying, and transfer the handle in both move operations.

### Which moves does the compiler declare?

Each row assumes the listed declaration is the only one you supply among the five.
Both `= default` and `= delete` count as user declarations, even for a destructor such as `~T() = default;`.

| User declaration | Move constructor | Move assignment |
| --- | --- | --- |
| None of the five | Implicitly declared | Implicitly declared |
| Destructor | Suppressed | Suppressed |
| Copy constructor | Suppressed | Suppressed |
| Copy assignment | Suppressed | Suppressed |
| Move constructor | User-declared | Suppressed |
| Move assignment | Suppressed | User-declared |

**Suppressed** means the compiler does not implicitly declare that move operation (though you can still explicitly request it with `= default` when valid).
Without a move operation, a copy taking `const T&` may still accept an rvalue.

Declaring either move operation causes any implicitly declared copy constructor and copy assignment operator to be defined as deleted.
If you want copies too, declare them explicitly.

### From implicit declaration to definition

The table tells you whether the compiler declares a move operation, not whether that operation is usable. Keep declaration, defaulting, and definition separate.

- **Implicit declaration:** When the conditions above are met, the compiler declares the move operation as a defaulted special member function. The declaration makes the function available for overload resolution, subject to the deletion rules.
- **Implicit definition:** If the defaulted operation is not deleted, its definition is supplied when required by the language (when it is odr-used or needed for constant evaluation). For example, constructing an object through its move constructor normally odr-uses that constructor.
- **Definition as deleted:** If the language's requirements for the defaulted operation are not satisfied, the function is defined as deleted instead of receiving a usable implementation. This is different from suppressing its declaration altogether.

For an ordinary non-union class, the defaulted move constructor initializes base and member subobjects from the corresponding source subobjects. The defaulted move assignment operator assigns to those subobjects instead. The required operations must be usable: a selected deleted or inaccessible operation can make the enclosing defaulted move deleted as well.

!!! info "Memberwise move does not mean every member transfers a resource"

    Each class-type subobject uses the operation selected by overload resolution. That operation may be a copy rather than a move.
    A scalar member such as an `int` simply receives the source value.
    The compiler does not automatically reset scalar members in the source.

### Requesting defaulted moves explicitly

If a user-declared destructor suppresses implicit move declarations, you can still request memberwise behavior by declaring the move operations with `= default`.
Defaulting them on their first declaration subjects them to the same deletion rules as implicitly declared moves; it does not guarantee that they will be usable.

Consider three classes with different special member declarations and member types:

```cpp
#include <cassert>
#include <string>
#include <utility>

struct Good {
    std::string name;
    // Both move operations are implicitly declared and usable.
};

struct BadAssign {
    const int id;
    std::string name;
    // Move construction is usable; move assignment is deleted.
};

struct Manual {
    std::string name;

    Manual() = default;
    ~Manual() = default;  // Suppresses implicit move declarations.

    Manual(Manual&&) = default;
    Manual& operator=(Manual&&) = default;
};

int main() {
    Good a{"ready"};
    Good b = std::move(a);  // Implicitly declared move constructor
    a = std::move(b);       // Implicitly declared move assignment
    assert(a.name == "ready");

    BadAssign c{42, "ready"};
    BadAssign d = std::move(c);  // OK: initializes d.id from c.id
    assert(d.id == 42 && d.name == "ready");
    // c = std::move(d);  // Error: neither assignment is usable

    Manual e;
    e.name = "ready";
    Manual f = std::move(e);  // Explicitly defaulted move constructor
    e = std::move(f);         // Explicitly defaulted move assignment
    assert(e.name == "ready");
}
```

| Class | Move constructor | Move assignment |
| --- | --- | --- |
| `Good` | Implicitly declared and usable | Implicitly declared and usable |
| `BadAssign` | Implicitly declared and usable | Implicitly declared but defined as deleted |
| `Manual` | Explicitly defaulted and usable | Explicitly defaulted and usable |

The `const int id` member of `BadAssign` illustrates why construction and assignment must be considered separately.
Move construction initializes a new `id` from the source value, which is legal. Move assignment would have to assign to an existing `const int`, which is not legal.
Both defaulted assignment operators of `BadAssign` are therefore deleted, so assigning from an rvalue fails even though move construction succeeds.

For `Manual`, the user-declared destructor would normally prevent either move operation from being implicitly declared. The two explicit `= default` declarations restore memberwise move behavior because its `std::string` member supports both operations. If `Manual` also had a `const int` member, its explicitly defaulted move assignment operator would be defined as deleted too.

`= default` requests the compiler's implementation; it does not override the rules that determine whether that implementation is valid. A defaulted move that becomes deleted also behaves differently in overload resolution from one explicitly declared with `= delete`.

### Defaulted moves that become deleted vs. explicitly deleted moves

A move operation may be unavailable for different reasons. The distinction matters when an rvalue can also bind to a copy operation taking `const T&`.

**Overload resolution selects the best viable function, not the best usable function.**
An explicitly deleted function can still be a viable candidate: deletion does not prevent its parameters from binding to the arguments or affect its ranking.
If the best viable function is deleted or inaccessible, the call is ill-formed; the compiler does not try the next-best candidate.

Defaulted move constructors and move assignment operators that are defined as deleted are a special exception: they are ignored by overload resolution.

| State of the move operation | Overload resolution | When a usable copy taking `const T&` is available |
| --- | --- | --- |
| Not declared | No move overload exists. | The copy can be selected. |
| Defaulted and usable | Participates normally. | The move is selected if it is the best match. |
| Defaulted but defined as deleted | The deleted move is ignored. | The copy can be selected. |
| Explicitly deleted with `= delete` | The deleted move still participates. | If the move is the best match, the expression is ill-formed. |

Consider a member type that permits copying but explicitly prohibits moving. What happens when the enclosing class requests a defaulted move constructor?

```cpp
#include <utility>

struct Member {
    Member() = default;
    Member(const Member&) = default;
    Member(Member&&) = delete;
};

struct DefaultedMove {
    Member member;

    DefaultedMove() = default;
    DefaultedMove(const DefaultedMove&) = default;
    DefaultedMove(DefaultedMove&&) = default;
};

struct DeletedMove {
    DeletedMove() = default;
    DeletedMove(const DeletedMove&) = default;
    DeletedMove(DeletedMove&&) = delete;
};

int main() {
    DefaultedMove a;
    DefaultedMove b = std::move(a);  // OK: copy construction

    DeletedMove c;
    // DeletedMove d = std::move(c);  // Error: deleted move constructor
}
```

To understand why the two initializations behave differently, separate the overload resolution for the member from the overload resolution for the enclosing object.

**Step 1: Determine whether the defaulted move constructor is usable.**

For `DefaultedMove`, the member initialization in its defaulted move constructor would behave like the following initializer:

```cpp
// Illustrative excerpt, not a replacement definition.
DefaultedMove(DefaultedMove&& other)
    : member(std::move(other.member)) {}
```

The non-const xvalue produced by `std::move(other.member)` can bind to either constructor parameter, `Member&&` or `const Member&`.
The move constructor is the better match, even though it is explicitly deleted.
The copy constructor is not selected as a fallback merely because the better match is deleted.

Since the member cannot be initialized through the selected constructor, the language rules define the enclosing defaulted move constructor, `DefaultedMove(DefaultedMove&&)`, as deleted.
The initializer above illustrates memberwise behavior only; a hand-written constructor with that invalid initializer would itself be ill-formed.

**Step 2: Resolve construction of the enclosing object.**

In `DefaultedMove b = std::move(a);`, the outer move constructor is defaulted and defined as deleted, so the special rule makes overload resolution ignore it.
The usable copy constructor, `DefaultedMove(const DefaultedMove&)`, can bind to the xvalue and is selected.
It copies `member` using `Member(const Member&)`.

For `DeletedMove`, the move constructor is explicitly deleted instead of defaulted.
It remains a viable candidate and is a better match for the non-const xvalue than the copy constructor.
Selecting it makes the initialization ill-formed.

Neither case involves trying a move and then retrying with a copy. The difference is whether the deleted move participates in overload resolution at all.

??? info "Mental model: no move overload vs. a deleted move overload"

    What if you remove the declaration `Member(Member&&) = delete;` from the example?

    The user-declared copy constructor suppresses the implicit declaration of a move constructor for `Member`.
    Without a move overload, `member(std::move(other.member))` can select `Member(const Member&)` directly.
    The enclosing defaulted move constructor is now usable: constructing `DefaultedMove` from a non-const xvalue invokes the outer move constructor but copies the inner member.

    | `Member` move constructor | `DefaultedMove` move constructor | Construction from `std::move(a)` |
    | --- | --- | --- |
    | Not declared | Usable | Outer move, member copy |
    | Defaulted and usable | Usable | Outer move, member move |
    | Explicitly deleted | Defined as deleted and ignored | Outer copy, member copy |

    These outcomes assume the copy constructors remain available as in the example and no other subobject prevents moving or copying.

The same distinction between defaulted moves that become deleted and explicitly deleted moves applies to move assignment operators.

!!! note "Choose between an unavailable move and a prohibited move"

    If a class should remain copyable from rvalues without providing a move operation, leave the move undeclared when the special member declaration rules allow it. If memberwise move behavior is appropriate, prefer the Rule of Zero or explicitly request it with `= default` as needed.

    Use `= delete` when you intend to reject calls that would select the move overload, rather than allowing them to use an available copy operation. A defaulted move that becomes deleted does not enforce that restriction. In either case, copying is possible only if a suitable, usable copy operation is available.

### Keeping the pointer and size consistent

Now consider a `Buffer` that stores an owning pointer and a separate count. Its contract promises that every index below `size()` refers to an accessible element. A defaulted move handles the members independently.

| Member | Effect of a defaulted move | Source after moving a three-element buffer |
| --- | --- | --- |
| `std::unique_ptr<int[]> data_` | Transfers the array | Null |
| `std::size_t size_` | Copies the count | `3` |

The source would report three accessible elements despite having no storage. Each member is individually valid, but the relationship between them no longer satisfies the class's contract.

The following move-only implementation preserves that relationship by resetting the source count whenever it transfers the array.

```cpp
#include <cassert>
#include <cstddef>
#include <memory>
#include <utility>

class Buffer {
public:
    explicit Buffer(std::size_t size)
        : data_(std::make_unique<int[]>(size)), size_(size) {}

    // Move-only type: disallow copying to avoid unintended large heap buffer copies,
    // while noexcept moves allow safe relocation in containers such as std::vector.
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

    Buffer& alias = second;
    second = std::move(alias);  // Self-move assignment
    assert(second.size() == 3 && second[0] == 42);
}
```

The two member operations serve different purposes. `std::move(other.data_)` lets the destination's smart pointer take the array. `std::exchange(other.size_, 0)` returns the old count and writes zero into the source. Writing `std::move(other.size_)` would leave that count unchanged.

For distinct buffers, `data_ = std::move(other.data_)` has the effect of `data_.reset(other.data_.release())` followed by assignment of the deleter. The source gives up its pointer, then `reset` stores that pointer in the destination and deletes the previous array, if any.
The `this != &other` check makes self-move assignment a no-op for this class.
Both move operations are `noexcept` because `std::unique_ptr` pointer transfer and integer operations do not throw here.

??? info "Mental model: member validity vs. class invariants"

    A class invariant describes a relationship that must hold for the object as a whole. The compiler-generated move operations work member by member; they do not infer relationships between members.

    In `Buffer`, the count describes the storage owned by `data_`. Moving the pointer without resetting the count leaves the source inconsistent, even though both members are individually valid.

    If a single `std::vector<int>` can represent the same state, it removes the need to maintain a separate count and makes a Rule of Zero design possible.

## Why `noexcept` matters when a vector grows

When `std::vector<T>` reallocates, it constructs elements in fresh storage. This makes the **move constructor** relevant here. Move assignment would require live objects in the new storage.

Suppose the third move throws after the first two elements have given up their resources. Restoring the original vector could require more moves, which could also throw. Copying leaves the originals intact, so the vector can discard the partial copies and keep its old storage. This is how copying can preserve the **strong exception guarantee** that a failed operation has no effect.

Try changing `noexcept(false)` to `noexcept` and running the example again.

```cpp
#include <iostream>
#include <vector>

struct Item {
    Item() = default;
    Item(const Item&) { std::cout << "copy\n"; }
    Item(Item&&) noexcept(false) { std::cout << "move\n"; }
};

int main() {
    std::vector<Item> items(2);
    items.reserve(items.capacity() + 1);
}
```

Inserting an element with `push_back` can trigger reallocation. Here, `reserve(items.capacity() + 1)` forces reallocation without inserting anything, so the trace shows only the two existing elements. On success, `size()` stays at two. The new capacity is at least the requested amount, and any extra slots contain no live `Item` objects.

Typical output with `noexcept(false)`:

```text
copy
copy
```

Typical output after changing the move constructor to `noexcept`:

```text
move
move
```

[![During reallocation, a vector typically copies two elements if moving may throw and copying is available, or moves them if moving cannot throw. The size stays at two.][vector-reallocation-noexcept-copy-vs-move]][vector-reallocation-noexcept-copy-vs-move]

[vector-reallocation-noexcept-copy-vs-move]: ../../assets/figures/fundamentals/value-and-move-semantics/move-semantics-and-std-move/vector-reallocation-noexcept-copy-vs-move.jpg

The standard specifies the exception guarantees and leaves the exact sequence of constructor calls to the implementation. Copying is a common way to preserve the original elements when a move may throw.

`std::move_if_noexcept` expresses the usual choice. It returns `const T&` if constructing `T` from `T&&` might throw and copying is available. Otherwise it returns `T&&`.

??? info "How does the library test these conditions?"

    The return type is `const T&` when both conditions hold:

    - `std::is_nothrow_move_constructible_v<T>` is false.
    - `std::is_copy_constructible_v<T>` is true.

    These traits describe which initializations are possible. They do not tell you which constructor runs. For example, if a class has a non-throwing copy constructor taking `const T&` and no move constructor, construction from `T&&` can still succeed without throwing.

The table assumes that the element type has a usable move constructor.

| Move construction | Copy construction available? | Typical relocation choice |
| --- | --- | --- |
| Non-throwing | Yes or no | Move |
| Potentially throwing | Yes | Copy |
| Potentially throwing | No | Move, with possible loss of the strong guarantee |

If the element type is move-only and its move constructor throws during reallocation, the effects of `reserve` can be unspecified.

Because `Buffer` is move-only and its move constructor is `noexcept` (it never throws), `std::vector<Buffer>` can relocate its elements safely during `reserve` without needing a copy constructor.

!!! warning "`noexcept` is a promise, not an optimization switch"

    Declare a move operation `noexcept` only when its implementation can uphold that guarantee. If an exception escapes a `noexcept` function, `std::terminate` is called. Adding the specifier does not make a potentially throwing operation safe.

## Common pitfalls and engineering habits

- **Treating `std::move` as a transfer:** The cast alone leaves the object unchanged. Check which operation actually receives the result.
- **Forgetting that named rvalue references are lvalues:** A named `T&&` parameter does not automatically select another move operation.
- **Moving too early:** Finish any work that depends on the original value before passing it to a consuming operation.
- **Assuming moved-from objects are empty:** Rely on the type's documented postconditions, not on observations from one implementation.
- **Forcing a move in a return statement:** Return eligible local objects by name to preserve NRVO and implicit move.
- **Defaulting moves without checking invariants:** Inspect both the source and destination, especially when one member describes a resource owned by another.

When reviewing a move, trace the resource owner before and after the operation. Then check whether both objects still satisfy their contracts.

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

    With the reference parameter, `job` still owns the integer. The call binds `incoming` to `job`, and `ready` is false, so the assignment is skipped.

    With a by-value parameter, the move constructor transfers ownership from `job` to `incoming` before the function body runs. When `ready` is false, the parameter deletes the integer on destruction. In both versions, `slot` stays empty.

### Exercise 2: Which assertion catches the bug?

Suppose only the move assignment operator of `Buffer` changes. It now uses `size_ = std::move(other.size_);`. Which assertion in the example fails, and why might a test that checks only the destination miss the bug?

??? note "Solution"

    `assert(first.size() == 0)` fails. The destination receives the correct count of three, but the source retains the same count after giving up its array. A test of `second` alone would pass.

### Exercise 3: Which constructor is selected?

```cpp
// Exercise excerpt.
// Inside main(), reuse Item from "Moving from a const object".
Item source;
const Item fixed;
Item&& ref = std::move(source);

Item a = ref;
Item b = std::move(ref);
Item c = std::move(fixed);
```

??? note "Solution"

    `a` uses the copy constructor because the expression `ref` is an lvalue.
    `b` uses the move constructor because `std::move(ref)` is a non-const xvalue.
    `c` uses the copy constructor because `std::move(fixed)` is an xvalue of type `const Item` and cannot bind to `Item&&`. This `std::move` call has return type `const Item&&`.

    The initialization of `ref` itself invokes neither constructor.

## Quick reference

| Situation | What to do |
| --- | --- |
| A destination can take a named object's value | Use `std::move(value)` at the point where you can give up that value. |
| The source is `const` | Expect a copy or a compile error with conventional move operations. `std::move` preserves `const`. |
| Returning an eligible local by value | Write `return local;` to allow NRVO or implicit move. |
| Reusing a moved-from object | Rely on the type's guarantees or assign a fresh value first. |
| Implementing a move | Check the invariants of both objects and account for any resource the destination already owns. |

Keep three rules in mind during code review:

- Separate the value category of an expression from the behavior of the selected operation.
- Track ownership and class invariants for both the source and the destination.
- Prefer Rule of Zero designs, and preserve copy elision opportunities when returning by value.

## Further reading

- [`std::move`](https://en.cppreference.com/cpp/utility/move) — Check the cast's return type and the guarantees for moved-from library objects.
- [`std::move_if_noexcept`](https://en.cppreference.com/cpp/utility/move_if_noexcept) — See how copy availability and exception guarantees affect vector reallocation.
- [Move constructors](https://en.cppreference.com/cpp/language/move_constructor) — Review implicit declaration, definition, and deletion rules for move construction.
- [Move assignment operators](https://en.cppreference.com/cpp/language/move_assignment) — Compare the corresponding rules for assignment, including const and reference members.
- [The rule of three, five, and zero](https://en.cppreference.com/cpp/language/rule_of_three) — Compare designs that manage a resource directly with those that delegate ownership to members.
- [Const in Function Parameters and Return Types](../qualifiers-and-mutability/const-in-functions-and-returns.md#returning-const-by-value) — See why returning a `const` value can change which assignment operator runs.
