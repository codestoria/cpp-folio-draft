# C++ 基础：类型、声明与对象模型（细粒度多层重构大纲）

本大纲面向系统梳理现代 C++（覆盖 C++11/14/17/20/23 关键演进）的开发者与学习者，作为可查阅、可复用的结构化知识库设计。所有目录与文件名均采用全小写 `kebab-case` 命名，允许多层子目录划分，遵循**单一职责、命名直观、循序渐进、便于检索与独立成篇**的原则。

## 目录结构总览

```text
01-cpp-basics/
└── 01-types-and-declarations/
    ├── 01-fundamental-types-and-arithmetic/
    │   ├── 01-fundamental-types-and-data-models.md
    │   ├── 02-integral-promotions-and-conversions.md
    │   ├── 03-signed-and-unsigned-arithmetic.md
    │   ├── 04-floating-point-precision-and-comparison.md
    │   └── 05-increment-operators-and-evaluation-order.md
    ├── 02-enums-and-strong-types/
    │   ├── 01-unscoped-and-scoped-enums.md
    │   ├── 02-enum-underlying-types-and-bitmasks.md
    │   └── 03-strong-types-and-domain-safety.md
    ├── 03-qualifiers-and-mutability/
    │   ├── 01-top-level-and-low-level-const.md
    │   ├── 02-const-pointers-and-references.md
    │   ├── 03-const-in-functions-and-returns.md
    │   ├── 04-member-const-and-shallow-constness.md
    │   ├── 05-member-ref-qualifiers.md
    │   ├── 06-mutable-logical-const-and-lambdas.md
    │   ├── 07-const-cast-and-ub.md
    │   ├── 08-volatile-and-concurrency.md
    │   └── 09-explicit-object-parameter-deducing-this.md
    ├── 04-initialization-and-object-lifetime/
    │   ├── 01-initialization-forms-and-vexing-parse.md
    │   ├── 02-narrowing-conversions-in-braced-init.md
    │   ├── 03-aggregates-and-designated-initializers.md
    │   ├── 04-member-initializer-lists-and-order.md
    │   ├── 05-std-initializer-list-and-overload-priority.md
    │   ├── 06-object-lifetime-and-implicit-lifetime-types.md
    │   ├── 07-placement-new-and-std-launder.md
    │   ├── 08-alignment-and-over-aligned-allocation.md
    │   └── 09-cache-line-false-sharing.md
    ├── 05-storage-linkage-and-translation-units/
    │   ├── 01-declarations-definitions-and-scope.md
    │   ├── 02-linkage-and-extern-keyword.md
    │   ├── 03-storage-durations.md
    │   ├── 04-static-variables-and-functions.md
    │   ├── 05-static-class-members.md
    │   ├── 06-static-initialization-order-fiasco.md
    │   ├── 07-one-definition-rule-and-consistency.md
    │   └── 08-inline-functions-and-inline-variables.md
    ├── 06-casts-rtti-and-contracts/
    │   ├── 01-implicit-and-explicit-conversions.md
    │   ├── 02-c-style-casts-vs-named-casts.md
    │   ├── 03-static-cast-usage-and-limits.md
    │   ├── 04-reinterpret-cast-strict-aliasing.md
    │   ├── 05-dynamic-cast-polymorphism-and-ctor-dtor.md
    │   ├── 06-rtti-typeid-type-info-and-type-index.md
    │   └── 07-runtime-assert-and-static-assert.md
    ├── 07-type-deduction-and-modern-types/
    │   ├── 01-auto-deduction-forwarding-ref-and-decay.md
    │   ├── 02-decltype-decltype-auto-and-trailing-return.md
    │   ├── 03-class-template-argument-deduction-and-guides.md
    │   ├── 04-structured-bindings.md
    │   ├── 05-non-owning-views-string-view-and-span.md
    │   └── 06-vocabulary-types.md
    └── 08-preprocessor-diagnostics-and-ub-handbook/
        ├── 01-preprocessor-macros-vs-language-features.md
        ├── 02-compiler-warnings-and-sanitizers-asan-ubsan-tsan.md
        └── 03-common-undefined-behavior-checklist.md
```

## 详细知识点大纲（共 8 个主题子目录 / 49 篇原子文档）

每篇文档建议保持统一微结构：**`定位与前置`** → **`核心知识点拆解`** → **`最小可运行示例`** → **`常见坑点与工程建议`**。

### 1. `01-fundamental-types-and-arithmetic/`（内置类型与算术转换规则）

#### 1.1 `01-fundamental-types-and-data-models.md` — 内置基本类型、数据模型与固定宽度类型

* **定位与前置**：掌握 C++ 基本类型体系及跨平台字节宽度差异；需了解二进制与内存基础。
* **核心知识点拆解**：
  * **内置类型分类**：`bool`、字符类型（`char`、`signed char`、`unsigned char`、`char8_t`、`char16_t`、`char32_t`、`wchar_t`）、有/无符号整型、浮点类型（`float`、`double`、`long double`）与 `void`。
  * **平台数据模型差异**：对比 LP64（Linux/macOS 64 位：`long` 与指针 8 字节）与 LLP64（Windows 64 位：`long` 4 字节、指针 8 字节），以及 ILP32 等模型。
  * **`<cstdint>` 与 `<cstddef>` 类型**：固定宽度类型（`int8_t`~`int64_t`、`uint8_t`~`uint64_t`）、`std::size_t`、`std::ptrdiff_t`、`std::intptr_t`/`std::uintptr_t` 与 `std::byte`。
* **最小可运行示例**：打印常见类型大小与对齐值，演示固定宽度类型在跨平台接口中的明确性。
* **常见坑点与工程建议**：序列化、网络协议与硬件寄存器映射优先使用固定宽度整型；与容器大小和索引交互时注意 `std::size_t`。

#### 1.2 `02-integral-promotions-and-conversions.md` — 整型提升与寻常算术转换

* **定位与前置**：理解表达式求值前编译器如何自动提升与对齐算术类型；需了解基本整型与运算符优先级。
* **核心知识点拆解**：
  * **整型提升（Integral Promotion）**：小于 `int` 的整型（如 `bool`、`char`、`short`、`char8_t`/`char16_t` 及其无符号版本）在参与算术运算前先提升为 `int` 或 `unsigned int`。
  * **寻常算术转换（Usual Arithmetic Conversions）**：二元运算符两侧操作数类型不同时，按转换秩提升并向更宽或无符号类型对齐（浮点类型优先于整型）。
* **最小可运行示例**：演示 `uint8_t` / `int16_t` 运算时的整型提升结果，以及混合类型表达式的类型推导差异。
* **常见坑点与工程建议**：在涉及位运算与移位时注意提升后的符号位与位宽，避免无意产生负数或溢出。

#### 1.3 `03-signed-and-unsigned-arithmetic.md` — 有/无符号算术规则、混用比较与 C++20 安全比较

* **定位与前置**：规避有符号与无符号整数混用时的隐式转换陷阱与溢出未定义行为；需了解基本整型与补码基础。
* **核心知识点拆解**：
  * **有/无符号混用比较陷阱**：`int(-1) < size_t(1)` 因向无符号转换而结果为 `false`；说明混合加减乘除时的类型转换规则。
  * **有符号溢出 UB vs 无符号模回绕**：有符号整数溢出属于未定义行为（UB），编译器可据此优化掉溢出检查；无符号整数溢出按模 $2^N$ 回绕，行为定义明确。
  * **C++20 安全比较工具**：使用 `std::cmp_equal`、`std::cmp_not_equal`、`std::cmp_less`、`std::cmp_greater`、`std::cmp_less_equal`、`std::cmp_greater_equal` 与 `std::in_range`。
