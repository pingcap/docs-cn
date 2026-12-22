---
title: ALTER MATERIALIZED VIEW
summary: 了解如何使用 ALTER MATERIALIZED VIEW 修改 TiDB 中的物化视图。
---

# ALTER MATERIALIZED VIEW

`ALTER MATERIALIZED VIEW` 语句用于修改物化视图的注释、刷新计划或属性。你可以在同一条语句中指定多个操作，并用逗号分隔。

## 语法图

```ebnf+diagram
AlterMaterializedViewStmt ::=
    'ALTER' 'MATERIALIZED' 'VIEW' MViewName AlterMaterializedViewActionList

MViewName ::= TableName

AlterMaterializedViewActionList ::=
    AlterMaterializedViewAction ( ',' AlterMaterializedViewAction )*

AlterMaterializedViewAction ::=
    'COMMENT' EqOpt stringLit
|   'REFRESH' MViewStartWithOrNextOpt
|   'ATTRIBUTES' EqOpt stringLit

MViewStartWithOrNextOpt ::=
    MViewStartWithOrNext?

MViewStartWithOrNext ::=
    'START' 'WITH' Expression 'NEXT' Expression
|   'NEXT' Expression
```

`START WITH` 和 `NEXT` 表达式必须返回 `DATETIME` 或 `TIMESTAMP` 值。

> **重要：**
>
> TiDB 在 UTC 时区下计算 `START WITH` 和 `NEXT` 表达式，并在计算调度时间时将其返回值解释为 UTC 时间，不受当前会话 `time_zone` 设置的影响。

## 示例

修改物化视图的注释：

```sql
ALTER MATERIALIZED VIEW mv COMMENT = 'updated comment';
```

修改刷新计划：

```sql
ALTER MATERIALIZED VIEW mv
    REFRESH START WITH NOW() NEXT DATE_ADD(NOW(), INTERVAL 1 HOUR);
```

在一条语句中修改多个属性：

```sql
ALTER MATERIALIZED VIEW mv
    COMMENT = 'updated comment',
    REFRESH NEXT DATE_ADD(NOW(), INTERVAL 1 HOUR),
    ATTRIBUTES = 'updated attributes';
```

## 另请参阅

- [物化视图](/materialized-views.md)
- [`CREATE MATERIALIZED VIEW`](/sql-statements/sql-statement-create-materialized-view.md)
- [`DROP MATERIALIZED VIEW`](/sql-statements/sql-statement-drop-materialized-view.md)
