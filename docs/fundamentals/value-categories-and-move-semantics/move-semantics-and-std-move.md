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

Look at what each line initializes. Line A binds a reference to the existing smart pointer. Line B initializes a separate smart pointer, transferring ownership from `source` to `owner`.

The integer itself stays at the same address throughout. What changes is which `std::unique_ptr` is responsible for deleting it.

[![Line A binds alias to source. Line B transfers ownership of the same integer to owner and leaves source null.][std-move-reference-cast-vs-transfer]][std-move-reference-cast-vs-transfer]

[std-move-reference-cast-vs-transfer]: ../../assets/figures/fundamentals/value-categories-and-move-semantics/move-semantics-and-std-move/std-move-reference-cast-vs-transfer.jpg

??? info "Mental model: value categories vs. resource transfer"

    For an object argument, `std::move` produces an xvalue that denotes the same object. It does not modify the object or transfer resources by itself.

    Separate two questions:

    - Do the expression's type and value category allow a move overload to be selected?
    - What does that chosen constructor or assignment operator actually do?

    In the opening example, line A only binds a reference to `source`, whereas line B runs `std::unique_ptr`'s move constructor to transfer ownership.

## What you'll learn

- Distinguish an rvalue cast from an actual move operation.
- Trace ownership through move construction and move assignment.
- Reuse moved-from objects without assuming their previous values.
- Return local objects by value while preserving opportunities for copy elision.
- Predict which special member functions the compiler declares and which overloads are usable.
- Decide when a class needs custom move operations to preserve its invariants.
- Explain how `noexcept` affects element relocation in `std::vector`.

## What exactly does `std::move` do?

`std::move` is a function template provided by `<utility>`. For object arguments, it produces an xvalue that designates the same object, preserving its cv-qualification. This allows overload resolution to consider operations that accept rvalue references.

The following simplified implementation shows the cast that matters for C++17 and C++20.

```cpp
// Implementation excerpt (not a standalone program).
#include <type_traits>

template <typename T>
constexpr std::remove_reference_t<T>&& move_cast(T&& value) noexcept {
    return static_cast<std::remove_reference_t<T>&&>(value);
}
```

For an object argument, `std::remove_reference_t<T>` removes any reference from the deduced type and preserves qualifiers such as `const`. Adding `&&` to that type gives the target type of the cast. The function returns an rvalue reference, so the call expression is an xvalue of the referred-to type. What happens next depends on how the caller uses that expression.

??? info "Why can the parameter `T&&` accept an lvalue?"

    In `move_cast`, the compiler deduces `T` from the argument. This makes `T&&` a **forwarding reference**. For an object of type `Widget`, deduction and reference collapsing give these results.

    | Argument | Deduced `T` | Parameter type | Return type |
    | --- | --- | --- | --- |
    | Lvalue `w` | `Widget&` | `Widget&` | `Widget&&` |
    | Const lvalue `cw` | `const Widget&` | `const Widget&` | `const Widget&&` |
    | Prvalue `Widget{}` | `Widget` | `Widget&&` | `Widget&&` |

    Here `w` is a mutable `Widget`, and `cw` is a `const Widget`. A parameter declared as `Widget&&` has a fixed type. It cannot bind directly to the lvalue `w`. The template accepts `w` because its parameter becomes `Widget&` for that call.

### Reference binding is not resource transfer

Return to the two lines in the opening example:

- **Line A** binds a reference. `alias` and `source` name the same smart pointer. No second smart pointer exists yet.
- **Line B** constructs a new smart pointer. The expression `alias` is an lvalue, so `std::move(alias)` lets the constructor take ownership. The move constructor of `std::unique_ptr` leaves `source` null. The raw pointer `original` still points to the integer.

If you replace line B with `auto owner = alias;`, the compiler tries to copy the smart pointer. That fails because `std::unique_ptr` prohibits copying. With a copyable type such as `std::string`, the same omission can silently produce a copy.

In line A, the deduced type of `alias` is `std::unique_ptr<int>&&`. As in the previous tutorial, using the name `alias` by itself produces an lvalue.

!!! warning "`std::move` does not extend a temporary's lifetime"

    ```cpp
    // Local declarations (with <string> and <utility> included).
    auto&& direct = std::string{"hello"};               // Lifetime extended
    auto&& indirect = std::move(std::string{"hello"});  // Dangling after this declaration
    ```

    In the first declaration, the reference binds directly to the temporary, extending its lifetime to that of the local reference.

    In the second, the temporary binds to the reference parameter of `std::move`. The function returns a reference to that same object, but binding `indirect` to the returned xvalue does not extend its lifetime. The temporary is destroyed at the end of the full-expression (the semicolon), leaving `indirect` dangling. Do not access the object through that reference afterward.

## Move construction and move assignment

