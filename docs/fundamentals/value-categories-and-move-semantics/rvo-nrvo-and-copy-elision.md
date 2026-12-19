---
title: "RVO, NRVO, and Copy Elision"
description: "Understand return value optimization, C++17 prvalue semantics, temporary materialization, and when returning objects by value avoids copies and moves."
tags:
  - rvo
  - nrvo
  - copy elision
  - move semantics
  - object lifetime
---

# RVO, NRVO, and Copy Elision

!!! info "Before you begin"

    - **Standard baseline:** C++17 / C++20. Earlier standards are discussed where their behavior differs; C++23 return-expression changes are identified separately.
    - **Prerequisites:** Constructors and destructors, copy and move semantics, expression value categories, and basic reference binding.

Why can a function return an object by value even when both its copy and move constructors are deleted?

Predict whether the following program compiles under C++17:

```cpp
#include <iostream>

struct Token {
    Token() { std::cout << "construct\n"; }
    Token(const Token&) = delete;
    Token(Token&&) = delete;
    ~Token() { std::cout << "destroy\n"; }
};

Token make_token() {
    return Token{};
}

int main() {
    Token token = make_token();
}
```

Output in C++17 and later:

```text
construct
destroy
```

Look at the two lines of output. There is only one construction and one destruction. The expression `Token{}` initializes the result directly, and that result is the caller's `token`. There is no intermediate `Token` to copy or move.

Now replace the body of `make_token` with a declaration of a named local `Token token;` followed by `return token;`. The resulting function is ill-formed: returning that named local would require a viable, accessible, non-deleted copy or move operation even if a compiler could omit it.

Both functions return a `Token` by value. The difference is whether the return expression initializes a new object directly or names an existing object.

??? info "Mental model: constructing a result vs. transferring an existing object"

    Start by asking whether there is already a source object whose value must be transferred to the destination.

    In `return Token{};`, the prvalue supplies the initialization of the result object. No separate source `Token` is required. In `return token;`, the name denotes an existing local object. The compiler may combine that object with the result through NRVO, but the return must still be valid without that optimization.

    The distinction is part of the C++ object model, not simply a question of how aggressively the compiler optimizes the code.

## What you'll learn

- Distinguish traditional return value optimization (RVO) from named return value optimization (NRVO).
- Understand why C++17 same-type prvalue initialization does not require a copy or move constructor.
- Identify when prvalues initialize objects directly and when temporary materialization creates a separate object.
- Recognize the boundaries involving function parameters, subobjects, `emplace`, and reference binding.
- Write return statements that enable NRVO and avoid unnecessary moves.

## Where is the returned object constructed?

Consider a function returning a class object by value. Compare two construction paths: first construct a separate source and then move from it, or construct the result in its destination from the beginning.

[![RVO vs Move Construction][rvo-direct-vs-move-construction]][rvo-direct-vs-move-construction]

[rvo-direct-vs-move-construction]: ../../assets/figures/fundamentals/value-categories-and-move-semantics/rvo-nrvo-and-copy-elision/rvo-direct-vs-move-construction.jpg

The first path involves two objects with separate lifetimes. The second requires no intermediate source object.

??? info "Mental model: object construction vs. machine-level storage"

    The diagram describes object construction, not a required stack layout. Many ABIs implement certain class returns using caller-provided result storage, sometimes called a hidden return slot. Small or trivial objects may instead use registers or other mechanisms.

    The C++ standard does not require a particular calling convention. When reasoning about copy elision, count the objects and construction operations required by the language rather than assuming where their bytes are stored.

### Two mechanisms with similar results

Two return statements can produce the same constructor trace without relying on the same rule. The term *copy elision* is commonly used for both optional elision and the required direct construction introduced by C++17. Keep their well-formedness requirements separate.

| Mechanism | Typical return statement | C++17 / C++20 behavior |
| --- | --- | --- |
| RVO (unnamed return, traditional terminology) | `return Widget{};` | Same-type prvalue initializes the result directly |
| NRVO (named return) | `return local;` | Compiler is permitted to omit a copy or move |
| Ordinary move or copy | `return std::move(local);` | An existing object initializes the result through constructor selection |

In older standards, unnamed return value optimization could omit a copy or move from a temporary. Starting in C++17, a same-type class prvalue can initialize its result object directly, with no intermediate object that needs to be copied or moved. The familiar name RVO remains useful, but the underlying language mechanism has changed.

## Returning a prvalue: RVO before and after C++17

### Returning a prvalue

Use a class that prints a message from each constructor and its destructor. How many messages would you expect if the result were moved through a separate temporary?

```cpp
#include <iostream>

struct Trace {
    Trace() { std::cout << "construct\n"; }
    Trace(const Trace&) { std::cout << "copy\n"; }
    Trace(Trace&&) noexcept { std::cout << "move\n"; }
    ~Trace() { std::cout << "destroy\n"; }
};

Trace make_trace() {
    return Trace{};
}

int main() {
    Trace result = make_trace();
    std::cout << "using result\n";
}
```

