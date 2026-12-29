---
title: CREATE MATERIALIZED VIEW
summary: 了解如何使用 CREATE MATERIALIZED VIEW 在 TiDB 中定义物化视图。
---

# CREATE MATERIALIZED VIEW

`CREATE MATERIALIZED VIEW` 语句根据 `SELECT` 语句定义物化视图。你可以为物化视图指定表选项、刷新计划和属性。

## 语法图

```ebnf+diagram
CreateMaterializedViewStmt ::=
    'CREATE' 'MATERIALIZED' 'VIEW' IfNotExists MViewName '(' ColumnList ')' MViewTableOptionListOpt MViewRefreshClauseOpt MViewAttributesOpt 'AS' CreateViewSelectOpt

IfNotExists ::=
    ( 'IF' 'NOT' 'EXISTS' )?

MViewName ::= TableName

MViewTableOptionListOpt ::=
    MViewTableOptionList?

MViewTableOptionList ::=
    MViewTableOption+

MViewTableOption ::=
    'COMMENT' EqOpt stringLit
|   'SHARD_ROW_ID_BITS' EqOpt LengthNum
|   'PRE_SPLIT_REGIONS' EqOpt LengthNum

MViewRefreshClauseOpt ::=
    MViewRefreshClause?

MViewRefreshClause ::=
    'REFRESH' 'FAST' MViewStartWithOrNextOpt

MViewStartWithOrNextOpt ::=
    MViewStartWithOrNext?

MViewStartWithOrNext ::=
    'START' 'WITH' Expression 'NEXT' Expression
|   'NEXT' Expression

MViewAttributesOpt ::=
    ( 'ATTRIBUTES' EqOpt stringLit )?
```

`COMMENT` 的长度上限为 2048 字节。如果注释超出此限制，TiDB 在严格 SQL 模式下返回错误 `1628`，在非严格 SQL 模式下将注释截断至 2048 字节并返回警告 `1628`。

设置周期性计划时，必须指定 `NEXT`，可以省略 `START WITH`。单独指定 `START WITH` 会返回语法错误 `1064`。

`START WITH` 和 `NEXT` 表达式的返回类型必须为 `DATE`、`DATETIME` 或 `TIMESTAMP`。表达式不能引用用户自定义变量或系统变量，也不能调用 `DATABASE()`、`SCHEMA()` 等依赖会话状态的函数。TiDB 还禁止在这些表达式中使用 `SLEEP()` 和 `BENCHMARK()`。

提交 DDL 任务前，TiDB 会对指定的每个表达式求值。即使 `START WITH` 指定了未来的时间或求值结果为 `NULL`，TiDB 也会对 `NEXT` 求值。如果任一表达式求值时报错，TiDB 会拒绝该语句。

TiDB 允许表达式返回 `NULL`。计算下次刷新时间时，如果 `NEXT` 返回 `NULL`，TiDB 会停止调度自动刷新任务，并在服务端日志中记录一条 `ERROR` 级别的消息。详情参见[故障排查](/materialized-views.md#自动刷新或日志清理停止)。

> **重要：**
>
> TiDB 在 UTC 时区下计算 `START WITH` 和 `NEXT` 表达式，并在计算调度时间时将其返回值解释为 UTC 时间，不受当前会话 `time_zone` 设置的影响。

`CREATE MATERIALIZED VIEW` 中的各子句必须按以下顺序排列：

1. 物化视图名称和列列表。
2. 表选项（如有）。
3. `REFRESH` 子句（如有）。
4. `ATTRIBUTES` 子句（如有）。
5. `AS` 子句和 `SELECT` 语句。

### IF NOT EXISTS

将 `IF NOT EXISTS` 放在物化视图名称之前。如果已存在同名对象，TiDB 会跳过创建并返回 `Note 1050`，可通过 `SHOW WARNINGS` 查看。现有对象的定义、数据和维护设置保持不变，TiDB 不会重新构建或刷新该对象。不使用 `IF NOT EXISTS` 时，重复创建会返回错误 1050。

## 索引限制

TiDB 会自动在物化视图的分组列上创建索引，以支持刷新操作。你不能删除或重命名该索引，也不能将其设置为不可见。此限制同样适用于主键索引。

你可以为物化视图添加非唯一索引，并重命名、删除或修改这些用户创建索引的可见性。

## 示例

先创建基表及其日志，再创建一个统计各组行数的物化视图。

```sql
CREATE TABLE t (a INT, b INT);
CREATE MATERIALIZED VIEW LOG ON t (a, b);
CREATE MATERIALIZED VIEW mv (a, cnt)
    AS SELECT a, COUNT(*) FROM t GROUP BY a;
```

仅在名称尚未被使用时创建物化视图。在本例中，`t` 上已存在包含列 `a` 的物化视图日志：

```sql
CREATE MATERIALIZED VIEW IF NOT EXISTS mv (a, cnt)
    AS SELECT a, COUNT(*) FROM t GROUP BY a;
SHOW WARNINGS;
```

如果 `mv` 已存在，`SHOW WARNINGS` 会显示代码为 `1050` 的提示。

创建物化视图，并指定表选项、刷新计划和属性：

```sql
CREATE MATERIALIZED VIEW mv_hourly (a, cnt)
    COMMENT = 'example'
    SHARD_ROW_ID_BITS = 2
    PRE_SPLIT_REGIONS = 3
    REFRESH FAST NEXT DATE_ADD(NOW(), INTERVAL 1 HOUR)
    ATTRIBUTES = 'mview_alert_refresh_failed=yes'
    AS SELECT a, COUNT(*) FROM t GROUP BY a;
```

## 另请参阅

- [物化视图](/materialized-views.md)
- [`ALTER MATERIALIZED VIEW`](/sql-statements/sql-statement-alter-materialized-view.md)
- [`DROP MATERIALIZED VIEW`](/sql-statements/sql-statement-drop-materialized-view.md)
