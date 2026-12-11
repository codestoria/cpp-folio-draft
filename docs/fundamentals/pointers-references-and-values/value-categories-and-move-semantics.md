---
title: "Value Categories and Move Semantics"
description: "Understand C++ expression value categories, rvalue references, actual resource transfers, and the limits of std::move."
tags:
  - value-categories
  - move-semantics
  - rvalue-references
---

# Value Categories and Move Semantics

!!! info "Before you begin"

    - **Standard baseline:** C++17, with C++20-compatible examples.
    - **Prerequisites:** C++ expressions, references, object lifetime, constructors, and assignment operators.

A named variable can have type `Widget&&` and still be an **lvalue**. Calling `std::move` on another variable can produce **no move at all**. Both observations follow from one distinction: **an expression's value category affects which operations are eligible; it does not report which operation actually ran.**

## What you'll learn

- Classify expressions as `lvalue`, `xvalue`, or `prvalue`, and recognize the `glvalue` and `rvalue` groupings.
- Explain why a named rvalue-reference variable is an lvalue expression.
- Write and recognize move constructors and move assignment operators that transfer owned resources safely.
- Predict what `std::move` changes—and what it does not.
- Avoid premature moves, accidental copies, and unnecessary `std::move` in return statements.

This is a practical foundation for reading modern C++ APIs and investigating performance surprises. Template deduction, forwarding references, and reference collapsing belong to the next article; detailed `const T&&` binding and temporary-lifetime rules belong to the dedicated reference tutorial.

## The puzzle: a move that does not move

Consider this complete program:

```cpp
#include <iostream>
#include <string>
#include <utility>

int main() {
    std::string original = "blue";
    std::string copied = original;
    std::string transferred = std::move(original);

    std::cout << copied << '\n';
    std::cout << transferred << '\n';
    std::cout << "Original remains valid: " << std::boolalpha
              << (original.size() <= original.max_size()) << '\n';
}
```

The first initialization calls the copy constructor. The second initialization makes the move constructor eligible. For `std::string`, moving from a non-`const` string normally transfers or otherwise efficiently reuses its representation, but the exact implementation strategy is not prescribed.

The moved-from `original` is still a valid `std::string`. Its exact value is not specified; do **not** assume it is empty. The final line deliberately checks only a valid invariant, not a particular moved-from value.

!!! note "The key separation"

    `std::move(original)` is an expression of a different **value category**. The subsequent `std::string` constructor is where any actual move happens. A cast cannot transfer heap memory by itself.

## Two questions behind the five categories

A useful teaching model asks two questions about an expression:

1. **Does it have identity?** Can it designate an identifiable object, function, or bit-field rather than merely compute a value?
2. **Is it treated as a source from which resources may be reused?** Is it an rvalue in contexts where move operations may be considered?

These are **classification aids**, not the formal definition of whether an object can be moved. A type can delete its move constructor; a `const` object may not support an ordinary stealing move; an rvalue of `int` has no resource to steal. An lvalue can also be copied, modified, or explicitly converted into an xvalue.

### The category tree

```text
                         expression
                         /        \
                    glvalue       rvalue
                    /     \       /    \
                 lvalue  xvalue  xvalue  prvalue
```

The repeated `xvalue` is intentional: it belongs to **both** groupings. The five names describe three fundamental categories plus two unions:

| Category | Identity? | In the rvalue group? | Typical example |
| --- | --- | --- | --- |
| `lvalue` | Yes | No | `variable`, `*pointer`, `++counter` |
| `xvalue` | Yes | Yes | `std::move(variable)`, function returning `T&&` |
| `prvalue` | No result-object identity at the expression level | Yes | `42`, `a + b`, function returning `T` |
| `glvalue` | Yes | Depends | Union of `lvalue` and `xvalue` |
| `rvalue` | Not necessarily | Yes | Union of `xvalue` and `prvalue` |

**Mental model:** an lvalue names or locates something you can revisit; an xvalue identifies something that may be treated as expiring; a prvalue computes a value. The analogy breaks down for functions, bit-fields, and materialized temporaries. In particular, the category does **not** determine an object's storage duration, lifetime, ownership, or whether a move operation exists.

!!! info "C++17 prvalues and result objects"

    Since C++17, a class prvalue can initialize its destination directly without first constructing a separate temporary and moving it. When a glvalue is needed, **temporary materialization** can create a result object. Consequently, “prvalues have no identity” describes the expression category, not a claim that a resulting class object can never exist in memory.