Output in C++17 and later:

```text
construct
using result
destroy
```

The return expression `Trace{}` is a prvalue of the function's return type. The call expression `make_trace()` is also a prvalue of type `Trace`. In this initialization, the final result object is `result`.

The `Trace` constructor initializes that object directly. There is no separate temporary `Trace` that must first be moved into a function result and then moved into `result`.

### Before and after C++17

Before C++17, the conceptual model involved temporary objects and copy or move construction, although implementations were permitted to omit those operations under the copy-elision rules.

| Property | C++11 / C++14 | C++17 and later |
| --- | --- | --- |
| `return Trace{};` | Unnamed copy elision is optional | Same-type prvalue directly initializes the result |
| `Trace result = make_trace();` | Another eligible elision may occur | Same-type prvalue initializes `result` directly |
| Viable, accessible, non-deleted copy or move operation | Required even if elided | Not required for the same-type prvalue initialization |
| Can a flag disable these direct constructions? | Optional elision can often be disabled | No; the construction semantics are required by the language |

!!! note "Guaranteed copy elision is conventional terminology"

    C++17's same-type prvalue rule is often called *guaranteed copy elision* or *mandatory copy elision*. Strictly speaking, no existing copy or move operation is removed in these cases: the language does not require an intermediate source object or such an operation in the first place.

## Returning a named local: NRVO

### Returning a named local object

What changes if the factory needs to modify the object before returning it? Instead of returning `Trace{}`, give the object a name, set its value, and return that name:

```cpp
#include <iostream>

struct Trace {
    int value = 0;

    Trace() { std::cout << "construct\n"; }
    Trace(const Trace& other) : value(other.value) {
        std::cout << "copy\n";
    }
    Trace(Trace&& other) noexcept : value(other.value) {
        std::cout << "move\n";
    }
    ~Trace() { std::cout << "destroy\n"; }
};

Trace make_trace() {
    Trace local;
    local.value = 42;
    return local;
}

int main() {
    Trace result = make_trace();
    std::cout << result.value << '\n';
}
```

One possible output when NRVO is performed:

```text
construct
42
destroy
```

Another possible output when NRVO is not performed in C++17 or C++20:

```text
construct
move
destroy
42
destroy
```

With NRVO, `local` and the result object are treated as two names for the same object. Construction occurs directly in result storage, and the object survives the return from `make_trace`. Without NRVO, the local object initializes the result through the selected constructor and is then destroyed as the function exits.

Both outputs are permitted by the language. **NRVO is optional**, even in C++17 and C++20.

[![NRVO vs Fallback Move][nrvo-vs-move-mechanics]][nrvo-vs-move-mechanics]

[nrvo-vs-move-mechanics]: ../../assets/figures/fundamentals/value-categories-and-move-semantics/rvo-nrvo-and-copy-elision/nrvo-vs-move-mechanics.jpg

??? info "Mental model: identical output vs. identical language rules"

    With NRVO, the local and the result are two ways of referring to the same object. Without NRVO, they are distinct objects, and a constructor initializes the result from the local.

    The first trace looks just like the earlier prvalue example. That does not make the rules interchangeable: the prvalue case does not require a copy or move constructor, while the named-local case must be valid even if NRVO is skipped.

### Conditions for NRVO

For the ordinary class return-by-value case, NRVO is permitted when the return operand names a non-volatile object with automatic storage duration whose type matches the function's class return type, ignoring top-level cv-qualification. A function parameter or an exception-handler parameter is excluded.

| Return operand (function returns `Widget`) | NRVO eligible? | Reason |
| --- | --- | --- |
| `return local;` for a local `Widget` | Yes | Same-type non-volatile automatic object |
| `return local;` for a local `const Widget` | Yes | Top-level `const` does not prevent NRVO |
| `return local;` for a local `volatile Widget` | No | Volatile object is excluded |
| `return parameter;` for a by-value `Widget` parameter | No | Function parameter is excluded |
| `return global;` for a global `Widget` | No | Not an automatic local object |
| `return member;` for a non-static data member | No | Not an eligible local object |
| `return std::move(local);` | No | Operand is a function-call expression, not the eligible object's name |
| `return Widget{};` | Not an NRVO case | Same-type prvalue construction applies instead |

Eligibility only means the compiler is allowed to perform NRVO. It does not guarantee that it will do so. If NRVO is not performed, the return must still be valid under the ordinary return initialization and implicit-move rules.

A `const` local object may qualify for NRVO, but if elision does not occur, its const qualification can prevent binding to an ordinary non-const move constructor. This may select a copy instead or make the return ill-formed if no usable constructor exists.

### Why returning a named local can move without `std::move`

An ordinary use of a named local variable is an lvalue expression. However, return initialization has special rules for eligible local objects and certain parameters: overload resolution can select a move constructor even though the return operand names a variable.

```cpp
#include <iostream>
#include <memory>

std::unique_ptr<int> make_number() {
    auto result = std::make_unique<int>(42);
    return result;
}

std::unique_ptr<int> pass_through(std::unique_ptr<int> value) {
    return value;
}

int main() {
    auto number = pass_through(make_number());
    std::cout << *number << '\n';
}
```

