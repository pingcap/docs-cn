---
title: CANCEL MATERIALIZED VIEW LOG PURGE JOB
summary: 了解如何使用 CANCEL MATERIALIZED VIEW LOG PURGE JOB 取消 TiDB 中的物化视图日志清理任务。
---

# CANCEL MATERIALIZED VIEW LOG PURGE JOB

`CANCEL MATERIALIZED VIEW LOG PURGE JOB` 语句根据任务 ID 取消物化视图日志清理任务。

## 语法图

```ebnf+diagram
CancelMaterializedViewJobStmt ::=
    'CANCEL' 'MATERIALIZED' 'VIEW' 'LOG' 'PURGE' 'JOB' Int64Num
```

## 示例

取消 ID 为 `1` 的物化视图日志清理任务：

```sql
CANCEL MATERIALIZED VIEW LOG PURGE JOB 1;
```

## 另请参阅

- [物化视图](/materialized-views.md)
- [`PURGE MATERIALIZED VIEW LOG`](/sql-statements/sql-statement-purge-materialized-view-log.md)
- [`mysql.tidb_mlog_purge_hist`](/mysql-schema/mysql-schema-tidb-mlog-purge-hist.md)
