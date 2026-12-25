---
title: CREATE MASKING POLICY
summary: TiDB 数据库中 CREATE MASKING POLICY 用法概述。
---

# CREATE MASKING POLICY <span class="version-mark">从 v8.5.9 和 v9.0.0 开始引入</span>

`CREATE MASKING POLICY` 语句用于定义列在查询结果中的显示方式。该策略还可以限制某些读取该列的写入操作。

## 语法图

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
- 使用 `ON table_name (column_name)` 指定目标表和目标列。目标表必须是普通表，目标列不能是生成列，且其数据类型必须支持脱敏。详情参见[前提条件](/column-masking-policy.md#前提条件和权限)和[支持的类型](/column-masking-policy.md#查询行为和限制)。
- 使用 `AS expression` 定义结果。该表达式可以使用目标列、常量和函数，包括[脱敏函数](/functions-and-operators/masking-functions.md)。引用其他列会导致报错。
- 使用 `RESTRICT ON` 指定要限制的[操作](/column-masking-policy.md#限制读取受保护列的操作)。默认值为 `NONE`。
- 使用 `ENABLE` 或 `DISABLE` 设置策略状态。如果省略此选项，TiDB 会启用该策略。
- `OR REPLACE` 会创建策略，或替换同一列上同名的现有策略。新定义会采用该语句中的选项设置，未指定的选项使用默认值。若要只修改某一项设置并保留其他设置，请使用 [ALTER TABLE ... MASKING POLICY](/sql-statements/sql-statement-alter-table-masking-policy.md)。
- 使用 `IF NOT EXISTS` 时，如果同一列上已存在同名策略，TiDB 会保留现有策略并返回警告。如果初始检查发现该表的其他列上已存在同名策略，或目标列上已存在不同名称的策略，TiDB 会返回错误。如果另一个会话同时在其他列上创建了同名策略，TiDB 可能只返回警告，而不创建当前语句指定的策略。并发创建策略后，请使用 [SHOW MASKING POLICIES](/sql-statements/sql-statement-show-masking-policies.md) 验证绑定关系。

`OR REPLACE` 和 `IF NOT EXISTS` 互斥。

## 所需权限

你需要目标表上的 `ALTER` 权限，以及全局 `CREATE MASKING POLICY` 动态权限。`OR REPLACE` 还需要全局 `ALTER MASKING POLICY` 动态权限。`SUPER` 可满足这两个动态权限要求。

## 示例

在当前数据库中创建一个表，并为其创建策略，对电话号码的中间数字进行脱敏。该策略还会限制受脱敏影响的会话通过 `INSERT ... SELECT` 读取 `phone` 列。

```sql
CREATE TABLE masking_create_demo (phone VARCHAR(20));

CREATE MASKING POLICY mask_phone
    ON masking_create_demo (phone)
    AS MASK_PARTIAL(phone, 3, 4, '*')
    RESTRICT ON (INSERT_INTO_SELECT);

SHOW MASKING POLICIES FOR masking_create_demo;
```

## MySQL 兼容性

`CREATE MASKING POLICY` 是 TiDB 对 MySQL 语法的扩展。

## 另请参阅

- [脱敏策略](/column-masking-policy.md)
- [ALTER TABLE ... MASKING POLICY](/sql-statements/sql-statement-alter-table-masking-policy.md)
- [SHOW MASKING POLICIES](/sql-statements/sql-statement-show-masking-policies.md)