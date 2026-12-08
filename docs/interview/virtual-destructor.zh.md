# 为什么基类析构函数通常需要声明为虚函数？

通过基类指针删除派生类对象时，基类析构函数通常必须是虚函数。否则，当静态类型和动态类型不同时，删除行为未定义（destroying `operator delete` 有特殊例外）。虚析构函数保证先执行派生类析构，再执行基类析构。

```cpp
struct Base {
    virtual ~Base() = default;
};
struct Derived : Base {
    ~Derived() override = default;
};
Base* p = new Derived;
delete p; // 先析构 Derived，再析构 Base
```

如果接口禁止通过基类指针删除对象，也可以使用 `protected` 的非虚析构函数。是否需要虚析构取决于所有权和删除方式，并不是只要发生继承就必须使用。
