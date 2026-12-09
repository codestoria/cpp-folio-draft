---
title: "Member Function Ref-Qualifiers"
description: "Use member function ref-qualifiers to control calls on lvalues and rvalues and prevent dangling references."
tags:
  - const
  - functions
  - move semantics
  - references
---

# Member Function Ref-Qualifiers: Controlling Calls on Lvalues and Rvalues

!!! info "Before you begin"

    - **Standard baseline:** C++17 / C++20
    - **Prerequisites:** Value categories, temporary object lifetime, references, and `const` member functions.

## What You'll Learn

- How `&`, `&&`, `const &`, and `const &&` constrain member function calls.
- How ref-qualified overloads distinguish persistent objects from temporary objects.
- Why `const &` alone cannot prevent dangling references.
- How to design safe accessors and move-aware interfaces.

Consider this expression (a non-runnable excerpt):

```cpp
const std::string& name = User{"Alice"}.name();
```

If `name()` returns a reference to an internal string, the expression may compile perfectly. Yet the temporary `User` is destroyed at the end of the declaration's full-expression, leaving `name` dangling. Reading the destroyed string through that reference is undefined behavior (UB).

The problem is not missing `const`. It is that the interface allows borrowing from an object that is about to disappear.

Member function ref-qualifiers give an interface a way to distinguish these calls at compile time. Focus first on safe borrowing and overload resolution; move-aware APIs can follow once you understand move semantics.

## 1. The Mental Model

A non-static member function has an implicit object argument: the object on which it is called. Its cv-qualifiers and ref-qualifier determine how that argument can bind to the implicit object parameter.

Think of a ref-qualifier as an admission rule for the receiver of a call. An `&`-qualified function accepts an appropriate lvalue receiver; an `&&`-qualified function accepts an appropriate rvalue receiver.

The analogy stops at overload resolution. These qualifiers do not track ownership, inspect runtime lifetimes, or guarantee that an accepted object will remain alive.

### Syntax and classification

The following is a declaration-only excerpt, not a standalone program.

```cpp
class Buffer {
public:
    void inspect() &;
    void inspect() const &;
    void inspect() &&;
    void inspect() const &&;
};
```

The ref-qualifier follows the cv-qualifier and precedes any `noexcept` specification.

| Declaration | Non-const lvalue | Const lvalue | Non-const rvalue | Const rvalue |
| --- | --- | --- | --- | --- |
| `void f() &` | Yes | No | No | No |
| `void f() const &` | Yes | Yes | Yes | Yes |
| `void f() &&` | No | No | Yes | No |
| `void f() const &&` | No | No | Yes | Yes |
| `void f()` | Yes | No | Yes | No |
| `void f() const` | Yes | Yes | Yes | Yes |

The table describes each declaration in isolation, not which overload wins when several candidates exist. It assumes ordinary non-volatile objects of the declaring class.

!!! warning "The const lvalue-reference exception"

    `const &` is a ref-qualifier combined with a cv-qualifier. Its implicit object parameter behaves like a reference to a const object, which can bind to rvalues as well as lvalues. Do not interpret it as an unconditional ban on temporary receivers.

### What happens to `this`?

Inside an `&&`-qualified member function, `this` is still a pointer and `*this` is still an lvalue expression. The qualifier controls the call, not the value category of expressions inside the function.

Likewise, a named rvalue-reference variable is an lvalue expression when used by name. Use `std::move` when you intentionally need an xvalue.

## 2. Overload Resolution in Practice

The following complete program demonstrates all four combinations.

```cpp
#include <iostream>
#include <utility>

struct Probe {
    void inspect() & { std::cout << "mutable lvalue\n"; }
    void inspect() const & { std::cout << "const lvalue\n"; }
    void inspect() && { std::cout << "mutable rvalue\n"; }
    void inspect() const && { std::cout << "const rvalue\n"; }
};

int main() {
    Probe p;
    const Probe cp;
    p.inspect();
    cp.inspect();
    Probe{}.inspect();
    std::move(cp).inspect();

    Probe&& ref = Probe{};
    ref.inspect();
    std::move(ref).inspect();
}
```

Expected output:

```text
mutable lvalue
const lvalue
mutable rvalue
const rvalue
mutable lvalue
mutable rvalue
```

