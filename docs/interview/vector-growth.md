# What happens when a `vector` grows?

When an insertion makes the size exceed the current capacity, `std::vector` allocates new storage and transfers its elements. The old storage is released, invalidating all pointers, references, and iterators to its elements, including the past-the-end iterator. If no reallocation occurs, invalidation depends on the insertion operation and position.

Repeated insertion at the end has amortized constant complexity, though an individual reallocation is linear in the number of elements. `reserve` can reduce reallocations when the expected size is known, but it does not change the vector's size and can itself invalidate references if it increases capacity.

During reallocation, exception guarantees depend on the element type and operation. For example, `vector` may copy elements instead of using a potentially throwing move constructor when copying is available.
