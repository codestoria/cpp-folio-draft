# Pitfall 03: Conditional Operator Types and Side Effects

> **Takeaway:** The conditional operator `?:` selects between expressions and has a type determined at compile time. Use it for clear value selection; prefer `if` and `else` when branches perform several actions.

## The problem

The conditional operator is useful for choosing a value:

```cpp
const double final_price = is_member ? base_price * 0.8 : base_price;
```

But its operands cannot have arbitrary unrelated types:

```cpp
// Error: int and const char* do not form a valid result type here.
auto label = use_default ? 42 : "custom";
```

The compiler must determine the type of the whole expression even though only one branch is evaluated at runtime. Changing the condition does not make an ill-typed expression valid.

## How the operator works

In `condition ? first : second`, the condition is evaluated first and converted to `bool`. Exactly one of `first` and `second` is then evaluated. The language applies rules to determine the result's type and value category from both operands; depending on the operands, conversions may be required, the result may refer to an existing object, or the expression may have type `void`.

For example, mixed arithmetic types can produce a surprising result:

```cpp
auto result = use_fraction ? 0.5 : 1; // result has type double
```

The integer `1` is converted to `double` when that branch is selected. Make the intended type clear, especially when the result is later converted again.

A special case is worth recognizing: `use_default ? 0 : "custom"` is valid because the literal `0` is a null pointer constant. The result is a pointer, which may be null; it is not a way to combine an integer value and a string.

## Choose values with `?:`

Use compatible operands that express the same kind of result:

```cpp
#include <iostream>
#include <string>

int main() {
    bool use_default = true;
    std::string custom_label = "Custom";
    std::string label = use_default ? std::string{"Default"} : custom_label;

    std::cout << label << '\n';
}
```

A string literal and a `std::string` can also be combined in this context: the literal can be converted to `std::string`. The explicit construction above makes the intended result type visible.

## Use `if` for multi-step actions

Side effects in `?:` are legal, but several actions in each branch are usually clearer as statements:

```cpp
#include <iostream>

int main() {
    bool use_default = true;
    int count = 0;

    if (use_default) {
        std::cout << "Default\n";
        ++count;
    } else {
        std::cout << "Custom\n";
        count += 2;
    }

    std::cout << "count = " << count << '\n';
}
```

Keep nested conditional expressions short enough to read at a glance. When conditions or branches become complicated, use an `if` chain or a named helper function.