* **最小可运行示例**：演示有/无符号比较反转与 `std::cmp_less` 修复，以及无符号回绕与有符号溢出风险。
* **常见坑点与工程建议**：循环条件避免 `i >= 0` 搭配无符号类型导致死循环；跨符号类型比较优先使用 C++20 安全比较函数。

#### 1.4 `04-floating-point-precision-and-comparison.md` — 浮点数表示、精度误差与容差比较

* **定位与前置**：掌握二进制浮点数精度限制、特殊值与安全比较方法；需了解 IEEE 754 浮点基础。
* **核心知识点拆解**：
  * **二进制浮点精度限制**：部分十进制小数无法在二进制浮点中精确表示，连续运算会产生累积舍入误差，导致直接 `==` 比较不可靠。
  * **特殊浮点值与分类**：`NaN`（非数，与自身比较亦为 `false`）、`±Inf`、次正规数（Subnormal），以及 `<cmath>` 中的 `std::isnan`、`std::isinf`、`std::isfinite`、`std::fpclassify`。
  * **容差比较策略**：绝对容差、相对容差与组合容差思路，以及 `<limits>` 中的 `std::numeric_limits<T>::epsilon()` 适用边界。
* **最小可运行示例**：演示浮点累加误差导致 `==` 失败、绝对/相对容差比较以及 `NaN` 比较行为。
* **常见坑点与工程建议**：金额、财务与高精度十进制计算避免使用二进制浮点，改用定点数或十进制库。

#### 1.5 `05-increment-operators-and-evaluation-order.md` — 前置/后置自增开销、定序规则与表达式求值顺序

* **定位与前置**：掌握前置/后置自增语义差异及定序与表达式求值顺序规则；需了解运算符重载与基本表达式。
* **核心知识点拆解**：
  * **前置自增（`++x`）与后置自增（`x++`）**：后置自增需保存旧值并返回副本，对迭代器或较重对象会产生额外拷贝/构造开销；前置自增直接修改并返回引用。
  * **定序（Sequenced-before）与表达式求值顺序**：C++17 进一步明确了部分运算符（如赋值、移位、成员访问、函数调用参数）的求值顺序，但同一表达式中对同一标量对象多次修改且无定序关系仍属 UB。
* **最小可运行示例**：对比自定义迭代器前置与后置自增实现及拷贝开销，演示清晰的语句拆分写法。
* **常见坑点与工程建议**：迭代器与泛型循环中优先使用 `++it`；拆分复杂单行表达式，避免依赖晦涩的求值顺序。

### 2. `02-enums-and-strong-types/`（枚举类型与强类型封装）

#### 2.1 `01-unscoped-and-scoped-enums.md` — 传统枚举 `enum` 与限定作用域枚举 `enum class`

* **定位与前置**：用枚举类型替代魔法数字，对比传统枚举与现代强作用域枚举的安全差异；需了解作用域与整型基础。
* **核心知识点拆解**：
  * **不限定作用域枚举（Unscoped `enum`）**：枚举项暴露在外层作用域易发生名称冲突，可隐式转换为整型，默认不支持前向声明。
  * **限定作用域枚举（`enum class` / `enum struct`）**：枚举项位于枚举作用域内，不隐式转换为整型，支持前向声明，支持 C++20 `using enum` 在局部块或类中简化书写。
* **最小可运行示例**：演示 `enum` 隐式转 `int` 造成的误用，以及 `enum class` 与 `using enum` 的规范用法。
* **常见坑点与工程建议**：新代码优先使用 `enum class`；需要与底层整型互转时显式转换（如 C++23 `std::to_underlying` 或 `static_cast`）。

#### 2.2 `02-enum-underlying-types-and-bitmasks.md` — 枚举底层类型、前向声明与位掩码枚举惯用法

* **定位与前置**：掌握枚举内存布局控制、头文件前向声明及类型安全标志位集合设计；需了解 `enum class` 与按位运算符。
* **核心知识点拆解**：
  * **指定底层类型与前向声明**：通过 `: UnderlyingType` 固定字节大小与符号性，使枚举可在头文件中前向声明并减少头文件依赖。
  * **位掩码枚举（Bitmask Enum）惯用法**：为表示选项组合的 `enum class` 重载 `|`、`&`、`^`、`~` 及复合赋值运算符，并提供标志组合与状态检查辅助函数。
* **最小可运行示例**：实现支持按位组合与标志检测的 `Permission` 位掩码枚举，并展示前向声明用法。
* **常见坑点与工程建议**：将外部整数强转为枚举前应校验值域合法性，防止传入超出枚举位域的非法值。

#### 2.3 `03-strong-types-and-domain-safety.md` — 强类型封装（Strong Typedef）防止同名底层类型误用

* **定位与前置**：通过轻量包装类型区分语义不同但底层相同的数值、单位或句柄；需了解结构体封装与 `explicit` 构造。
* **核心知识点拆解**：
  * **同名底层类型误用问题**：如 `Meters` 与 `Seconds`、`UserId` 与 `OrderId` 若都用 `int` 或 `uint64_t`，实参顺序颠倒时编译器无法拦截。
  * **强类型包装设计**：用轻量结构体包裹底层值，配合 `explicit` 构造函数与按需暴露的算术/比较/哈希操作，兼顾零成本抽象与类型安全。
* **最小可运行示例**：定义 `Meters` 与 `Seconds` 强类型，展示编译期拦截单位混用的效果。
* **常见坑点与工程建议**：仅暴露业务真正需要的操作（例如两个 `Meters` 相加有意义，但 `Meters + Seconds` 应禁止），避免直接暴露底层原始类型。

### 3. `03-qualifiers-and-mutability/`（类型限定符、成员限定与可变性边界）

#### 3.1 `01-top-level-and-low-level-const.md` — 顶层 `const` 与底层 `const` 的判定规则

* **定位与前置**：建立 `const` 修饰对象自身与修饰间接访问目标的区分框架；需掌握基础变量声明、指针与引用语法。
* **核心知识点拆解**：
  * **顶层 `const`（Top-level `const`）**：修饰实体本身不可修改（如 `const int a = 1;`、`int* const p = &a;`），拷贝初始化时顶层 `const` 可被忽略。
  * **底层 `const`（Low-level `const`）**：修饰指针所指或引用所绑定的目标不可修改（如 `const int* p`、`const int& r`），赋值或初始化时必须满足只读权限兼容（非 `const` 可向 `const` 降级，反之禁止）。
  * **复杂声明阅读方法**：从标识符出发向两侧扩展、遇修饰符停顿、顺时针/螺旋法则，以及“东 `const`（`T const`）”与“西 `const`（`const T`）”的等价性。
* **最小可运行示例**：演示顶层/底层 `const` 在变量定义、指针拷贝与只读降级中的编译合法性与非法拦截。
* **常见坑点与工程建议**：避免在复合指针声明中混淆 `const` 绑定对象；团队内部统一“东 `const`”或“西 `const`”风格以提升可读性。

#### 3.2 `02-const-pointers-and-references.md` — 常量指针、指向常量的指针与常量引用

* **定位与前置**：掌握指针与引用在 `const` 组合下的绑定语义、生命周期延长及语法限制；需了解左值/右值与临时对象基础。
* **核心知识点拆解**：
  * **指针与 `const` 的四种组合**：`const T*` / `T const*`（指向常量的指针）、`T* const`（常量指针）、`const T* const`（指向常量的常量指针）的读写权限差异。
  * **常量引用（`const T&`）与生命周期延长**：可绑定左值、右值、字面量及可隐式转换的类型；绑定临时对象时延长其生命周期至引用作用域结束。
  * **为什么没有 `T& const` 与 `const T&&` 语义**：引用一旦绑定不可重新绑定，因此顶层 `const` 修饰引用无意义；简述 `const T&&` 的绑定限制与禁用右值重载用途（如 `std::as_const` 防止传入右值）。
