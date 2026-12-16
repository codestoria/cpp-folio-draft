---
title: "Value Categories and Value Semantics"
description: "Understand value semantics, the five C++ expression categories, and how to classify expressions in real code."
tags:
  - value categories
  - value semantics
  - move semantics
---

# Value Categories and Value Semantics

!!! info "Before you begin"

    - **Standard baseline:** C++17 / C++20. The five-category terminology was introduced in C++11; C++17 refined the object model for prvalues.
    - **Prerequisites:** Variables, expressions, references, function declarations, and basic move semantics.

Why does a variable declared as `std::string&&` select a different overload from `std::move` applied to that same variable?

**Value semantics** describes how a type behaves when copied, moved, or assigned. **Value category** describes how a particular expression refers to an object or produces a value in context.

Consider the three calls to `inspect` below. They all refer to the same string. Which overload does each call select?

```cpp
#include <iostream>
#include <string>
#include <utility>

void inspect(const std::string&) {
    std::cout << "lvalue-compatible overload\n";
}

void inspect(std::string&&) {
    std::cout << "rvalue overload\n";
}

int main() {
    std::string name = "Ada";
    std::string&& alias = std::move(name);

    inspect(name);              // lvalue -> const std::string&
    inspect(alias);             // lvalue -> const std::string&
    inspect(std::move(alias));  // xvalue -> std::string&&
}
```

Compare the last two calls. The declared type of `alias` is `std::string&&` in both. What changes is the expression you pass to `inspect`.

Overload resolution considers both the type and the value category of the argument expression. Here, `alias` and `std::move(alias)` both have type `std::string`, but their value categories differ:

- In `inspect(alias)`, the name `alias` is an lvalue. Of the two overloads, only the one taking `const std::string&` can accept it. This is also the overload selected for `name` in the first call.
- In `inspect(std::move(alias))`, the expression `std::move(alias)` is an xvalue. Both overloads can accept it, and the compiler prefers `std::string&&`.

**Classify the expression you pass to the function.** Even when a variable is declared as an rvalue reference (`T&&`), its name is an lvalue expression.

## What you'll learn

- Distinguish value semantics from expression value categories.
- Explain how value semantics and move semantics fit together.
- Understand the five expression categories: `lvalue`, `xvalue`, `prvalue`, `glvalue`, and `rvalue`.
- Explain how C++17 prvalues initialize result objects and when temporary materialization produces an xvalue.
- Classify variables, literals, built-in operator expressions, and function-call expressions.
- Avoid common mistakes involving named rvalue references and `std::move`.

## Value semantics and move semantics

### Value semantics describes object behavior

A type has value-like behavior when users can reason about its instances primarily through the values they represent, rather than through shared object identity.

For a typical value type such as `std::string`, copying creates a separate string value. Modifying the copy does not modify the original:

```cpp
#include <iostream>
#include <string>

int main() {
    std::string original = "hello";
    std::string copy = original;

    copy += " world";

    std::cout << original << '\n';
    std::cout << copy << '\n';
}
```

Output:

```text
hello
hello world
```

The type's public contract defines what a copy represents. Copying a `std::shared_ptr`, for example, gives you a second pointer to the same object. Changes to that object are visible through both pointers.

### Move semantics complements value semantics

Copying a resource-owning object can be expensive. Move semantics gives a type another way to initialize or assign an object when the source is an rvalue: the type can transfer ownership of its resources instead of performing an expensive copy.

```cpp
#include <string>
#include <utility>

int main() {
    std::string source = "a potentially large string";
    std::string destination = std::move(source);
}
```

Here, `std::move(source)` produces an xvalue, and overload resolution selects the move constructor of `std::string`. The constructor decides how to transfer the contents. The cast alone leaves `source` unchanged.

For standard-library types, a moved-from object remains valid but has an unspecified value unless the operation's contract says otherwise. User-defined types should document their own moved-from guarantees.

!!! note "Three related terms, three different questions"

    | Term | Question it answers |
    | --- | --- |
    | Value semantics | What does copying or assigning an object mean? |
    | Move semantics | Can an operation transfer resources instead of copying them? |
    | Expression value category | How does this particular expression denote or produce an object or value? |

    Do not treat *value semantics* and *value category* as interchangeable terms.

