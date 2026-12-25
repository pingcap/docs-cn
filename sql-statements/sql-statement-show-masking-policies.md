---
title: SHOW MASKING POLICIES
summary: TiDB 数据库中 SHOW MASKING POLICIES 用法概述。
---

# SHOW MASKING POLICIES <span class="version-mark">从 v8.5.9 和 v9.0.0 开始引入</span>

`SHOW MASKING POLICIES` 语句列出指定表的所有[脱敏策略](/column-masking-policy.md)，包括已启用和已禁用的策略。

## 语法图

```ebnf+diagram
ShowMaskingPoliciesStmt ::= 'SHOW' 'MASKING' 'POLICIES' 'FOR' TableName ( 'WHERE' Expression )?

TableName ::= ( DatabaseName '.' )? Identifier
```

你可以使用 `WHERE` 子句按输出列的值筛选结果行。如果该表中没有匹配的策略，语句会返回空结果。

## 所需权限

你需要拥有该表上的以下权限之一：`SELECT`、`INSERT`、`UPDATE` 或 `REFERENCES`。

## 输出列

| 列 | 说明 |
| --- | --- |
| `Policy_name` | 策略名称。 |
| `Column_name` | 绑定到该策略的列。 |
| `Expression` | 用于确定脱敏结果的 SQL 表达式。 |
| `Status` | `ENABLED` 或 `DISABLED`。 |
| `Function_type` | 如果表达式的最外层函数是 `MASK_FULL`、`MASK_PARTIAL`、`MASK_NULL` 或 `MASK_DATE`，则显示对应的函数名。其他表达式（例如 `CASE`）显示为 `CUSTOM`。 |
| `Restrict_on` | 已配置的限制名称，多个名称以逗号分隔；如果策略没有限制，则为 `NONE`。 |

## 示例

在当前数据库中，创建一个表和一个策略，然后列出该表的策略。

```sql
CREATE TABLE masking_show_demo (phone VARCHAR(20));

CREATE MASKING POLICY mask_phone
    ON masking_show_demo (phone)
    AS MASK_FULL(phone)
    RESTRICT ON (INSERT_INTO_SELECT);

SHOW MASKING POLICIES FOR masking_show_demo;
```

```text
+-------------+-------------+--------------------+---------+---------------+--------------------+
| Policy_name | Column_name | Expression         | Status  | Function_type | Restrict_on        |
+-------------+-------------+--------------------+---------+---------------+--------------------+
| mask_phone  | phone       | MASK_FULL(`phone`) | ENABLED | MASK_FULL     | INSERT_INTO_SELECT |
+-------------+-------------+--------------------+---------+---------------+--------------------+
```

以下查询仅返回 `phone` 列的策略。

```sql
SHOW MASKING POLICIES FOR masking_show_demo WHERE column_name = 'phone';
```

## MySQL 兼容性

`SHOW MASKING POLICIES` 是 TiDB 对 MySQL 语法的扩展。

## 另请参阅

- [CREATE MASKING POLICY](/sql-statements/sql-statement-create-masking-policy.md)
- [ALTER TABLE ... MASKING POLICY](/sql-statements/sql-statement-alter-table-masking-policy.md)
- [SHOW CREATE TABLE](/sql-statements/sql-statement-show-create-table.md#脱敏策略注释)