### Initializing a new object or assigning to an existing one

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
| Construct `first` | `first` | Not yet allocated. |
| Construct `second` | `first` | `second` owns it. |
| Assign to `second` | `second` | `second` deleted it during assignment. |

The declaration `auto first = std::move(source);` invokes a move constructor, not a move assignment operator. There is no previous resource in `first` to release. By contrast, `second = std::move(first);` assigns to an existing owner, so its previous integer must be accounted for. Here, `second` takes the pointer from `first` and deletes the integer with the value `7`. The destination object itself stays alive.

[![Move construction transfers 42 to first. Move assignment transfers 42 to second and deletes the integer holding 7.][move-construction-vs-assignment]][move-construction-vs-assignment]

[move-construction-vs-assignment]: ../../assets/figures/fundamentals/value-categories-and-move-semantics/move-semantics-and-std-move/move-construction-vs-assignment.jpg

!!! warning "Moving does not end the source object's lifetime"

    After both operations, `source` and `first` are still live smart pointer objects.
    They no longer own an integer, but their destructors will still run normally when they leave scope.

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

    [[maybe_unused]] Item first = std::move(source);
    [[maybe_unused]] Item second = std::move(fixed);
}
```

Output:

```text
move
copy
```

The first cast produces an `Item` xvalue, which can bind to `Item&&`. The second produces a `const Item` xvalue, which cannot bind to a non-const `Item&&`. The copy constructor accepts `const Item&`, so it is selected instead.

If copying is unavailable, as with `std::unique_ptr`, moving from a const source in this way can fail to compile.

!!! info "A move is not necessarily cheaper than a copy"

    Move operations are defined by the type.
    Transferring a smart pointer can be inexpensive because the owned allocation stays where it is.
    Initializing or assigning a scalar such as `int` from an xvalue simply copies its value. Even class move operations may copy part or all of the object's state.
    The cast itself guarantees neither a resource transfer nor a particular complexity.

## What can you do with the source?

After a successful move, the source object remains alive. **Its type determines what you can rely on after the move.** Unless specified otherwise, moved-from standard-library objects are in a *valid but unspecified state*. Their invariants still hold, and you can call operations whose preconditions are satisfied.

| Moved-from object (after moving to a distinct object) | What you can rely on | Safe next step |
| --- | --- | --- |
| `std::unique_ptr<int> p` | `p.get() == nullptr` | Assign a non-null owning pointer before dereferencing it. |
| `std::string s` | Its contents are unspecified. | Use `s.front()` only if `!s.empty()`, or assign a new value. |
| A user-defined type | Its own documented guarantees | Check the type's contract before reusing it. |

??? info "Mental model: valid state vs. known value"

    A valid but unspecified state is not an invalid or dangling object. The object's invariants still hold, but its exact value need not be specified.

    A moved-from string may be empty or nonempty. You can query its size, clear it, or assign another string to it. You cannot assume that it still contains the original text, or call `front()` without establishing that it is nonempty.

    Some types provide stronger guarantees. A `std::unique_ptr` moved into a distinct owner is guaranteed to become null. Do not generalize that guarantee to every movable type.

### Finish using the original value before moving

Suppose a queue and an audit log both need the same message. If you move the message into the queue first, you can no longer rely on its contents when you write the log. Copy the message for the log while its contents are known, then move it into the queue.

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

## Returning objects by value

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

Here `return message;` permits **named return value optimization (NRVO)** because `message` is a non-volatile local object with automatic storage duration, is not a parameter, and has the same type as the function's return type (ignoring cv-qualification). The compiler can construct `message` directly in the result's storage. If it skips NRVO, implicit move lets the string's move constructor take over.

In C++17 and C++20, `return std::move(message);` loses that opportunity because NRVO requires the operand to name the local variable directly. If the local and return types differ beyond cv-qualification, NRVO is already unavailable. An eligible local can still benefit from implicit move when constructing the result through a conversion.

| Return expression | C++17 / C++20 behavior when returning `T` by value |
| --- | --- |
| `return local;` | Permits NRVO when its requirements are met. If NRVO is not performed, implicit move is considered when the local is eligible. |
| `return std::move(local);` | Prevents NRVO; initialization proceeds from an xvalue. |
| `return T{};` | The prvalue initializes the result object directly when the cv-unqualified types match. |

### Avoid moving from a same-type prvalue

NRVO is optional. A matching prvalue such as `T{}` initializes the result object directly under the C++17 rules. Adding `std::move` here can introduce a requirement that the original expression never had.

Recall the `Widget` example from [Expression Types and Value Categories](expression-types-and-value-categories.md):

```cpp
#include <utility>

struct Widget {
    Widget() = default;
    Widget(const Widget&) = delete;
    Widget(Widget&&) = delete;
};