When all four overloads are available, the best match preserves the receiver's constness and prefers the appropriate reference binding. For a mutable rvalue, `&&` wins over `const &`; for a const rvalue, `const &&` wins over `const &`.

`std::move` does not move an object by itself. It casts its argument to an rvalue reference, enabling rvalue-oriented overload resolution. In this example, no resources are transferred.

## 3. Restricting Mutation to Lvalues

Some operations make sense only when the caller has an object it can continue using. A configuration setter is one example.

```cpp
#include <iostream>

class Config {
    int timeout_ = 10;

public:
    void set_timeout(int seconds) & {
        timeout_ = seconds;
    }

    void set_timeout(int) && = delete;

    int timeout() const {
        return timeout_;
    }
};

int main() {
    Config config;
    config.set_timeout(30);
    std::cout << config.timeout() << '\n';

    // Config{}.set_timeout(30);  // Compile-time error: deleted overload.
}
```

Expected output:

```text
30
```

The `&` qualifier already prevents the setter from being called on a temporary. The deleted `&&` overload makes that policy explicit and can improve diagnostics.

This is an API design choice, not a universal safety rule. Mutating a temporary is not inherently undefined behavior. Builders and fluent interfaces often support it deliberately.

## 4. Preventing Dangling References

### The unsafe accessor

This program compiles and runs safely as written. Uncommenting the declaration creates a dangling reference; subsequently reading the referenced string would cause UB.

```cpp
#include <iostream>
#include <string>

struct User {
    std::string value;

    const std::string& name() const & {
        return value;
    }
};

int main() {
    User user{"Alice"};
    std::cout << user.name() << '\n';

    // const std::string& bad = User{"Bob"}.name();
    // std::cout << bad;  // UB if executed with the declaration above.
}
```

The `const &` overload accepts the temporary `User`. Returning a reference through a function call does not extend the lifetime of that temporary receiver.

### A borrowing-only interface

Reject both mutable and const rvalues explicitly.

```cpp
#include <iostream>
#include <string>
#include <utility>

class User {
    std::string name_;

public:
    explicit User(std::string name) : name_(std::move(name)) {}

    std::string& name() & { return name_; }
    const std::string& name() const & { return name_; }

    std::string& name() && = delete;
    const std::string& name() const && = delete;
};

int main() {
    User user{"Alice"};
    user.name() = "Bob";
    const User& view = user;
    std::cout << view.name() << '\n';

    // User{"Eve"}.name();      // Compile-time error.
    // std::move(view).name();  // Compile-time error.
}
```

Expected output:

```text
Bob
```

Deleted functions participate in overload resolution. If a deleted overload is the best match, the call is ill-formed; the compiler does not fall back to `const &`.

For an accessor that exposes only read-only borrowing, `const T& get() const &` paired with `const T& get() const && = delete` is sufficient to reject both kinds of rvalues.

!!! warning "Borrowing is still a lifetime contract"

    Ref-qualifiers do not make references lifetime-safe in general. A reference obtained from an lvalue can still dangle when its owner is destroyed or when an operation invalidates the referenced storage. The same concern applies to pointers, iterators, `std::string_view`, and `std::span` (C++20).

## 5. Borrow from Lvalues, Return Values from Rvalues

Instead of rejecting temporary receivers, an accessor can return an owning value from them. This is useful when a caller wants to extract a resource from an object it no longer needs.

```cpp
#include <iostream>
#include <string>
#include <utility>

class Document {
    std::string text_;

public:
    explicit Document(std::string text) : text_(std::move(text)) {}

    std::string& text() & { return text_; }
    const std::string& text() const & { return text_; }

    std::string text() && { return std::move(text_); }
    std::string text() const && { return text_; }
};

int main() {
    Document doc{"draft"};
    doc.text() += " updated";
    std::cout << doc.text() << '\n';

    std::string owned = Document{"temporary"}.text();
    std::cout << owned << '\n';

    std::string extracted = std::move(doc).text();
    std::cout << extracted << '\n';

    const Document archived{"archive"};
    std::string copied = std::move(archived).text();
    std::cout << copied << '\n';
}
```

Expected output:

```text
draft updated
temporary
draft updated
archive
```

