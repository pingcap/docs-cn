---
title: SHOW CREATE MATERIALIZED VIEW
summary: 了解 TiDB 数据库中 SHOW CREATE MATERIALIZED VIEW 的使用方法。
---

# SHOW CREATE MATERIALIZED VIEW

`SHOW CREATE MATERIALIZED VIEW` 语句用于查看物化视图的创建语句。

<!-- TODO: Confirm the introduction version, output columns, and required privileges. Source: pingcap/tidb#72409. -->

## 语法图

```ebnf+diagram
ShowCreateMaterializedViewStmt ::=
    'SHOW' 'CREATE' 'MATERIALIZED' 'VIEW' MViewName

MViewName ::= TableName
```

`MViewName` 指定物化视图名称，可以包含数据库限定名。

## 示例

查看物化视图的创建语句，可指定或省略数据库限定名：

```sql
SHOW CREATE MATERIALIZED VIEW mv;
SHOW CREATE MATERIALIZED VIEW test.mv;
```

## 另请参阅

- [物化视图](/materialized-views.md)
- [`CREATE MATERIALIZED VIEW`](/sql-statements/sql-statement-create-materialized-view.md)
- [`SHOW MATERIALIZED VIEWS`](/sql-statements/sql-statement-show-materialized-views.md)