int main() {
    [[maybe_unused]] Widget first = Widget{};  // OK since C++17
    // Widget second = std::move(Widget{});    // Error: deleted move constructor
}
```

The first declaration initializes `first` directly from the prvalue. No copy or move constructor is required.

In the commented-out declaration, `Widget{}` is materialized as a temporary to bind to the parameter of `std::move`. The call produces an xvalue, so overload resolution selects the deleted move constructor.

Adding `std::move` to a same-type prvalue can introduce an unnecessary copy or move, or make otherwise valid code ill-formed. The same principle applies to `return std::move(Widget{});` in a function returning `Widget` by value.

## How the compiler declares special member functions

So far, the examples have used types with known copy and move behavior. For a class you write, three questions guide the analysis.

1. **Declaration.** Which operations does the compiler declare for you?
2. **Overload resolution.** Which operation wins for a given expression, and can you use it?
3. **Class invariants.** Does the operation preserve the relationships the class promises to maintain?

Start with a class that changes behavior when you add just one declaration.

### Why an rvalue can select a copy constructor

A user-declared destructor can change how a class is constructed from an rvalue, even if the destructor is explicitly defaulted.

```cpp
#include <iostream>
#include <type_traits>
#include <utility>

struct Payload {
    Payload() = default;
    Payload(const Payload&) { std::cout << "copy\n"; }
    Payload(Payload&&) noexcept { std::cout << "move\n"; }
};

struct Record {
    Payload payload;
};

struct RecordWithDestructor {
    Payload payload;
    ~RecordWithDestructor() = default;
};

