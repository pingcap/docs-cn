---
title: CANCEL MATERIALIZED VIEW REFRESH JOB
summary: 了解如何取消 TiDB 中正在运行的物化视图刷新任务。
---

# CANCEL MATERIALIZED VIEW REFRESH JOB

`CANCEL MATERIALIZED VIEW REFRESH JOB` 语句用于请求取消正在运行的物化视图刷新任务。

## 所需权限

要取消刷新任务，你需要具有任务关联物化视图的 `OPERATE VIEW` 权限。

## 语法图

```ebnf+diagram
CancelMaterializedViewJobStmt ::=
    'CANCEL' 'MATERIALIZED' 'VIEW' 'REFRESH' 'JOB' Int64Num
```

任务必须正在运行。要查找刷新任务 ID，请查询 [`mysql.tidb_mview_refresh_hist`](/mysql-schema/mysql-schema-tidb-mview-refresh-hist.md)。

## 示例

取消 ID 为 `1` 的物化视图刷新任务：

```sql
CANCEL MATERIALIZED VIEW REFRESH JOB 1;
```

## 另请参阅

- [物化视图](/materialized-views.md)
- [`REFRESH MATERIALIZED VIEW`](/sql-statements/sql-statement-refresh-materialized-view.md)
- [`mysql.tidb_mview_refresh_hist`](/mysql-schema/mysql-schema-tidb-mview-refresh-hist.md)