## The five expression value categories

Every C++ expression has a type and a value category. The type tells you what kind of value or object is involved; the value category describes how the expression relates to an object or value.

![The Five C++ Expression Value Categories](../../assets/figures/fundamentals/value-and-move-semantics/value-categories-and-value-semantics/cpp-value-categories-matrix.jpg)

Every expression belongs to exactly one primary category — `lvalue`, `xvalue`, or `prvalue`. Two broader categories group them by shared properties.

- `glvalue` (generalized lvalue) = `lvalue` ∪ `xvalue`
- `rvalue` = `xvalue` ∪ `prvalue`

An `xvalue` belongs to both groups. Like an `lvalue`, it identifies an object. Like a `prvalue`, it can bind to a compatible rvalue reference.

### A two-property mental model

A useful first approximation is to ask two questions:

1.  **Has identity?** Does the expression identify an existing object or function?
2.  **Is it an rvalue?** Does the expression belong to the xvalue or prvalue category?

| Category  | Has identity?     | Is it an rvalue? | Practical interpretation                                               |
|:----------|:------------------|:--------------------------------|:-----------------------------------------------------------------------|
| `lvalue`  | Yes               | No                              | Identifies a function or an object that is not treated as expiring. |
| `xvalue`  | Yes               | Yes                             | Identifies an existing object whose resources may be reused.           |
| `prvalue` | No, not by itself | Yes                             | Computes a value or initializes a result object.                       |

For a mutable `std::string message`, `std::move(message)` still identifies the same string as `message`, but it lets overload resolution consider functions that take `std::string&&`.

!!! warning "Rvalue does not mean that a move must happen"

    An rvalue can participate in overload resolution without invoking a move constructor. The type may not have a move operation, overload resolution may select a copy, a `const` qualification may prevent binding to a typical `T&&` parameter, or C++17 copy-elision rules may construct an object directly.

    An object lvalue can also be explicitly converted to an xvalue with `std::move`. The category describes the expression as written; it does not describe an object's permanent ability to be moved.

### `lvalue`: an expression with identity

An lvalue identifies an object or function. A variable name is the most familiar example.

Consider these statements inside a function.

```cpp
int count = 10;

count = 20;  // count is an lvalue
int* address = &count;
```

The expression `count` identifies the existing object. It can appear on the left side of an assignment, and its address can be taken.

An lvalue does not have to be a variable name. Other common examples include:

- A dereference expression such as `*pointer`.
- A built-in subscript such as `items[index]` when `items` is a named array.
- A function call whose declared return type is `T&`.
- A string literal such as `"hello"`.

An lvalue is not inherently immutable. Whether it can be modified depends on its type and qualification. For example, a `const int` object is still an lvalue when named, but it cannot be modified through that expression.

### `xvalue`: an identifiable object treated as expiring

An xvalue (expiring value) identifies an existing object but presents it as an rvalue. This is the category commonly used when an operation is allowed to reuse or take over an object's resources.

A common source of xvalues is `std::move`:

```cpp
#include <iostream>
#include <string>
#include <utility>

void inspect(const std::string&) {
    std::cout << "lvalue overload\n";
}

void inspect(std::string&&) {
    std::cout << "rvalue overload\n";
}

int main() {
    std::string message = "hello";

    inspect(message);
    inspect(std::move(message));
}
```

Output:

```text
lvalue overload
rvalue overload
```

`message` is an lvalue expression. `std::move(message)` is an xvalue expression. `std::move` does not move the string by itself; it enables overload resolution to select an operation that may move from it.

An xvalue still identifies an object. The object does not disappear merely because an xvalue expression refers to it. Its lifetime is governed by the ordinary lifetime rules.

### `prvalue`: an expression that computes a value

A **prvalue** (pure rvalue) computes a value or initializes a result object. Unlike an lvalue or xvalue, a prvalue does not by itself denote an existing object with identity.

Here are four initializers that are prvalues.

```cpp
int total = 10 + 20;  // 10 + 20 is a prvalue
double ratio = 3.14;  // 3.14 is a prvalue
bool ready = true;    // true is a prvalue
char letter = 'A';    // 'A' is a prvalue
```