Output:

```text
42
```

`std::unique_ptr` cannot be copied. Returning `result` is valid because NRVO is permitted, and the implicit-move rules can select its move constructor when elision is not performed. Returning the parameter `value` is also valid, although that parameter is not eligible for NRVO.

In C++17 and C++20, the applicable return rules provide special overload-resolution treatment for move-eligible operands. C++23 changes the formulation by treating move-eligible expressions as xvalues in the relevant contexts. For ordinary movable local objects returned by value, the practical advice is the same: return the local by name.

!!! warning "Optional NRVO cannot rescue an ill-formed return"

    If a type has no usable copy or move constructor, returning a named local of that type is ill-formed even when the compiler could theoretically construct it in the caller's result storage. Optional NRVO is not a substitute for a well-formed return statement.

### Multiple return paths and NRVO

Does adding a second return statement prevent NRVO? Compare these three functions. Pay attention to which objects are alive together and which object each branch returns. The program does not print constructor traces; it illustrates the structure of the return paths.

```cpp
#include <string>

struct Widget {
    std::string name;
};

Widget one_local(bool flag) {
    Widget result{"default"};
    if (flag) {
        result.name = "first";
        return result;
    }
    result.name = "second";
    return result;
}

Widget competing_locals(bool flag) {
    Widget first{"first"};
    Widget second{"second"};
    if (flag) {
        return first;
    }
    return second;
}

Widget separate_branches(bool flag) {
    if (flag) {
        Widget first{"first"};
        return first;
    } else {
        Widget second{"second"};
        return second;
    }
}

int main() {
    auto a = one_local(true);
    auto b = competing_locals(false);
    auto c = separate_branches(true);
}
```

- `one_local` returns the same local object on every path and is a straightforward NRVO candidate.
- `competing_locals` returns one of two simultaneously live local objects. This can make it harder or impossible for an implementation to apply NRVO on every path, but the individual named return expressions are not categorically excluded by the language rule.
- `separate_branches` creates candidates in non-overlapping scopes. An implementation can have more opportunities to construct the selected object directly in result storage.

Actual NRVO decisions depend on the compiler, control flow, and build settings. When each branch can produce a prvalue directly, the following form avoids relying on optional NRVO altogether (function excerpt using the same `Widget` type):

```cpp
Widget make_widget(bool flag) {
    if (flag) {
        return Widget{"first"};
    }
    return Widget{"second"};
}
```

Each return operand is a same-type prvalue. The direct construction rule applies independently to each branch.

## Why `return std::move(local)` is usually a mistake

### An unnecessary cast can prevent NRVO

When a local object is already eligible for NRVO and implicit move, adding `std::move` does not improve the return path. Under C++17 and C++20 it prevents NRVO, because the return operand is no longer the eligible local object's name.

```cpp
#include <iostream>
#include <utility>

struct Trace {
    Trace() { std::cout << "construct\n"; }
    Trace(const Trace&) { std::cout << "copy\n"; }
    Trace(Trace&&) noexcept { std::cout << "move\n"; }
    ~Trace() { std::cout << "destroy\n"; }
};

Trace make_trace() {
    Trace local;
    return std::move(local);
}

int main() {
    Trace result = make_trace();
    std::cout << "using result\n";
}
```

Output under the C++17 / C++20 object model:

```text
construct
move
destroy
using result
destroy
```

The explicit cast produces an xvalue referring to `local`, so the result is move-constructed from an existing object. The caller's initialization from the function's prvalue still does not require another move.

The better form is `return local;`. It permits NRVO and still allows implicit move when NRVO is not performed.

!!! tip "Watch for pessimizing moves"

    GCC and Clang can warn about return statements such as `return std::move(local);` with `-Wpessimizing-move`. They can also diagnose some redundant moves with `-Wredundant-move`. Warning availability and wording depend on the compiler version.

    An explicit move can be appropriate when returning from a non-eligible source, such as a data member that you intentionally want to consume. That is a different ownership decision from returning a fresh local result.

### Do not move a prvalue that can initialize its result directly

The same principle applies to a same-type prvalue. `return std::move(Widget{});` forces reference binding to a temporary and presents an xvalue to the return initialization. It does not improve `return Widget{};`.

Likewise, `Widget item = std::move(make_widget());` can introduce a move where `Widget item = make_widget();` would initialize `item` directly. Use a prvalue as-is when the destination can be initialized from it directly.

## What exactly does a C++17 prvalue initialize?

### A prvalue initializes its result object

So far, the examples have focused on return statements. The same rule also explains why an immovable object can be initialized in a variable or passed directly to a by-value parameter.

For initialization from a prvalue of the same class type as the destination (ignoring cv-qualification), the initializer can directly initialize the destination when it is not a potentially-overlapping subobject. This applies to more than return statements.