* **最小可运行示例**：演示 `const T&` 延长临时对象生命周期、拒绝传入右值给 `std::as_const`，以及指针常量与常量指针的区别。
* **常见坑点与工程建议**：函数只读参数优先使用 `const T&`（大对象/非平凡类型）或按值（极小平凡类型）；警惕函数返回局部对象的 `const T&` 导致悬垂引用。

#### 3.3 `03-const-in-functions-and-returns.md` — 函数形参顶层 `const`、重载与返回值 `const`

* **定位与前置**：厘清 `const` 出现在函数声明参数列表与返回类型时的编译期处理规则；需掌握函数重载与移动语义基础。
* **核心知识点拆解**：
  * **形参顶层 `const` 的等价性与声明一致性**：`void f(int)` 与 `void f(const int)` 对应同一函数类型，不能构成重载；底层 `const` 指针/引用参数则可参与重载。
  * **按值返回 `const` 类型的副作用**：返回 `const T`（尤其是类类型）会阻止移动构造（退化为拷贝构造）并影响 NRVO/移动衔接。
  * **返回 `const T&` 与 `const T*` 的契约表达**：向调用方暴露只读访问接口，同时提示调用方不得修改被引用/指向的内部状态。
* **最小可运行示例**：对比返回 `T` 与返回 `const T` 时移动构造函数的调用情况，以及指针/引用形参的 `const` 重载决议。
* **常见坑点与工程建议**：不要在函数声明或定义中无意义地给按值传递的形参加顶层 `const`；避免按值返回 `const` 类类型。

#### 3.4 `04-member-const-and-shallow-constness.md` — 常成员函数与浅层只读（Shallow Constness）边界

* **定位与前置**：掌握类 `const` 成员函数对 `*this` 的只读约束及间接成员的可变性边界；需了解类成员函数、指针与引用基础。
* **核心知识点拆解**：
  * **常成员函数与 `this` 指针类型**：`const` 成员函数中 `*this` 为只读（`const T* const this`），`const` 对象只能调用 `const` 成员函数；`const` 与非 `const` 成员函数可构成重载。
  * **浅层只读（Shallow Constness）漏洞**：`const` 成员函数保护的是数据成员本身，若成员为裸指针 `int* p_`，仍可通过 `*p_` 修改其指向内容。
  * **非 `const` 重载复用 `const` 逻辑**：通过规范的 `const_cast` 惯用法在非 `const` 版本中复用 `const` 版本实现，避免重复逻辑。
* **最小可运行示例**：演示 `const` 重载分发、裸指针成员的浅层只读风险，以及安全的 `const` 逻辑复用写法。
* **常见坑点与工程建议**：注意指针/引用成员在只读接口下的所有权与可变性语义，避免通过只读接口意外暴露可写目标。

#### 3.5 `05-member-ref-qualifiers.md` — 成员函数引用限定符（`&`、`const &`、`&&`）

* **定位与前置**：掌握如何通过引用限定符约束 `*this` 的值类别，防止对临时右值误用；需了解左值/右值、临时对象与常成员函数基础。
* **核心知识点拆解**：
  * **引用限定符语法与分类**：在成员函数声明末尾添加 `&`、`const &` 或 `&&`，限定仅当 `*this` 为左值或右值时才可调用。
  * **防止右值调用修改或返回悬垂引用**：禁止对临时右值调用非常量修改方法，或为返回内部成员引用的访问器添加 `&` / `const &` 限定，避免返回指向即将销毁临时对象的引用。
  * **与 `const` 限定组合重载**：说明 `const &` 与 `&&` 组合时的重载决议规则。
* **最小可运行示例**：演示 `&&` 限定符拦截对右值对象的危险调用，以及 `&` / `const &` 保护内部成员引用访问。
* **常见坑点与工程建议**：暴露内部成员引用或状态的成员函数，优先考虑添加 `&` / `const &` 引用限定。

#### 3.6 `06-mutable-logical-const-and-lambdas.md` — `mutable` 修饰符：逻辑常量性与闭包副本修改

* **定位与前置**：理解如何在维持外部只读契约的同时修改内部辅助状态；需了解 `const` 成员函数与 Lambda 捕获机制。
* **核心知识点拆解**：
  * **物理常量性与逻辑常量性**：物理常量性指对象底层字节不变；逻辑常量性指对外呈现的抽象值不变，允许缓存、计数器、锁等内部状态变化。
  * **类非静态成员的 `mutable`**：允许在 `const` 成员函数中修改 `mutable` 成员（如 `mutable std::mutex`、`mutable Cache`）；不可用于静态成员、引用或 `const` 成员。
  * **Lambda 表达式的 `mutable`**：按值捕获变量的 Lambda 默认 `operator()(...) const` 禁止修改捕获副本，添加 `mutable` 后可修改闭包内部副本，但不影响外部原变量。
* **最小可运行示例**：演示 `mutable` 互斥锁保护惰性缓存，以及按值捕获 Lambda 加 `mutable` 修改副本的独立性。
* **常见坑点与工程建议**：多线程并发访问 `mutable` 成员时必须配合同步原语防止数据竞争；不要用 `mutable` 掩盖本应为非 `const` 的状态变更。

#### 3.7 `07-const-cast-and-ub.md` — `const_cast` 合法边界与修改常量的未定义行为

* **定位与前置**：明确 `const_cast` 的用途限制与触发未定义行为（UB）的红线；需了解指针/引用、内存段与 UB 概念。
* **核心知识点拆解**：
  * **`const_cast` 的转换能力与限制**：仅用于增删指向/引用同一底层类型的指针、引用或成员指针的 `const` 或 `volatile` 限定，不能改变底层类型。
  * **合法写回条件**：仅当**底层原始对象本身不是以 `const` 定义或放入只读存储区**（例如非 `const` 对象经 `const T&` 传参后，需调用仅接受 `T*` 的遗留接口）时，移除 `const` 并写入才合法。
  * **触发 UB 的典型场景**：对原本定义为 `const` 的对象、字符串字面量或 `.rodata` 只读段对象强转并写入，属于严格 UB，可能导致崩溃或读到陈旧值。
* **最小可运行示例**：对比非 `const` 源对象经 `const` 引用后 `const_cast` 写回（合法）与真 `const` 对象强转写入（UB）。
* **常见坑点与工程建议**：优先通过修改接口签名或拷贝副本解决只读接口对接问题，仅在无法修改的第三方/遗留接口处审慎使用 `const_cast`。

#### 3.8 `08-volatile-and-concurrency.md` — `volatile` 访存语义与并发误区澄清

* **定位与前置**：掌握 `volatile` 对编译器优化的约束及硬件/信号场景用法，厘清其与并发同步的本质区别；需了解编译器优化与并发基础。
* **核心知识点拆解**：
  * **`volatile` 的访存语义**：要求每次读取直接从内存加载、每次写入立即写回内存，禁止寄存器缓存、死存储消除与访存合并。
  * **合法应用场景**：内存映射硬件寄存器（MMIO）、信号处理函数与主程序共享的 `volatile std::sig_atomic_t`、`setjmp`/`longjmp` 跨跳转修改的局部变量，以及 `const volatile` 只读硬件状态寄存器。
  * **严正澄清并发误区**：`volatile` 不提供原子性，也不提供跨线程/跨核内存屏障与 Happens-Before 顺序；C++20 起对 `volatile` 复合赋值等语法逐步弃用。