int main() {
    Record a;
    [[maybe_unused]] Record b = std::move(a);

    RecordWithDestructor c;
    [[maybe_unused]] RecordWithDestructor d = std::move(c);

    static_assert(std::is_move_constructible_v<RecordWithDestructor>);
}
```

Output:

```text
move
copy
```

`Record` has an implicitly declared move constructor, which moves its `Payload` member. `RecordWithDestructor` has a user-declared destructor, so its move constructor is not implicitly declared. Its implicitly declared copy constructor can still bind to the xvalue and copies the member. The implicit definition of that copy constructor is deprecated in this situation, but remains permitted under C++17 and C++20.

The type trait `std::is_move_constructible_v<T>` tests whether `T` can be constructed from `T&&` in the trait's immediate context. It does not test whether `T` declares a move constructor. That is why the assertion succeeds even for `RecordWithDestructor`.

### The six special member functions

Special member functions govern the creation, copying, moving, assignment, and destruction of class objects. Since C++11, there have been six kinds:

| Special member function | Typical declaration |
| --- | --- |
| Default constructor | `T()` |
| Copy constructor | `T(const T&)` |
| Copy assignment operator | `T& operator=(const T&)` |
| Move constructor | `T(T&&)` |
| Move assignment operator | `T& operator=(T&&)` |
| Destructor | `~T()` |

These are conventional signatures, not the only permitted forms. Each kind has its own declaration and definition rules.

### Implicit declaration and definition

Distinguish the following terms before examining those rules:

| Term | Meaning |
| --- | --- |
| Implicitly declared | The compiler introduces a declaration according to the language rules. |
| Defaulted | The operation is implicitly declared or explicitly requested with `= default`. |
| Implicitly defined | The compiler supplies the definition of a defaulted operation, rather than the programmer writing its body. |
| Not implicitly declared | No declaration of that operation is introduced by the compiler. |
| Defined as deleted | The function is declared but deleted. If overload resolution selects it, the program is generally ill-formed. |

An implicitly declared move operation does not necessarily have a definition immediately. If the operation is not defined as deleted, the compiler implicitly defines it when the language requires its definition — for example, when it is used to construct or assign an object.

If the requirements for a defaulted operation are not satisfied, such as when a required member operation is deleted or inaccessible, the defaulted operation can instead be defined as deleted.

??? info "When is an implicit definition required?"

    ODR stands for the **One Definition Rule**, a set of C++ rules governing the definitions of entities in a program.

    In this context, a function is *odr-used* when it is used in a way that requires its definition. Calling a move constructor to initialize an object is a typical example.

    Formally, an implicitly declared move constructor or move assignment operator that is not defined as deleted is implicitly defined when it is odr-used or needed for constant evaluation.

!!! note "User-declared is not the same as user-provided"

    A function explicitly declared by the programmer is user-declared, including one declared with `= default` or `= delete`.

    A user-declared function is user-provided if it is neither explicitly defaulted nor deleted on its first declaration. For example, `~T() = default;` inside the class is user-declared but not user-provided.

    Defaulting a function after its first declaration makes it user-provided. Such a function is implicitly defined at the point where it is defaulted; if that definition would be deleted, the program is ill-formed. The distinction also matters for properties such as triviality.

### Which operations does the compiler declare?

Use the table to predict what happens when you declare a constructor, an assignment operator, or a destructor.

Assume an ordinary non-union class whose bases and members satisfy the requirements for the defaulted operations.

Each row considers a single user declaration in isolation. A declaration using `= default` or `= delete` still counts as user-declared.

| Symbol | Meaning |
| --- | --- |
| `I` | Implicitly declared and defaulted. |
| `I*` | Implicitly declared and defaulted, but its implicit definition is deprecated. |
| `D` | Implicitly declared and defined as deleted. |
| `—` | Not implicitly declared. |
| `U` | User-declared. |

| User declaration | Default ctor | Copy ctor | Copy assign | Move ctor | Move assign | Destructor |
| --- | :---: | :---: | :---: | :---: | :---: | :---: |
| None | I | I | I | I | I | I |
| Default constructor | **U** | I | I | I | I | I |
| Other constructor (e.g., `T(int)`) | — | I | I | I | I | I |
| Copy constructor | — | **U** | I\* | — | — | I |
| Copy assignment | I | I\* | **U** | — | — | I |
| Move constructor | — | D | D | **U** | — | I |
| Move assignment | I | D | D | — | **U** | I |
| Destructor | I | I\* | I\* | — | — | **U** |

#### How to read the table

Read the last row for a class whose only user-declared special member function is `~T() = default;`.

- The default constructor is still implicitly declared (`I`).
- Both copy operations are implicitly declared, but their implicit definitions are deprecated (`I*`).
- Neither move operation is implicitly declared (`—`).

This explains the earlier example: adding a user-declared destructor suppresses the implicit move operations. Construction from an rvalue may therefore select a copy constructor instead.

**Deprecated does not mean deleted.** C++17 and C++20 still permit these implicit copy definitions, although relying on them is discouraged. The copy operations remain usable unless other language rules make them unavailable.

For example, a class containing an `int` member and a user-declared destructor can still be copied. If the class instead contains a `std::unique_ptr` member, its defaulted copy constructor is defined as deleted because that member cannot be copied — not because the implicit definition is deprecated.

#### Four rules worth remembering

1. **Default constructor:** A user-declared constructor or constructor template suppresses the implicit declaration of the default constructor.

2. **Move operations:** The compiler implicitly declares a move operation only if the class has no user-declared copy constructor, copy assignment operator, move constructor, move assignment operator, or destructor.

3. **Copy operations:** Declaring either move operation causes any implicitly declared copy operations to be defined as deleted. Explicitly declaring copy operations remains possible.

4. **Deprecated implicit copies:** A user-declared destructor deprecates the implicit definitions of both copy operations. A user-declared copy constructor deprecates the implicit definition of copy assignment, and a user-declared copy assignment operator deprecates the implicit definition of the copy constructor.

!!! warning "Implicitly declared does not mean usable"

    The table describes how user declarations affect other special member functions. It does not guarantee that a defaulted operation is usable.

    For example, a `std::unique_ptr` member causes a defaulted copy constructor to be defined as deleted. A `const int` or reference data member causes defaulted copy and move assignment operators to be defined as deleted.

For the formal rules, see:

- [Default constructors (`[class.default.ctor]`)](https://timsong-cpp.github.io/cppwp/n4861/class.default.ctor)
- [Copy and move constructors (`[class.copy.ctor]`)](https://timsong-cpp.github.io/cppwp/n4861/class.copy.ctor)
- [Copy and move assignment operators (`[class.copy.assign]`)](https://timsong-cpp.github.io/cppwp/n4861/class.copy.assign)
- [Deprecated implicit copy definitions (`[depr.impldec]`)](https://timsong-cpp.github.io/cppwp/n4861/depr.impldec)

## Missing, deleted, and defaulted move operations

Once you know which declarations exist, consider how the compiler initializes `b` in `T b = std::move(a);`. A small change to the class can turn a successful copy into a compilation error.

### Missing vs. explicitly deleted move operations

Not having a move constructor is different from having one explicitly declared with `= delete`. A missing move overload cannot be selected, whereas an explicitly deleted move overload can still participate in overload resolution.

```cpp
#include <type_traits>
#include <utility>

struct CopyOnly {
    CopyOnly() = default;
    CopyOnly(const CopyOnly&) = default;
};

struct DeletedMove {
    DeletedMove() = default;
    DeletedMove(const DeletedMove&) = default;
    DeletedMove(DeletedMove&&) = delete;
};