### Value category belongs to an expression, not a type

The type of a declaration and the category of using its name are separate questions. This becomes especially important for references.

```cpp
#include <iostream>
#include <type_traits>
#include <utility>

int main() {
    int value = 7;
    int& left = value;
    int&& right = 42;

    static_assert(std::is_lvalue_reference_v<decltype((value))>);
    static_assert(std::is_lvalue_reference_v<decltype((left))>);
    static_assert(std::is_lvalue_reference_v<decltype((right))>);
    static_assert(std::is_rvalue_reference_v<decltype((std::move(value)))>);

    right = 9;
    std::cout << value << ' ' << right << '\n';  // 7 9
}
```

`right` was **declared** as `int&&`, but the **expression** `right` is an lvalue: it names a stable entity. The double parentheses in `decltype((right))` inspect the expression's category. The special unparenthesized `decltype(right)` would instead report its declared type, `int&&`.

!!! warning "Names do not become xvalues because their types contain &&"

    Inside a function whose parameter is `T&&`, using the parameter by name is an lvalue expression. Moving from it requires an explicit cast or a different operation; the compiler does not silently treat every named rvalue reference as disposable.

## Classify everyday expressions

Here are the cases most likely to appear in code reviews and interviews.

| Expression | Category | Reason |
| --- | --- | --- |
| `x` (named object) | `lvalue` | Names an object |
| `ref` (named `T&` or `T&&` reference) | `lvalue` | A reference name is an lvalue expression |
| `*ptr` | `lvalue` | Designates the pointed-to object |
| `"abc"` | `lvalue` | A string literal is an array object of type `const char[4]` |
| `42`, `3.14`, `true` | `prvalue` | Ordinary scalar literals |
| `a + b` for built-in arithmetic | `prvalue` | Computes a value |
| `++i` for built-in integer `i` | `lvalue` | Returns an lvalue referring to `i` |
| `i++` for built-in integer `i` | `prvalue` | Produces the old value |
| `make()` returning `T` | `prvalue` | Returns by value |
| `get()` returning `T&` | `lvalue` | Returns an lvalue reference |
| `take()` returning `T&&` | `xvalue` | Returns an rvalue reference |
| `std::move(x)` for an object `x` | `xvalue` | Casts to an rvalue reference |

The increment rows concern **built-in** operators; overloaded operators may return different types and categories.

The following test makes the return-type distinctions visible without relying on compiler-specific diagnostic messages:

```cpp
#include <type_traits>
#include <utility>

struct Item {};

Item make_item() { return Item{}; }
Item& get_item(Item& item) { return item; }
Item&& expire_item(Item& item) { return std::move(item); }

int main() {
    Item item;

    static_assert(std::is_same_v<decltype(make_item()), Item>);
    static_assert(std::is_same_v<decltype((get_item(item))), Item&>);
    static_assert(std::is_same_v<decltype((expire_item(item))), Item&&>);
    static_assert(std::is_same_v<decltype((item)), Item&>);
}
```

Here `expire_item` does not own or destroy `item`; it exposes the original object as an xvalue. The caller must still respect that object's lifetime.

### Why string literals are different

```cpp
#include <iostream>
#include <type_traits>

int main() {
    static_assert(std::is_lvalue_reference_v<decltype(("cat"))>);
    static_assert(std::is_same_v<decltype("cat"), const char (&)[4]>);

    std::cout << sizeof("cat") << '\n';  // 4, including '\0'
}
```

A string literal is an array lvalue, not a pointer prvalue. In many contexts it **decays** to `const char*`, but the literal itself remains an array expression. For array decay and `sizeof` details, see `arrays-decay-and-sizeof.md`.

## Rvalue references: binding versus moving

A non-`const` rvalue reference `T&&` can bind directly to an eligible rvalue of type `T`, including an xvalue or prvalue. It cannot bind directly to an ordinary lvalue of type `T`.

```cpp
#include <iostream>
#include <utility>

int main() {
    int number = 10;
    int&& from_temporary = 20;
    int&& from_xvalue = std::move(number);

    from_xvalue = 30;  // Assigns to number: the reference aliases it.
    std::cout << number << ' ' << from_temporary << '\n';  // 30 20
}
```

This code **binds references** and assigns an `int`; it does not invoke a user-defined move constructor. Binding an rvalue reference alone is not the same event as transferring a resource.

**Non-compiling example (intentionally invalid):**

