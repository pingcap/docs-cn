---
title: 脱敏函数
summary: 了解如何使用 TiDB 脱敏函数来替换整个值、保留选定的字符或日期组成部分，以及返回 NULL。
---

# 脱敏函数

你可以在[脱敏策略](/masking-policy.md)中使用脱敏函数，也可以在 SQL 中直接调用它们。TiDB 从 v8.5.9 和 v9.0.0 开始支持这些函数。当参数类型对函数有效时，`NULL` 参数会产生 `NULL`。

> **Note:**
>
> 在 SQL 语句中直接调用脱敏函数只会转换表达式结果；它不会创建或强制执行脱敏策略。

## `MASK_FULL()`

`MASK_FULL(value)` 会根据值的类型替换整个值。

| 输入类型 | 结果 |
| --- | --- |
| 字符串 | 每个字符替换为一个 `X` |
| 二进制字符串和 `BLOB` 值 | 每个字节替换为一个 `X` |
| `DATE` | `1970-01-01` |
| `DATETIME` 和 `TIMESTAMP` | `1970-01-01 00:00:00`，并保留输入类型和小数秒精度 |
| `TIME` | 零时长，并保留输入精度 |
| `YEAR`、浮点类型和 `DECIMAL` | 零，并保留输入类型 |

对于普通整数类型，包括 `INT`、`BIGINT` 及其无符号变体，请使用 [`MASK_NULL()`](#mask_null) 或自定义表达式。`MASK_FULL()` 接受一个参数，并使用 `X` 作为字符串的替换字符。

```sql
SELECT MASK_FULL('secret');
```

结果为 `XXXXXX`。

## `MASK_PARTIAL()`

`MASK_PARTIAL(value, preserve_left, preserve_right, mask_char)` 会保留字符串两端指定数量的字符，并用 `mask_char` 替换中间的字符。

- `value` 必须是字符字符串或二进制字符串。对于字符字符串，该函数按字符计数；对于二进制字符串，按字节计数。
- `preserve_left` 和 `preserve_right` 必须是非负整数。如果保留的部分覆盖了整个输入，函数将返回原始值。请选择合适的数量，以确保也能对数据中的较短值进行脱敏。
- `mask_char` 对于字符字符串必须恰好包含一个字符，对于二进制字符串必须恰好包含一个字节。

```sql
SELECT MASK_PARTIAL('13812345678', 3, 4, '*');
```

结果为 `138****5678`。

## `MASK_NULL()`

`MASK_NULL(value)` 返回 SQL `NULL`。它接受[脱敏策略支持的任何列类型](/masking-policy.md#query-behavior-and-limitations)，包括普通整数类型。

```sql
SELECT MASK_NULL(12345);
```

结果为 `NULL`。

## `MASK_DATE()`

`MASK_DATE(value, date_template)` 会替换 `DATE`、`DATETIME` 或 `TIMESTAMP` 值中的组成部分。对于 `DATETIME` 和 `TIMESTAMP`，时间部分会变为午夜零点，结果会保留输入类型和小数秒精度。`MASK_DATE()` 不接受 `TIME` 或 `YEAR` 值。

`date_template` 由三个以连字符分隔的组成部分构成。使用大写 `Y`、`M` 或 `D` 分别保留年、月或日。使用固定数字可替换某个组成部分。固定数字可以省略前导零。生成的日期必须有效。

```sql
SELECT MASK_DATE(CAST('1990-05-15' AS DATE), 'Y-01-01');
```

结果为 `1990-01-01`。

| 模板 | `1990-05-15` 的结果 |
| --- | --- |
| `'1970-01-01'` | `1970-01-01` |
| `'Y-01-01'` | `1990-01-01` |
| `'Y-M-1'` | `1990-05-01` |
| `'2000-1-1'` | `2000-01-01` |

## 另请参阅

- [脱敏策略](/masking-policy.md)
- [CREATE MASKING POLICY](/sql-statements/sql-statement-create-masking-policy.md)