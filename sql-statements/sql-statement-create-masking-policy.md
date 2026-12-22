---
title: CREATE MASKING POLICY
summary: TiDB 数据库中 CREATE MASKING POLICY 用法概述。
---

# CREATE MASKING POLICY

`CREATE MASKING POLICY` 语句用于定义列在查询结果中的显示方式。该策略还可以限制会读取该列的部分选定写操作。此语句从 TiDB v8.5.9 和 v9.0.0 开始支持。

## 语法概要

```ebnf+diagram
CreateMaskingPolicyStmt ::=
    'CREATE' ( 'MASKING' 'POLICY' ( 'IF' 'NOT' 'EXISTS' )? | 'OR' 'REPLACE' 'MASKING' 'POLICY' )
    PolicyName 'ON' TableName '(' ColumnName ')' 'AS' Expression
    MaskingPolicyRestrictOn? ( 'ENABLE' | 'DISABLE' )?

TableName ::= ( DatabaseName '.' )? Identifier

MaskingPolicyRestrictOn ::= 'RESTRICT' 'ON' ( '(' Operation ( ',' Operation )* ')' | 'NONE' )

Operation ::= 'INSERT_INTO_SELECT' | 'UPDATE_SELECT' | 'DELETE_SELECT' | 'CTAS'
```

## 选项和行为

- 策略名称在表内必须唯一，并且不能包含 `*` 或 `/`，即使加了引号也不可以。每列最多只能有一个策略，包括已禁用的策略。
- 使用 `ON table_name (column_name)` 指定持久化基表中的受支持列。详情参见[前提条件](/masking-policy.md#prerequisites-and-privileges)和[支持的类型](/masking-policy.md#query-behavior-and-limitations)。
- 使用 `AS expression` 定义结果。该表达式可以使用目标列、常量和函数，包括[脱敏函数](/functions-and-operators/masking-functions.md)。引用其他列会导致报错。
- 使用 `RESTRICT ON` 指定要限制的[操作](/masking-policy.md#restrict-operations-that-read-protected-columns)。默认值为 `NONE`。
- 使用 `ENABLE` 或 `DISABLE` 设置策略状态。如果省略此选项，TiDB 会启用该策略。
- `OR REPLACE` 会创建策略，或替换同一列上同名的现有策略。新定义会采用语句中指定的选项，包括其默认值。若要只修改某一项设置并保留其他设置，请使用 [ALTER TABLE ... MASKING POLICY](/sql-statements/sql-statement-alter-table-masking-policy.md)。
- 使用 `IF NOT EXISTS` 时，如果同一列上已存在同名策略，TiDB 会保留现有策略并返回警告。如果初始检查发现该表中其他列上存在相同名称，或目标列上存在不同名称的策略，TiDB 会返回错误。如果另一个会话并发地在其他列上创建了同名策略，TiDB 可能会在不创建所请求策略的情况下返回警告。并发创建策略后，请使用 [SHOW MASKING POLICIES](/sql-statements/sql-statement-show-masking-policies.md) 验证绑定关系。

`OR REPLACE` 和 `IF NOT EXISTS` 互斥。

## 所需权限

你需要目标表上的 `ALTER` 权限，以及全局 `CREATE MASKING POLICY` 动态权限。`OR REPLACE` 还需要全局 `ALTER MASKING POLICY` 动态权限。`SUPER` 可满足这两个动态权限要求。

## 示例

在当前数据库中，创建一个表和一个策略，用于对电话号码中间的数字进行脱敏。该策略还会对受脱敏约束的会话，限制其通过 `INSERT ... SELECT` 读取 `phone`。

```sql
CREATE TABLE masking_create_demo (phone VARCHAR(20));

CREATE MASKING POLICY mask_phone
    ON masking_create_demo (phone)
    AS MASK_PARTIAL(phone, 3, 4, '*')
    RESTRICT ON (INSERT_INTO_SELECT);

SHOW MASKING POLICIES FOR masking_create_demo;
```

## MySQL 兼容性

`CREATE MASKING POLICY` 是对 MySQL 语法的 TiDB 扩展。

## 另请参阅

- [脱敏策略](/masking-policy.md)
- [ALTER TABLE ... MASKING POLICY](/sql-statements/sql-statement-alter-table-masking-policy.md)
- [SHOW MASKING POLICIES](/sql-statements/sql-statement-show-masking-policies.md)