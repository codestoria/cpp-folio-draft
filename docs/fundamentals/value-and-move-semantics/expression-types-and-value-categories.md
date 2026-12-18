---
title: "Expression Types and Value Categories"
description: "Distinguish declared types from expression types, understand the five C++ value categories, and classify expressions using decltype and practical examples."
tags:
  - expression types
  - value categories
  - move semantics
---

# Expression Types and Value Categories

!!! info "Before you begin"

    - **Standard baseline:** C++17 / C++20. The five-category terminology was introduced in C++11; C++17 refined the object model for prvalues.
    - **Prerequisites:** Variables, expressions, references, function declarations, and basic function overloading.

Every C++ expression has two distinct properties: a **type** and a **value category**. The type tells you what kind of entity or value the expression involves. The value category tells you whether the expression identifies an entity, computes a value, or initializes a result object. Both properties matter when the compiler selects an overload or binds a reference.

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

Compare the last two calls. The variable `alias` is declared as `std::string&&`, but the argument expressions are different. In this example, `std::move` is a utility that presents an object as an rvalue without moving anything by itself.

Overload resolution considers both the type and the value category of the argument expression. Here, `alias` and `std::move(alias)` both have type `std::string`, but their value categories differ:

- In `inspect(alias)`, the name `alias` is an lvalue. Of the two overloads, only the one taking `const std::string&` can accept it. This is also the overload selected for `name` in the first call.
- In `inspect(std::move(alias))`, the expression `std::move(alias)` is an xvalue. Both overloads can accept it, and the compiler prefers `std::string&&`.

**Classify the expression you pass to the function.** Even when a variable is declared as an rvalue reference (`T&&`), its name is an lvalue expression.

## What you'll learn

- Distinguish an entity's declared type from the type and value category of an expression.
- Use `decltype` to inspect declared types and encode expression properties.
- Understand the five expression categories: `lvalue`, `xvalue`, `prvalue`, `glvalue`, and `rvalue`.
- Explain how C++17 prvalues initialize result objects and when temporary materialization produces an xvalue.
- Classify variables, literals, built-in operator expressions, and function-call expressions.
- Avoid common mistakes involving named rvalue references and `std::move`.

## Expression types and value categories

### Two distinct properties of an expression

Expressions of the same type can belong to different value categories. Expressions of different types can also belong to the same value category. Neither property can generally be inferred from the other.

Consider these declarations inside a function (with `<utility>` included):

```cpp
int value = 10;
const int limit = 20;
int& left = value;
int&& right = std::move(value);
```

| Expression | Expression type | Value category |
|:-----------|:----------------|:---------------|
| `value` | `int` | `lvalue` |
| `limit` | `const int` | `lvalue` |
| `left` | `int` | `lvalue` |
| `right` | `int` | `lvalue` |
| `std::move(right)` | `int` | `xvalue` |
| `42` | `int` | `prvalue` |
| `value + 1` | `int` | `prvalue` |
| `&value` | `int*` | `prvalue` |

The expressions `value`, `std::move(right)`, and `42` all have type `int`, but each belongs to a different primary value category. The expressions `value` and `limit` have different types, but both are lvalues.

These are properties of the expressions as written, before any conversions required by their surrounding context. For example, the expression `value` is an lvalue, but using it as an operand of built-in arithmetic requires an lvalue-to-rvalue conversion.

### Declared type vs. expression type

A declared type belongs to an entity, such as a variable or a function parameter. An expression type belongs to a particular expression. When a variable is declared with a reference type, these two types differ.

C++ applies a **reference type adjustment**: if an expression initially has a reference type (`T&` or `T&&`), its type is adjusted to the referred-to type `T` before further analysis.

Consequently, an ordinary expression's type is never a reference type. The expression denotes the object or function to which the reference refers, while its value category is governed separately by the rules for that expression.

This adjustment removes the reference, not the cv-qualification of the referred-to type. For example, a name declared as `const int&` is an lvalue of type `const int`.

| Declaration | Declared type | Type of the name expression | Value category of the name |
|:------------|:--------------|:----------------------------|:---------------------------|
| `int value = 10;` | `int` | `int` | `lvalue` |
| `int& left = value;` | `int&` | `int` | `lvalue` |
| `int&& right = std::move(value);` | `int&&` | `int` | `lvalue` |
| `const int& view = value;` | `const int&` | `const int` | `lvalue` |

