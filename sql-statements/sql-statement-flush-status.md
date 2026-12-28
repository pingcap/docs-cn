---
title: FLUSH STATUS
summary: TiDB 数据库中 FLUSH STATUS 的使用概况。
aliases: ['/docs-cn/dev/sql-statements/sql-statement-flush-status/','/docs-cn/dev/reference/sql/statements/flush-status/']
---

# FLUSH STATUS

从 v8.5.9 和 v9.0.0 版本开始，`FLUSH STATUS` 语句将当前会话中 [`tidb_keys_examined`](/status-variables.md#tidb_keys_examined-从-v859-和-v900-版本开始引入) 的值重置为 `0`。该操作不会改变 [`tidb_max_keys_read`](/system-variables.md#tidb_max_keys_read-从-v859-和-v900-版本开始引入) 的设置。执行 `FLUSH STATUS` 需要 `RELOAD` 权限。

## 语法图

```ebnf+diagram
FlushStmt ::=
    'FLUSH' NoWriteToBinLogAliasOpt FlushOption

NoWriteToBinLogAliasOpt ::=
    ( 'NO_WRITE_TO_BINLOG' | 'LOCAL' )?

FlushOption ::=
    'PRIVILEGES'
|   'STATUS'
|    'TIDB' 'PLUGINS' PluginNameList
|    'HOSTS'
|   LogTypeOpt 'LOGS'
|   TableOrTables TableNameListOpt WithReadLockOpt
```

## 示例

在同一会话中创建一个包含 3 行数据的表。先清零计数，再扫描全表并查看计数。

{{< copyable "sql" >}}

```sql
CREATE TABLE flush_status_demo (id INT PRIMARY KEY);
INSERT INTO flush_status_demo VALUES (1), (2), (3);
FLUSH STATUS;
SELECT COUNT(*) FROM flush_status_demo;
```

```
+----------+
| COUNT(*) |
+----------+
|        3 |
+----------+
```

{{< copyable "sql" >}}

```sql
SHOW SESSION STATUS LIKE 'tidb_keys_examined';
```

```
+--------------------+-------+
| Variable_name      | Value |
+--------------------+-------+
| tidb_keys_examined | 3     |
+--------------------+-------+
```

再次执行 `FLUSH STATUS` 后，当前会话的计数从 `3` 变为 `0`。

{{< copyable "sql" >}}

```sql
FLUSH STATUS;
SHOW SESSION STATUS LIKE 'tidb_keys_examined';
```

```
+--------------------+-------+
| Variable_name      | Value |
+--------------------+-------+
| tidb_keys_examined | 0     |
+--------------------+-------+
```

删除示例表。

{{< copyable "sql" >}}

```sql
DROP TABLE flush_status_demo;
```

## MySQL 兼容性

* `FLUSH STATUS` 语句与 MySQL 兼容。

## 另请参阅

* [SHOW \[GLOBAL|SESSION\] STATUS](/sql-statements/sql-statement-show-status.md)
* [服务器状态变量](/status-variables.md)