int main() {
    CopyOnly a;
    [[maybe_unused]] CopyOnly b = std::move(a);  // OK: copy construction

    [[maybe_unused]] DeletedMove c;
    // DeletedMove d = std::move(c);  // Error: deleted move constructor

    static_assert(std::is_move_constructible_v<CopyOnly>);
    static_assert(!std::is_move_constructible_v<DeletedMove>);
}
```

`CopyOnly` has no implicitly declared move constructor because it declares a copy constructor. Its copy constructor can accept the xvalue through `const CopyOnly&`.

For `DeletedMove`, both the copy and move constructors can accept the non-const xvalue, but the move constructor is the better match. Selecting it makes the initialization ill-formed.

**Overload resolution selects the best viable function, not the best usable function.** If the selected function is deleted or inaccessible, overload resolution does not retry with a worse match.

### Defaulted moves defined as deleted

A defaulted move constructor or move assignment operator that is defined as deleted is ignored by overload resolution. This exception allows an available copy operation to be selected instead.

Consider a member type that supports copying but explicitly deletes its move constructor:

```cpp
#include <type_traits>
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

int main() {
    DefaultedMove a;
    [[maybe_unused]] DefaultedMove b = std::move(a);  // OK: copy construction

    static_assert(std::is_move_constructible_v<DefaultedMove>);
}
```

Separate the overload resolution for the member from the overload resolution for the enclosing object.

**Step 1. Check the member initialization.**

The compiler checks whether it could initialize `member` as shown here.

```cpp
// Illustrative excerpt, not a valid replacement definition.
DefaultedMove(DefaultedMove&& other)
    : member(std::move(other.member)) {}
```

The xvalue `std::move(other.member)` can bind to both `Member&&` and `const Member&`. The deleted move constructor is the better match. The compiler does not fall back to the member's copy constructor. As a result, the enclosing defaulted move constructor is defined as deleted. A hand-written constructor with that initializer would be ill-formed instead.

**Step 2. Resolve construction of the enclosing object.**

In `DefaultedMove b = std::move(a);`, the enclosing defaulted move constructor is ignored because it is defined as deleted. The available copy constructor of `DefaultedMove` can therefore be selected, and it copies `member`.

Neither step involves attempting a move at runtime and then retrying with a copy. The difference is which functions participate in overload resolution.

| State of a move operation | Overload resolution | With a suitable, usable copy operation |
| --- | --- | --- |
| Not declared | No move overload exists. | Copy can be selected. |
| Defaulted and usable | Participates normally. | Move is selected if it is the best match. |
| Defaulted but defined as deleted | Ignored. | Copy can be selected. |
| Explicitly deleted with `= delete` | Participates normally. | Ill-formed if the deleted move is selected. |

??? info "What if the member has no move constructor?"

    Remove `Member(Member&&) = delete;` from the example. The user-declared copy constructor prevents implicit declaration of a move constructor for `Member`, but copying from an xvalue is still possible.

    The enclosing defaulted move constructor is now usable. It is selected for `DefaultedMove b = std::move(a);`, but it copies the inner member.

    | `Member` move constructor | `DefaultedMove` move constructor | Construction from `std::move(a)` |
    | --- | --- | --- |
    | Not declared | Usable | Outer move, member copy |
    | Defaulted and usable | Usable | Outer move, member move |
    | Explicitly deleted | Defined as deleted and ignored | Outer copy, member copy |

    These outcomes assume the copy constructors remain available and no other subobject prevents the required operation.

The same distinction applies to move assignment operators. Use `= delete` when you intend to reject calls that would select a particular move overload. Leaving it undeclared, or defaulting it when it becomes deleted, may allow copying instead.

### Requesting defaulted operations explicitly

A user-declared destructor prevents implicit declaration of the move operations, but it does not prevent you from requesting them with `= default`. Similarly, you can explicitly request copy operations after declaring moves.

```cpp
#include <cassert>
#include <string>
#include <type_traits>
#include <utility>

struct Record {
    std::string name;

    Record() = default;
    Record(const Record&) = default;
    Record& operator=(const Record&) = default;
    Record(Record&&) = default;
    Record& operator=(Record&&) = default;
    ~Record() = default;
};

int main() {
    Record a;
    a.name = "ready";

    Record b = a;             // Copy construction
    Record c = std::move(b);  // Move construction
    b = a;                    // Copy assignment
    a = std::move(c);         // Move assignment
    assert(a.name == "ready" && b.name == "ready");

    static_assert(std::is_nothrow_move_constructible_v<Record>);
    static_assert(std::is_nothrow_move_assignable_v<Record>);
}
```

All six special member functions are usable here. The string member supplies the required copy, move, and destruction behavior. If the destructor declaration is unnecessary, simply omitting all six declarations is preferable.

An implicitly declared move operation, or one explicitly defaulted on its first declaration without a `noexcept` specifier, receives an implicit exception specification based on the operations needed to construct or assign its subobjects. You do not need to write `noexcept` when the implicit specification is already non-throwing. This becomes important when a vector reallocates, as discussed later.

### When defaulted operations are unavailable

For an ordinary non-union class, defaulted move operations work on its base and member subobjects individually. This behavior is known as **memberwise move**.

- A defaulted move constructor initializes each base and member subobject from the corresponding source subobject.
- A defaulted move assignment operator assigns to each base and member subobject from the corresponding source subobject.

These operations depend on the types of the individual subobjects. If a required operation is deleted or inaccessible, the enclosing defaulted move operation may also be defined as deleted.

Consider the following two classes:

```cpp
#include <memory>
#include <string>
#include <type_traits>

