---
title: SHOW MATERIALIZED VIEW REMAIN_LOGS
summary: 了解 TiDB 数据库中 SHOW MATERIALIZED VIEW REMAIN_LOGS 的使用方法。
---

# SHOW MATERIALIZED VIEW REMAIN_LOGS

`SHOW MATERIALIZED VIEW ... REMAIN_LOGS` 语句用于查看物化视图刷新尚未处理的日志信息。

<!-- TODO: Confirm the introduction version, output columns, and required privileges. Source: pingcap/tidb#72409. -->

## 语法图

```ebnf+diagram
ShowMaterializedViewRemainLogsStmt ::=
    'SHOW' 'MATERIALIZED' 'VIEW' MViewName 'REMAIN_LOGS'

MViewName ::= TableName
```

`MViewName` 指定物化视图名称，可以包含数据库限定名。`REMAIN_LOGS` 为必填项。此语法不接受 `LIKE` 或 `WHERE` 子句。

## 示例

查看物化视图尚未处理的刷新日志：

```sql
SHOW MATERIALIZED VIEW mv REMAIN_LOGS;
SHOW MATERIALIZED VIEW test.mv REMAIN_LOGS;
```

## 另请参阅

- [物化视图](/materialized-views.md)
- [`SHOW MATERIALIZED VIEWS`](/sql-statements/sql-statement-show-materialized-views.md)
- [`REFRESH MATERIALIZED VIEW`](/sql-statements/sql-statement-refresh-materialized-view.md)
