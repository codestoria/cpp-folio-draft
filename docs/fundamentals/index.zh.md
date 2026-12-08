# C++ 基础

从程序的基本组成开始，逐步掌握类型、控制流和资源生命周期。

## 学习路线

1. **程序结构**：头文件、函数、命名空间与编译过程。
2. **类型与表达式**：基本类型、初始化、`const` 与类型转换。
3. **控制流**：条件、循环、函数和作用域。
4. **内存与对象**：引用、指针、数组、对象生命周期。

## 从一个程序开始

```cpp
#include <iostream>

int main() {
    const int answer = 42;
    std::cout << "Hello, C++! " << answer << '\n';
}
```

`main` 是程序入口；`const` 表示初始化后不能通过该变量修改值。用支持 C++17 的编译器构建：`c++ -std=c++17 main.cpp -o hello`。

!!! tip "学习建议"
    尝试修改示例并亲自编译运行，再观察编译器给出的诊断信息。

??? note "类型系统、限定符与转换"

    - [const 限定符与函数重载](types-qualifiers-and-casts/const-qualifiers-and-overloading.md)
    - [const 成员函数与 mutable](types-qualifiers-and-casts/const-member-functions-and-mutable.md)
    - [C++ 类型转换](types-qualifiers-and-casts/cpp-type-casts.md)
    - [volatile 与内存映射 I/O](types-qualifiers-and-casts/volatile-and-mmio.md)
    - [限定作用域枚举](types-qualifiers-and-casts/scoped-enums.md)
    - [隐式转换与 explicit](types-qualifiers-and-casts/implicit-conversions-and-explicit.md)
    - [指针运算与边界](types-qualifiers-and-casts/pointer-arithmetic-and-bounds.md)
    - [数组退化与多维数组](types-qualifiers-and-casts/array-decay-and-multidimensional-arrays.md)
    - [严格别名规则](types-qualifiers-and-casts/strict-aliasing-rule.md)
    - [整型提升与转换](types-qualifiers-and-casts/integer-promotion-and-conversions.md)
    - [前置与后置自增](types-qualifiers-and-casts/prefix-vs-postfix-increment.md)
    - [表达式求值顺序与未定义行为](types-qualifiers-and-casts/expression-evaluation-order-and-ub.md)
    - [std::bit_cast](types-qualifiers-and-casts/std-bit-cast.md)

## 从源码到程序

```mermaid
flowchart LR
    Source[源代码] --> Compiler[编译器]
    Compiler --> Program[可执行程序]
```

C++ 程序由翻译单元经过编译处理。[^translation-unit]

[^translation-unit]: 语言模型可参考 [C++ 标准草案中的独立翻译](https://eel.is/c++draft/lex.separate)。

RAII 将资源管理与对象生命周期关联起来。

*[RAII]: Resource Acquisition Is Initialization，即资源获取即初始化