struct Owner {
    std::unique_ptr<int> resource;

    Owner() = default;
    Owner(const Owner&) = default;  // Defined as deleted
    Owner(Owner&&) = default;       // Usable
};

struct IdentifiedRecord {
    const int id;
    std::string name;
};

static_assert(!std::is_copy_constructible_v<Owner>);
static_assert(std::is_move_constructible_v<Owner>);

static_assert(std::is_copy_constructible_v<IdentifiedRecord>);
static_assert(std::is_move_constructible_v<IdentifiedRecord>);
static_assert(!std::is_copy_assignable_v<IdentifiedRecord>);
static_assert(!std::is_move_assignable_v<IdentifiedRecord>);
```

`Owner` cannot copy its `std::unique_ptr` member. Its defaulted copy constructor is therefore deleted. If exclusive ownership is intentional, explicitly deleting the copy operations can communicate that policy more clearly. If independent copies are needed, choose a suitable representation or implement the intended copy semantics.

`IdentifiedRecord` can initialize a new `const int` member from an existing value, but cannot assign to that member after construction. Both defaulted assignment operators are deleted. Reference data members also cause defaulted copy and move assignment operators to be deleted, although a class with an lvalue-reference member can still be copy-constructed and move-constructed if its other members permit it.

### Memberwise moves can involve copies

Even when a defaulted move operation is usable, its behavior depends on the types of the individual subobjects.

Revisit `IdentifiedRecord` from the preceding example. Its move constructor initializes each member according to that member's type.

| Member | Operation | Effect on the source member |
| --- | --- | --- |
| `id` | Copies the integer value | Remains unchanged. |
| `name` | Invokes the move constructor of `std::string` | Left in a valid but unspecified state. |

The enclosing class has a move constructor, but this does not mean that every member transfers a resource.

More generally:

- Class-type subobjects use the constructor or assignment operator selected by overload resolution. That operation may be a copy rather than a move.
- Scalar members, such as integers and raw pointers, simply copy their values. Their source values are not automatically reset.

## When does a class need custom move operations?

A defaulted move can compile and leave every member individually valid while breaking a relationship between members. Such a relationship is a **class invariant** if the class requires it to hold at specified points, such as after construction and assignment.

### Rule of Zero and Rule of Five

Prefer the **Rule of Zero**: let resource-owning members manage their own lifetimes, and avoid user-declared copy operations, move operations, and destructors when the resulting behavior satisfies the class's contract.

```cpp
#include <string>
#include <vector>

