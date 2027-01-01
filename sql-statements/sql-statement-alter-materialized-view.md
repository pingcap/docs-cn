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

`COMMENT` 的长度上限为 2048 字节。如果注释超出此限制，TiDB 在严格 SQL 模式下返回错误 `1628`，在非严格 SQL 模式下将注释截断至 2048 字节并返回警告 `1628`。

`REFRESH` 子句会替换整个刷新计划。如果只想修改开始时间，请在 `START WITH` 之后重复指定原有的 `NEXT` 表达式。单独指定 `START WITH` 会返回语法错误 `1064`，原有计划保持不变。单独指定 `REFRESH` 可关闭自动刷新。

`START WITH` 和 `NEXT` 表达式的返回类型必须为 `DATE`、`DATETIME` 或 `TIMESTAMP`。表达式不能引用用户自定义变量或系统变量，也不能调用 `DATABASE()`、`SCHEMA()` 等依赖会话状态的函数。TiDB 还禁止在这些表达式中使用 `SLEEP()` 和 `BENCHMARK()`。

提交 DDL 任务前，TiDB 会对指定的每个表达式求值。即使 `START WITH` 指定了未来的时间或求值结果为 `NULL`，TiDB 也会对 `NEXT` 求值。如果任一表达式求值时报错，TiDB 会拒绝该语句。

TiDB 允许表达式返回 `NULL`。计算下次刷新时间时，如果 `NEXT` 返回 `NULL`，TiDB 会停止调度自动刷新任务，并在服务端日志中记录一条 `ERROR` 级别的消息。详情参见[故障排查](/materialized-views.md#自动刷新或日志清理停止)。

> **重要：**
>
> TiDB 在 UTC 时区下计算 `START WITH` 和 `NEXT` 表达式，并在计算调度时间时将其返回值解释为 UTC 时间，不受当前会话 `time_zone` 设置的影响。

如果 TiDB 已保存新的刷新计划，但因锁冲突等原因无法更新下次刷新时间，`ALTER MATERIALIZED VIEW` 语句会执行成功并返回警告。你可以在执行该语句后立即运行 `SHOW WARNINGS` 查看警告。TiDB 会在后台重试更新。如果重试延迟，TiDB 可能会跳过 `START WITH` 指定的首次刷新。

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
    ATTRIBUTES = 'mview_alert_refresh_failed=yes';
```

## 另请参阅

- [物化视图](/materialized-views.md)
- [`CREATE MATERIALIZED VIEW`](/sql-statements/sql-statement-create-materialized-view.md)
- [`DROP MATERIALIZED VIEW`](/sql-statements/sql-statement-drop-materialized-view.md)