```cpp
int main() {
    int value = 1;
    int&& ref = value;  // Error: an lvalue cannot bind to int&&.
}
```

For `std::move(value)`, the expression is an xvalue and can bind. Whether a subsequent construction moves, copies, or fails to compile depends on the target type's constructors and overload resolution.

## What a move operation actually does

An owning class often has one inexpensive resource handle and one expensive resource: a pointer and its heap allocation, for example. A **move constructor** initializes a new owner by taking the handle; a **move assignment operator** must first release or otherwise manage the destination's old resource, then take the source's handle.

### A minimal owning buffer

This example is intentionally small enough to audit. It implements all five special member functions needed for this ownership model (the Rule of Five), using a null pointer to represent an empty moved-from buffer.

```cpp
#include <algorithm>
#include <cstddef>
#include <iostream>
#include <utility>

class Buffer {
public:
    explicit Buffer(std::size_t size)
        : size_(size), data_(size ? new int[size]{} : nullptr) {}

    ~Buffer() { delete[] data_; }

    Buffer(const Buffer& other)
        : Buffer(other.size_) {
        if (size_ != 0) {
            std::copy_n(other.data_, size_, data_);
        }
        std::cout << "copy constructor\n";
    }

    Buffer& operator=(const Buffer& other) {
        if (this != &other) {
            Buffer copy(other);
            swap(copy);
        }
        return *this;
    }

    Buffer(Buffer&& other) noexcept
        : size_(std::exchange(other.size_, 0)),
          data_(std::exchange(other.data_, nullptr)) {
        std::cout << "move constructor\n";
    }

    Buffer& operator=(Buffer&& other) noexcept {
        if (this != &other) {
            delete[] data_;
            size_ = std::exchange(other.size_, 0);
            data_ = std::exchange(other.data_, nullptr);
        }
        return *this;
    }

    void swap(Buffer& other) noexcept {
        using std::swap;
        swap(size_, other.size_);
        swap(data_, other.data_);
    }

    std::size_t size() const noexcept { return size_; }

private:
    std::size_t size_ = 0;
    int* data_ = nullptr;
};

int main() {
    Buffer first(1000);
    Buffer copied(first);             // Deep copy.
    Buffer moved(std::move(first));  // Steal pointer and size.

    std::cout << first.size() << ' ' << copied.size()
              << ' ' << moved.size() << '\n';

    Buffer destination(5);
    destination = std::move(moved);  // Release old storage, take new storage.
    std::cout << moved.size() << ' ' << destination.size() << '\n';
}
```

Expected output:

```text
copy constructor
move constructor
0 1000 1000
0 1000
```

The move constructor does not allocate a replacement array. The destination takes the allocation, while `std::exchange` sets the source's members to a state the destructor can safely handle. The move assignment operator also checks self-move (`obj = std::move(obj)`) before deleting storage.

!!! tip "State guarantees need precise wording"

    For this `Buffer` implementation, a moved-from source is **guaranteed to be empty** because we wrote that guarantee. The C++ library's general convention for many moved-from standard-library objects is **valid but unspecified state**, unless a particular type or operation promises more. A moved-from object must still be destructible; reuse it through operations whose preconditions it satisfies, typically assignment or a documented reset operation.

### Resources are not all interchangeable

The same ownership-transfer idea applies to RAII wrappers for heap allocations, file descriptors, sockets, or other unique handles. The details differ: a file descriptor wrapper must transfer descriptor ownership and mark the source as not owning it; a `std::mutex` itself is not movable. “Moving a lock” is also not a general license to move a locked synchronization primitive. Keep object invariants and resource-specific rules in view.

Move operations are not automatically cheap: an implementation may perform element-wise work or allocate, depending on the type and context. The performance gain comes from the type's move implementation, not from the punctuation `&&`.

## `std::move` is a cast, not an action

Conceptually, for an object expression `expr`, `std::move(expr)` is comparable to a `static_cast` to an rvalue-reference type determined from the expression. In practical terms, it usually turns an lvalue expression into an xvalue. It neither destroys `expr` nor calls a constructor on its own.

```cpp
#include <iostream>
#include <string>
#include <utility>

int main() {
    std::string text = "hello";
    auto&& expression_alias = std::move(text);

    // No string move constructor was called by this binding.
    expression_alias += "!";
    std::cout << text << '\n';  // hello!
}
```