The mutable rvalue overload moves the internal string into an independent result. The const rvalue overload copies it because the ordinary string move constructor requires a non-const rvalue.

Inside `text() &&`, the expression `text_` is an lvalue. That is why `std::move(text_)` is needed to request a move from the member. After extraction, `doc` remains alive and its string is valid but in an unspecified state.

!!! warning "Return an owning value"

    Do not replace the value return type with `std::string&&`: that would return another reference to the internal member rather than an independent owning result.

## 6. Common Pitfalls

| Mistake | Correction |
| --- | --- |
| Assuming `const &` rejects temporaries | Delete `const &&` or provide a safe value-returning rvalue overload. |
| Assuming `*this` becomes an rvalue in an `&&` function | Use `std::move(*this)` only when an rvalue expression is intended. |
| Assuming `std::move(obj)` destroys `obj` | It changes the expression category; the object's lifetime is unchanged. |
| Returning `T&&` to avoid dangling references | Return an owning `T` by value instead. |
| Mixing unqualified and ref-qualified overloads with the same parameter list | Use consistent ref-qualification across that overload family. |

For example, the following declaration-only excerpt is ill-formed:

```cpp
struct Invalid {
    void run();
    void run() &&;  // Compile-time error.
};
```

An unqualified member function is not equivalent to an `&`-qualified function: an unqualified non-const member function has a special binding allowance for rvalue receivers.

## 7. Self-Check

### Exercise 1: Which calls compile?

This complete program includes three candidate calls as comments. Predict which can be uncommented independently.

```cpp
#include <utility>

struct X {
    void f() const & {}
    void f() && = delete;
};

int main() {
    X x;
    const X cx;
    // x.f();
    // X{}.f();
    // std::move(cx).f();
}
```

??? note "Solution"

    - `x.f()` compiles: the `const &` overload accepts the lvalue.
    - `X{}.f()` fails: the deleted `&&` overload is the best match.
    - `std::move(cx).f()` compiles: the non-const `&&` overload cannot bind to a const receiver, so `const &` is selected.

    To reject the third call as well, add `void f() const && = delete;`.

### Exercise 2: What is the value category of `*this`?

```cpp
#include <iostream>
#include <type_traits>

struct X {
    void check() && {
        std::cout << std::boolalpha
                  << std::is_lvalue_reference_v<decltype(*this)> << '\n';
    }
};

int main() {
    X{}.check();
}
```

??? note "Solution"

    The output is `true`. The receiver is an rvalue at the call site, but dereferencing `this` produces an lvalue inside the function.

### Exercise 3: Fix the borrowing bug

The following declaration-only excerpt is not a standalone program.

```cpp
#include <string>

struct Record {
    std::string data;
    const std::string& get() const & { return data; }
};
```

How would you reject temporary receivers without removing read-only access for lvalues?

??? note "Solution"

    Add a deleted const rvalue overload. It is preferred over `const &` for both mutable and const rvalues in this overload set.

    ```cpp
    #include <string>

    struct Record {
        std::string data;
        const std::string& get() const & { return data; }
        const std::string& get() const && = delete;
    };

    int main() {
        const Record record{"safe"};
        const std::string& borrowed = record.get();
        return borrowed.empty() ? 1 : 0;
    }
    ```

## 8. Takeaways and Cheat Sheet

Choose qualifiers according to the lifetime and ownership contract of the API, not as decoration on every member function.

| API intent | Recommended declaration pattern |
| --- | --- |
| Mutate only mutable lvalues | `void update() &` |
| Read without borrowing | `T get() const` |
| Borrow mutable internal state | `T& get() &` |
| Borrow read-only state and reject rvalues | `const T& get() const &` plus `const T& get() const && = delete` |
| Extract an owning value from a mutable rvalue | `T get() &&` |
| Copy an owning value from a const rvalue | `T get() const &&` |

- Ref-qualifiers constrain implicit object parameter binding at compile time.
- `const &` alone does not reject rvalues.
- `*this` remains an lvalue, even inside an `&&`-qualified function.
- Borrow from persistent objects when appropriate; reject temporary receivers or return owning values from them.
- Ref-qualifiers complement lifetime management rather than replacing it.