```cpp
#include <iostream>

struct Immovable {
    int value;

    explicit Immovable(int n) : value(n) {}
    Immovable(const Immovable&) = delete;
    Immovable(Immovable&&) = delete;
};

Immovable make_value() {
    return Immovable{42};
}

void take_value(Immovable value) {
    std::cout << value.value << '\n';
}

int main() {
    Immovable a = Immovable{1};
    Immovable b(Immovable{2});
    Immovable c = make_value();

    std::cout << a.value << ' ' << b.value << ' ' << c.value << '\n';
    take_value(Immovable{3});
}
```

Output in C++17 and later:

```text
1 2 42
3
```

The initializers for `a`, `b`, and `c` are same-type prvalues. The by-value parameter of `take_value` can also be initialized directly from `Immovable{3}`. No copy or move constructor is required for any of these initializations.

The term *copy-initialization* in a declaration such as `Immovable a = Immovable{1};` names a syntactic and semantic initialization category. It does not imply that a copy constructor is called.

### Initialization is not assignment

Compare `Trace item = make_trace();` with `item = make_trace();`. Both use `=`, but only the first initializes a new object. The second must operate on an object whose lifetime has already begun.

```cpp
#include <iostream>

struct Trace {
    Trace() { std::cout << "construct\n"; }

    Trace& operator=(Trace&&) noexcept {
        std::cout << "move assign\n";
        return *this;
    }
};

Trace make_trace() {
    return Trace{};
}

int main() {
    Trace item = make_trace();
    item = make_trace();
}
```

Output:

```text
construct
construct
move assign
```

The first statement initializes `item`. The second creates a new result object for the right-hand side, binds it to the move-assignment parameter, and calls the assignment operator. `item` already exists, so direct initialization of `item` cannot replace assignment.

### The destructor must still be usable

A deleted copy or move constructor does not prevent same-type prvalue initialization, but the destructor must still satisfy the relevant accessibility and deletion rules. In particular, the destructor of a returned class type must be accessible and non-deleted at the return statement, even when no separate temporary is destroyed there.

Consider this intentionally ill-formed declaration excerpt:

```cpp
struct NoDestroy {
    NoDestroy() = default;
    ~NoDestroy() = delete;
};

NoDestroy make_value() {
    return NoDestroy{};  // ill-formed: deleted destructor
}
```

Guaranteed direct construction does not waive the rules governing object destruction.

[![C++17 Prvalues: Direct Initialization vs Temporary Materialization][prvalue-direct-init-vs-materialization]][prvalue-direct-init-vs-materialization]

[prvalue-direct-init-vs-materialization]: ../../assets/figures/fundamentals/value-categories-and-move-semantics/rvo-nrvo-and-copy-elision/prvalue-direct-init-vs-materialization.jpg

## When does a prvalue become a temporary object?

### When a prvalue must become an identifiable object

A variable of type `Widget` can be initialized directly from `Widget{}`. But what if you bind a reference to that same expression? A reference needs an object to denote, even when there is no separately declared destination variable.

The **temporary materialization conversion** converts a prvalue of type `T` to an xvalue of type `T` by initializing a temporary object as the prvalue's result object. The resulting xvalue denotes that temporary.

For example, binding an object prvalue to a reference requires an object for that reference to denote:

```cpp
#include <iostream>

struct Trace {
    Trace() { std::cout << "construct\n"; }
    ~Trace() { std::cout << "destroy\n"; }
};

Trace make_trace() {
    return Trace{};
}

int main() {
    const Trace& ref = make_trace();
    std::cout << "using reference\n";
}
```

Output:

```text
construct
using reference
destroy
```

Here, the result object is a materialized temporary, not a separately declared `Trace` variable. Because the local reference binds directly to that materialized temporary in this initialization, the temporary's lifetime is extended to the lifetime of `ref`.

Temporary materialization is not an additional copy or move. The temporary is itself the result object initialized by the prvalue.

??? info "Mental model: materialization vs. lifetime extension"

    Materialization answers which temporary object a prvalue initializes when the context requires an identifiable object. Lifetime extension answers how long that temporary remains alive.

    Binding `const Trace& ref = make_trace();` involves both rules. Passing a temporary through a reference parameter can also require materialization, but that does not mean a reference returned from the function extends its lifetime. Check the binding context separately.

### Materialization contexts

Reference binding is the most familiar case, but it is not the only one. C++17 and C++20 specify materialization in several contexts, including the following:

| Context | Example | Why materialization occurs |
| --- | --- | --- |
| Reference binding | `const Widget& ref = Widget{};` | A reference needs an object to denote |
| Non-static data member access on a class prvalue | `Widget{}.value` | Member access needs the containing object |
| Implicit object argument for an ordinary non-static member function | `Widget{}.run()` | The call needs an object on which to operate |
| Array-to-pointer conversion or subscripting of an array prvalue | Subscript on a prvalue array expression | The operation needs an actual array object |
| Discarded non-void prvalue expression | `Widget{};` | The temporary result is constructed and later destroyed |
| Certain unevaluated contexts, such as `sizeof` and `typeid` on prvalues | `sizeof(Widget{})` | Language rules apply materialization where specified, without runtime construction in an unevaluated operand |

