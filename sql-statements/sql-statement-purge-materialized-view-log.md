---
title: PURGE MATERIALIZED VIEW LOG
summary: 了解如何使用 PURGE MATERIALIZED VIEW LOG 手动清理 TiDB 中的物化视图日志。
---

# PURGE MATERIALIZED VIEW LOG

`PURGE MATERIALIZED VIEW LOG` 语句用于手动清理基表上的物化视图日志。

## 语法图

```ebnf+diagram
PurgeMaterializedViewLogStmt ::=
    'PURGE' 'MATERIALIZED' 'VIEW' 'LOG' 'ON' TableName
```

## 示例

清理 `t` 上的物化视图日志：

```sql
PURGE MATERIALIZED VIEW LOG ON t;
```

## 另请参阅

- [物化视图](/materialized-views.md)
- [`CREATE MATERIALIZED VIEW LOG`](/sql-statements/sql-statement-create-materialized-view-log.md)
- [`CANCEL MATERIALIZED VIEW LOG PURGE JOB`](/sql-statements/sql-statement-cancel-materialized-view-log-purge-job.md)
- [`mysql.tidb_mlog_purge_hist`](/mysql-schema/mysql-schema-tidb-mlog-purge-hist.md)