The rule also applies to function calls that return references. A call to a function returning `int&&` has expression type `int` and is an xvalue, not an expression of type `int&&`.

!!! note "Reference adjustment is not a conversion to a value"

    Adjusting an expression's reference type does not copy an object, move a resource, or read the stored value. For example, `right` still identifies the original `value` object.

    There is a separate type-adjustment rule for prvalues: top-level cv-qualification is removed from non-class, non-array prvalues. Class and array prvalues can retain cv-qualification. See [expression type rules (`[expr.type]`)](https://timsong-cpp.github.io/cppwp/n4861/expr.type).

### Inspecting expression properties with `decltype`

`decltype` is a compile-time type specifier. It is useful for distinguishing a variable's declared type from the type and value category of an expression.

For an unparenthesized name of an ordinary variable or an unparenthesized class member access, `decltype` yields the type of the named entity. Structured bindings and non-type template parameters have their own special rules.

Otherwise, for an expression `expr` of type `T`, the result depends on its value category:

| Value category of `expr` | Result of `decltype((expr))` |
|:-------------------------|:-----------------------------|
| `lvalue` | `T&` |
| `xvalue` | `T&&` |
| `prvalue` | `T` |

The extra parentheses bypass the special rule for an unparenthesized name or member access. They do not change the expression's type or value category.

```cpp
#include <type_traits>
#include <utility>

int main() {
    int value = 10;
    int& left = value;
    int&& right = std::move(value);
    const int& view = value;

    // Inspect declared types.
    static_assert(std::is_same_v<decltype(value), int>);
    static_assert(std::is_same_v<decltype(left), int&>);
    static_assert(std::is_same_v<decltype(right), int&&>);
    static_assert(std::is_same_v<decltype(view), const int&>);

    // Inspect expression type and value category.
    static_assert(std::is_same_v<decltype((value)), int&>);
    static_assert(std::is_same_v<decltype((left)), int&>);
    static_assert(std::is_same_v<decltype((right)), int&>);
    static_assert(std::is_same_v<decltype((view)), const int&>);
    static_assert(std::is_same_v<decltype(std::move(right)), int&&>);
    static_assert(std::is_same_v<decltype(std::move(view)), const int&&>);
    static_assert(std::is_same_v<decltype(42), int>);
}
```

For `right`, `decltype(right)` gives the declared type `int&&`, while `decltype((right))` yields `int&` because the expression `right` is an lvalue of type `int`. In contrast, `std::move(right)` is an xvalue of type `int`, so its `decltype` result is `int&&`.

The `decltype` operand is unevaluated. These checks do not execute `std::move` or create runtime temporaries.

!!! warning "A `decltype` result is not necessarily the expression type"

    `decltype((right))` is `int&`, but the expression `right` has type `int`. The reference in the `decltype` result encodes the expression's value category. To recover the expression type in these examples, remove the reference from `decltype((expr))` using `std::remove_reference_t` (not `std::decay_t`, which performs additional type transformations).

## The five expression value categories

C++ groups expression value categories according to how expressions identify entities or produce results. The category names classify expressions, not objects, types, or storage locations.

[![The Five C++ Expression Value Categories][cpp-value-categories-matrix]][cpp-value-categories-matrix]

[cpp-value-categories-matrix]: ../../assets/figures/fundamentals/value-and-move-semantics/expression-types-and-value-categories/cpp-value-categories-matrix.jpg

Every expression belongs to exactly one primary category — `lvalue`, `xvalue`, or `prvalue`. Two broader categories group them by shared properties.

- `glvalue` (generalized lvalue) = `lvalue` ∪ `xvalue`
- `rvalue` = `xvalue` ∪ `prvalue`

A glvalue identifies an object, bit-field, or function. An rvalue is either an xvalue or a prvalue. An xvalue belongs to both groups: it identifies an entity and, when the reference-binding rules permit, can bind to an rvalue reference to an object.

### A two-property mental model

A useful way to distinguish the three primary categories is to ask two questions:

1.  **Has identity?** Does the expression identify an object, bit-field, or function?
2.  **Is it an rvalue?** Does the expression belong to the xvalue or prvalue category?

| Category  | Has identity?     | Is it an rvalue? | Practical interpretation                                               |
|:----------|:------------------|:--------------------------------|:-----------------------------------------------------------------------|
| `lvalue`  | Yes               | No                              | Identifies an object, bit-field, or function without treating it as expiring. |
| `xvalue`  | Yes               | Yes                             | Identifies an object or bit-field treated as expiring.           |
| `prvalue` | No, not by itself | Yes                             | Computes a value or initializes a result object.                       |

For a mutable `std::string message`, `std::move(message)` still identifies the same string as `message`, but it lets overload resolution consider functions that take `std::string&&`.

!!! warning "Rvalue does not mean that a move must happen"

    An rvalue can participate in overload resolution without invoking a move constructor. The type may not have a move operation, overload resolution may select a copy, a `const` qualification may prevent binding to a typical `T&&` parameter, or C++17 copy-elision rules may construct an object directly.

    An object lvalue can also be explicitly converted to an xvalue with `std::move`. The category describes the expression as written; it does not describe an object's permanent ability to be moved.

### `lvalue`: an expression with identity

An lvalue is a glvalue that is not an xvalue. It identifies an object, bit-field, or function. An ordinary variable name is the most familiar example.

Consider these statements inside a function.

```cpp
int count = 10;

count = 20;  // count is an lvalue
int* address = &count;
```

The expression `count` identifies the existing object. In this example, it can be assigned to and its address can be taken. However, neither assignability nor addressability defines an lvalue: an expression naming a `const int` object is still an lvalue even though it cannot be assigned to, and an lvalue expression denoting a bit-field cannot be used directly with the built-in address-of operator.

An lvalue does not have to be a variable name. Other common examples include:

- A dereference expression such as `*pointer`.
- A built-in subscript such as `items[index]` when `items` is a named array.
- A function call whose declared return type is `T&`.
- A string literal such as `"hello"`.

An lvalue is not inherently immutable. Whether the entity it denotes can be modified through that expression depends on its type and the applicable language rules.

### `xvalue`: an identifiable object treated as expiring

An xvalue (expiring value) identifies an object or bit-field but presents it as an rvalue. For objects that manage resources, this is the category commonly used when an operation is allowed to reuse or take over those resources.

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

An xvalue still has identity. An object does not disappear merely because an xvalue expression refers to it. Its lifetime is governed by the ordinary lifetime rules.

### `prvalue`: an expression that computes a value

A **prvalue** (pure rvalue) computes a value or initializes an object or bit-field, depending on its context. Unlike a glvalue, a prvalue does not itself identify an entity. A `void` expression, such as a call to a function returning `void`, is also a prvalue, but has no result.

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

## Prvalues and temporary materialization

### A prvalue is not always a separate temporary object

Before C++17, class-type prvalues were often explained as temporary objects that were then copied or moved. C++17 changed the model: a prvalue describes initialization of a result object, allowing direct construction in place without an intermediate object to copy or move from.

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

Under C++17 rules (often called **guaranteed copy elision**), `make_widget()` initializes `item` directly in place without creating a separate intermediate `Widget` object first. The example compiles even though `Widget` explicitly deletes both its copy and move constructors.

What changes if we write `Widget&& ref = make_widget();` instead? Now the reference needs an object to bind to.

### Temporary materialization: from `prvalue` to `xvalue`

Since C++17, a prvalue can initialize its result object directly. However, some contexts, such as binding a reference to a prvalue, need an object with identity rather than just a value.

In such contexts, the **temporary materialization conversion** allows a prvalue of complete object type `T` to be converted into an xvalue of type `T`. The prvalue is evaluated with a temporary object as its result object, initializing that object directly. The resulting xvalue denotes the newly initialized temporary object.

In other words, materialization makes a temporary object available to operations that need to identify it. It does not create an intermediate object and then copy or move from it. For example, in `Widget&& ref = make_widget();`, the temporary is the result object of `make_widget()`. The reference binds to that object without invoking a copy or move constructor.

#### Binding a prvalue to a reference

Temporary materialization is an implicit conversion; it requires no special keyword. Two common ways to trigger it are binding a prvalue to a compatible const lvalue reference (`const T&`) or to an rvalue reference (`T&&`).

The same rule applies to scalar types. Compare how the literal `42` initializes an `int` and how it initializes a reference.

[![The prvalue 42 initializes value directly. Binding right materializes a temporary int and produces an xvalue denoting it.][temporary-materialization-conversion]][temporary-materialization-conversion]

[temporary-materialization-conversion]: ../../assets/figures/fundamentals/value-and-move-semantics/expression-types-and-value-categories/temporary-materialization-conversion.jpg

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

Each reference therefore binds to its own temporary object: a `const int` for `left` and an `int` for `right`. This follows the C++17 reference-initialization rules as corrected by [CWG 2657](https://cplusplus.github.io/CWG/issues/2657.html).

In these ordinary local reference declarations, both bindings also extend the lifetime of their respective temporaries to the lifetime of the corresponding reference. This is a separate effect of the lifetime-extension rules, not of materialization itself.

When you later use the names `left` and `right`, both expressions are lvalues. The xvalue produced during reference initialization does not change the value category of subsequent expressions naming the references.

#### Accessing a member of a class prvalue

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
4. An lvalue-to-rvalue conversion reads the member's value to initialize `coordinate`. The temporary `Point` is destroyed at the end of the full-expression.

The `decltype` assertions verify the expression categories without evaluating the expressions or creating runtime objects. The extra parentheses around `Point{10}.x` are necessary to apply the value-category rules of `decltype`, rather than its special rule for an unparenthesized member access.

The member-access rule above applies to non-static, non-reference data members. If a data member is declared as a reference (`T&` or `T&&`), accessing it yields an lvalue of type `T`, regardless of the value category of the object expression. Accessing a static data member also yields an lvalue. See [class member access (`[expr.ref]`)](https://timsong-cpp.github.io/cppwp/n4861/expr.ref).

Other contexts that can trigger temporary materialization include invoking a non-static member function on a class prvalue, subscripting an array prvalue, and discarding a non-`void` prvalue in an evaluated expression (for example, `Point{10};`).

!!! warning "Materialization does not turn a prvalue into an lvalue"

    The conversion produces an xvalue, not an lvalue. Although an xvalue has identity, the built-in address-of operator generally requires an lvalue. For example, `&42` and `&Point{10}.x` are ill-formed.

## Classifying expressions in everyday C++

The fastest way to classify an expression is to look at the expression itself, not merely at the declared type of the variable involved.

### Variables and named rvalue references

In ordinary expression contexts under C++17 / C++20, naming a variable produces an lvalue expression, even if the variable is declared as an rvalue reference. For example, `int&& right = std::move(value);` initializes a reference, but the name `right` is still an lvalue of type `int` when used as an ordinary argument expression.

The distinction is especially important for named parameters. An rvalue-reference parameter can bind to an rvalue at the call site, but its name inside the function body is an lvalue.

[![The name alias is an lvalue, std::move(alias) is an xvalue, and std::string{"Ada"} is a prvalue.][declared-type-vs-value-category]][declared-type-vs-value-category]

[declared-type-vs-value-category]: ../../assets/figures/fundamentals/value-and-move-semantics/expression-types-and-value-categories/declared-type-vs-value-category.jpg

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

The declared return type of the statically selected function determines the value category of an ordinary function call. Reference return types are adjusted to their referred-to type when determining the expression type. In this table, `T` is a cv-unqualified, non-array object type.

| Declared return type | Expression type of `function()` | Value category |
|:---------------------|:--------------------------------|:---------------|
| `T&` | `T` | `lvalue` |
| `T&&` | `T` | `xvalue` |
| `T` (by value) | `T` | `prvalue` |

For non-class, non-array return types by value, top-level cv-qualification is removed from the resulting prvalue. For example, a call to a function returning `const int` is a prvalue of type `int`, while a call returning `const Widget` is a prvalue of type `const Widget` (where `Widget` is a class type). A call returning `const int&` remains an lvalue of type `const int`.

A reference to a function follows a different rule. If `F` is a function type, a call returning either `F&` or `F&&` is an lvalue of type `F`. A call returning `void` is a prvalue of type `void`.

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

[![Classifying Expressions in Everyday C++][classifying-cpp-expressions]][classifying-cpp-expressions]

[classifying-cpp-expressions]: ../../assets/figures/fundamentals/value-and-move-semantics/expression-types-and-value-categories/classifying-cpp-expressions.jpg

## A practical classification workflow

When reviewing unfamiliar code, use this sequence:

1. **Identify the exact expression.** Classify the expression itself, not the declared type of a variable it uses. Determine its type, accounting for reference and prvalue cv-qualification adjustments where applicable.
2. **Check for a name.** In ordinary expression contexts, a variable or parameter name is an lvalue — even when declared with type `T&&`.
3. **Check built-in operator behavior.** Built-in arithmetic typically yields prvalues; built-in assignment, `*p`, and `++x` yield lvalues.
4. **Check data member access.** For a non-static, non-reference data member, an lvalue object operand yields an lvalue and an xvalue object operand yields an xvalue. A class prvalue is materialized before such member access. Reference members and static data members yield lvalues.
5. **Check function return types.** A call returning an rvalue reference to an object is an xvalue. Other reference results give lvalues. A call returning by value (or returning `void`) is a prvalue.
6. **Check casts and utilities.** For an object expression `x` that can be passed to `std::move`, `std::move(x)` yields an xvalue without moving data by itself.
7. **Check overloaded operators.** For overloaded operators, follow the selected operator function's return type rather than the symbol alone.
8. **Verify when needed.** Use `decltype((expr))` to encode the type and value category, keeping the special rules of `decltype` in mind.

!!! tip "Do not classify from spelling alone"

    `++x` and `x++` have different categories for built-in integers. But an overloaded `operator++` can choose its own return type. Likewise, a variable declared as `T&&` does not make its name an xvalue.

## Common pitfalls

- **Confusing declared type, expression type, and value category:** `T&& value` (for an object type `T`) declares an rvalue-reference variable, but its name in an ordinary expression has type `T` and is an lvalue.
- **Treating `decltype` as a direct expression-type query in every context:** `decltype((value))` yields `T&` for an lvalue of type `T`; the reference encodes the category rather than being part of the expression type.
- **Assuming every rvalue causes a move:** an rvalue makes certain overloads viable; it does not guarantee that a move operation is selected or performed.
- **Treating `std::move` as an operation that moves data:** it is a cast-like utility that produces an xvalue for an object argument. The subsequent initialization or function call determines what happens.
- **Calling every prvalue a temporary object:** under the C++17 model, a class prvalue can initialize its result object directly.
- **Confusing temporary materialization with lifetime extension:** materialization produces an xvalue denoting a temporary; only specific reference-binding rules extend that temporary's lifetime.
- **Forgetting string literals are lvalues:** `"hello"` is an lvalue array expression, unlike numeric and character literals.
- **Classifying overloaded operators by their symbols:** the selected operator function's return type determines the result category.
- **Assuming an xvalue ends an object's lifetime:** an object's lifetime does not end merely because an expression denotes it as an xvalue.

## Self-check

### Exercise 1: Determine the type and category of each expression

Use these declarations for all ten expressions. Treat each expression independently and classify it before any context-dependent conversions.

```cpp
#include <utility>

int value = 5;
int& left = value;
int&& right = std::move(value);
int* pointer = &value;
```

Determine the expression type, value category, and result of `decltype((expr))` for each expression:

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

    | Expression | Expression type | Value category | `decltype((expr))` |
    | --- | --- | --- | --- |
    | `value` | `int` | `lvalue` | `int&` |
    | `left` | `int` | `lvalue` | `int&` |
    | `right` | `int` | `lvalue` | `int&` |
    | `*pointer` | `int` | `lvalue` | `int&` |
    | `42` | `int` | `prvalue` | `int` |
    | `"hello"` | `const char[6]` | `lvalue` | `const char (&)[6]` |
    | `++value` | `int` | `lvalue` | `int&` |
    | `value++` | `int` | `prvalue` | `int` |
    | `value + 1` | `int` | `prvalue` | `int` |
    | `std::move(value)` | `int` | `xvalue` | `int&&` |

    The most easily missed entries are `right` and `"hello"`. Although `right` is declared as `int&&`, its name is an lvalue of type `int`. The string literal is an lvalue of array type, not a pointer or a prvalue.

    Without the extra parentheses, `decltype(right)` instead yields the declared type `int&&`.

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

### Exercise 3: Which calls are well-formed?

Classify each call independently. The example intentionally contains ill-formed calls; comment them out before compiling the program.

```cpp
#include <string>
#include <utility>

void consume(std::string&&) {}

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

### Declared type, expression type, and `decltype`

For an ordinary variable declared as `int&& alias = std::move(value);`:

| Property | Result |
|:---------|:-------|
| Declared type of `alias` | `int&&` |
| Expression type of `alias` | `int` |
| Value category of `alias` | `lvalue` |
| `decltype(alias)` | `int&&` |
| `decltype((alias))` | `int&` |
| Expression type of `std::move(alias)` | `int` |
| Value category of `std::move(alias)` | `xvalue` |
| `decltype(std::move(alias))` | `int&&` |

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

- Expression type and value category are distinct properties. Reference types are adjusted to the referred-to type in expressions.
- Outside its special name and member-access rules, `decltype` encodes lvalues as `T&`, xvalues as `T&&`, and prvalues as `T`.
- `glvalue` = `lvalue` ∪ `xvalue`
- `rvalue` = `xvalue` ∪ `prvalue`
- In ordinary expression contexts, a variable name is an lvalue expression, including the name of a variable declared as `T&&`.
- Ordinary string literals are lvalue array expressions; numeric, Boolean, and character literals are prvalues.
- For built-in operators, `++x` is an lvalue and `x++` is a prvalue.
- Built-in pointer subscripting always yields an lvalue. Built-in array subscripting yields an lvalue for an lvalue array operand and an xvalue otherwise.
- Accessing a non-static, non-reference data member yields an lvalue for an lvalue object operand and an xvalue for an xvalue object operand. Reference and static data members yield lvalues.
- For a non-array object type `T`, calls returning `T&`, `T&&`, and `T` are lvalues, xvalues, and prvalues, respectively. Calls returning references to functions are always lvalues.
- Non-class, non-array prvalues lose top-level cv-qualification; class and array prvalues can retain it.
- For an object argument, `std::move(x)` produces an xvalue. For a function argument, the result is an lvalue. `std::move` does not move anything by itself.
- An rvalue expression does not guarantee that a move constructor runs.
- Since C++17, temporary materialization converts a prvalue into an xvalue denoting a temporary object. A prvalue that directly initializes a same-type destination object need not materialize a separate temporary.

The key habit is to identify both the **expression type** and its **value category**, rather than relying on the declared type of an entity. These properties explain which references can bind and which overloads are viable. The selected operation, not the category alone, determines whether copying, moving, or resource transfer occurs.

## Further reading

- [Expression type (`[expr.type]`)](https://timsong-cpp.github.io/cppwp/n4861/expr.type) — Review reference and prvalue type adjustments.
- [Value category (`[basic.lval]`)](https://timsong-cpp.github.io/cppwp/n4861/basic.lval) — Review the formal category definitions.
- [Class member access (`[expr.ref]`)](https://timsong-cpp.github.io/cppwp/n4861/expr.ref) — Review the category rules for data member access.
- [Function call (`[expr.call]`)](https://timsong-cpp.github.io/cppwp/n4861/expr.call) — Review how the selected function's return type determines the call expression's category.
- [`decltype` (`[dcl.type.decltype]`)](https://timsong-cpp.github.io/cppwp/n4861/dcl.type.decltype) — Review the entity-specific and category-based rules.
- [Value categories](https://en.cppreference.com/cpp/language/value_category) — Look up the category of a conditional expression, a cast, or a member access.
- [Temporary materialization conversion](https://en.cppreference.com/cpp/language/implicit_conversion#Temporary_materialization) — Understand how a prvalue initializes a temporary object and is converted to an xvalue denoting that object since C++17.
- [Object lifetime](https://en.cppreference.com/cpp/language/lifetime) — Review temporary creation, destruction, and lifetime extension.
- [`decltype`](https://en.cppreference.com/cpp/language/decltype) — Compare `decltype(x)` with `decltype((x))` to distinguish a declaration from an expression.

[^string-literal-lvalue]: The ordinary string literal `"hello"` designates a `const char[6]` array with static storage duration. The reference `text` binds directly to that array without materializing a temporary. C++ leaves it unspecified whether repeated evaluations of a string literal designate the same array, so comparing addresses cannot reliably tell you whether two strings have the same contents.