The examples in the table assume the relevant member functions, data members, and types exist. These are expression excerpts, not a standalone program.

`decltype` has a specific exception: its top-level prvalue operand normally does not undergo temporary materialization. Consequently, `decltype(make_widget())` can name the result type without constructing a `Widget` object. Unevaluated expressions may still impose type or destructor requirements depending on the context.

!!! note "Avoid an overly broad materialization rule"

    Saying that a prvalue is materialized when a glvalue is needed is a useful starting point, especially for reference binding. It is not a complete list of the language's materialization contexts. Discarded-value expressions and certain unevaluated operands also have explicit rules.

### Materialization and lifetime are separate questions

After materialization, the temporary object has a lifetime. Unless a lifetime-extension rule or another special rule applies, a temporary is normally destroyed at the end of the full-expression that contains its creation.

```cpp
#include <iostream>

struct Trace {
    Trace() { std::cout << "construct\n"; }
    ~Trace() { std::cout << "destroy\n"; }
};

int main() {
    Trace{};
    std::cout << "after full-expression\n";

    const Trace& ref = Trace{};
    std::cout << "before scope exit\n";
}
```

Output:

```text
construct
destroy
after full-expression
construct
before scope exit
destroy
```

The discarded prvalue in the first statement produces a temporary that is destroyed at the semicolon. The second temporary is lifetime-extended through direct binding to `ref` and survives until the end of the scope.

A reference returned from a function does not generally extend a temporary's lifetime again. For example, `auto&& ref = std::move(Widget{});` does not keep the original temporary alive beyond that initialization's full-expression. Using that reference afterward would access an object whose lifetime has ended.

## Where does direct construction need extra care?

### Ordinary members and aggregate initialization

The direct construction rule is not limited to complete objects declared as local variables.
It can also apply to ordinary, non-potentially-overlapping member subobjects.

```cpp
#include <iostream>

struct Immovable {
    int value;

    explicit Immovable(int n) : value(n) {}
    Immovable(const Immovable&) = delete;
    Immovable(Immovable&&) = delete;
};

Immovable make_value(int n) {
    return Immovable{n};
}

struct Aggregate {
    Immovable member;
};

struct Holder {
    Immovable member;

    explicit Holder(int n) : member(make_value(n)) {}
};

int main() {
    Aggregate aggregate{make_value(10)};
    Holder holder{20};

    std::cout << aggregate.member.value << '\n';
    std::cout << holder.member.value << '\n';
}
```

Output in C++17 and later:

```text
10
20
```

The aggregate initializer directly initializes `aggregate.member`. The member initializer list in `Holder` directly initializes `holder.member`. Both members are ordinary subobjects of the same type as their initializing prvalues, so neither requires an `Immovable` copy or move constructor.

### Potentially-overlapping subobjects are an exception

The same-type prvalue guarantee does not generally apply when the destination is a **potentially-overlapping subobject**. Examples include base-class subobjects and, starting in C++20, non-static data members declared with `[[no_unique_address]]`.

The following is an intentionally ill-formed declaration excerpt under the standard rules:

```cpp
struct Immovable {
    Immovable() = default;
    Immovable(const Immovable&) = delete;
    Immovable(Immovable&&) = delete;
};

Immovable make_value() {
    return Immovable{};
}

struct Derived : Immovable {
    Derived() : Immovable(make_value()) {}
};
```

The destination in the member initializer is a base-class subobject, not an ordinary complete result object. The initialization cannot rely on the same-type prvalue guarantee to bypass a deleted move constructor.

Delegating constructors also require care: a class initialized through delegation may itself be a base-class subobject of another object. Do not assume that passing a same-type prvalue to a delegating constructor establishes the direct construction guarantee.

| Destination | Same-type prvalue direct construction guaranteed? |
| --- | --- |
| Ordinary complete class object | Yes |
| By-value function parameter | Yes, subject to the ordinary initialization rules |
| Ordinary non-overlapping member | Yes |
| Ordinary aggregate element of class type | Yes |
| Base-class subobject | No |
| Member declared with `[[no_unique_address]]` (C++20) | No |
| Destination that may be a base subobject in a delegating constructor | No general guarantee |

These distinctions come from the object model, not from whether the initializer uses parentheses or braces. Compiler acceptance of a borderline subobject case may differ because of implementation issues; a successful build alone does not establish a portable guarantee.

### Different types require separate analysis

The same-type guarantee does not automatically extend to a conversion between different class types. A conversion constructor may initialize the destination directly from an argument, but that argument can still be a separate object.

```cpp
#include <iostream>

struct Source {
    Source() { std::cout << "construct source\n"; }
    ~Source() { std::cout << "destroy source\n"; }
};

struct Destination {
    explicit Destination(Source&&) {
        std::cout << "construct destination\n";
    }
};

int main() {
    Destination value{Source{}};
    std::cout << "using destination\n";
}
```

Output:

```text
construct source
construct destination
destroy source
using destination
```

