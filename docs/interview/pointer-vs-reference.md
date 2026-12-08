# What is the difference between a pointer and a reference?

A pointer is an object that stores an address. It can be reassigned, can be null, and can be dereferenced to access its pointee. A reference is an alias initialized to refer to an object; it cannot later be reseated to refer to another object.

```cpp
int a = 1, b = 2;
int* p = &a;
p = &b;       // p now points to b
int& r = a;
r = b;        // assigns b's value to a; r still refers to a
```

Use a reference when an argument must refer to an existing object, and a pointer when null or reseating is part of the interface. Neither guarantees that the referenced object is still alive: a dangling pointer or reference must not be used. References can also bind to functions, and their initialization and lifetime rules have additional details.
