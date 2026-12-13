# Pitfall 02: The Dangling `else`

> **Takeaway:** An `else` belongs to the nearest unmatched `if` allowed by the syntax, regardless of indentation. Use braces to make the intended branch structure explicit.

## The problem

Consider a login check with a nested administrator check:

```cpp
#include <iostream>

int main() {
    bool is_logged_in = true;
    bool is_admin = false;

    if (is_logged_in)
        if (is_admin)
            std::cout << "Welcome, administrator.\n";
    else
        std::cout << "Please log in to continue.\n";
}
```

The indentation suggests that the `else` belongs to `if (is_logged_in)`. In fact, it belongs to `if (is_admin)`. The program therefore asks a logged-in non-administrator to log in, and prints nothing when the user is logged out.

## Why it happens

Indentation helps readers but does not determine C++ control flow. An `else` is associated with the closest preceding unmatched `if` that the syntax permits. The code above is equivalent to:

```cpp
if (is_logged_in) {
    if (is_admin) {
        std::cout << "Welcome, administrator.\n";
    } else {
        std::cout << "Please log in to continue.\n";
    }
}
```

This is valid C++, so it can compile despite implementing the wrong behavior. Compiler warnings can flag the suspicious structure, but they do not replace checking the intended logic.

## Make the branches explicit

Add braces around the outer branch to associate its `else` with the login check:

```cpp
#include <iostream>

int main() {
    bool is_logged_in = true;
    bool is_admin = false;

    if (is_logged_in) {
        if (is_admin) {
            std::cout << "Welcome, administrator.\n";
        } else {
            std::cout << "Welcome, user.\n";
        }
    } else {
        std::cout << "Please log in to continue.\n";
    }
}
```

The inner `else` here deliberately adds a message for logged-in non-administrators. Omit it if that case should do nothing.

For a function with a clear precondition, an early return can also reduce nesting:

```cpp
#include <iostream>

void greet_user(bool is_logged_in, bool is_admin) {
    if (!is_logged_in) {
        std::cout << "Please log in to continue.\n";
        return;
    }

    if (is_admin) {
        std::cout << "Welcome, administrator.\n";
    } else {
        std::cout << "Welcome, user.\n";
    }
}
```

Use braces even for a single statement when practical: adding another indented statement later will otherwise leave it outside the conditional. Enable warnings such as `-Wall -Wextra` with GCC or Clang and review the diagnostics for ambiguous control flow.