The `Source` prvalue is materialized to bind to the constructor's `Source&&` parameter. The constructor then initializes a distinct `Destination` object. A different class type does not share the same-type prvalue construction guarantee, although other initialization or optimization rules may still apply.

## Why can emplacement still call a move constructor?

### Emplacing constructor arguments is not copy elision

Compare `slot.emplace(1)` with `slot.emplace(Trace{2})`. Both calls use emplacement, but only the first supplies the arguments needed to construct a `Trace` without first creating a separate `Trace` object.

Use `std::optional::emplace` to observe the difference without involving relocation of existing container elements:

```cpp
#include <iostream>
#include <optional>

struct Trace {
    int value;

    explicit Trace(int n) : value(n) {
        std::cout << "construct " << value << '\n';
    }

    Trace(const Trace& other) : value(other.value) {
        std::cout << "copy " << value << '\n';
    }

    Trace(Trace&& other) noexcept : value(other.value) {
        std::cout << "move " << value << '\n';
    }
};

int main() {
    std::optional<Trace> first;
    std::optional<Trace> second;

    first.emplace(1);
    second.emplace(Trace{2});
}
```

Output:

```text
construct 1
construct 2
move 2
```

`first.emplace(1)` forwards the integer constructor argument and constructs a `Trace` in the optional object's contained-value storage. No intermediate `Trace` is needed.

`second.emplace(Trace{2})` first materializes a `Trace` temporary to bind to the forwarding-reference parameter. Forwarding that parameter produces an xvalue, so a move constructor initializes the contained object from the temporary.

For an immovable type, the difference can determine whether the call compiles:

```cpp
#include <optional>

struct Immovable {
    explicit Immovable(int) {}
    Immovable(const Immovable&) = delete;
    Immovable(Immovable&&) = delete;
};

int main() {
    std::optional<Immovable> value;
    value.emplace(42);  // valid: constructs Immovable from int

    // value.emplace(Immovable{42});  // ill-formed: requires a usable move/copy
}
```

The valid call constructs the contained object from an integer. The commented-out call fails because constructing the contained object from the forwarded `Immovable` argument requires a constructor that the type has deleted.

!!! warning "Vector emplacement has additional requirements"

    The same argument-versus-object distinction applies to `std::vector<T>::emplace_back`. However, vector growth may also need to relocate existing elements, and vector operations impose additional type requirements. Do not infer that a non-copyable, non-movable type is supported by vector emplacement merely because it works with `std::optional::emplace`.

### A forwarding wrapper cannot reconstruct a prvalue

A forwarding reference can preserve whether an argument was an lvalue or rvalue, but forwarding a named object parameter produces a glvalue: an lvalue or an xvalue. It does not recreate the original prvalue expression.

Consider this runnable demonstration with a movable type:

```cpp
#include <iostream>
#include <utility>

struct Trace {
    Trace() { std::cout << "construct\n"; }
    Trace(const Trace&) { std::cout << "copy\n"; }
    Trace(Trace&&) noexcept { std::cout << "move\n"; }
};

void take(Trace) {}

template <typename T>
void relay(T&& arg) {
    take(std::forward<T>(arg));
}

int main() {
    std::cout << "direct call:\n";
    take(Trace{});

    std::cout << "forwarded call:\n";
    relay(Trace{});
}
```

Output in C++17 and later:

```text
direct call:
construct
forwarded call:
construct
move
```

The direct call initializes the by-value parameter from a prvalue. The forwarded call materializes a temporary for the reference parameter and then initializes the destination from the forwarded xvalue. For an immovable class, the direct call can be valid while the forwarded call is ill-formed.

??? info "Mental model: forwarding arguments vs. forwarding constructed objects"

    Emplacement can construct an object from its constructor arguments. If you supply an already constructed object instead, the forwarding-reference parameter binds to that object and forwarding produces a glvalue.

    In the direct call `take(Trace{})`, the parameter is the result object of the prvalue. In `relay(Trace{})`, the reference parameter first needs a temporary to denote. The forwarded xvalue then initializes the by-value parameter of `take` from that existing temporary.

    Perfect forwarding preserves the lvalue/rvalue distinction and cv-qualification, not every possible construction path. See [Reference Collapsing and Template Argument Deduction](reference-collapsing-and-template-deduction.md) for the deduction rules.

## How can you observe the difference in practice?

Constructor traces can help you distinguish the permitted NRVO path from the required C++17 direct construction path. Save the following standalone program as `trace.cpp`:

```cpp
#include <iostream>

struct Trace {
    Trace() { std::cout << "construct\n"; }
    Trace(const Trace&) { std::cout << "copy\n"; }
    Trace(Trace&&) noexcept { std::cout << "move\n"; }
    ~Trace() { std::cout << "destroy\n"; }
};

Trace unnamed() {
    return Trace{};
}

Trace named() {
    Trace local;
    return local;
}

int main() {
    std::cout << "unnamed:\n";
    {
        Trace first = unnamed();
    }

    std::cout << "named:\n";
    {
        Trace second = named();
    }
}
```