* **最小可运行示例**：演示优化开启下轮询状态标志的差异，并给出信号处理或 `std::atomic` 的正确对照。
* **常见坑点与工程建议**：多线程共享状态一律使用 `std::atomic`，切勿用 `volatile` 替代锁或原子操作。

#### 3.9 `09-explicit-object-parameter-deducing-this.md` — C++23 显式对象参数（Deducing This）

* **定位与前置**：掌握 C++23 显式 `this` 语法如何简化多组重载与自递归 Lambda；需了解成员函数重载、引用限定符与泛型 Lambda 基础。
* **核心知识点拆解**：
  * **显式对象参数语法**：在参数列表首位声明 `this Self&& self`（或 `this const auto& self`），将隐式 `this` 转化为可推导的显式参数。
  * **统一 `const`/非 `const` 与左值/右值重载**：通过模板参数推导自动保留 `*this` 的 cv 限定与值类别，替代四份重复的访问器重载。
  * **自递归 Lambda 与 CRTP 简化**：显式 `this` 使 Lambda 可直接调用自身实现递归，并在部分场景下简化传统 CRTP 样板代码。
* **最小可运行示例**：展示用 `this Self&&` 合并 `const`/非 `const` 与左/右值 `get()` 重载，以及递归 Lambda 写法。
* **常见坑点与工程建议**：注意显式对象参数转发时的引用折叠与移动语义，避免在需要保留左值时意外移动 `self`。

### 4. `04-initialization-and-object-lifetime/`（初始化机制与对象生命周期）

#### 4.1 `01-initialization-forms-and-vexing-parse.md` — 初始化形式全览与 Most Vexing Parse 消歧

* **定位与前置**：厘清 C++ 多种初始化语法的语义差异与常见解析歧义；需了解对象构造与作用域基础。
* **核心知识点拆解**：
  * **主要初始化形式**：默认初始化（`T x;`）、值初始化（`T x{};` / `T x();`）、直接初始化（`T x(arg);`）、拷贝初始化（`T x = arg;`）、直接/拷贝列表初始化（`T x{arg};` / `T x = {arg};`）、聚合初始化与常量初始化。
  * **Most Vexing Parse 与花括号消歧**：`T x(U());` 会被解析为函数声明，使用 `{}` 可避免该歧义。
* **最小可运行示例**：演示各初始化形式对内置类型与类类型的差异，以及 Most Vexing Parse 的修正。
* **常见坑点与工程建议**：避免用圆括号调用无参构造的混淆写法，优先使用 `{}` 统一初始化语义。

#### 4.2 `02-narrowing-conversions-in-braced-init.md` — 窄化转换（Narrowing Conversion）规则与拦截

* **定位与前置**：理解列表初始化如何在编译期阻止可能丢失精度或改变符号的类型转换；需了解列表初始化与整型/浮点类型。
* **核心知识点拆解**：
  * **什么是窄化转换**：浮点转整型、长浮点转短浮点、大整型转小整型、无法在目标类型精确表示的常量整型转换，以及有符号与无符号之间（非满足条件的常量表达式）的转换。
  * **列表初始化的拦截作用**：在 `{}` 列表初始化中，窄化转换属于 ill-formed（编译报错），而圆括号或赋值转换可能仅产生告警或静默截断。
* **最小可运行示例**：演示 `double` 转 `int`、`int` 转 `uint8_t` 在 `{}` 初始化下触发编译错误，以及合法常量表达式的例外。
* **常见坑点与工程建议**：在变量定义与聚合体初始化中优先使用 `{}`，借助编译器对窄化转换的硬性检查尽早发现截断隐患。

#### 4.3 `03-aggregates-and-designated-initializers.md` — 聚合体规则与 C++20 指派初始化器

* **定位与前置**：掌握聚合体初始化语法与 C++20 指派初始化器提高可读性；需了解结构体与列表初始化基础。
* **核心知识点拆解**：
  * **聚合体（Aggregate）核心特征与演进**：无用户声明/继承的构造函数、无私有/保护非静态数据成员、无虚函数与虚基类（现代 C++ 逐步放宽部分限制如基类/类内默认成员初始化）。
  * **C++20 指派初始化器（Designated Initializers）**：支持 `{.x = 1, .y = 2}` 按成员声明顺序初始化聚合体成员，提升配置结构体可读性；说明不支持跳序或嵌套跨层指派的限制。
* **最小可运行示例**：演示配置结构体使用 C++20 指派初始化器与默认成员初始值组合。
* **常见坑点与工程建议**：使用指派初始化器时严格按成员声明顺序书写，避免跨编译器或标准版本出现兼容问题。

#### 4.4 `04-member-initializer-lists-and-order.md` — 成员初始化列表：必填场景、构造顺序与析构逆序

* **定位与前置**：掌握类构造函数成员初始化列表的正确用法与顺序铁律；需了解类成员、引用与 `const` 成员基础。
* **核心知识点拆解**：
  * **必须使用成员初始化列表的场景**：`const` 成员、引用成员（`T&`）、无默认构造函数的成员对象、基类带参构造与虚基类初始化。
  * **执行顺序铁律**：基类（按声明顺序）→ 非静态成员（严格按**类内声明顺序**，而非初始化列表书写顺序）→ 构造函数体；析构时按构造逆序销毁。
* **最小可运行示例**：展示初始化列表书写顺序与类内声明顺序不一致引发的未初始化问题，以及基类/成员构造与析构顺序输出。
* **常见坑点与工程建议**：始终让成员初始化列表的排列顺序与类定义中成员声明顺序保持一致，并开启 `-Wreorder` 告警。

#### 4.5 `05-std-initializer-list-and-overload-priority.md` — `std::initializer_list<T>` 原理、重载优先级与只读限制

* **定位与前置**：理解 `std::initializer_list` 如何支撑花括号列表传参及其重载劫持与元素不可移动特性；需了解模板与拷贝/移动语义基础。
* **核心知识点拆解**：
  * **底层轻量视图结构**：`std::initializer_list<T>` 指向底层数组起始与结束/长度，拷贝它是廉价的（仅拷贝指针/长度，不拷贝元素数组）。
  * **花括号重载优先级**：当类型同时具备 `std::initializer_list` 构造与其他构造时，花括号列表初始化会优先匹配 `std::initializer_list`（如 `std::vector<int>{3, 5}` vs `std::vector<int>(3, 5)`）。
  * **元素恒为 `const T`**：列表元素具有 `const` 属性，因此无法通过 `std::initializer_list<T>` 移动出元素，元素类型必须可拷贝。
* **最小可运行示例**：演示 `std::vector` 圆括号与花括号差异、自定义函数接收 `std::initializer_list<int>`，以及 `std::unique_ptr` 在 `initializer_list` 中的限制。
* **常见坑点与工程建议**：管理只移类型（如 `std::unique_ptr`）集合时不要依赖 `std::initializer_list` 构造；在泛型模板 `T{args...}` 中留意重载劫持。

#### 4.6 `06-object-lifetime-and-implicit-lifetime-types.md` — 对象生命周期、存储期与隐式生命周期类型

* **定位与前置**：掌握对象从存储分配、生命周期开始到结束销毁的完整规则；需了解指针、内存与基本类型。
* **核心知识点拆解**：
  * **生命周期起止边界**：存储分配不等于对象生命周期开始；非类类型与类类型生命周期开始/结束的精确条件，以及析构前/销毁后访问对象的风险。
  * **隐式生命周期类型（Implicit-lifetime Types）**：标量类型、聚合体（具备特定条件）与平凡可拷贝类型等可在提供存储时隐式启动生命周期（如配合 `std::memcpy`、`std::bit_cast` 或 C++23 `std::start_lifetime_as`）。
