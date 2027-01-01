---
title: REFRESH MATERIALIZED VIEW
summary: 了解如何使用快速刷新或全量刷新方法手动刷新 TiDB 中的物化视图。
---

# REFRESH MATERIALIZED VIEW

`REFRESH MATERIALIZED VIEW` 语句用于手动刷新物化视图。使用 `FAST` 应用物化视图日志中的变更，或使用 `COMPLETE` 重新计算物化视图查询。

## 所需权限

要刷新物化视图，你需要具有该物化视图的 `OPERATE VIEW` 权限以及其基表的 `SELECT` 权限。使用 `DRY RUN` 和 `WITH PROFILE` 还需要具有物化视图的 `SHOW VIEW` 权限。

## 语法图

```ebnf+diagram
RefreshMaterializedViewStmt ::=
    'REFRESH' 'MATERIALIZED' 'VIEW' MViewName RefreshWithAsyncModeOpt ( FastRefresh | CompleteRefresh ) RefreshObserveOpt

MViewName ::= TableName

RefreshWithAsyncModeOpt ::=
    ( 'WITH' 'ASYNC' 'MODE' )?

FastRefresh ::=
    'FAST' AsOfClauseOpt

AsOfClauseOpt ::=
    ( 'AS' 'OF' 'TIMESTAMP' Expression )?

CompleteRefresh ::=
    'COMPLETE' ( 'IN' 'PLACE' | 'DELTA' 'APPLY' | 'OUT' 'OF' 'PLACE' )

RefreshObserveOpt ::=
    ( 'DRY' 'RUN' | 'WITH' 'PROFILE' )?
```

各子句必须按语法图所示的顺序排列。`AS OF TIMESTAMP` 仅可与 `FAST` 一起使用。`DRY RUN` 和 `WITH PROFILE` 不能同时使用。

> **注意：**
>
> 解析器接受 `WITH ASYNC MODE`，但物化视图刷新目前尚不支持此模式。

## 刷新方法

### FAST

`FAST` 刷新应用上次成功刷新后物化视图日志中记录的变更。你可以使用 `AS OF TIMESTAMP` 将刷新限定到指定时间戳。

如果源日志缺失或输入日志基线发生变化，`FAST` 刷新会返回错误 `8183`。请确认所需源日志存在，并通过支持的 `COMPLETE` 刷新方法重建基线。详情参见[物化视图故障排查](/materialized-views.md#故障排查)。

### COMPLETE IN PLACE

`COMPLETE IN PLACE` 会删除当前所有行，再插入完整结果，以重新计算物化视图查询。TiDB 在同一事务中执行删除和插入操作。

如果物化视图带有自身的物化视图日志，则不支持此方法。请改用 `COMPLETE DELTA APPLY` 或 `COMPLETE OUT OF PLACE`。

### COMPLETE DELTA APPLY

`COMPLETE DELTA APPLY` 会重新执行完整的物化视图查询。TiDB 按分组键比较重新计算的结果与当前物化视图，仅应用需要插入、删除或更新的行。此方法仍需计算完整查询结果，因此不属于快速刷新。

`COMPLETE DELTA APPLY` 要求物化视图显式定义 `PRIMARY KEY` 或 `UNIQUE KEY`，以便 TiDB 唯一定位现有行。物化视图查询必须具有分组键，以便 TiDB 比较当前结果与重新计算的结果。比较和生成的行变更在同一事务中执行。

### COMPLETE OUT OF PLACE

`COMPLETE OUT OF PLACE` 会创建影子表，将重新计算的完整结果加载到该表中，然后将物化视图切换到替代表。切换之前，原有物化视图仍然可用。

此方法不通过单个事务执行：构建影子表和切换到影子表不在同一事务中。如果在切换之前构建影子表失败，TiDB 会保持原有物化视图不变。

构建失败后，TiDB 会尝试删除影子表。如果仍有废弃的影子表遗留，当其创建时间戳距今至少 7 天时，可以使用 `DROP TABLE` 手动删除。

影子表名称的格式为 `__mv_shadow_<mview_id>_<creation_timestamp>`，其中 `<creation_timestamp>` 是以纳秒为单位的 Unix 时间戳。TiDB 根据该时间戳判断表的创建时间。如果时间戳无效或距今不足 7 天，手动删除会被拒绝。该时间限制仅适用于手动删除；内部清理可以提前删除影子表。

要删除满足此要求的废弃影子表，请将 `<shadow_table_name>` 替换为实际表名：

```sql
DROP TABLE `<shadow_table_name>`;
```

## 观察刷新过程

使用 `DRY RUN` 可以构建并返回计划执行的刷新步骤，而不实际执行刷新。使用 `WITH PROFILE` 可以执行刷新，并返回每个刷新步骤的执行时间和执行计划信息。

## 示例

使用物化视图日志刷新物化视图：

```sql
REFRESH MATERIALIZED VIEW mv FAST;
```

将物化视图刷新到指定时间戳：

```sql
REFRESH MATERIALIZED VIEW mv FAST AS OF TIMESTAMP '2026-09-24 12:00:00';
```

通过替换所有现有行来刷新物化视图：

```sql
REFRESH MATERIALIZED VIEW mv COMPLETE IN PLACE;
```

仅应用完整重算结果中的差异来刷新物化视图：

```sql
REFRESH MATERIALIZED VIEW mv COMPLETE DELTA APPLY;
```

通过构建替代表来刷新物化视图：

```sql
REFRESH MATERIALIZED VIEW mv COMPLETE OUT OF PLACE;
```

查看刷新计划而不实际执行刷新：

```sql
REFRESH MATERIALIZED VIEW mv COMPLETE DELTA APPLY DRY RUN;
```

执行刷新并返回性能分析信息：

```sql
REFRESH MATERIALIZED VIEW mv COMPLETE OUT OF PLACE WITH PROFILE;
```

## 另请参阅

- [物化视图](/materialized-views.md)
- [`CREATE MATERIALIZED VIEW`](/sql-statements/sql-statement-create-materialized-view.md)
- [`ALTER MATERIALIZED VIEW`](/sql-statements/sql-statement-alter-materialized-view.md)
- [`CANCEL MATERIALIZED VIEW REFRESH JOB`](/sql-statements/sql-statement-cancel-materialized-view-refresh-job.md)
- [`mysql.tidb_mview_refresh_hist`](/mysql-schema/mysql-schema-tidb-mview-refresh-hist.md)
