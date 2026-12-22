---
title: ALTER TABLE ... MASKING POLICY
summary: TiDB 数据库中 ALTER TABLE ... MASKING POLICY 用法概述。
---

# ALTER TABLE ... MASKING POLICY

使用 `ALTER TABLE` 可以为表添加、修改、启用、禁用或删除[脱敏策略](/masking-policy.md)。这些操作从 TiDB v8.5.9 和 v9.0.0 开始支持。

## 概要

```ebnf+diagram
AlterTableMaskingPolicyStmt ::= 'ALTER' 'TABLE' TableName MaskingPolicyAlterSpec

TableName ::= ( DatabaseName '.' )? Identifier

MaskingPolicyAlterSpec ::=
    'ADD' 'MASKING' 'POLICY' PolicyName 'ON' '(' ColumnName ')' 'AS' Expression
        ( 'RESTRICT' 'ON' Restriction )? ( 'ENABLE' | 'DISABLE' )?
|   'MODIFY' 'MASKING' 'POLICY' PolicyName 'SET' ( 'EXPRESSION' '=' Expression | 'RESTRICT' 'ON' Restriction )
|   ( 'ENABLE' | 'DISABLE' | 'DROP' ) 'MASKING' 'POLICY' PolicyName

Restriction ::= '(' Operation ( ',' Operation )* ')' | 'NONE'

Operation ::= 'INSERT_INTO_SELECT' | 'UPDATE_SELECT' | 'DELETE_SELECT' | 'CTAS'
```

## 操作和权限

每种操作都要求对目标表具有 `ALTER` 权限，以及相应的全局动态权限。`SUPER` 可以满足动态权限要求。每个脱敏策略操作都需要在单独的 `ALTER TABLE` 语句中执行。

| 操作 | 行为 | 动态权限 |
| --- | --- | --- |
| `ADD MASKING POLICY` | 向指定列添加策略。默认情况下该策略处于启用状态，且没有操作限制，除非你显式指定。 | `CREATE MASKING POLICY` |
| `MODIFY MASKING POLICY ... SET EXPRESSION` | 修改表达式，并保留策略状态和限制。 | `ALTER MASKING POLICY` |
| `MODIFY MASKING POLICY ... SET RESTRICT ON` | 替换限制列表，并保留表达式和状态。使用 `SET RESTRICT ON NONE` 可清除限制。 | `ALTER MASKING POLICY` |
| `ENABLE MASKING POLICY` | 启用结果脱敏以及已配置的操作限制。 | `ALTER MASKING POLICY` |
| `DISABLE MASKING POLICY` | 停止结果脱敏和操作限制，同时保留策略定义。 | `ALTER MASKING POLICY` |
| `DROP MASKING POLICY` | 删除策略定义，并停止结果脱敏和操作限制。 | `DROP MASKING POLICY` |

`ADD MASKING POLICY` 与 `CREATE MASKING POLICY` 使用相同的[策略名称、目标列、表达式和默认规则](/sql-statements/sql-statement-create-masking-policy.md#options-and-behavior)。如需使用 `OR REPLACE` 或 `IF NOT EXISTS`，请使用 [CREATE MASKING POLICY](/sql-statements/sql-statement-create-masking-policy.md)。

有关每种限制的作用范围，请参阅[限制读取受保护列的操作](/masking-policy.md#restrict-operations-that-read-protected-columns)。

## 示例

在当前数据库中，创建一个表，添加脱敏策略，修改其表达式，并配置一个限制。

```sql
CREATE TABLE masking_alter_demo (phone VARCHAR(20));

ALTER TABLE masking_alter_demo
    ADD MASKING POLICY mask_phone ON (phone) AS MASK_FULL(phone);

ALTER TABLE masking_alter_demo
    MODIFY MASKING POLICY mask_phone SET EXPRESSION = MASK_PARTIAL(phone, 3, 4, '*');

ALTER TABLE masking_alter_demo
    MODIFY MASKING POLICY mask_phone SET RESTRICT ON (INSERT_INTO_SELECT);
```

禁用该策略，重新启用它，然后查看其定义。

```sql
ALTER TABLE masking_alter_demo DISABLE MASKING POLICY mask_phone;
ALTER TABLE masking_alter_demo ENABLE MASKING POLICY mask_phone;
SHOW MASKING POLICIES FOR masking_alter_demo;
```

要删除该策略，请使用 `ALTER TABLE ... DROP MASKING POLICY`。

```sql
ALTER TABLE masking_alter_demo DROP MASKING POLICY mask_phone;
```

## MySQL 兼容性

`ALTER TABLE` 的 masking policy 子句是 TiDB 对 MySQL 语法的扩展。

## 另请参阅

- [ALTER TABLE](/sql-statements/sql-statement-alter-table.md)
- [CREATE MASKING POLICY](/sql-statements/sql-statement-create-masking-policy.md)
- [SHOW MASKING POLICIES](/sql-statements/sql-statement-show-masking-policies.md)