Here `expression_alias` refers to the same `std::string` object as `text`. The original is still intact because no consuming operation has occurred. Notice again that using the **name** `expression_alias` is an lvalue expression.

!!! warning "A cast does not guarantee a move"

    Move construction requires a viable move constructor (or another selected operation with an equivalent effect). Some classes are nonmovable; others have no move constructor but can copy from an rvalue. `std::move` merely allows overload resolution to consider an rvalue argument.

### A `const` source usually gets copied

This brief example illustrates the common pitfall without exploring the full `const T&&` rule set.

```cpp
#include <iostream>
#include <utility>

struct Tracer {
    Tracer() = default;
    Tracer(const Tracer&) { std::cout << "copy\n"; }
    Tracer(Tracer&&) noexcept { std::cout << "move\n"; }
};

int main() {
    Tracer mutable_value;
    const Tracer fixed_value;

    Tracer a(std::move(mutable_value));  // move
    Tracer b(std::move(fixed_value));    // copy
}
```

`std::move(fixed_value)` retains `const`, yielding a `const Tracer&&` expression. It cannot bind to `Tracer&&` (which would allow mutation), so `Tracer(const Tracer&)` is selected. A type with different constructor overloads could behave differently; the rule is **not** “moving `const` always copies.”

### Moved-from does not mean destroyed

```cpp
#include <iostream>
#include <memory>
#include <utility>

int main() {
    auto original = std::make_unique<int>(17);
    auto destination = std::move(original);

    std::cout << std::boolalpha << (original == nullptr) << '\n';
    std::cout << *destination << '\n';

    original = std::make_unique<int>(23);  // Reassignment is fine.
    std::cout << *original << '\n';
}
```

For `std::unique_ptr`, the moved-from pointer is specifically guaranteed to be empty (`nullptr`). That is a property of `unique_ptr`, not a blanket rule for every moved-from type. Accessing `*original` **before** restoring ownership would violate the dereference precondition and cause undefined behavior.

## Three bugs that are easy to ship

### Moving too early

If you intend to keep the original value, copying or rearranging the program's operations is safer than moving and hoping the source is unchanged.

```cpp
#include <iostream>
#include <string>
#include <utility>
#include <vector>

int main() {
    std::string label = "report";
    std::cout << "Submitting: " << label << '\n';

    std::vector<std::string> queue;
    queue.push_back(std::move(label));

    // Do not depend on label still containing "report" here.
    label = "next report";  // Restores a known value before reuse.
    std::cout << label << '\n';
}
```

After an actual move, avoid inspecting values whose exact post-move state is unspecified. Assigning a new value is a straightforward way to establish a new invariant before using it again.

### Adding `std::move` to every return

When returning a named eligible local object by value, C++ permits **named return value optimization (NRVO)**. Even when NRVO is not performed, eligible local return expressions have special implicit-move rules. Writing `std::move` on that local usually removes the NRVO opportunity.

```cpp
#include <string>
#include <utility>

std::string good() {
    std::string result = "payload";
    return result;  // NRVO is permitted; otherwise move can be used.
}

std::string less_good() {
    std::string result = "payload";
    return std::move(result);  // Prevents NRVO for this return expression.
}

int main() {
    auto a = good();
    auto b = less_good();
}
```

The second function is generally well-formed, but may introduce a move where the first can construct directly in the caller. NRVO is optional; never claim a particular compiler **must** perform it.

A different rule applies when returning a same-type prvalue:

```cpp
#include <string>

std::string make_message() {
    return std::string("payload");
}

int main() {
    std::string message = make_message();
}
```

In C++17 and later, the same-type prvalue is used to initialize the result object directly (**guaranteed copy elision** in the relevant initialization contexts). This is distinct from optional NRVO. `std::move(std::string("payload"))` would turn that prvalue into an xvalue and lose this direct-construction property.

!!! note "A useful return rule"

    For ordinary by-value returns, write `return local;` or `return T{...};` rather than automatically wrapping the expression in `std::move`. There are exceptions involving return types and specific APIs, but they should be deliberate rather than habitual.

### Expecting a move from every rvalue

```cpp
#include <iostream>
#include <utility>

struct CopyOnly {
    CopyOnly() = default;
    CopyOnly(const CopyOnly&) { std::cout << "copy\n"; }
};

int main() {
    CopyOnly first;
    CopyOnly second(std::move(first));  // copy
}
```

This class has no move constructor. Its copy constructor can bind to the xvalue, so `std::move` still results in a copy. Conversely, a type that explicitly deletes a matching move constructor may cause such code to **fail to compile** instead of falling back to a copy.