A function call that returns a non-reference type is also a prvalue:

```cpp
int make_number() {
    return 42;
}

int main() {
    [[maybe_unused]] int value = make_number();
}
```

#### A prvalue is not always a separate temporary object

Before C++17, class-type prvalues were often explained as temporary objects that were then copied or moved.
C++17 changed the model: a prvalue describes initialization of a result object, allowing direct construction in place without an intermediate object to copy or move from.

```cpp
struct Widget {
    Widget() = default;
    Widget(const Widget&) = delete;
    Widget(Widget&&) = delete;
};

Widget make_widget() {
    return Widget{};
}

int main() {
    [[maybe_unused]] Widget item = make_widget();
}
```

Under C++17 rules (often called **guaranteed copy elision**), `make_widget()` initializes `item` directly in place without creating a separate intermediate `Widget` object first.
The example compiles even though `Widget` explicitly deletes both its copy and move constructors.

What changes if we write `Widget&& ref = make_widget();` instead? Now the reference needs an object to bind to.

#### Temporary materialization: from `prvalue` to `xvalue`

Since C++17, a prvalue can initialize its result object directly. However, some contexts, such as binding a reference to a prvalue, need an object with identity rather than just a value.

In such contexts, the **temporary materialization conversion** allows a prvalue of complete object type `T` to be converted into an xvalue of type `T`. The prvalue is evaluated with a temporary object as its result object, initializing that object directly. The resulting xvalue denotes the newly initialized temporary object.

In other words, materialization makes a temporary object available to operations that need to identify it. It does not create an intermediate object and then copy or move from it.

For example, in `Widget&& ref = make_widget();`, the temporary is the result object of `make_widget()`. The reference binds to that object without invoking a copy or move constructor.

##### Binding a prvalue to a reference

Temporary materialization is an implicit conversion; it requires no special keyword. Two common ways to trigger it are binding a prvalue to a compatible const lvalue reference (`const T&`) or to an rvalue reference (`T&&`).

The same rule applies to scalar types. Compare how the literal `42` initializes an `int` and how it initializes a reference.

![The prvalue 42 initializes value directly. Binding right materializes a temporary int and produces an xvalue denoting it.](../../assets/figures/fundamentals/value-and-move-semantics/value-categories-and-value-semantics/temporary-materialization-conversion.jpg)

```cpp
int value = 42;        // initializes value directly
const int& left = 42;  // materializes a temporary, then binds to it
int&& right = 42;      // materializes a temporary, then binds to it
```

In the initialization of `value`, the prvalue initializes the destination object directly, without materializing a separate temporary.

In the initialization of each reference:

1. The literal `42` is a prvalue of type `int`.
2. Reference initialization applies the temporary materialization conversion, taking the required cv-qualification into account. The prvalue directly initializes a temporary object, and the conversion produces an xvalue denoting it.
3. The reference binds to that temporary object.

