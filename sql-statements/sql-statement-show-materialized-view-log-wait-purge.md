---
title: SHOW MATERIALIZED VIEW LOG WAIT_PURGE
summary: 了解 TiDB 数据库中 SHOW MATERIALIZED VIEW LOG WAIT_PURGE 的使用方法。
---

# SHOW MATERIALIZED VIEW LOG WAIT_PURGE

`SHOW MATERIALIZED VIEW LOG ... WAIT_PURGE` 语句用于查看基表上物化视图日志中等待清理的日志记录信息。

<!-- TODO: Confirm the introduction version, output columns, and required privileges. Source: pingcap/tidb#72409. -->

## 语法图

```ebnf+diagram
ShowMaterializedViewLogWaitPurgeStmt ::=
    'SHOW' 'MATERIALIZED' 'VIEW' 'LOG' 'ON' TableName 'WAIT_PURGE'
```

`TableName` 指定基表名称，可以包含数据库限定名。`ON` 和 `WAIT_PURGE` 均为必填项。此语法不接受 `LIKE` 或 `WHERE` 子句。

## 示例

查看等待清理的物化视图日志记录：

```sql
SHOW MATERIALIZED VIEW LOG ON t WAIT_PURGE;
SHOW MATERIALIZED VIEW LOG ON test.t WAIT_PURGE;
```

## 另请参阅

- [物化视图](/materialized-views.md)
- [`SHOW MATERIALIZED VIEW LOGS`](/sql-statements/sql-statement-show-materialized-view-logs.md)
- [`PURGE MATERIALIZED VIEW LOG`](/sql-statements/sql-statement-purge-materialized-view-log.md)
