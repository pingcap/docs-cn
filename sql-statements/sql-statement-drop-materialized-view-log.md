---
title: DROP MATERIALIZED VIEW LOG
summary: 了解如何使用 DROP MATERIALIZED VIEW LOG 删除 TiDB 中的物化视图日志。
---

# DROP MATERIALIZED VIEW LOG

`DROP MATERIALIZED VIEW LOG` 语句用于删除基表上的物化视图日志。

## 语法图

```ebnf+diagram
DropMaterializedViewLogStmt ::=
    'DROP' 'MATERIALIZED' 'VIEW' 'LOG' IfExists 'ON' TableName

IfExists ::=
    ( 'IF' 'EXISTS' )?
```

## 示例

删除物化视图日志：

```sql
DROP MATERIALIZED VIEW LOG ON t;
```

仅在物化视图日志存在时删除：

```sql
DROP MATERIALIZED VIEW LOG IF EXISTS ON t;
```

## 另请参阅

- [物化视图](/materialized-views.md)
- [`CREATE MATERIALIZED VIEW LOG`](/sql-statements/sql-statement-create-materialized-view-log.md)