On GCC or Clang, compile and run it with and without the optional-elision control flag. The commands below use a POSIX-style shell:

```bash
g++ -std=c++17 -O0 trace.cpp -o trace
./trace

g++ -std=c++17 -O0 -fno-elide-constructors trace.cpp -o trace_no_elision
./trace_no_elision
```

A common output from the first build is:

```text
unnamed:
construct
destroy
named:
construct
destroy
```

An expected output with optional elision disabled is:

```text
unnamed:
construct
destroy
named:
construct
move
destroy
destroy
```

The first path remains unchanged because the same-type prvalue initialization is required by C++17. The second path reveals a move from the named local when NRVO is not performed.

For comparison, compile the same source using C++14:

```bash
g++ -std=c++14 -O0 -fno-elide-constructors trace.cpp -o trace_cpp14
./trace_cpp14
```

In this configuration, GCC and Clang can show additional move constructions for the unnamed return path and for initialization of the caller's object. The exact behavior of compiler flags is implementation-specific; the language-level distinction is that those older elisions are optional.

!!! note "Optimization level is not the language rule"

    `-O0` does not mean that NRVO is disabled. A compiler may perform permitted elision in a debug build, and required C++17 direct construction must remain valid regardless of optimization level. MSVC has its own NRVO controls; do not assume GCC or Clang flags are accepted there.

    For a narrow ABI-related exception, the standard permits implementations to introduce temporary objects when passing or returning certain trivial class types. The instrumented `Trace` and immovable examples in this article are not such types; the exception does not change their construction traces or the same-type initialization rules discussed here.

## Choosing the right return style

For ordinary factory functions and functions that compute values, return objects by value unless the interface has a specific reason to expose a reference or pointer. Returning a local by reference would not be a valid way to avoid a copy: it would leave the caller with a dangling reference once the local object is destroyed.

| Situation | Preferred expression | Reason |
| --- | --- | --- |
| Result can be constructed immediately | `return Widget{args};` | Same-type prvalue construction in C++17 and later |
| Result needs multiple preparation steps | `return result;` | Permits NRVO and implicit move |
| Return one of several fresh results | `return Widget{args};` in each branch when practical | Does not depend on optional NRVO |
| Return a by-value parameter | `return value;` | Implicit move can apply; NRVO cannot |
| Transfer a member out of an existing object | `return std::move(member);` when consumption is intended | Explicitly presents the member as an rvalue |
| Initialize a new object from a factory | `Widget value = make_widget();` | Allows direct same-type prvalue initialization |
| Construct an element in storage | `container.emplace_back(args...)` when appropriate | Forwards constructor arguments, not a preconstructed element |

These are defaults for ordinary same-type value-returning functions, not a substitute for ownership or lifetime design. A function returning a borrowed reference has a different contract from a function returning a new value.

## Common pitfalls and engineering habits

- **Assuming NRVO is mandatory:** returning a named local still relies on optional elision and must be well-formed without it.
- **Adding `std::move` to every return statement:** this can prevent NRVO and force a move from an existing local object.
- **Assuming deleted copy and move constructors prohibit every by-value return:** C++17 same-type prvalue initialization can make such a return valid.
- **Equating prvalues with separate temporary objects:** a prvalue can initialize its destination without materializing an intermediate temporary.
- **Confusing initialization with assignment:** assignment to an existing object is not replaced by guaranteed copy elision.
- **Ignoring potentially-overlapping subobjects:** base-class subobjects and `[[no_unique_address]]` members are outside the general same-type guarantee.
- **Assuming `emplace` always avoids moves:** passing a preconstructed object through a forwarding reference can require moving it.
- **Treating compiler output as a language guarantee:** a single observed NRVO result does not prove that elision is required in every build.

## Self-check

### Exercise 1: Which factory functions compile?

Consider the following declaration excerpt. Evaluate each function independently under C++17 or C++20. Two definitions are intentionally ill-formed.

```cpp
#include <utility>

struct Item {
    Item() = default;
    Item(const Item&) = delete;
    Item(Item&&) = delete;
};

Item direct() {
    return Item{};
}

Item named() {
    Item value;
    return value;
}

Item moved() {
    return std::move(Item{});
}
```

Which function definitions are valid?

??? note "Solution"

    Only `direct` is valid. Its return expression is a same-type prvalue, so the result object is initialized directly.

    `named` requires a usable copy or move constructor because NRVO is optional. `moved` materializes a temporary to bind to `std::move` and then returns an xvalue, which requires a usable constructor to initialize the result from that existing object. Both definitions are ill-formed.

### Exercise 2: Count the constructions

```cpp
#include <iostream>

struct Trace {
    Trace() { std::cout << "C\n"; }
    Trace(const Trace&) { std::cout << "K\n"; }
    Trace(Trace&&) noexcept { std::cout << "M\n"; }
    ~Trace() { std::cout << "D\n"; }
};

Trace make_trace() {
    Trace local;
    return local;
}

int main() {
    Trace result = make_trace();
}
```

