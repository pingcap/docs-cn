---
title: DROP MATERIALIZED VIEW
summary: 了解如何使用 DROP MATERIALIZED VIEW 删除 TiDB 中的物化视图。
---

# DROP MATERIALIZED VIEW

`DROP MATERIALIZED VIEW` 语句用于删除物化视图。

## 语法图

```ebnf+diagram
DropMaterializedViewStmt ::=
    'DROP' 'MATERIALIZED' 'VIEW' MViewName
|   'DROP' 'MATERIALIZED' 'VIEW' 'IF' 'EXISTS' MViewName

MViewName ::= TableName
```

## 示例

删除物化视图：

```sql
DROP MATERIALIZED VIEW mv;
```

仅在物化视图存在时删除：

```sql
DROP MATERIALIZED VIEW IF EXISTS mv;
```

## 另请参阅

- [物化视图](/materialized-views.md)
- [`CREATE MATERIALIZED VIEW`](/sql-statements/sql-statement-create-materialized-view.md)
