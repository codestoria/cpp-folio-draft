# Why should a base class destructor be virtual?

When a derived object is deleted through a base-class pointer, the base destructor must normally be virtual. Otherwise, if the static and dynamic types differ, deletion has undefined behavior (with a narrow exception for destroying `operator delete`). A virtual destructor ensures that the derived destructor runs before the base destructor.

```cpp
struct Base {
    virtual ~Base() = default;
};
struct Derived : Base {
    ~Derived() override = default;
};
Base* p = new Derived;
delete p; // destroys Derived, then Base
```

A common alternative for a base class that must not be deleted through a base pointer is a protected, non-virtual destructor. Virtual destructors are not required merely because a class is inherited from; the ownership and deletion interface determine the choice.
