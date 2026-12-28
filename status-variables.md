---
title: 服务器状态变量
summary: 使用状态变量查看系统和会话状态。
---

# 服务器状态变量

服务器状态变量提供有关服务器全局状态和 TiDB 中当前会话状态的信息。大多数变量与 MySQL 兼容。

你可以使用 [SHOW GLOBAL STATUS](/sql-statements/sql-statement-show-status.md) 命令查看全局状态，使用 [SHOW SESSION STATUS](/sql-statements/sql-statement-show-status.md) 命令查看当前会话状态。  

此外，[FLUSH STATUS](/sql-statements/sql-statement-flush-status.md) 命令与 MySQL 兼容。

## 变量参考

### Compression

- 作用域：SESSION
- 类型：布尔值
- MySQL 是否使用压缩协议。

### Compression_algorithm

- 作用域：SESSION
- 类型：字符串
- MySQL 协议使用的压缩算法。

### Compression_level

- 作用域：SESSION
- 类型：整数型
- MySQL 协议使用的压缩等级。

### Performance_schema_session_connect_attrs_longest_seen

- 作用域：GLOBAL
- 类型：整数型
- TiDB 观测到的会话连接属性的最大总大小（单位为字节 bytes）。

### Performance_schema_session_connect_attrs_lost

- 作用域：GLOBAL
- 类型：整数型
- 由于 `performance_schema_session_connect_attrs_size` 而导致连接属性被截断的会话数量。

### Ssl_cipher

- 作用域：SESSION | GLOBAL
- 类型：字符串
- 正在使用的 TLS 加密套件。

### Ssl_cipher_list

- 作用域：SESSION | GLOBAL
- 类型：字符串
- 服务器支持的 TLS 加密套件列表。

### Ssl_server_not_after

- 作用域：SESSION | GLOBAL
- 类型：日期
- 服务器用于 TLS 连接的 X.509 证书的过期时间。

### Ssl_server_not_before

- 作用域：SESSION | GLOBAL
- 类型：字符串
- 服务器用于 TLS 连接的 X.509 证书的开始时间。

### Ssl_verify_mode

- 作用域：SESSION | GLOBAL
- 类型：整数型
- TLS 验证模式掩码。

### Ssl_version

- 作用域：SESSION | GLOBAL
- 类型：字符串
- TLS 协议使用的版本。

### Uptime

- 作用域：SESSION | GLOBAL
- 类型：整数型
- 服务器正常运行时间（秒）。

### ddl_schema_version

- 作用域：SESSION | GLOBAL
- 类型：整数型
- DDL schema 使用的版本。

### last_plan_binding_update_time <span class="version-mark">从 v5.2.0 版本开始引入</span>

- 作用域：SESSION
- 类型：时间戳
- 最后一次计划绑定更新的日期时间。

### server_id

- 作用域：SESSION | GLOBAL
- 类型：字符串
- 服务器的通用唯一识别码 (UUID)。

### tidb_gc_last_run_time

- 作用域：SESSION | GLOBAL
- 类型：字符串
- 最近一次运行[垃圾回收 (GC)](/garbage-collection-overview.md) 的时间戳。

### tidb_gc_leader_desc

- 作用域：SESSION | GLOBAL
- 类型：字符串
- [GC](/garbage-collection-overview.md) leader 的相关信息，包括主机名和进程 ID (PID)。

### tidb_gc_leader_lease

- 作用域：SESSION | GLOBAL
- 类型：字符串
- [GC](/garbage-collection-overview.md) leader 的租约时间戳。

### tidb_gc_leader_uuid

- 作用域：SESSION | GLOBAL
- 类型：字符串
- [GC](/garbage-collection-overview.md) leader 的 UUID。

### tidb_gc_safe_point

- 作用域：SESSION | GLOBAL
- 类型：字符串
- [GC](/garbage-collection-overview.md) safe point 的时间戳。

### tidb_keys_examined <span class="version-mark">从 v8.5.9 和 v9.0.0 版本开始引入</span>

- 作用域：SESSION
- 类型：整数型
- 当前会话中通过 Coprocessor 请求累计检查的 Key 数量。即使 [`tidb_max_keys_read`](/system-variables.md#tidb_max_keys_read-从-v859-和-v900-版本开始引入) 为 `0`，TiDB 也会累计计数。
- `tidb_max_keys_read` 仅限制 `SELECT` 语句。`UPDATE` 和 `DELETE` 语句通过 Coprocessor 请求读取的 Key 也计入 `tidb_keys_examined`，但不受该上限约束。
- `Point_Get` 和 `Batch_Point_Get` 算子读取的 Key 不计入该值。
- 执行 `SHOW SESSION STATUS LIKE 'tidb_keys_examined';` 查看该值。执行 [`FLUSH STATUS`](/sql-statements/sql-statement-flush-status.md) 可将当前会话的计数清零。该操作需要 `RELOAD` 权限。