Each reference therefore binds to its own temporary object: a `const int` for `left` and an `int` for `right`, under the corrected C++17 reference-initialization rules (see [CWG 2657](https://cplusplus.github.io/CWG/issues/2657.html)).

In these ordinary local reference declarations, both bindings also extend the lifetime of their respective temporaries to the lifetime of the corresponding reference. This is a separate effect of the lifetime-extension rules, not of materialization itself.

When you later use the names `left` and `right`, both expressions are lvalues. The xvalue produced during reference initialization does not change the value category of subsequent expressions naming the references.

##### Accessing a member of a class prvalue

Accessing a non-static, non-reference data member of a class prvalue is another common case:

```cpp
#include <type_traits>

struct Point {
    int x;
};

int main() {
    [[maybe_unused]] int coordinate = Point{10}.x;

    static_assert(std::is_same_v<decltype(Point{10}), Point>);
    static_assert(std::is_same_v<decltype((Point{10}.x)), int&&>);
}
```

In the initialization of `coordinate`:

1. `Point{10}` is a prvalue of type `Point`.
2. Member access materializes a temporary `Point` object and yields an xvalue denoting it as the object operand of `.`.
3. `Point{10}.x` is an xvalue of type `int` denoting the member of that temporary.
4. The member's value initializes `coordinate`. The temporary `Point` is destroyed at the end of the full-expression.

The `decltype` assertions verify the expression categories without evaluating the expressions or creating runtime objects. The extra parentheses around `Point{10}.x` are necessary to apply the value-category rules of `decltype`, rather than its special rule for an unparenthesized member access.

Other contexts that can trigger temporary materialization include invoking a non-static member function on a class prvalue, subscripting an array prvalue, and discarding a non-`void` prvalue in an evaluated expression (for example, `Point{10};`).

!!! warning "Materialization does not turn a prvalue into an lvalue"

    The conversion produces an xvalue, not an lvalue. Although an xvalue has identity, the built-in address-of operator generally requires an lvalue. For example, `&42` and `&Point{10}.x` are ill-formed.

##### Materialization and temporary lifetime

**Temporary materialization** determines how a prvalue initializes a temporary object and produces an xvalue denoting it. **Lifetime extension** determines whether that temporary survives beyond the full-expression in which it is created. These are separate rules.

A temporary is normally destroyed at the end of the full-expression in which it is created. As the local reference declarations above illustrate, both const lvalue references and rvalue references can extend a temporary's lifetime when the lifetime-extension rules apply.

Neither materialization nor lifetime extension occurs merely because a reference is bound to an existing non-temporary object, as in `int&& alias = std::move(value);` (assuming `<utility>` is included).

Lifetime extension is not automatic for every binding to a temporary. For instance, a temporary bound to a reference parameter lasts until the end of the full-expression containing the call. Returning that reference does not extend the temporary's lifetime again.

!!! note "Keep the expression, object, and lifetime separate"

    - A prvalue is an expression category, not a synonym for a temporary object.
    - Temporary materialization initializes a temporary and produces an xvalue denoting it.
    - An xvalue is an expression, not an object or a lifetime state.
    - Binding a reference can extend a temporary's lifetime under specific rules; producing an xvalue does not by itself extend any lifetime.

    The reference-binding rules and their lifetime exceptions are covered in more detail in [Const References and Temporary Lifetimes](../qualifiers-and-mutability/const-references-and-temporary-lifetimes.md).

## Classifying expressions in everyday C++

The fastest way to classify an expression is to look at the expression itself, not merely at the declared type of the variable involved.

### Variables and named rvalue references

A name that refers to a variable is an lvalue expression. This remains true when the variable's declared type is an rvalue reference. You can check the distinction at compile time with `decltype`.

```cpp
#include <type_traits>
#include <utility>

int main() {
    int value = 10;
    int& left_reference = value;
    int&& right_reference = std::move(value);

    static_assert(std::is_same_v<decltype(right_reference), int&&>);

    static_assert(std::is_same_v<decltype((value)), int&>);
    static_assert(std::is_same_v<decltype((left_reference)), int&>);
    static_assert(std::is_same_v<decltype((right_reference)), int&>);
    static_assert(std::is_same_v<decltype(std::move(right_reference)), int&&>);
}
```

The extra parentheses matter. For a variable name, `decltype(right_reference)` gives the declared type, `int&&`. With `decltype((right_reference))`, the compiler applies the expression rules. The name is an lvalue, so the result is `int&`. The call `std::move(right_reference)` is an xvalue, so its `decltype` is `int&&`.

| Declaration             | Declared type | Value category of the name |
|:------------------------|:--------------|:---------------------------|
| `int value`             | `int`         | `lvalue`                   |
| `int& left_reference`   | `int&`        | `lvalue`                   |
| `int&& right_reference` | `int&&`       | `lvalue`                   |

![The name alias is an lvalue, std::move(alias) is an xvalue, and std::string{"Ada"} is a prvalue.](../../assets/figures/fundamentals/value-and-move-semantics/value-categories-and-value-semantics/declared-type-vs-value-category.jpg)

!!! note "A named rvalue-reference parameter is also an lvalue expression"

    ```cpp
    #include <iostream>
    #include <string>
    #include <utility>

    void use(const std::string&) {
        std::cout << "lvalue-compatible\n";
    }

    void use(std::string&&) {
        std::cout << "rvalue\n";
    }

    void process(std::string&& input) {
        use(input);
        use(std::move(input));
    }

    int main() {
        process(std::string{"hello"});
    }
    ```

    Output:

    ```text
    lvalue-compatible
    rvalue
    ```

    Naming the parameter gives you an lvalue expression — a deliberate safety rule in C++.
    If `input` remained an rvalue expression on every mention inside `process`, the first `use(input)` could move from it, leaving subsequent uses in the same function reading a moved-from object.
    Writing `std::move(input)` marks the point where `process` allows `use` to move from `input`. Whether a transfer occurs depends on what `use` does.

### Literals: string literals are the exception

Most familiar scalar literals are prvalues:

| Literal   | Value category |
|:----------|:---------------|
| `42`      | `prvalue`      |
| `3.14`    | `prvalue`      |
| `true`    | `prvalue`      |
| `'A'`     | `prvalue`      |
| `nullptr` | `prvalue`      |

String literals are different. A string literal is an lvalue expression whose type is an array of `const char` elements (for an ordinary narrow string literal).

```cpp
#include <iostream>

int main() {
    const char (&text)[6] = "hello";

    std::cout << text << '\n';
}
```

The array has six elements: the five visible characters and the terminating null character. The expression `"hello"` is an lvalue, even though it looks like a literal value.[^string-literal-lvalue]

### Built-in operators

Assume `value` is a mutable `int`, `pointer` points to the first element of a live integer array, and `array` is a named array of integers. Assume `index` is valid for both subscripting expressions.

| Expression       | Value category | Why                                                                   |
|:-----------------|:---------------|:----------------------------------------------------------------------|
| `++value`        | `lvalue`       | Built-in prefix increment refers to the updated operand.              |
| `value++`        | `prvalue`      | Built-in postfix increment produces the old value.                    |
| `value + 1`      | `prvalue`      | Arithmetic computes a new value.                                      |
| `value = 5`      | `lvalue`       | Built-in assignment refers to the assigned-to object.                 |
| `*pointer`       | `lvalue`       | Built-in indirection yields an lvalue denoting the pointed-to object. |
| `array[index]`   | `lvalue`       | Subscripting an lvalue array yields an lvalue.                        |
| `pointer[index]` | `lvalue`       | Subscripting a pointer always yields an lvalue.                       |

The value category of a built-in subscript expression depends on whether the operand being subscripted is an array or a pointer:

- **Array operand:** The result is an lvalue if the array operand is an lvalue, and an xvalue otherwise. An array prvalue undergoes temporary materialization before subscripting.
- **Pointer operand:** The result is always an lvalue, regardless of the original value category of the pointer expression.

For example:

```cpp
#include <utility>

int main() {
    int array[3]{};
    int* pointer = array;

    array[0];             // lvalue: lvalue array operand
    std::move(array)[0];  // xvalue: xvalue array operand

    pointer[0];             // lvalue: lvalue pointer operand
    std::move(pointer)[0];  // lvalue: xvalue pointer operand
    (array + 1)[0];         // lvalue: prvalue pointer operand
}
```

None of these expressions transfers resources. In particular, `std::move(array)[0]` produces an xvalue denoting an array element without moving from it.

For an overloaded operator, the result category follows the return type of the selected operator function.

For example, a user-defined prefix `operator++` that returns `T&` produces an lvalue result, while one that returns `T` produces a prvalue result. Do not classify an overloaded expression from the operator symbol alone.

### Function-call expressions

The declared return type determines the value category of an ordinary function call. In this table, `T` is an object type.

| Function return type | Category of `function()` |
|:---------------------|:-------------------------|
| `T&`                 | `lvalue`                 |
| `T&&`                | `xvalue`                 |
| `T` (by value)       | `prvalue`                |

A reference to a function follows a different rule. If `F` is a function type, a call returning either `F&` or `F&&` is an lvalue.

Here is an example with `int` as the object type:

```cpp
#include <iostream>
#include <utility>

int stored = 10;

int& get_lvalue() {
    return stored;
}

int&& get_xvalue() {
    return std::move(stored);
}

int get_prvalue() {
    return stored;
}

int main() {
    get_lvalue() = 20;

    int&& named = get_xvalue();
    named = 30;

    int copy = get_prvalue();

    std::cout << stored << ' ' << copy << '\n';
}
```

Output:

```text
30 30
```

The three calls have different categories:

- `get_lvalue()` is an lvalue because the function returns `int&`.
- `get_xvalue()` is an xvalue because the function returns `int&&`.
- `get_prvalue()` is a prvalue because the function returns `int` by value.

The name `named` is still an lvalue expression inside `main`, even though its declared type is `int&&`.

![Classifying Expressions in Everyday C++](../../assets/figures/fundamentals/value-and-move-semantics/value-categories-and-value-semantics/classifying-cpp-expressions.jpg)

## A practical classification workflow

When reviewing unfamiliar code, use this sequence:

1. **Identify the exact expression.** Classify the expression itself, not the declared type of a variable it uses.
2. **Check for a name.** A variable or parameter name is an lvalue — even when declared with type `T&&`.
3. **Check built-in operator behavior.** Built-in arithmetic typically yields prvalues; built-in assignment, `*p`, and `++x` yield lvalues.
4. **Check function return types.** A call returning an rvalue reference to an object is an xvalue. Other reference results give lvalues. A call returning by value is a prvalue.
5. **Check casts and utilities.** `std::move(x)` yields an xvalue for an object expression without moving data by itself.
6. **Check overloaded operators.** For overloaded operators, follow the selected operator function's return type rather than the symbol alone.

!!! tip "Do not classify from spelling alone"

    `++x` and `x++` have different categories for built-in integers. But an overloaded `operator++` can choose its own return type. Likewise, a variable declared as `T&&` does not make its name an xvalue.

## Common pitfalls

- **Confusing a variable's declared type with its expression category:** `T&& value` declares an rvalue-reference variable, but the expression `value` is an lvalue.
- **Assuming every rvalue causes a move:** an rvalue makes certain overloads viable; it does not guarantee that a move operation is selected or performed.
- **Treating `std::move` as an operation that moves data:** it is a cast-like utility that produces an xvalue. The subsequent initialization or function call determines what happens.
- **Calling every prvalue a temporary object:** under the C++17 model, a class prvalue can initialize its result object directly.
- **Confusing temporary materialization with lifetime extension:** materialization produces an xvalue denoting a temporary; only specific reference-binding rules extend that temporary's lifetime.
- **Forgetting string literals are lvalues:** `"hello"` is an lvalue array expression, unlike numeric and character literals.
- **Classifying overloaded operators by their symbols:** the selected operator function's return type determines the result category.
- **Assuming an xvalue ends an object's lifetime:** an xvalue identifies an existing object. Its lifetime does not end merely because it is treated as an rvalue.

## Self-check

### Exercise 1: Classify each expression

Use these declarations for all ten expressions.

```cpp
#include <utility>

int value = 5;
int& left = value;
int&& right = std::move(value);
int* pointer = &value;
```

Classify each expression:

- `value`
- `left`
- `right`
- `*pointer`
- `42`
- `"hello"`
- `++value`
- `value++`
- `value + 1`
- `std::move(value)`

??? note "Solution"

    | Expression | Category |
    | --- | --- |
    | `value` | `lvalue` |
    | `left` | `lvalue` |
    | `right` | `lvalue` |
    | `*pointer` | `lvalue` |
    | `42` | `prvalue` |
    | `"hello"` | `lvalue` |
    | `++value` | `lvalue` |
    | `value++` | `prvalue` |
    | `value + 1` | `prvalue` |
    | `std::move(value)` | `xvalue` |

    The most easily missed entries are `right` and `"hello"`. The name `right` is an lvalue expression because it is a named variable. A string literal is an lvalue array expression, not a prvalue.

### Exercise 2: Which overload is selected?

```cpp
#include <iostream>
#include <string>
#include <utility>

void select(const std::string&) {
    std::cout << "lvalue-compatible\n";
}

void select(std::string&&) {
    std::cout << "rvalue\n";
}

int main() {
    std::string text = "C++";

    select(text);

    std::string&& alias = std::move(text);
    select(alias);
    select(std::move(alias));
    select(std::string{"value"});
}
```

??? note "Solution"

    Output:

    ```text
    lvalue-compatible
    lvalue-compatible
    rvalue
    rvalue
    ```

    - `text` is an lvalue, so the first overload is selected.
    - `alias` is a named variable, so the second call also passes an lvalue expression.
    - `std::move(alias)` is an xvalue, so the `std::string&&` overload is selected.
    - `std::string{"value"}` is a prvalue, so the rvalue overload is selected.

### Exercise 3: Which calls compile?

Evaluate each call independently.

```cpp
#include <string>
#include <utility>

void consume(std::string&&);

int main() {
    std::string name = "Ada";

    consume(name);
    consume(std::move(name));

    std::string&& alias = std::move(name);
    consume(alias);
    consume(std::move(alias));
}
```

Which calls are valid?

??? note "Solution"

    The first and third calls are ill-formed: `name` and `alias` are both lvalue expressions, and a non-const `std::string&&` parameter cannot bind to an lvalue.

    The second and fourth calls are valid because `std::move` produces xvalue expressions. This only makes the calls eligible for the rvalue-reference parameter; the function's implementation determines what it does with the argument.

## Quick reference

### The five categories at a glance

Here `T` is an object type and `x` names an object.

| Category  | Identity          | Rvalue?         | Common examples                                                             |
|:----------|:------------------|:----------------|:----------------------------------------------------------------------------|
| `lvalue`  | Yes               | No              | Variable names, string literals, `*p`, built-in `++x`, calls returning `T&` |
| `xvalue`  | Yes               | Yes             | `std::move(x)`, calls returning `T&&`                                       |
| `prvalue` | No, not by itself | Yes             | Numeric literals, arithmetic results, calls returning `T`                   |
| `glvalue` | Yes               | Not necessarily | `lvalue` or `xvalue`                                                        |
| `rvalue`  | Not necessarily   | Yes             | `xvalue` or `prvalue`                                                       |

### Rules worth memorizing

- `glvalue` = `lvalue` ∪ `xvalue`
- `rvalue` = `xvalue` ∪ `prvalue`
- A named variable is an lvalue expression, including a variable declared as `T&&`.
- Ordinary string literals are lvalue array expressions; numeric, Boolean, and character literals are prvalues.
- For built-in operators, `++x` is an lvalue and `x++` is a prvalue.
- Built-in pointer subscripting always yields an lvalue. Built-in array subscripting yields an lvalue for an lvalue array operand and an xvalue otherwise.
- For an object type `T`, calls returning `T&`, `T&&`, and `T` are lvalues, xvalues, and prvalues, respectively. Calls returning references to functions are always lvalues.
- `std::move(x)` produces an xvalue. It does not move anything by itself.
- An rvalue expression does not guarantee that a move constructor runs.
- Since C++17, temporary materialization converts a prvalue into an xvalue denoting a temporary object. A prvalue that directly initializes a same-type destination object need not materialize a separate temporary.

The key habit is to classify the **expression you are using**, not the type you remember from its declaration. Once that distinction is clear, overload selection and move-aware code become much easier to reason about.

## Further reading

- [Value categories](https://en.cppreference.com/cpp/language/value_category) — Look up the category of a conditional expression, a cast, or a member access.
- [Temporary materialization conversion](https://en.cppreference.com/cpp/language/implicit_conversion#Temporary_materialization) — Understand how a prvalue initializes a temporary object and is converted to an xvalue denoting that object since C++17.
- [Object lifetime](https://en.cppreference.com/cpp/language/lifetime) — Review temporary creation, destruction, and lifetime extension.
- [`decltype`](https://en.cppreference.com/cpp/language/decltype) — Compare `decltype(x)` with `decltype((x))` to distinguish a declaration from an expression.


[^string-literal-lvalue]: The ordinary string literal `"hello"` designates a `const char[6]` array with static storage duration. The reference `text` binds directly to that array without materializing a temporary. C++ leaves it unspecified whether repeated evaluations of a string literal designate the same array, so comparing addresses cannot reliably tell you whether two strings have the same contents.
