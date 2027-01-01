---
title: COMPARE MATERIALIZED VIEW
summary: 了解 TiDB 数据库中 COMPARE MATERIALIZED VIEW 的使用方法。
---

# COMPARE MATERIALIZED VIEW

`COMPARE MATERIALIZED VIEW` 语句用于将物化视图与其定义查询结果的快照进行比较。

> **警告：**
>
> 比较在 TiDB 上执行，不支持大规模并行处理 (MPP)。比较大型物化视图可能耗尽 TiDB 服务器的可用内存，并因内存不足 (OOM) 而失败。在比较大型物化视图之前，请评估其数据量和 TiDB 服务器的可用内存。

<!-- TODO: Confirm the introduction version, comparison details, output table requirements, and required privileges. Source: pingcap/tidb#72409. -->

## 语法图

```ebnf+diagram
CompareMaterializedViewStmt ::=
    'COMPARE' 'MATERIALIZED' 'VIEW' MViewName AsOfClause CompareMaterializedViewOutputOpt

MViewName ::= TableName

AsOfClause ::=
    'AS' 'OF' 'TIMESTAMP' Expression

CompareMaterializedViewOutputOpt ::=
    ( 'OUTPUT' 'INTO' 'TABLE' TableName )?
```

- `MViewName` 指定物化视图名称。
- `AS OF TIMESTAMP` 为必填子句，接受表示快照时间戳的 SQL 表达式。
- `OUTPUT INTO TABLE` 为可选子句，用于指定存储比较结果的表。该子句必须位于 `AS OF TIMESTAMP` 之后。
- `MViewName` 和输出表的 `TableName` 均可包含数据库限定名。

## 示例

将物化视图与其定义查询结果的快照进行比较：

```sql
COMPARE MATERIALIZED VIEW mv AS OF TIMESTAMP '2026-01-01 00:00:00';
```

指定用于存储比较结果的表：

```sql
COMPARE MATERIALIZED VIEW test.mv AS OF TIMESTAMP '2026-01-01 00:00:00'
    OUTPUT INTO TABLE test.diff;
```

## 另请参阅

- [物化视图](/materialized-views.md)
- [`CREATE MATERIALIZED VIEW`](/sql-statements/sql-statement-create-materialized-view.md)
- [`REFRESH MATERIALIZED VIEW`](/sql-statements/sql-statement-refresh-materialized-view.md)
