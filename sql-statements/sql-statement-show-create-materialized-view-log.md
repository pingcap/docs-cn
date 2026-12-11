---
title: SHOW CREATE MATERIALIZED VIEW LOG
summary: 了解 TiDB 数据库中 SHOW CREATE MATERIALIZED VIEW LOG 的使用方法。
---

# SHOW CREATE MATERIALIZED VIEW LOG

`SHOW CREATE MATERIALIZED VIEW LOG` 语句用于查看基表上物化视图日志的创建语句。

<!-- TODO: Confirm the introduction version, output columns, and required privileges. Source: pingcap/tidb#72409. -->

## 语法图

```ebnf+diagram
ShowCreateMaterializedViewLogStmt ::=
    'SHOW' 'CREATE' 'MATERIALIZED' 'VIEW' 'LOG' 'ON' TableName
```

`ON` 子句为必填项。`TableName` 指定基表名称，可以包含数据库限定名。

## 示例

查看物化视图日志的创建语句，可指定或省略数据库限定名：

```sql
SHOW CREATE MATERIALIZED VIEW LOG ON t;
SHOW CREATE MATERIALIZED VIEW LOG ON test.t;
```

## 另请参阅

- [物化视图](/materialized-views.md)
- [`CREATE MATERIALIZED VIEW LOG`](/sql-statements/sql-statement-create-materialized-view-log.md)
- [`SHOW MATERIALIZED VIEW LOGS`](/sql-statements/sql-statement-show-materialized-view-logs.md)