struct Document {
    std::string title;
    std::vector<int> pages;
};
```

`Document` needs no custom copy, move, or destruction logic. Its members provide the necessary behavior, and the compiler-generated operations compose that behavior. The Rule of Zero does not imply that every class is copyable: a class containing a `std::unique_ptr` can be move-only without declaring any of these five functions.

If a class directly manages a resource or needs special behavior to preserve an invariant, follow the **Rule of Five**: consider the destructor, both copy operations, and both move operations together. Implement, explicitly default, delete, or leave them implicit as appropriate. The default constructor is not one of the five, although its availability may also need attention.

Neither rule requires writing all five function bodies. For example, an exclusive handle owner may need a custom destructor and custom moves but should delete copying. Defaulting a move of a raw owning pointer merely copies the address; it does not implement a transfer of ownership or clear the source pointer.

Use this decision process when designing a class:

| Situation | Preferred approach |
| --- | --- |
| Memberwise behavior preserves the class contract, with no conflicting declarations | Rule of Zero |
| Memberwise behavior is correct, but implicit declarations are suppressed | Explicitly default the required operations. |
| An operation must be prohibited | Explicitly delete it. |
| Memberwise behavior violates ownership rules or class invariants | Redesign the representation or implement custom operations. |

### When memberwise moves break class invariants

Consider a `Buffer` that stores an owning pointer and a separate count. Its contract promises that every index below `size()` refers to an accessible element. A defaulted move handles the members independently.

| Member | Effect of a defaulted move | Source after moving a three-element buffer |
| --- | --- | --- |
| `std::unique_ptr<int[]> data_` | Transfers the array | Null |
| `std::size_t size_` | Copies the count | `3` |

The source would report three accessible elements despite having no storage. Each member is individually valid, but the relationship between them no longer satisfies the class's contract.

If a single `std::vector<int>` can represent the buffer, it keeps the element count and storage together and lets the class follow the Rule of Zero. To see how to maintain the invariant yourself, keep the two members separate.

### Implementing a move-only buffer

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

    // Buffer owns its storage exclusively and does not support copying.
    // Moving transfers the array and leaves a distinct source empty.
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

    // Precondition: index < size().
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

For distinct buffers, move assignment also releases the array the destination previously owned. The assertions check both sides of each transfer. Checking only the destination would miss a stale count in the source.

??? info "What happens to the destination's old array?"

    For these distinct smart pointers, `data_ = std::move(other.data_)` has the effect of `data_.reset(other.data_.release())` followed by assignment of the deleter. The source releases its pointer. The destination stores that pointer and deletes its previous array, if any.

### Handling self-move assignment

In the final test, `alias` and `second` name the same buffer. The check `this != &other` fails, so the assignment leaves the array and its size unchanged. This is a guarantee of this particular `Buffer` implementation. Other types may specify a different outcome.

Both move operations can promise `noexcept` because transferring this smart pointer and exchanging an integer with zero cannot throw. That promise also matters when a container has to relocate its elements.

??? info "Is `std::exchange` declared `noexcept`?"

    [`std::exchange`](https://en.cppreference.com/cpp/utility/exchange) gained a conditional `noexcept` specification in C++23. In C++17 and C++20, the integer operations in this example still cannot throw.

## Why `noexcept` matters when a vector grows

### How vector reallocation works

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

[vector-reallocation-noexcept-copy-vs-move]: ../../assets/figures/fundamentals/value-categories-and-move-semantics/move-semantics-and-std-move/vector-reallocation-noexcept-copy-vs-move.jpg

The standard specifies the exception guarantees and leaves the exact sequence of constructor calls to the implementation. Copying is a common way to preserve the original elements when a move may throw.

### How `std::move_if_noexcept` chooses a reference type

The standard library provides `std::move_if_noexcept` to help choose between copying and moving when exception safety matters.

For an object argument, `std::move_if_noexcept` (from `<utility>`) chooses its reference return type based on two properties of the deduced type `T`:

- Whether construction from `T&&` is known to be non-throwing.
- Whether copy construction is available.

| Condition | Return type | Typical effect |
| --- | --- | --- |
| Construction from `T&&` may throw, and copying is available | `const T&` | Prefer copying. |
| Otherwise | `T&&` | Allow moving. |

A return type of `const T&` produces a const lvalue expression, allowing a conventional copy constructor to be selected. A return type of `T&&` produces an xvalue for an object type `T`, allowing a suitable move constructor to be selected if one exists.

Like `std::move`, `std::move_if_noexcept` does not copy or move the object itself. The operation that receives its result determines what actually happens.

??? info "How does the library determine the return type?"

    The library uses two type traits defined in `<type_traits>`:

    | Type trait | What it checks |
    | --- | --- |
    | `std::is_nothrow_move_constructible_v<T>` | Whether `T` can be constructed from `T&&` without throwing. |
    | `std::is_copy_constructible_v<T>` | Whether `T` can be constructed from `const T&`. |

    `std::move_if_noexcept` returns `const T&` when the first trait is `false` and the second is `true`. Otherwise, it returns `T&&`.

    These traits check whether the corresponding initialization is well-formed in its immediate context. `std::is_nothrow_move_constructible_v<T>` also checks whether that initialization is non-throwing. Neither trait tells you which constructor is selected.

    For example, a class with a non-throwing copy constructor taking `const T&` but no move constructor can still satisfy `std::is_nothrow_move_constructible_v<T>`. Construction from an rvalue is non-throwing in this case because it selects the copy constructor.

### When the strong exception guarantee can be lost

The following table assumes that the element type has a usable move constructor and that the vector uses its default allocator.

| Move construction | Copy construction available? | Typical relocation choice |
| --- | --- | --- |
| Non-throwing | Yes or no | Move |
| Potentially throwing | Yes | Copy |
| Potentially throwing | No | Move, with possible loss of the strong guarantee |

If an exception comes from the move constructor of an element type that cannot be copied into the vector, `reserve` does not guarantee that the vector is unchanged. Its effects may be unspecified. Formally, the exception concerns a type that does not satisfy the `Cpp17CopyInsertable` requirement for the vector (see [`[vector.capacity]`](https://timsong-cpp.github.io/cppwp/n4861/vector.capacity)).

Because `Buffer` is move-only and provides a non-throwing move constructor, `std::vector<Buffer>` can relocate its elements during `reserve` without requiring a copy constructor.

!!! warning "`noexcept` is a promise, not an optimization switch"

    Declare a move operation `noexcept` only when its implementation can uphold that guarantee. If an exception escapes a `noexcept` function, `std::terminate` is called. Adding the specifier does not make a potentially throwing operation safe.

## Common pitfalls

- **Treating `std::move` as a transfer:** The cast alone leaves the object unchanged. Check which operation actually receives the result.
- **Forgetting that named rvalue references are lvalues:** A named `T&&` parameter does not automatically select another move operation.
- **Moving too early:** Finish any work that depends on the original value before passing it to a consuming operation.
- **Assuming moved-from objects are empty:** Rely on the type's documented postconditions, not on observations from one implementation.
- **Forcing a move in a return statement:** Return eligible local objects by name to preserve NRVO and implicit move.
- **Moving from a same-type prvalue unnecessarily:** Let the prvalue initialize its destination directly instead of introducing a separate temporary through `std::move`.
- **Assuming `std::move` extends a temporary's lifetime:** A reference returned by `std::move` does not extend the lifetime of a temporary bound to its parameter.
- **Confusing missing and deleted moves:** A missing move may permit copying; an explicitly deleted move can make the call ill-formed. A defaulted move defined as deleted is ignored by overload resolution.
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

[[maybe_unused]] Item a = ref;
[[maybe_unused]] Item b = std::move(ref);
[[maybe_unused]] Item c = std::move(fixed);
```