* **最小可运行示例**：演示原始存储空间中隐式生命周期类型的读写与生命周期边界检查。
* **常见坑点与工程建议**：不要在对象尚未构造或已经析构后访问其成员或地址。

#### 4.7 `07-placement-new-and-std-launder.md` — 定位 `new`、显式析构与 `std::launder`

* **定位与前置**：掌握在已有内存上原位构造/销毁对象及安全获取新对象指针的规则；需了解动态内存、对齐与对象生命周期基础。
* **核心知识点拆解**：
  * **定位 `new`（Placement `new`）与显式析构**：在指定对齐缓冲区构造对象，并在离开作用域或复用内存前显式调用析构函数（如 `obj.~T()`）。
  * **`std::launder`（C++17）的作用**：在同一存储地址原位析构旧对象并构造新对象（特别是含 `const` 或引用成员时），需通过 `std::launder(ptr)` 获取合法指向新对象的指针，防止编译器基于旧对象假设优化出错。
* **最小可运行示例**：演示在对齐缓冲区中使用 `placement new` 构造、显式析构及 `std::launder` 获取新对象指针。
* **常见坑点与工程建议**：在原位重建对象后务必使用 `std::launder` 返回的指针访问新对象，不要直接复用未洗净的旧指针。

#### 4.8 `08-alignment-and-over-aligned-allocation.md` — `alignas` 内存对齐控制与过对齐动态分配

* **定位与前置**：掌握显式内存对齐控制及过对齐类型在栈/堆上的安全分配规则；需了解内存布局、对齐与 `new`/`delete` 基础。
* **核心知识点拆解**：
  * **`alignas` 与对齐查询/调整工具**：使用 `alignas(N)` 指定类型或变量对齐要求，`alignof` 查询对齐值，了解 `std::align` 缓冲区对齐调整。
  * **过对齐（Over-aligned）类型与动态分配**：当对齐超过默认最大对齐（`__STDCPP_DEFAULT_NEW_ALIGNMENT__`）时，C++17 起通过 `std::align_val_t` 传递对齐参数调用对齐版 `operator new`/`operator delete`。
* **最小可运行示例**：演示 `alignas` 声明对齐类型、检查对齐值及过对齐对象的动态分配与释放。
* **常见坑点与工程建议**：自定义 `operator new` / `operator delete` 重载时注意对齐参数配套，避免手工分配与释放时对齐不匹配。

#### 4.9 `09-cache-line-false-sharing.md` — 缓存行伪共享（False Sharing）成因与消除

* **定位与前置**：掌握多核并发下相邻变量共享同一缓存行引发的性能退化及隔离手段；需了解 CPU 缓存行、线程与内存对齐基础。
* **核心知识点拆解**：
  * **伪共享成因**：不同核心上的线程高频修改位于同一缓存行（常见 64 字节）的不同独立变量，导致缓存行在核心间频繁无效化与同步。
  * **缓存行隔离实践**：使用 `alignas(std::hardware_destructive_interference_size)`（C++17 `<new>`，常见为 64）隔离高频写入变量或线程槽位。
* **最小可运行示例**：对比共享同一缓存行与按缓存行对齐隔离高频写入计数器的结构设计及基准思路。
* **常见坑点与工程建议**：仅在热点并发数据结构上使用缓存行对齐，避免对所有小对象盲目过对齐造成内存膨胀。

### 5. `05-storage-linkage-and-translation-units/`（声明定义、链接性、存储期、ODR 与内联）

#### 5.1 `01-declarations-definitions-and-scope.md` — 声明与定义、作用域、存储期与链接性区分

* **定位与前置**：建立编译期名字查找、运行期存活期与链接期符号解析的清晰坐标系；需了解翻译单元与基本语法。
* **核心知识点拆解**：
  * **声明（Declaration）与定义（Definition）**：声明引入名称及类型信息；定义同时分配存储或实例化实体（函数声明、类型别名、模板声明、`extern` 无初始化声明等属于声明而非定义）。
  * **四大正交维度对比**：作用域（Scope，名称可见范围）、存储期（Storage Duration，内存分配与销毁时机）、链接性（Linkage，跨声明/跨翻译单元是否指代同一实体）、类型（Type）。
* **最小可运行示例**：通过多文件简例对照变量/函数的声明与定义，展示作用域与链接性的直观差异。
* **常见坑点与工程建议**：在阅读编译器/链接器报错时，先区分“名称未声明（编译期）”、“定义缺失（链接期未解析符号）”与“重复定义（链接期符号冲突）”。

#### 5.2 `02-linkage-and-extern-keyword.md` — 内部链接、外部链接、无链接与 `extern` 关键字

* **定位与前置**：掌握符号在单翻译单元与多翻译单元之间的可见性与合并规则；需了解声明与定义区别。
* **核心知识点拆解**：
  * **三种链接性类别**：外部链接（External，跨翻译单元共享同一实体）、内部链接（Internal，仅限当前翻译单元）、无链接（No Linkage，仅局部/块/参数作用域内有效）。
  * **各类实体的默认链接性**：非 `const` 命名空间变量与非 `static` 函数默认外部链接；命名空间 `const`/`constexpr` 变量默认内部链接；局部变量与函数参数无链接。
  * **`extern` 声明与初始化陷阱**：在命名空间作用域写 `extern int x;` 表示引用外部定义；若同时写 `extern int x = 10;`，在命名空间作用域中会成为定义。
* **最小可运行示例**：演示跨 `.cpp` 文件通过 `extern` 共享全局变量，以及 `const` 全局变量默认内部链接的行为。
* **常见坑点与工程建议**：在头文件中声明外部变量时使用 `extern T var;`，在唯一 `.cpp` 中给出定义；优先用匿名命名空间表达文件局部内部链接。

#### 5.3 `03-storage-durations.md` — 四大存储期：自动、静态、线程与动态存储期

* **定位与前置**：掌握不同存储期对象的分配与销毁时机及其生命周期风险；需了解作用域与堆/栈概念。
* **核心知识点拆解**：
  * **自动存储期（Automatic）**：块作用域非 `static`/`thread_local` 变量，进入块时创建、离开块时按逆序销毁。
  * **静态存储期（Static）**：命名空间变量、类静态成员与局部 `static` 变量，贯穿程序运行期（受初始化与销毁顺序规则约束）。
  * **线程存储期（Thread）**：`thread_local` 变量，每个线程拥有独立实例，线程启动时初始化、线程退出时销毁。
  * **动态存储期（Dynamic）**：由 `new` / `new[]` 或分配器创建，由 `delete` / `delete[]` 或回收机制销毁，生命周期由开发者显式控制。
* **最小可运行示例**：演示自动存储期作用域销毁、`thread_local` 在多线程下的独立状态及动态存储期生命周期管理。
* **常见坑点与工程建议**：切勿返回自动存储期局部对象的指针或引用；动态存储期优先使用 `std::unique_ptr` / `std::shared_ptr` 管理。

#### 5.4 `04-static-variables-and-functions.md` — `static` 在局部、命名空间与自由函数中的语义

* **定位与前置**：掌握非类成员场景下 `static` 对生命周期、线程安全与链接性的影响；需了解存储期与链接性基础。
* **核心知识点拆解**：
  * **函数局部 `static` 变量**：静态存储期，首次控制流经过定义点时初始化；C++11 起保证并发首次初始化的线程安全性，若初始化抛异常则视为未完成，后续线程可重试。
  * **命名空间作用域 `static` 变量与函数**：赋予内部链接，每个翻译单元拥有独立副本；对比匿名命名空间（可包裹类/函数/类型，现代 C++ 中更通用）。
