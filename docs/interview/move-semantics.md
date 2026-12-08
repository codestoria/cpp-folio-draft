# What are move semantics, and when is an object moved?

Move semantics allow an object to transfer resources from another object, usually through a move constructor or move assignment operator. They can avoid expensive copies, but the actual behavior depends on the type.

```cpp
std::vector<int> source{1, 2, 3};
std::vector<int> target = std::move(source);
```

`std::move` itself performs no move: it casts its argument to an xvalue, allowing overload resolution to select a move operation. A copy may still be selected if moving is unavailable. After a standard-library object is moved from, it is valid but generally in an unspecified state unless its type specifies otherwise; do not assume `source` is empty. Copy elision may also construct an object directly without a move.
