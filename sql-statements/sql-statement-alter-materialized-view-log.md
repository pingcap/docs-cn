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

`PURGE` 子句会替换整个清理计划。如果只想修改开始时间，请在 `START WITH` 之后重复指定原有的 `NEXT` 表达式。单独指定 `START WITH` 会返回语法错误 `1064`，原有计划保持不变。单独指定 `PURGE` 可关闭自动清理。TiDB 能解析 `PURGE IMMEDIATE` 语法，但执行时会返回错误 `8200`。

`START WITH` 和 `NEXT` 表达式的返回类型必须为 `DATE`、`DATETIME` 或 `TIMESTAMP`。表达式不能引用用户自定义变量或系统变量，也不能调用 `DATABASE()`、`SCHEMA()` 等依赖会话状态的函数。TiDB 还禁止在这些表达式中使用 `SLEEP()` 和 `BENCHMARK()`。

提交 DDL 任务前，TiDB 会对指定的每个表达式求值。即使 `START WITH` 指定了未来的时间或求值结果为 `NULL`，TiDB 也会对 `NEXT` 求值。如果任一表达式求值时报错，TiDB 会拒绝该语句。

TiDB 允许表达式返回 `NULL`。计算下次清理时间时，如果 `NEXT` 返回 `NULL`，TiDB 会停止调度自动清理任务，并在服务端日志中记录一条 `ERROR` 级别的消息。详情参见[故障排查](/materialized-views.md#自动刷新或日志清理停止)。

如果 TiDB 已保存新的清理计划，但因锁冲突等原因无法更新下次清理时间，`ALTER MATERIALIZED VIEW LOG` 语句会执行成功并返回警告。你可以在执行该语句后立即运行 `SHOW WARNINGS` 查看警告。TiDB 会在后台重试更新。如果重试延迟，TiDB 可能会跳过 `START WITH` 指定的首次清理。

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
