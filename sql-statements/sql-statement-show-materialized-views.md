---
title: SHOW MATERIALIZED VIEWS
summary: 了解 TiDB 数据库中 SHOW MATERIALIZED VIEWS 的使用方法。
---

# SHOW MATERIALIZED VIEWS

`SHOW MATERIALIZED VIEWS` 语句用于列出数据库中的物化视图。

<!-- TODO: Confirm the introduction version, output columns, and required privileges. Source: pingcap/tidb#72409. -->

## 语法图

```ebnf+diagram
ShowMaterializedViewsStmt ::=
    'SHOW' 'MATERIALIZED' 'VIEWS' ShowDatabaseNameOpt ShowLikeOrWhereOpt

ShowDatabaseNameOpt ::=
    ( ( 'FROM' | 'IN' ) DBName )?

ShowLikeOrWhereOpt ::=
    ( 'LIKE' SimpleExpr | 'WHERE' Expression )?
```

数据库子句和过滤子句均为可选项。数据库名称必须使用标识符，不能使用字符串字面值。`LIKE` 和 `WHERE` 不能同时使用。

## 示例

列出物化视图，可选择指定数据库和过滤条件：

```sql
SHOW MATERIALIZED VIEWS;
SHOW MATERIALIZED VIEWS FROM test;
SHOW MATERIALIZED VIEWS IN test LIKE 'mv%';
```

## 另请参阅

- [物化视图](/materialized-views.md)
- [`CREATE MATERIALIZED VIEW`](/sql-statements/sql-statement-create-materialized-view.md)
- [`SHOW CREATE MATERIALIZED VIEW`](/sql-statements/sql-statement-show-create-materialized-view.md)
- [`SHOW MATERIALIZED VIEW REMAIN_LOGS`](/sql-statements/sql-statement-show-materialized-view-remain-logs.md)