What are the possible outputs in C++17 when NRVO is performed or not performed?

??? note "Solution"

    With NRVO:

    ```text
    C
    D
    ```

    Without NRVO:

    ```text
    C
    M
    D
    D
    ```

    Without NRVO, the local object is moved into the result and destroyed as the function exits. The caller's object is destroyed at the end of `main`. There is no additional move from the call expression into `result` under C++17 same-type prvalue initialization.

### Exercise 3: Find the lifetime error

The following program binds a reference through `std::move`. The final access is commented out because evaluating it would have undefined behavior:

```cpp
#include <iostream>
#include <string>
#include <utility>

std::string make_text() {
    return std::string{"hello"};
}

int main() {
    const auto& text = std::move(make_text());
    // std::cout << text.size() << '\n';  // Undefined behavior if evaluated.
}
```

Why does the reference dangle? How can you fix the initialization?

??? note "Solution"

    `make_text()` produces a prvalue, which is materialized to bind to the `std::move` reference parameter. `std::move` returns an rvalue reference to that temporary; its call expression is an xvalue. Binding `text` to the function call's result does not extend the temporary's lifetime.

    The temporary is destroyed at the end of the initialization statement. Use `const auto& text = make_text();` to bind directly to the materialized temporary with lifetime extension, or use `auto text = make_text();` to initialize an owned string directly.

### Exercise 4: Direct construction or emplacement from an object?

Consider this declaration excerpt. The commented-out call is intentionally ill-formed if uncommented.

```cpp
#include <optional>

struct Item {
    explicit Item(int) {}
    Item(const Item&) = delete;
    Item(Item&&) = delete;
};

int main() {
    Item direct = Item{42};

    std::optional<Item> slot;
    slot.emplace(42);

    // slot.emplace(Item{42});
}
```

Why are the first two initializations valid while the commented-out call is not?

??? note "Solution"

    `Item direct = Item{42};` directly initializes `direct` from a same-type prvalue under C++17 rules. `slot.emplace(42)` uses the integer constructor argument to construct the contained `Item` in place.

    `slot.emplace(Item{42})` would bind a forwarding reference to a materialized `Item` temporary. The forwarded argument would be an xvalue, requiring a usable constructor from an existing `Item`. The type has no such constructor.

## Quick reference

### Construction paths at a glance

Assume a function returning `T` by value, an ordinary complete destination object, and a class `T` with a usable move constructor unless otherwise stated.

| Expression or operation | Mechanism | Copy/move construction required? |
| --- | --- | --- |
| `return T{};` | Same-type prvalue initialization | No |
| `T object = make_T();` | Same-type prvalue initialization | No additional copy/move |
| `return local;` | Optional NRVO, otherwise implicit move or copy | Not if NRVO occurs |
| `return std::move(local);` | Initialization from an xvalue | Move or copy selected |
| `T object = std::move(make_T());` | Materialization followed by initialization from xvalue | Move or copy selected |
| `object = make_T();` | Assignment to an existing object | Assignment, not copy/move construction of `object` |
| `const T& ref = make_T();` | Temporary materialization and lifetime extension | No additional copy/move |
| `slot.emplace(args...)` | Construction from forwarded constructor arguments | No intermediate `T` required when the constructor accepts those arguments |
| `slot.emplace(T{args...})` | Construction from forwarded xvalue | Move or copy selected for ordinary copy/move constructors |

### RVO and NRVO compared

| Property | Same-type prvalue return (C++17+) | NRVO |
| --- | --- | --- |
| Typical statement | `return T{};` | `return local;` |
| Return operand | Prvalue | Name of an eligible local object |
| Direct construction required? | Yes, under the applicable initialization rule | No, permitted but optional |
| Can both copy and move constructors be deleted? | Yes, if other requirements are satisfied | No usable return construction would remain |
| Can optional-elision flags disable it? | No | Compiler-dependent; commonly yes |

Keep three questions in mind during code review:

- Does the initializer supply a same-type prvalue, or does it designate an existing source object?
- Is the destination a new object, an existing object being assigned to, or a potentially-overlapping subobject?
- Does the expression require temporary materialization or introduce a reference whose lifetime must be checked?

For ordinary value-returning functions, return a freshly constructed prvalue directly or return an eligible local by name. Avoid adding `std::move` unless you intend to consume an existing object and the explicit cast is appropriate for that return path.

## Further reading

- [Copy elision and prvalue semantics](https://en.cppreference.com/cpp/language/copy_elision) — Check which forms of elision are optional and which initializations construct the result directly.
- [Guaranteed Copy Elision Does Not Elide Copies](https://devblogs.microsoft.com/cppblog/guaranteed-copy-elision-does-not-elide-copies/) — Follow the C++17 change through examples involving types that cannot be copied or moved.
- [Reference initialization and temporary lifetime](https://en.cppreference.com/cpp/language/reference_initialization) — Identify when binding a reference requires temporary materialization.
- [Move Semantics and `std::move`](move-semantics-and-std-move.md) — See how an eligible local can move into the result when the compiler skips NRVO.