??? note "Solution"

    - `a` uses the copy constructor because the expression `ref` is an lvalue.
    - `b` uses the move constructor because `std::move(ref)` is a non-const xvalue.
    - `c` uses the copy constructor because `std::move(fixed)` is an xvalue of type `const Item` and cannot bind to `Item&&`. The selected specialization of `std::move` returns `const Item&&`, so the call expression is an xvalue of type `const Item`.

    The initialization of `ref` itself invokes neither constructor.

## Quick reference

| Situation | What to do |
| --- | --- |
| A destination can take a named object's value | Use `std::move(value)` at the point where you can give up that value. |
| The source is `const` | Expect a copy or a compile error with conventional move operations. `std::move` preserves `const`. |
| Returning an eligible local by value | Write `return local;` to allow NRVO or implicit move. |
| Initializing from a same-type prvalue | Initialize directly; avoid an unnecessary `std::move`. |
| Binding a reference to a temporary | Do not use `std::move` to try to extend its lifetime. |
| Reusing a moved-from object | Rely on the type's guarantees or assign a fresh value first. |
| A move operation is unavailable | Distinguish a missing declaration from a deleted definition; check whether copying is still allowed. |
| Implementing a move | Check the invariants of both objects and account for any resource the destination already owns. |
| Relocating elements in a vector | Check whether move construction can throw and whether copying is available. |

Keep these three rules in mind during code review.

- Separate the value category of an expression from the behavior of the selected operation.
- Track ownership and class invariants for both the source and the destination.
- Prefer designs that follow the Rule of Zero, and preserve copy elision opportunities when returning by value.

## Further reading

- [`std::move`](https://en.cppreference.com/cpp/utility/move) — Check the cast's return type and the guarantees for moved-from library objects.
- [`std::move_if_noexcept`](https://en.cppreference.com/cpp/utility/move_if_noexcept) — See how copy availability and exception guarantees affect vector reallocation.
- [Move constructors](https://en.cppreference.com/cpp/language/move_constructor) — Review implicit declaration, definition, and deletion rules for move construction.
- [Move assignment operators](https://en.cppreference.com/cpp/language/move_assignment) — Compare the corresponding rules for assignment, including const and reference members.
- [Forward/move helpers (`[forward]`)](https://timsong-cpp.github.io/cppwp/n4861/forward) — Review the return types and semantics of `std::move` and `std::move_if_noexcept`.
- [Copy/move elision (`[class.copy.elision]`)](https://timsong-cpp.github.io/cppwp/n4861/class.copy.elision) — Review NRVO and implicit move in return statements.
- [Temporary objects (`[class.temporary]`)](https://timsong-cpp.github.io/cppwp/n4861/class.temporary) — Review temporary materialization and the lifetime of temporaries bound to reference parameters.
- [Moved-from state of library types (`[lib.types.movedfrom]`)](https://timsong-cpp.github.io/cppwp/n4861/lib.types.movedfrom) — Review the default guarantees for moved-from standard-library objects.
- [Vector capacity (`[vector.capacity]`)](https://timsong-cpp.github.io/cppwp/n4861/vector.capacity) — Review reallocation and the exception guarantees of `reserve`.
- [Explicitly defaulted functions (`[dcl.fct.def.default]`)](https://timsong-cpp.github.io/cppwp/n4861/dcl.fct.def.default) — Review defaulting, implicit definitions, and user-provided functions.
- [Exception specifications (`[except.spec]`)](https://timsong-cpp.github.io/cppwp/n4861/except.spec) — Review implicit exception specifications for defaulted operations.
- [The rule of three, five, and zero](https://en.cppreference.com/cpp/language/rule_of_three) — Compare designs that manage a resource directly with those that delegate ownership to members.
- [Const in Function Parameters and Return Types](../qualifiers-and-mutability/const-in-functions-and-returns.md#returning-const-by-value) — See why returning a `const` value can change which assignment operator runs.
