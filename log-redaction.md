---
title: 日志脱敏
summary: 了解 TiDB 各组件中的日志脱敏。
---

# 日志脱敏

TiDB 各组件的日志中可能包含用户敏感数据。从 v8.5.9 和 v9.0.0 开始，本文中的这些组件默认启用日志脱敏。对于从早期版本升级而来的 TiDB 集群，[`tidb_redact_log`](/system-variables.md#tidb_redact_log) 保持升级前的值不变。如果升级前 `tidb_redact_log` 为默认值 `OFF`，升级后仍为 `OFF`，不会自动变为 `ON`。TiCDC 日志脱敏仅在 [TiCDC 新架构](/ticdc/ticdc-architecture.md)中受支持。

## TiDB 组件日志脱敏

从 v8.5.9 和 v9.0.0 开始，新集群默认将 [`tidb_redact_log`](/system-variables.md#tidb_redact_log) 设为 `ON`，因此 TiDB 日志中的用户数据会被替换为 `?`。对于现有集群，升级后会保留集群中已存储的值。在 v8.5.9 和 v9.0.0 之前，默认值为 `OFF`。

要隐藏日志中的用户数据，请将 `tidb_redact_log` 设为 `ON`。要标记用户数据并保留其原始值，请将其设为 `MARKER`。要禁用日志脱敏，请将其设为 `OFF`。

可以通过 `set` 语法，设置全局系统变量 `tidb_redact_log`，示例如下：

```sql
set @@global.tidb_redact_log = ON;
```

设置后，所有新 session 产生的日志都会脱敏：

```sql
create table t (a int, unique key (a));
Query OK, 0 rows affected (0.00 sec)

insert into t values (1),(1);
ERROR 1062 (23000): Duplicate entry '1' for key 't.a'
```

打印出的错误日志如下：

```
[2024/07/02 11:35:32.686 +08:00] [INFO] [conn.go:1146] ["command dispatched failed"] [conn=1482686470] [session_alias=] [connInfo="id:1482686470, addr:127.0.0.1:52258 status:10, collation:utf8mb4_0900_ai_ci, user:root"] [command=Query] [status="inTxn:0, autocommit:1"] [sql="insert into `t` values ( ... )"] [txn_mode=PESSIMISTIC] [timestamp=450859193514065921] [err="[kv:1062]Duplicate entry '?' for key 't.a'"]
```

从以上报错日志可以看到，当把 `tidb_redact_log` 的值设为 `ON` 后，TiDB 日志中会把敏感信息隐藏掉（以问号 `?` 替换），以此规避数据安全风险。

此外，TiDB 还提供了 `MARKER` 选项，当设置 `tidb_redact_log` 的值为 `MARKER` 时，TiDB 会在日志中用 `‹ ›` 符号标记出敏感信息，而不是直接隐藏，以便用户能够自定义脱敏规则。

```sql
set @@global.tidb_redact_log = MARKER;
```

设置后，所有新 session 产生的日志都会对敏感信息进行标记，而不进行替换：

```sql
create table t (a int, unique key (a));
Query OK, 0 rows affected (0.07 sec)

insert into t values (1),(1);
ERROR 1062 (23000): Duplicate entry '‹1›' for key 't.a'
```

打印出的错误日志如下：

```
[2024/07/02 11:35:01.426 +08:00] [INFO] [conn.go:1146] ["command dispatched failed"] [conn=1482686470] [session_alias=] [connInfo="id:1482686470, addr:127.0.0.1:52258 status:10, collation:utf8mb4_0900_ai_ci, user:root"] [command=Query] [status="inTxn:0, autocommit:1"] [sql="insert into `t` values ( ‹1› ) , ( ‹1› )"] [txn_mode=PESSIMISTIC] [timestamp=450859185309483010] [err="[kv:1062]Duplicate entry '‹1›' for key 't.a'"]
```

从以上报错日志可以看到，当把 `tidb_redact_log` 的值设为 `MARKER` 后，TiDB 日志中会用 `‹ ›` 符号标记出敏感信息，你可以根据自己的需求自定义脱敏规则来处理日志中的敏感信息。

## TiKV 组件日志脱敏

从 v8.5.9 和 v9.0.0 开始，[`security.redact-info-log`](/tikv-configuration-file.md#redact-info-log-从-v408-版本开始引入) 默认值为 `true`。如果省略该配置项，TiKV 会对日志中的用户数据进行脱敏，包括升级后也是如此。将其设为 `false` 或 `"off"` 可禁用日志脱敏，或将其设为 `"marker"` 以使用 `‹` 和 `›` 包裹敏感值，同时保留其原始值。在 v8.5.9 和 v9.0.0 之前，默认值为 `false`。

## PD 组件日志脱敏

从 v8.5.9 和 v9.0.0 开始，[`security.redact-info-log`](/pd-configuration-file.md#redact-info-log-从-v50-版本开始引入) 默认值为 `true`。如果省略该配置项，PD 会对日志中的用户数据进行脱敏，包括升级后也是如此。将其设为 `false` 可禁用日志脱敏，或将其设为 `"marker"` 以使用 `‹` 和 `›` 包裹敏感值，同时保留其原始值。在 v8.5.9 和 v9.0.0 之前，默认值为 `false`。

脱敏适用于 PD 日志、调度操作 (operator) 的附加信息、[Online Unsafe Recovery](/online-unsafe-recovery.md) 计划，以及返回给客户端的部分错误消息。审计日志中的请求参数和请求体也会被脱敏。

该配置项无法在线修改。修改后需要重启 PD。

TSO 和 Scheduling 服务在其配置文件中对 `security.redact-info-log` 使用相同的默认值。参见 [TSO](/tso-configuration-file.md#redact-info-log) 和 [Scheduling](/scheduling-configuration-file.md#redact-info-log)。

## TiFlash 组件日志脱敏

从 v8.5.9 和 v9.0.0 开始，tiflash-server 中 [`security.redact_info_log`](/tiflash/tiflash-configuration.md#配置文件-tiflashtoml) 配置项的值以及 tiflash-learner 中 [`security.redact-info-log`](/tiflash/tiflash-configuration.md#配置文件-tiflash-learnertoml) 配置项的值默认均为 `true`。如果省略其中任一配置项，对应组件都会对其日志中的用户数据进行脱敏，包括升级后也是如此。将某个配置项设为 `false` 或 `"off"` 可禁用该组件的日志脱敏，或将其设为 `"marker"` 以使用 `‹` 和 `›` 包裹敏感值，同时保留其原始值。在 v8.5.9 和 v9.0.0 之前，这两个配置项的默认值均为 `false`。

## TiCDC 组件日志脱敏

> **注意：**
>
> 从 TiCDC v8.5.6 开始，仅 [TiCDC 新架构](/ticdc/ticdc-architecture.md)支持日志脱敏。

从 v8.5.9 和 v9.0.0 开始，当未设置 [`security.redact-info-log`](/ticdc/ticdc-server-config.md#redact-info-log-从-v856-版本开始引入) 时，其默认值为 `true`。此时 TiCDC 会将日志中的敏感值替换为 `?`。将其设为 `false` 可禁用日志脱敏，或将其设为 `"marker"` 以使用 `‹` 和 `›` 包裹敏感值，同时保留其原始值。在 v8.5.9 和 v9.0.0 之前，默认值为 `false`。

该配置不会对所有日志内容进行脱敏。例如，DDL 查询及其默认值、库名、表名和列名仍可能包含敏感信息。对于严格合规场景，请结合额外的日志过滤策略。

## BR 日志脱敏

从 v8.5.9 和 v9.0.0 开始，[BR 命令行参数](/br/use-br-command-line-tool.md#常用选项) `--redact-info-log` 的默认值从 `false` 改为 `true`。BR 默认对日志中的敏感信息进行脱敏。如需禁用日志脱敏，请在执行 BR 命令时指定 `--redact-info-log=false`。

## TiDB Lightning 日志脱敏

从 v8.5.9 和 v9.0.0 开始，[`security.redact-info-log`](/tidb-lightning/tidb-lightning-configuration.md#redact-info-log) 默认值为 `true`。此时 TiDB Lightning 会将日志中的敏感信息替换为 `?`。将其设为 `false`，或传入 `--redact-info-log=false`，可禁用日志脱敏。从 v8.5.9 和 v9.0.0 开始，显式指定的命令行参数值会覆盖配置文件。在早于 v8.5.9 和 v9.0.0 的版本中，`--redact-info-log=false` 不会更改配置文件中的 `redact-info-log = true`，因此要禁用日志脱敏，需要在配置文件中设置 `redact-info-log = false`。在 v8.5.9 和 v9.0.0 之前，默认值为 `false`。

日志脱敏由启动时加载的全局配置或 `--redact-info-log=<bool>` 命令行参数控制。在 server 模式下，已提交的任务无法更改此设置。要更改该设置，请使用所需的全局配置或命令行参数重启 TiDB Lightning。

## DM-worker 组件日志脱敏

从 v8.5.9 和 v9.0.0 开始，[`redact-info-log`](/dm/dm-worker-configuration-file.md#redact-info-log-从-v859-和-v900-版本开始引入) 默认值为 `true`。此时 DM-worker 会将日志中的敏感信息（包括详细的查询参数）替换为 `?`。将其设为 `false`，或传入 `--redact-info-log=false`，可禁用日志脱敏。显式指定的命令行参数值会覆盖配置文件。该配置项和命令行参数从 v8.5.9 和 v9.0.0 开始提供。

## sync-diff-inspector 日志脱敏

从 v8.5.9 和 v9.0.0 开始，顶层配置项 `redact-info-log` 和 `--redact-info-log` 参数默认值为 `true`。此时 sync-diff-inspector 会将日志中包含敏感信息的字段替换为 `?`，包括 SQL 语句及其参数、行数据、chunk 和 histogram 边界、配置转储、列元信息以及比对过程中产生的错误。发送到数据库的查询、checkpoint 以及生成的修复 SQL 会保留原始值。控制台和报告中的错误仍会包含连接地址和文件路径。错误中的其他补充说明以及包含数据的消息会被替换为 `details redacted`。将 `redact-info-log` 设为 `false`，或传入 `--redact-info-log=false`，可禁用日志脱敏。显式指定的命令行参数值会覆盖配置文件。如果配置文件存在语法错误，请在命令行中传入 `--redact-info-log=false` 以显示解析错误详情。更多信息，参见 [sync-diff-inspector 用户文档](/sync-diff-inspector/sync-diff-inspector-overview.md#日志脱敏-v859-和-v900-新增)。
