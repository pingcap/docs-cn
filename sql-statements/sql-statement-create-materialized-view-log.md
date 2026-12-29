---
title: CREATE MATERIALIZED VIEW LOG
summary: 了解如何使用 CREATE MATERIALIZED VIEW LOG 在 TiDB 中定义物化视图日志。
---

# CREATE MATERIALIZED VIEW LOG

`CREATE MATERIALIZED VIEW LOG` 语句在基表或父物化视图上创建物化视图日志。你可以指定表选项、清理计划和日志积压告警阈值。

## 语法图

```ebnf+diagram
CreateMaterializedViewLogStmt ::=
    'CREATE' 'MATERIALIZED' 'VIEW' 'LOG' IfNotExists 'ON' TableName '(' ColumnList ')' MLogCreateOptionListOpt MLogPurgeClauseOpt MLogAccumulationAlertClauseOpt

IfNotExists ::=
    ( 'IF' 'NOT' 'EXISTS' )?

MLogCreateOptionListOpt ::=
    MLogCreateOptionList?

MLogCreateOptionList ::=
    MLogCreateOption+

MLogCreateOption ::=
    'SHARD_ROW_ID_BITS' EqOpt LengthNum
|   'PRE_SPLIT_REGIONS' EqOpt LengthNum

MLogPurgeClauseOpt ::=
    MLogPurgeClause?

MLogPurgeClause ::=
    'PURGE' 'IMMEDIATE'
|   'PURGE' MLogStartWithOpt 'NEXT' Expression

MLogStartWithOpt ::=
    ( 'START' 'WITH' Expression )?

MLogAccumulationAlertClauseOpt ::=
    ( 'ALERT' 'ROWS' SignedNum )?
```

设置周期性计划时，必须指定 `NEXT`，可以省略 `START WITH`。单独指定 `START WITH` 会返回语法错误 `1064`。TiDB 能解析 `PURGE IMMEDIATE` 语法，但执行时会返回错误 `8200`。

`START WITH` 和 `NEXT` 表达式的返回类型必须为 `DATE`、`DATETIME` 或 `TIMESTAMP`。表达式不能引用用户自定义变量或系统变量，也不能调用 `DATABASE()`、`SCHEMA()` 等依赖会话状态的函数。TiDB 还禁止在这些表达式中使用 `SLEEP()` 和 `BENCHMARK()`。

提交 DDL 任务前，TiDB 会对指定的每个表达式求值。即使 `START WITH` 指定了未来的时间或求值结果为 `NULL`，TiDB 也会对 `NEXT` 求值。如果任一表达式求值时报错，TiDB 会拒绝该语句。

TiDB 允许表达式返回 `NULL`。计算下次清理时间时，如果 `NEXT` 返回 `NULL`，TiDB 会停止调度自动清理任务，并在服务端日志中记录一条 `ERROR` 级别的消息。详情参见[故障排查](/materialized-views.md#自动刷新或日志清理停止)。

`CREATE MATERIALIZED VIEW LOG` 中的各子句必须按以下顺序排列：

1. 基表名称和列列表。
2. 表选项（如有）。
3. `PURGE` 子句（如有）。
4. `ALERT ROWS` 子句（如有）。

### IF NOT EXISTS

将 `IF NOT EXISTS` 放在 `LOG` 之后、`ON` 之前。如果基表上已存在物化视图日志，TiDB 会跳过创建并返回 `Note 1050`，可通过 `SHOW WARNINGS` 查看。现有日志的列列表、数据、清理计划和告警设置保持不变。不使用 `IF NOT EXISTS` 时，重复创建会返回错误 1050。

## 示例

创建物化视图日志并配置积压告警。

```sql
CREATE MATERIALIZED VIEW LOG ON t (a, b)
    ALERT ROWS 10;
```

创建带有定时清理配置的物化视图日志：

```sql
CREATE MATERIALIZED VIEW LOG ON t (a)
    PURGE NEXT DATE_ADD(NOW(), INTERVAL 1 HOUR);
```

仅在基表上不存在物化视图日志时创建日志：

```sql
CREATE MATERIALIZED VIEW LOG IF NOT EXISTS ON t (a);
SHOW WARNINGS;
```

如果日志已存在，`SHOW WARNINGS` 会显示代码为 `1050` 的提示。

## 另请参阅

- [物化视图](/materialized-views.md)
- [`ALTER MATERIALIZED VIEW LOG`](/sql-statements/sql-statement-alter-materialized-view-log.md)
- [`PURGE MATERIALIZED VIEW LOG`](/sql-statements/sql-statement-purge-materialized-view-log.md)
- [`DROP MATERIALIZED VIEW LOG`](/sql-statements/sql-statement-drop-materialized-view-log.md)