* **最小可运行示例**：演示线程安全局部静态变量初始化、异常重试行为，以及文件级 `static` 函数的隔离性。
* **常见坑点与工程建议**：避免在局部 `static` 构造函数中递归调用自身或形成循环依赖；头文件中慎用文件级 `static` 变量以免造成多份独立状态。

#### 5.5 `05-static-class-members.md` — 类静态数据成员与静态成员函数

* **定位与前置**：掌握类级别共享状态与无实例上下文方法的规则；需了解类定义、访问控制与成员函数基础。
* **核心知识点拆解**：
  * **类静态数据成员**：属于类而非单个对象，不计入 `sizeof(Class)`；类内声明，类外单一 `.cpp` 定义（C++17 起支持 `inline static` 类内直接初始化）。
  * **类静态成员函数**：没有 `this` 指针，不能直接访问非静态数据成员或非静态成员函数，不能声明为 `const`、`volatile`、引用限定或 `virtual`。
* **最小可运行示例**：展示类静态计数器、C++17 `inline static` 类内初始化及静态工厂成员函数的典型用法。
* **常见坑点与工程建议**：头文件内需要直接初始化的类静态成员优先使用 `inline static`，避免额外维护 `.cpp` 定义样板。

#### 5.6 `06-static-initialization-order-fiasco.md` — 静态初始化顺序灾难（SIOF）与工程防治

* **定位与前置**：根治跨编译单元全局/静态对象初始化顺序不确定带来的崩溃；需了解静态存储期与初始化阶段基础。
* **核心知识点拆解**：
  * **动态初始化顺序未定义问题**：不同翻译单元中非局部静态对象的动态初始化顺序未指定，若 A 的动态初始化依赖 B 且 B 尚未初始化，即发生 SIOF。
  * **常量初始化与动态初始化两阶段**：常量初始化在静态初始化阶段优先完成，不依赖其他动态初始化对象。
  * **防治手段**：函数局部静态变量（Meyer's Singleton / Magic Statics）、C++20 `constinit` 强制要求常量初始化、C++17 `inline` 变量，以及关注程序退出时逆序析构的依赖顺序。
* **最小可运行示例**：重现跨文件全局对象依赖导致的 SIOF 反例，并演示用函数局部静态或 `constinit` 修复。
* **常见坑点与工程建议**：尽量减少跨文件全局可变状态；程序退出阶段避免在析构函数中访问可能已销毁的其他全局对象。

#### 5.7 `07-one-definition-rule-and-consistency.md` — 单一定义规则（ODR）与多翻译单元一致性要求

* **定位与前置**：理解 ODR 如何保障大型 C++ 工程的链接正确性与类型一致性；需了解声明、定义与链接性基础。
* **核心知识点拆解**：
  * **非 `inline` 实体单定义约束**：整个程序中，非 `inline` 变量与非 `inline` 非模板函数只能有一个定义，多处定义会触发链接期重复定义错误。
  * **可跨 TU 重复出现的实体与一致性要求**：类类型、枚举、模板、`inline` 函数及 `inline` 变量可在多个翻译单元中出现定义，但各翻译单元中的定义必须满足严格等价（Token-by-Token 与绑定规则一致）。
  * **违反 ODR 的常见后果**：头文件条件编译不一致或同名类型在不同 TU 定义不同，会导致未定义行为或难以排查的内存布局错位。
* **最小可运行示例**：展示合法的多文件共享类/内联函数定义，以及违反 ODR 导致链接错误或不一致的反例。
* **常见坑点与工程建议**：所有头文件必须配备 Include Guard 或 `#pragma once`，确保同一类/模板在各编译单元中视图完全一致。

#### 5.8 `08-inline-functions-and-inline-variables.md` — `inline` 语义演进：内联建议与 ODR 多定义合并

* **定位与前置**：厘清 `inline` 从“编译期展开提示”到“现代 C++ 多定义合并许可”的完整语义；需了解函数调用与 ODR 规则。
* **核心知识点拆解**：
  * **内联展开机制与编译器自主权**：编译器将调用替换为函数体并处理参数与返回跳转，减少调用开销；但 `inline` 只是建议，递归、取地址或复杂函数可能不被内联，过度内联会增大代码体积并挤占指令缓存。
  * **隐式 `inline` 场景**：类体内直接定义的成员函数、`constexpr` 函数默认隐式为 `inline`。
  * **ODR 合并与 `inline` 变量（C++17）**：允许 `inline` 函数与 `inline` 变量在多个翻译单元中重复定义并由链接器合并为单一实体，支撑 Header-only 组件；说明 `inline virtual` 在动态派发与静态调用时的差异。
* **最小可运行示例**：演示头文件中的 `inline` 函数与 `inline constexpr` / `inline` 变量跨多个 `.cpp` 文件安全共享。
* **常见坑点与工程建议**：不要凭直觉滥用 `inline` 追求性能，应结合性能剖析与基准测试；将 `inline` 函数定义放在头文件中而非仅写在 `.cpp`。

### 6. `06-casts-rtti-and-contracts/`（隐式/显式转换、命名强转、RTTI 与契约断言）

#### 6.1 `01-implicit-and-explicit-conversions.md` — 隐式转换、`explicit(bool)` 与 `explicit operator bool()`

* **定位与前置**：精确控制单参数构造函数与类型转换运算符的调用时机；需了解构造函数、转换函数与初始化方式。
* **核心知识点拆解**：
  * **隐式转换发生点**：非 `explicit` 的单参数构造函数与非 `explicit` 转换运算符在拷贝初始化、实参传递与返回转换时可能被隐式调用。
  * **`explicit` 与 C++20 `explicit(bool)`**：阻止隐式转换，仅允许直接初始化或显式转换；`explicit(bool)` 支持依据模板/常量表达式条件动态启用 `explicit`。
  * **`explicit operator bool()`**：禁止隐式转为整型参与算术运算，但在 `if`、`while`、`!`、`&&`、`||` 等布尔上下文中自动生效。
* **最小可运行示例**：演示单参数构造加 `explicit` 前后的差异、`explicit(bool)` 条件用法及 `explicit operator bool()` 判真。
* **常见坑点与工程建议**：单参数构造函数除明确需要隐式转换的适配类型外，建议默认加上 `explicit`。

#### 6.2 `02-c-style-casts-vs-named-casts.md` — C 风格强转的风险与 C++ 四大命名转换分工

* **定位与前置**：理解为何现代 C++ 主张用四大命名转换替代 C 风格强转；需了解类型转换与 `const` 基础。
* **核心知识点拆解**：
  * **C 风格转换的试探机制**：`(T)expr` 与 `T(expr)` 按规则尝试多种转换组合，意图不明确且容易误剥 `const` 或执行危险重解释。
  * **前向声明缺失下的隐蔽风险**：当目标类仅有前向声明而未定义时，某些转换可能退化为无指针偏移调整的解释，导致静默错误。
  * **四大命名转换职责分工**：`static_cast`、`dynamic_cast`、`const_cast`、`reinterpret_cast` 各司其职，便于代码评审与检索。
* **最小可运行示例**：对比 C 风格转换与对应 C++ 命名转换在可读性与安全性上的差异。
* **常见坑点与工程建议**：在现代 C++ 项目中启用 `-Wold-style-cast`，统一使用命名转换表达明确意图。

#### 6.3 `03-static-cast-usage-and-limits.md` — `static_cast` 的适用场景与边界

* **定位与前置**：掌握编译期良性/相关类型转换的核心用法；需了解基本类型、继承与指针基础。
* **核心知识点拆解**：
  * **常见合法用法**：显式算术转换、枚举与整型互转、`void*` 与具体对象指针互转、继承层次内的向上与无检查向下转型、显式调用 `explicit` 构造/转换函数。
  * **抑制未使用表达式告警**：`static_cast<void>(expr)` 显式丢弃表达式结果。
  * **边界限制**：不能移除底层 `const`；继承体系向下转型若实际动态类型不符会导致 UB。
