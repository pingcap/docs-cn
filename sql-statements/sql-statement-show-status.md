---
title: SHOW [GLOBAL|SESSION] STATUS
summary: TiDB 数据库中 SHOW [GLOBAL|SESSION] STATUS 的使用概况。
aliases: ['/docs-cn/dev/sql-statements/sql-statement-show-status/','/docs-cn/dev/reference/sql/statements/show-status/']
---

# SHOW [GLOBAL|SESSION] STATUS

`SHOW [GLOBAL|SESSION] STATUS` 语句用于提供 MySQL 兼容性。对于大部分监控指标，TiDB 使用 Prometheus 和 Grafana 来集中收集，而不是使用 `SHOW STATUS`。

该语句输出中各变量的详细介绍，请参考[服务器状态变量](/status-variables.md)。

## 语法图

```ebnf+diagram
ShowStatusStmt ::=
    'SHOW' Scope? 'STATUS' ShowLikeOrWhere?
Scope ::=
    ( 'GLOBAL' | 'SESSION' )
ShowLikeOrWhere ::=
    "LIKE" SimpleExpr
|   "WHERE" Expression
```

## 示例

以下示例显示当前会话的状态变量。要单独查看 [`tidb_keys_examined`](/status-variables.md#tidb_keys_examined-从-v859-和-v900-版本开始引入)，可以执行 `SHOW SESSION STATUS LIKE 'tidb_keys_examined';`。`SHOW GLOBAL STATUS` 不显示该会话状态变量。

```sql
SHOW SESSION STATUS;
```

```
+-------------------------------------------------------+--------------------------------------+
| Variable_name                                         | Value                                |
+-------------------------------------------------------+--------------------------------------+
| Compression                                           | OFF                                  |
| Compression_algorithm                                 |                                      |
| Compression_level                                     | 0                                    |
| Performance_schema_session_connect_attrs_longest_seen | 103                                  |
| Performance_schema_session_connect_attrs_lost         | 0                                    |
| Ssl_cipher                                            |                                      |
| Ssl_cipher_list                                       |                                      |
| Ssl_server_not_after                                  |                                      |
| Ssl_server_not_before                                 |                                      |
| Ssl_verify_mode                                       | 0                                    |
| Ssl_version                                           |                                      |
| Uptime                                                | 1                                    |
| ddl_schema_version                                    | 64                                   |
| last_plan_binding_update_time                         | 0000-00-00 00:00:00                  |
| server_id                                             | a3c9b7a3-6a62-4a2c-9b86-07843cd1752f |
| tidb_keys_examined                                    | 3                                    |
+-------------------------------------------------------+--------------------------------------+
16 rows in set (0.00 sec)
```

```sql
SHOW GLOBAL STATUS;
```

```
+-------------------------------------------------------+--------------------------------------+
| Variable_name                                         | Value                                |
+-------------------------------------------------------+--------------------------------------+
| Performance_schema_session_connect_attrs_longest_seen | 103                                  |
| Performance_schema_session_connect_attrs_lost         | 0                                    |
| Ssl_cipher                                            |                                      |
| Ssl_cipher_list                                       |                                      |
| Ssl_server_not_after                                  |                                      |
| Ssl_server_not_before                                 |                                      |
| Ssl_verify_mode                                       | 0                                    |
| Ssl_version                                           |                                      |
| Uptime                                                | 1                                    |
| ddl_schema_version                                    | 64                                   |
| server_id                                             | a3c9b7a3-6a62-4a2c-9b86-07843cd1752f |
+-------------------------------------------------------+--------------------------------------+
11 rows in set (0.00 sec)
```

## MySQL 兼容性

`SHOW [GLOBAL|SESSION] STATUS` 语句与 MySQL 兼容。

## 另请参阅

* [FLUSH STATUS](/sql-statements/sql-statement-flush-status.md)
* [服务器状态变量](/status-variables.md)