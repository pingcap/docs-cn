---
title: SHOW CREATE TABLE
summary: TiDB 数据库中 SHOW CREATE TABLE 的使用概况。
aliases: ['/docs-cn/dev/sql-statements/sql-statement-show-create-table/','/docs-cn/dev/reference/sql/statements/show-create-table/']
---

# SHOW CREATE TABLE

`SHOW CREATE TABLE` 语句用于显示已有表的 `CREATE TABLE` 语句。

## 语法图

```ebnf+diagram
ShowCreateTableStmt ::=
    "SHOW" "CREATE" "TABLE" (SchemaName ".")? TableName
```

## 示例

{{< copyable "sql" >}}

```sql
CREATE TABLE t1 (a INT);
```

```
Query OK, 0 rows affected (0.12 sec)
```

{{< copyable "sql" >}}

```sql
SHOW CREATE TABLE t1\G
```

```
*************************** 1. row ***************************
       Table: t1
Create Table: CREATE TABLE `t1` (
  `a` int DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin
1 row in set (0.00 sec)
```

## 脱敏策略注释

从 TiDB v8.5.9 和 v9.0.0 开始，`SHOW CREATE TABLE` 会为每个带有[脱敏策略](/column-masking-policy.md)的列添加一条 SQL 注释。该注释会显示策略名称和状态，例如 ``/* MASKING POLICY `mask_phone` ENABLED */``。执行返回的 `CREATE TABLE` 语句可以重建该表，但不会重建表上的脱敏策略。

使用 [SHOW MASKING POLICIES](/sql-statements/sql-statement-show-masking-policies.md) 查看完整的策略定义，并使用 [CREATE MASKING POLICY](/sql-statements/sql-statement-create-masking-policy.md) 重新创建这些策略。

## MySQL 兼容性

`SHOW CREATE TABLE` 使用与 MySQL 兼容的语法。对于绑定了脱敏策略的列，TiDB 会在输出中添加相应的脱敏策略注释。

## 另请参阅

* [CREATE TABLE](/sql-statements/sql-statement-create-table.md)
* [DROP TABLE](/sql-statements/sql-statement-drop-table.md)
* [SHOW TABLES](/sql-statements/sql-statement-show-tables.md)
* [SHOW COLUMNS FROM](/sql-statements/sql-statement-show-columns-from.md)