## Self-check: predict before compiling

### Exercise: classify the expressions

For each expression, choose `lvalue`, `xvalue`, or `prvalue`.

```cpp
#include <string>
#include <utility>

std::string make_text() { return "text"; }
std::string& borrow(std::string& s) { return s; }

int main() {
    std::string name = "Ada";
    std::string&& r = std::string("temporary");

    // Classify: name, r, std::move(name), make_text(), borrow(name), "hi"
}
```

??? note "Answer and reasoning"

    | Expression | Category | Why |
    | --- | --- | --- |
    | `name` | `lvalue` | Names a variable |
    | `r` | `lvalue` | A named rvalue reference is an lvalue expression |
    | `std::move(name)` | `xvalue` | Produces an rvalue-reference expression |
    | `make_text()` | `prvalue` | Returns `std::string` by value |
    | `borrow(name)` | `lvalue` | Returns `std::string&` |
    | `"hi"` | `lvalue` | String literal array |

### Exercise: will it compile?

This **intentionally non-compiling example** contains one invalid binding. Which line fails?

```cpp
#include <utility>

int main() {
    int count = 5;
    int&& a = 12;
    int&& b = std::move(count);
    int&& c = count;  // One invalid binding.
}
```

??? note "Answer and reasoning"

    `int&& c = count;` fails because `count` is an lvalue expression. Both `12` (a prvalue) and `std::move(count)` (an xvalue) can bind to `int&&`.

### Exercise: how many copies and moves?

Assume the constructors shown are the selected overloads and ignore any unrelated optimizer effects.

```cpp
#include <iostream>
#include <utility>

struct Tracer {
    Tracer() = default;
    Tracer(const Tracer&) { std::cout << "copy\n"; }
    Tracer(Tracer&&) { std::cout << "move\n"; }
};

int main() {
    Tracer original;
    const Tracer frozen;
    Tracer one(original);
    Tracer two(std::move(original));
    Tracer three(std::move(frozen));
}
```

??? note "Answer and reasoning"

    The program prints:

    ```text
    copy
    move
    copy
    ```

    The named `original` is an lvalue, so `one` copies. `std::move(original)` produces an xvalue that matches `Tracer(Tracer&&)`. The `const` qualification survives `std::move(frozen)`, preventing a match with the non-`const` move constructor; the copy constructor remains viable.

### Exercise: review the return statement

Which function preserves an NRVO opportunity? Is the other function necessarily incorrect?

```cpp
#include <vector>
#include <utility>

std::vector<int> build_a() {
    std::vector<int> numbers{1, 2, 3};
    return numbers;
}

std::vector<int> build_b() {
    std::vector<int> numbers{1, 2, 3};
    return std::move(numbers);
}

int main() {
    auto a = build_a();
    auto b = build_b();
}
```

??? note "Answer and reasoning"

    `build_a` preserves the opportunity for NRVO. `build_b` is still valid C++, but its explicit cast prevents NRVO on that return expression and may require moving the vector instead. If `build_a` does not receive NRVO, the local variable is eligible for the language's implicit-move treatment. Prefer `return numbers;` in this ordinary case.

## Quick reference

| Question | Rule of thumb | Important limit |
| --- | --- | --- |
| Is a named `T&&` variable an rvalue expression? | No, its name is an `lvalue` | Its declared type is still `T&&` |
| Does `std::move(x)` move anything immediately? | No, it changes the expression category | The next operation might move, copy, or be ill-formed |
| Does an xvalue have identity? | Yes | Identity does not guarantee a cheap move |
| Is a prvalue necessarily a temporary that must be moved? | No | C++17 direct construction often avoids a separate temporary |
| Can `T&&` bind to a named `T` lvalue? | Not directly | An explicit cast can yield an xvalue |
| Is a moved-from object destroyed? | No | Only documented post-move operations and invariants are safe to assume |
| Does `std::move` remove `const`? | No | A conventional non-`const` move constructor cannot bind to `const T&&` |
| Should a local return expression use `std::move`? | Usually not | It may block NRVO; inspect special cases individually |
| Is move always faster than copy? | No | Actual work depends on the class and operation |

**The durable mental model:** value categories describe **expressions**. Reference types describe **declarations and bindings**. Move operations describe **the work performed by selected functions**. Keeping these three layers separate makes modern C++ code much easier to reason about.