* **最小可运行示例**：演示 `static_cast` 处理 `void*` 回调参数、枚举转换及显式调用 `explicit` 构造函数。
* **常见坑点与工程建议**：对多态基类向派生类转换且不确定动态类型时，优先使用 `dynamic_cast` 而非盲目 `static_cast`。

#### 6.4 `04-reinterpret-cast-strict-aliasing.md` — `reinterpret_cast`、严格别名规则与 `std::bit_cast`

* **定位与前置**：掌握底层指针/位模式转换的严格规则与安全替代方案；需了解指针、内存布局与别名概念。
* **核心知识点拆解**：
  * **`reinterpret_cast` 能力与限制**：用于不相关指针互转、指针与足够宽整型（`std::uintptr_t`）互转、函数指针互转；不能丢弃 `const`/`volatile`。
  * **严格别名规则（Strict Aliasing）**：通过不兼容类型指针读写同一内存会违反严格别名规则引发 UB；`char*`、`unsigned char*`、`std::byte*` 享有字节访问别名豁免（注意 `signed char*` 不在豁免列表）。
  * **安全位模式转换**：多继承指针调整应走 `static_cast`/`dynamic_cast`；类型双关应使用 `std::memcpy` 或 C++20 `std::bit_cast`，而非指针强转或读非活跃 `union` 成员。
* **最小可运行示例**：演示使用 `std::bit_cast` / `std::memcpy` 进行安全类型双关，以及 `std::byte*` 安全检查原始字节。
* **常见坑点与工程建议**：避免用 `reinterpret_cast` 做多继承类指针转换或任意类型双关，开启 `-Wstrict-aliasing`。

#### 6.5 `05-dynamic-cast-polymorphism-and-ctor-dtor.md` — `dynamic_cast`：多态向下转型、交叉转型与构造/析构限制

* **定位与前置**：掌握运行时多态类型安全检查与失败处理机制；需了解虚函数与继承层次基础。
* **核心知识点拆解**：
  * **多态前提与运行时机制**：源类型必须包含至少一个虚函数（通常含虚析构函数），依赖运行时类型信息进行校验。
  * **指针与引用失败行为**：指针转换失败返回 `nullptr`；引用转换失败抛出 `std::bad_cast`。
  * **向下转型、交叉转型与 `dynamic_cast<const void*>`**：支持向下转型、多继承/虚继承兄弟类交叉转型，以及获取最派生对象地址。
  * **构造/析构期动态类型与开销**：构造或析构函数执行期间 `*this` 的动态类型视为当前正在构造/析构的类；涉及运行时查表/图遍历开销。
* **最小可运行示例**：演示 `dynamic_cast` 指针判空、引用捕获 `std::bad_cast` 与构造期间动态类型表现。
* **常见坑点与工程建议**：大量 `dynamic_cast` 分支往往提示可改用虚函数多态、访问者或 `std::variant`；禁用 RTTI（`-fno-rtti`）时需采用替代设计。

#### 6.6 `06-rtti-typeid-type-info-and-type-index.md` — RTTI：`typeid` 双模求值、`std::type_info` 与 `std::type_index`

* **定位与前置**：掌握编译期与运行期 `typeid` 的求值差异及类型元信息容器化用法；需了解多态类型与编译器 RTTI 开关。
* **核心知识点拆解**：
  * **`typeid` 静态与动态求值**：非多态类型/表达式在编译期静态求值且不求值表达式操作数；多态类型左值在运行期动态求值，对空指针解引用抛出 `std::bad_typeid`。
  * **`std::type_info` 与 `std::type_index`**：`std::type_info` 不可拷贝，提供比较、`name()`（实现定义，常为 Mangled 名称）与 `hash_code()`；`std::type_index` 可作为关联容器或哈希表键。
* **最小可运行示例**：演示 `typeid` 对非多态与多态对象的区分、`std::bad_typeid` 触发及 `std::type_index` 建表。
* **常见坑点与工程建议**：不要依赖 `typeid(T).name()` 的文本字符串做跨编译器或跨版本持久化标识。

#### 6.7 `07-runtime-assert-and-static-assert.md` — 运行期断言 `assert` 与编译期断言 `static_assert`

* **定位与前置**：明确编译期契约与运行期不变量检查的分工及错误归类边界；需了解常量表达式与宏开关。
* **核心知识点拆解**：
  * **`assert(expr)`（`<cassert>`）**：检查运行期内部不变量，失败时输出诊断并调用 `std::abort()`；定义 `NDEBUG` 时展开为空语句，零运行期开销。
  * **`static_assert(cond, msg)`**：在编译期校验常量布尔表达式，不满足时直接中止编译（C++17 起可省略提示字符串）；常用于检查结构体大小/对齐与类型特征。
  * **内部契约与外部错误边界**：断言用于捕捉违反内部假设的 Bug，外部非法输入或 I/O 失败应通过返回值、异常或 `std::expected` 处理。
* **最小可运行示例**：演示 `static_assert` 校验结构体布局与 `assert` 校验内部前置条件。
* **常见坑点与工程建议**：绝不在 `assert(...)` 中放置有副作用的表达式（如函数调用改变状态），防止 `NDEBUG` 生效后行为丢失。

### 7. `07-type-deduction-and-modern-types/`（类型推导、结构化绑定与常用现代类型）

#### 7.1 `01-auto-deduction-forwarding-ref-and-decay.md` — `auto` 推导、转发引用（`auto&&`）与类型退化

* **定位与前置**：掌握 `auto` 各修饰形态的推导规则与退化行为，避免意外拷贝或悬垂引用；需了解引用、cv 限定与值类别基础。
* **核心知识点拆解**：
  * **按值推导与退化（Decay）**：`auto x = expr` 丢弃顶层 `const` 与引用，并将数组/函数退化为指针。
  * **引用与转发引用推导**：`auto&`、`const auto&` 保留对应 cv 与引用属性；`auto&&` 为转发引用，根据初始化表达式的值类别推导为左值引用或右值引用。
* **最小可运行示例**：演示 `auto`、`const auto&`、`auto&&` 在遍历与泛型变量绑定中的类型推导与退化表现。
* **常见坑点与工程建议**：范围 `for` 循环遍历大型或不可拷贝元素时使用 `const auto&` 或 `auto&&`，避免 `auto` 导致意外拷贝；警惕 `std::vector<bool>` 代理引用。

#### 7.2 `02-decltype-decltype-auto-and-trailing-return.md` — `decltype`、`decltype(auto)` 与尾置返回类型

* **定位与前置**：掌握精确保留表达式类型与值类别的推导工具；需了解左值/亡值/纯右值与函数返回类型规则。
* **核心知识点拆解**：
  * **`decltype(expr)` 规则**：未加括号的标识符或类成员访问推导为声明类型；加括号的左值表达式推导为 `T&`，亡值（xvalue）推导为 `T&&`，纯右值（prvalue）推导为 `T`。
  * **`decltype(auto)` 与尾置返回类型**：`decltype(auto)` 按表达式精确推导变量或函数返回类型，常用于完美转发包装器；尾置返回类型（`-> RetType`）支持依赖参数名或简化复杂返回类型。
* **最小可运行示例**：对比 `decltype(x)` 与 `decltype((x))` 的差异，以及 `decltype(auto)` 在转发函数返回值中的用法。
* **常见坑点与工程建议**：使用 `decltype(auto)` 返回表达式时注意不要意外返回局部变量的引用（如 `return (local);`）。

