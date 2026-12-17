---
title: ALTER MATERIALIZED VIEW LOG
summary: 了解如何使用 ALTER MATERIALIZED VIEW LOG 修改 TiDB 中的物化视图日志。
---

# ALTER MATERIALIZED VIEW LOG

`ALTER MATERIALIZED VIEW LOG` 语句用于修改物化视图日志的清理配置或向日志添加列。你可以在同一条语句中指定多个操作，并用逗号分隔。

## 语法图

```ebnf+diagram
AlterMaterializedViewLogStmt ::=
    'ALTER' 'MATERIALIZED' 'VIEW' 'LOG' 'ON' TableName AlterMaterializedViewLogActionList

AlterMaterializedViewLogActionList ::=
    AlterMaterializedViewLogAction ( ',' AlterMaterializedViewLogAction )*

AlterMaterializedViewLogAction ::=
    AlterMLogPurgeClause
|   'ADD' ColumnKeywordOpt '(' ColumnList ')'

AlterMLogPurgeClause ::=
    MLogPurgeClause
|   'PURGE'

MLogPurgeClause ::=
    'PURGE' 'IMMEDIATE'
|   'PURGE' MLogStartWithOpt 'NEXT' Expression

MLogStartWithOpt ::=
    ( 'START' 'WITH' Expression )?
```

`START WITH` 和 `NEXT` 表达式必须返回 `DATETIME` 或 `TIMESTAMP` 值。

## 示例

修改清理计划：

```sql
ALTER MATERIALIZED VIEW LOG ON t PURGE NEXT DATE_ADD(NOW(), INTERVAL 1 HOUR);
```

向物化视图日志添加列：

```sql
ALTER MATERIALIZED VIEW LOG ON t ADD COLUMN (b, c);
```

在一条语句中指定多个操作：

```sql
ALTER MATERIALIZED VIEW LOG ON t
    PURGE,
    ADD COLUMN (b, c);
```

## 另请参阅

- [物化视图](/materialized-views.md)
- [`CREATE MATERIALIZED VIEW LOG`](/sql-statements/sql-statement-create-materialized-view-log.md)
- [`PURGE MATERIALIZED VIEW LOG`](/sql-statements/sql-statement-purge-materialized-view-log.md)
- [`DROP MATERIALIZED VIEW LOG`](/sql-statements/sql-statement-drop-materialized-view-log.md)