#### 7.3 `03-class-template-argument-deduction-and-guides.md` — 类模板实参推导（CTAD）与自定义推导指引

* **定位与前置**：掌握从构造函数实参自动推导类模板参数的机制及自定义扩展方法；需了解类模板与构造函数重载基础。
* **核心知识点拆解**：
  * **CTAD 工作原理**：根据初始化时提供的构造函数实参自动推导类模板参数（如 `std::pair(1, 2.5)`、`std::lock_guard`）。
  * **推导指引（Deduction Guides）**：当默认推导不足或需要调整时，编写推导指引将构造函数签名映射到目标模板特化。
* **最小可运行示例**：展示标准库 CTAD 常见用法与为简单包装类模板编写自定义推导指引。
* **常见坑点与工程建议**：设计支持 CTAD 的模板类时，确保构造函数参数类型与模板参数映射清晰，避免歧义。

#### 7.4 `04-structured-bindings.md` — 结构化绑定：底层绑定机制、Tuple-like 协议与捕获规则

* **定位与前置**：掌握现代 C++ 解包语法的底层实现与扩展协议；需了解结构体、数组、`std::tuple` 与 Lambda 捕获基础。
* **核心知识点拆解**：
  * **底层机制与 cv 传递**：`auto [a, b] = expr` 底层绑定隐藏对象，解包名称相当于其成员/元素别名；`const auto& [a, b]` 可延长临时对象生命周期。
  * **支持的解包类型与 Tuple-like 协议**：支持数组、聚合结构体，以及通过特化 `std::tuple_size`、`std::tuple_element` 与提供 `get<N>()` 适配的 Tuple-like 类型。
  * **Lambda 捕获演进**：C++17 中 Lambda 捕获结构化绑定变量存在限制，C++20 起支持显式捕获结构化绑定。
* **最小可运行示例**：演示结构体、`std::pair` 结构化绑定，以及为自定义类型实现 Tuple-like 协议。
* **常见坑点与工程建议**：结构化绑定名称并非独立声明的变量，对其使用 `decltype` 或跨标准版本捕获时需留意语义差异。

#### 7.5 `05-non-owning-views-string-view-and-span.md` — 非拥有视图：`std::string_view` 与 `std::span` 的生命周期与陷阱

* **定位与前置**：掌握轻量非拥有视图在接口解耦中的优势及悬垂引用/空终止符风险；需了解指针、字符串与连续容器基础。
* **核心知识点拆解**：
  * **轻量值传递与接口统一**：`std::string_view` 与 `std::span<T>` 仅保存指针与长度，按值传参廉价，可统一接收多种字符串或连续容器视图。
  * **生命周期契约与空终止陷阱**：视图不拥有底层内存，返回局部/临时对象的视图会导致悬垂；`std::string_view` 不保证以 `'\0'` 结尾，传入需要 C 字符串的 API 前需谨慎。
* **最小可运行示例**：展示 `std::string_view` 与 `std::span` 接收不同容器的统一接口，以及悬垂视图与非空终止风险的反例。
* **常见坑点与工程建议**：函数返回值与类成员变量保存视图时，必须在接口文档与类型设计中明确底层宿主生命周期长于视图。

#### 7.6 `06-vocabulary-types.md` — 现代词汇类型：`optional`、`variant`、`any` 与 `expected`

* **定位与前置**：掌握现代标准库核心词汇类型的语义定位、内存特性与安全访问模式；需了解值语义与异常处理基础。
* **核心知识点拆解**：
  * **`std::optional<T>`**：表达“有值或无值”的原位存储类型，替代哨兵值或输出参数；区分 `.value()`（抛异常）与解引用前检查 `.has_value()`。
  * **`std::variant<Ts...>`**：类型安全联合体，配合 `std::visit` 与重载辅助对象实现模式匹配，关注异常导致的 `valueless_by_exception` 状态。
  * **`std::any` 与 `std::expected<T, E>`（C++23）**：`std::any` 提供类型擦除与小对象优化（SBO）；`std::expected` 清晰承载预期值或结构化错误值。
* **最小可运行示例**：演示 `std::optional` 返回可选结果、`std::variant` + `std::visit` 访问及 `std::expected` 错误处理。
* **常见坑点与工程建议**：已知有限备选类型时优先选 `std::variant` 而非无界 `std::any`；访问 `std::optional` / `std::variant` 前做好状态检查或使用 `std::get_if`。

### 8. `08-preprocessor-diagnostics-and-ub-handbook/`（预处理器、诊断工具与常见 UB 手册）

#### 8.1 `01-preprocessor-macros-vs-language-features.md` — 预处理器宏与现代 C++ 语言特性的选型边界

* **定位与前置**：建立用 `const`/`constexpr`/`inline`/模板替代宏的习惯，同时保留宏的合法工程用途；需了解预处理器文本替换流程。
* **核心知识点拆解**：
  * **宏的固有缺陷**：无类型检查、无作用域隔离、调试符号不友好、参数括号缺失导致优先级错误、实参多次求值引发副作用。
  * **现代 C++ 替代映射**：常量用 `const` / `constexpr` / `enum class`；短小计算与工具函数用 `inline` 函数或模板。
  * **宏仍不可替代的场景**：Include Guard / 条件编译（`#ifdef` / `#if`）、源码位置宏与 `#` / `##` 记号操作生成样板代码。
* **最小可运行示例**：对比宏函数多次求值导致的副作用与 `inline` 模板函数的安全行为，展示 `do { ... } while (0)` 包裹多语句宏的写法。
* **常见坑点与工程建议**：业务与算法逻辑优先使用类型安全的语言特性；编写多语句宏时始终使用 `do { ... } while (0)`。

#### 8.2 `02-compiler-warnings-and-sanitizers-asan-ubsan-tsan.md` — 编译器告警与 Sanitizers（ASan / UBSan / TSan）实战

* **定位与前置**：掌握借助编译器静态诊断与动态检测工具快速定位内存与 UB 问题的方法；需了解编译构建流程。
* **核心知识点拆解**：
  * **高价值编译告警开关**：`-Wall -Wextra -Wpedantic` 以及针对类型/转换/顺序的 `-Wconversion`、`-Wsign-conversion`、`-Wreorder`、`-Wshadow`、`-Wold-style-cast`、`-Wstrict-aliasing`。
  * **三大核心 Sanitizer**：ASan（越界、use-after-free、栈/堆溢出检测）、UBSan（有符号溢出、空解引用、错误转换等 UB 检测）、TSan（数据竞争检测）。
* **最小可运行示例**：提供一段含越界或数据竞争的简短示例，说明编译开启 Sanitizer 后的诊断输出特征。
* **常见坑点与工程建议**：在开发与 CI 流水线中建立独立的 Sanitizer 测试构建配置，及早暴露隐藏的 UB 与并发竞态。

#### 8.3 `03-common-undefined-behavior-checklist.md` — C++ 高频未定义行为（UB）速查与规避清单

* **定位与前置**：系统汇总日常开发中最易踩中的未定义行为类别与排查思路；需了解指针、内存、类型转换与控制流基础。
* **核心知识点拆解**：
  * **指针、内存与生命周期类 UB**：空指针/悬垂指针解引用、数组越界、释放后使用（Use-after-free）、重复释放、违反对齐或严格别名规则。
  * **算术、转换与控制流类 UB**：有符号整数溢出、除零/取模零、非法位移、违反 ODR、修改真 `const` 对象、非 `void` 函数无返回值到达末尾。
* **最小可运行示例**：展示典型 UB 片段与对应的安全改写对照。
* **常见坑点与工程建议**：绝不把 UB 行为当作“特定编译器下凑巧能跑”的既成事实，结合强类型、RAII 与 Sanitizer 持续收敛。