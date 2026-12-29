---
title: 同步数据到 MySQL 兼容数据库
summary: 了解如何使用 TiCDC 将数据同步到 TiDB 或 MySQL
---

# 同步数据到 MySQL 兼容数据库

本文介绍如何使用 TiCDC 创建一个将增量数据复制到下游 TiDB 数据库，或其他兼容 MySQL 协议数据库的 Changefeed。同时介绍了如何使用 TiCDC 灾难场景的最终一致性复制功能。

## 创建同步任务，复制增量数据到 MySQL 兼容数据库

使用以下命令来创建同步任务：

```shell
cdc cli changefeed create \
    --server=http://10.0.10.25:8300 \
    --sink-uri="mysql://root:123456@127.0.0.1:3306/" \
    --changefeed-id="simple-replication-task"
```

```shell
Create changefeed successfully!
ID: simple-replication-task
Info: {"sink-uri":"mysql://root:123456@127.0.0.1:3306/","opts":{},"create-time":"2023-11-28T22:04:08.103600025+08:00","start-ts":415241823337054209,"target-ts":0,"admin-job-type":0,"sort-engine":"unified","sort-dir":".","config":{"case-sensitive":false,"filter":{"rules":["*.*"],"ignore-txn-start-ts":null,"ddl-allow-list":null},"mounter":{"worker-num":16},"sink":{"dispatchers":null},"scheduler":{"type":"table-number","polling-time":-1}},"state":"normal","history":null,"error":null}
```

- `--server`：TiCDC 集群中任意一个 TiCDC 服务器的地址。
- `--changefeed-id`：同步任务的 ID，格式需要符合正则表达式 `^[a-zA-Z0-9]+(\-[a-zA-Z0-9]+)*$`。如果不指定该 ID，TiCDC 会自动生成一个 UUID（version 4 格式）作为 ID。
- `--sink-uri`：同步任务下游的地址，详见 [Sink URI 配置 `mysql`/`tidb`](#sink-uri-配置-mysqltidb)。
- `--start-ts`：指定 changefeed 的开始 TSO。TiCDC 集群将从这个 TSO 开始拉取数据。默认为当前时间。
- `--target-ts`：指定 changefeed 的目标 TSO。TiCDC 集群拉取数据直到这个 TSO 停止。默认为空，即 TiCDC 不会自动停止。
- `--config`：指定 changefeed 配置文件，详见：[TiCDC Changefeed 配置参数](/ticdc/ticdc-changefeed-config.md)。

> **注意：**
>
> TiCDC 工具只负责复制增量数据，需要使用 Dumpling/TiDB Lightning 工具或者 BR 工具进行全量数据的初始化。
> 经过全量数据的初始化后，需要将 `start-ts` 指定为上游备份时的 TSO。例如：Dumpling 目录下 metadata 文件中的 pos 值，或者 BR 备份完成后输出日志中的 `backupTS`。

## Sink URI 配置 `mysql`/`tidb`

Sink URI 用于指定 TiCDC 目标系统的连接信息，遵循以下格式：

```
[scheme]://[userinfo@][host]:[port][/path]?[query_parameters]
```

> **注意：**
>
> `/path` 不适用于 MySQL sink。

一个通用的配置样例如下所示：

```shell
--sink-uri="mysql://root:12345678@127.0.0.1:3306"
```

URI 中可配置的参数如下：

| 参数         | 描述                                             |
| :------------ | :------------------------------------------------ |
| `root`        | 下游数据库的用户名。当同步数据到 TiDB 或其它兼容 MySQL 的数据库时，下游数据库的用户需要具备[一定的权限](#下游数据库用户所需的权限)。                             |
| `12345678`     | 下游数据库密码（可采用 Base64 进行编码）。                                   |
| `127.0.0.1`    | 下游数据库的 IP。                                |
| `3306`         | 下游数据库的连接端口。                                 |
| `worker-count` | 向下游执行 SQL 语句的并发度（可选，默认值为 `16`，最大值为 `1024`）。       |
| `cache-prep-stmts` | 向下游执行 SQL 时是否使用 prepared statement 并且开启客户端的 prepared statement 缓存（可选，默认值为 `true`）。 |
| `multi-stmt-enable` | 向下游执行的 SQL 语句是否支持通过分号分隔多个 SQL 语句（可选，默认值为 `true`）。如果设置为 `false`，则每个 SQL 语句都作为独立的事务执行。如果设置为 `true`，`cache-prep-stmts` 不会生效。 |
| `max-txn-row`  | 向下游执行 SQL 语句的 batch 大小（可选，默认值为 `256`，最大值为 `2048`）。 |
| `max-multi-update-row`  | 开启批量写入时，向下游执行 `UPDATE ROWS` SQL 语句的 batch 大小，总是小于 `max-txn-row`（可选，默认值为 `40`，最大值为 `256`）。|
| `max-multi-update-row-size` | 开启批量写入特性时 (`batch-dml-enable`)，此参数用于控制向下游执行 `UPDATE ROWS` SQL 语句的批量处理大小（单位：字节）。若单行数据平均大小超过该阈值，则每行数据会作为独立的 SQL 执行（可选，默认值为 `1024`，最大值为 `8192`）。|
| `ssl-ca`       | 连接下游 MySQL 实例所需的 CA 证书文件路径（可选）。 |
| `ssl-cert`     | 连接下游 MySQL 实例所需的证书文件路径（可选）。 |
| `ssl-key`      | 连接下游 MySQL 实例所需的证书密钥文件路径（可选）。 |
| `time-zone`    | 连接下游 MySQL 和 TiDB 实例时使用的时区名称（即下游连接会话的 `time_zone`），从 v4.0.8 开始生效。（可选。如果不指定该参数，使用 TiCDC 服务进程的时区；如果指定该参数但使用空值，例如：`time-zone=""`，则表示连接时不指定会话时区，使用下游默认时区）。 |
| `transaction-atomicity`      | 指定事务的原子性级别（可选，默认值为 `none`）。当该值为 `table` 时 TiCDC 保证单表事务的原子性，当该值为 `none` 时 TiCDC 可以拆分单表事务。对于 [`txn-order-tables`](/ticdc/ticdc-changefeed-config.md#txn-order-tables-从-v859-版本开始引入) 匹配的表，即使该值为 `none`，TiCDC 也不会拆分单表事务。 |
| `batch-dml-enable` | 开启 batch-dml 批量写入特性（可选，默认值为 `true`）。|
| `read-timeout` | go-sql-driver 参数，[I/O 读取超时](https://pkg.go.dev/github.com/go-sql-driver/mysql#readme-readtimeout)（可选，默认值为 `2m`）。|
| `async-ddl-timeout` | 从 v8.5.9 和 v9.0.0 开始，使用 TiCDC 新架构在下游 TiDB 异步执行 `ADD INDEX` 时，可通过该参数设置读取下游响应的超时时间，默认值为 `2m`（2 分钟）。该参数不限制下游创建索引所需的时间。如果同时在 sink URI 和 Changefeed 配置文件中设置该参数，以 sink URI 中的值为准。 |
| `write-timeout` | go-sql-driver 参数，[I/O 写入超时](https://pkg.go.dev/github.com/go-sql-driver/mysql#readme-writetimeout)（可选，默认值为 `2m`）。|
| `timeout` | go-sql-driver 参数，[建立连接的超时时间](https://pkg.go.dev/github.com/go-sql-driver/mysql#readme-timeout)，即拨号超时（可选，默认值为 `2m`）。|
| `tidb-txn-mode` | 设置环境变量 [`tidb_txn_mode`](/system-variables.md#tidb_txn_mode)（可选，默认值为 `optimistic`）。 |
| `safe-mode` | 指定向下游同步数据时 `INSERT` 和 `UPDATE` 语句的处理方式。当设置为 `true` 时，TiCDC 会将上游所有的 `INSERT` 语句转换为 `REPLACE INTO` 语句，所有的 `UPDATE` 语句转换为 `DELETE` + `REPLACE INTO` 语句。在 v6.1.3 版本之前，该参数的默认值为 `true`。从 v6.1.3 版本开始，该参数的默认值调整为 `false`，TiCDC 在启动时会获取一个当前时间戳 `ThresholdTs`：<ul><li>对于 `CommitTs` 小于 `ThresholdTs` 的 `INSERT` 语句和 `UPDATE` 语句，TiCDC 会分别将其转换为 `REPLACE INTO` 语句和 `DELETE` + `REPLACE INTO` 语句。</li><li>对于 `CommitTs` 大于等于 `ThresholdTs` 的 `INSERT` 语句和 `UPDATE` 语句，`INSERT` 语句将直接同步到下游，`UPDATE` 语句的具体行为则参考 [TiCDC 拆分 UPDATE 事件行为说明](/ticdc/ticdc-split-update-behavior.md)。</li></ul> |

> **注意：**
>
> - `time-zone` 仅对 `mysql` 和 `tidb` 类型的 sink 生效。TiCDC 在建立与下游的连接后，会设置该会话的 `time_zone`，用于下游在执行 DDL 和 DML 时解析 `TIMESTAMP` 等受时区影响的时间值。`DATETIME`、`DATE` 和 `TIME` 数据类型不受时区设置影响。
> - 为避免因时区设置不一致导致数据不一致，建议显式设置 `time-zone`，并确保其值与 TiCDC Server 的 `--tz` 参数以及下游数据库的时区保持一致。

若需要对 Sink URI 中的数据库密码使用 Base64 进行编码，可以参考如下命令：

```shell
echo -n '12345678' | base64   # 假设待编码的密码为 12345678
```

编码后的密码如下：

```shell
MTIzNDU2Nzg=
```

> **注意：**
>
> 当 Sink URI 的参数中包含特殊字符时，如 `! * ' ( ) ; : @ & = + $ , / ? % # [ ]`，需要对 URI 特殊字符进行转义处理。你可以使用 [URI Encoder](https://www.urlencoder.org/) 工具对 URI 进行转义。
>
> 例如，如果连接到下游数据库的用户名为 `R&D (2)`、并要指定证书文件路径为 `/data1/R&D (2).pem` 时，需要对这些参数进行如下转义：
>
> ```shell
> --sink-uri="mysql://R%26D%20%282%29:MTIzNDU2Nzg%3D@127.0.0.1:3306/?ssl-cert=/data1/R%26D%20%282%29.pem"
> #                    ^~~ ^~~^~~ ^~~            ^~~                                  ^~~ ^~~^~~ ^~~
> ```

## 保持指定表的事务提交顺序

默认情况下，MySQL Sink 保证同一行数据的更新顺序，但不保证同一张表中不同事务的提交顺序与上游一致。从 v8.5.9 起，如果下游业务要求同一张表中的事务按上游提交顺序（即 Commit TS 顺序）写入，可以使用 Changefeed 配置项 [`sink.mysql-config.txn-order-tables`](/ticdc/ticdc-changefeed-config.md#txn-order-tables-从-v859-版本开始引入)。

例如，在 Changefeed 配置文件 `changefeed.toml` 中添加以下配置：

```toml
[sink.mysql-config]
txn-order-tables = ["sales.orders", "sales.ledger_*", "!sales.ledger_tmp"]
```

该配置对 `sales.orders` 表和 `sales` 库中以 `ledger_` 开头的表生效，但排除 `sales.ledger_tmp` 表。在 TiCDC 新架构中，如果同时配置了[表路由](/ticdc/ticdc-table-routing.md)，该参数匹配上游库表名。该配置不会改变 `filter.rules` 指定的同步范围。

创建同步任务时，通过 `--config=changefeed.toml` 指定配置文件。对于已有的同步任务，可以按照[更新同步任务配置](/ticdc/ticdc-manage-changefeed.md#更新同步任务配置)的流程修改该参数。更新配置时，在 TiCDC 新架构中省略 `txn-order-tables` 会保留已有规则。在 TiCDC 老架构中，更新请求包含 `replica_config` 时需要显式保留已有规则，否则会关闭该功能。设置为 `[]` 则会关闭该功能。

使用此功能时，需要注意以下事项：

- TiCDC 保证匹配表的单表事务完整性，即使 `transaction-atomicity` 设置为 `none`，也不会拆分单表事务。每个单表事务独立提交，不会与其他事务合并批量提交。
- 事务顺序保证仅限同一张表，不保证跨表事务的原子性或不同表之间的事务提交顺序。
- 匹配的表不能是分区表，也不能是已进行表级任务拆分的表。`scheduler.enable-table-across-nodes` 必须为 `false`。如果在同步过程中通过 DDL 使匹配表变成分区表，或使已拆分的表匹配该规则，Changefeed 会报错。
- 同一匹配表的事务需要顺序提交，这可能降低该表的数据同步吞吐量。建议仅为有事务顺序要求的表开启该功能。

## 下游数据库用户所需的权限

当同步数据到 TiDB 或其它兼容 MySQL 的数据库时，下游数据库的用户需要以下权限：

- `Select`
- `Index`
- `Insert`
- `Update`
- `Delete`
- `Create`
- `References`
- `Drop`
- `Alter`
- `Create View`

如果要同步 [`RECOVER TABLE`](/sql-statements/sql-statement-recover-table.md) 到下游 TiDB，下游数据库的用户还需要有 `Super` 权限。

如果下游 TiDB 集群开启了[只读模式](/system-variables.md#tidb_restricted_read_only-从-v520-版本开始引入)，下游数据库的用户还需要有 `RESTRICTED_REPLICA_WRITER_ADMIN` 权限。

## 灾难场景的最终一致性复制

TiCDC 的最终一致性复制功能使用 redo log 来确保上游灾难场景中的数据一致性。从 v6.1.1 版本开始，该功能 GA。从 v5.3.0 开始，TiCDC 支持将上游 TiDB 的增量数据备份到下游集群的对象存储或 NFS 文件系统。当上游集群出现了灾难，完全无法使用时，TiCDC 可以将下游集群恢复到最近的一致状态，即提供灾备场景的最终一致性复制能力，确保应用可以快速切换到下游集群，避免数据库长时间不可用，提高业务连续性。

目前，TiCDC 支持将 TiDB 集群的增量数据复制到 TiDB 或兼容 MySQL 的数据库系统（包括 Aurora、MySQL 和 MariaDB）。如果 TiCDC 在上游发生灾难前正常运行，且上游 TiDB 集群没有出现数据复制延迟大幅度增加的情况，灾难发生后，下游集群可以在 5 分钟之内恢复集群，并且最多丢失出现问题前 10 秒钟的数据，即 RTO <= 5 min，P95 RPO <= 10s。

当上游 TiDB 集群出现以下情况时，会导致 TiCDC 延迟上升，进而影响 RPO：

- TPS 短时间内大幅度上升
- 上游出现大事务或者长事务
- Reload 或 Upgrade 上游 TiKV 集群或 TiCDC 集群
- 执行耗时很长的 DDL 语句，例如：add index
- 使用过于激进的 PD 调度策略，导致频繁 region leader 迁移或 region merge/split

> **注意：**
>
> TiCDC 最终一致性功能从 v6.1.1 开始支持兼容 Amazon S3 协议的对象存储，从 v6.1.4 开始支持兼容 GCS 和 Azure 协议的对象存储。

### 使用前提

- 准备高可用的对象存储或 NFS 系统，用于存储 TiCDC 的实时增量数据备份文件，在上游发生灾难情况下，该文件存储可以访问。
- TiCDC 对需要具备灾难场景最终一致性的 changefeed 开启该功能，开启方式是在 changefeed 配置文件中增加以下配置：

```toml
[consistent]
# 一致性级别，选项有：
# - none： 默认值，非灾难场景，只有在任务指定 finished-ts 情况下保证最终一致性。
# - eventual： 使用 redo log，提供上游灾难情况下的最终一致性。
level = "eventual"

# 单个 redo log 文件大小，单位 MiB，默认值 64，建议该值不超过 128。
max-log-size = 64

# 刷新或上传 redo log 至 S3 的间隔，单位毫秒，建议该参数 >= 2000。
flush-interval = 2000

# redo log 备份文件的地址，支持的 scheme 包括 nfs（NFS 目录）和 Amazon S3、GCS 和 Azure（上传至对象存储）。
storage = "$SCHEME://logbucket/test-changefeed?endpoint=http://$ENDPOINT/"
```

### 灾难恢复

当上游发生灾难后，需要通过 `cdc redo` 命令在下游手动恢复。恢复流程如下：

1. 确保 TiCDC 进程已经退出，防止在数据恢复过程中上游恢复服务，TiCDC 重新开始同步数据。
2. 使用 cdc binary 进行数据恢复，具体命令如下：

```shell
cdc redo apply --tmp-dir="/tmp/cdc/redo/apply" \
    --storage="s3://logbucket/test-changefeed?endpoint=http://10.0.10.25:24927/" \
    --sink-uri="mysql://normal:123456@10.0.10.55:3306/"
```

以上命令中：

- `tmp-dir`：指定用于下载 TiCDC 增量数据备份文件的临时目录。
- `storage`：指定存储 TiCDC 增量数据备份文件的地址，为对象存储 URI 或者 NFS 目录。
- `sink-uri`：数据恢复的目标地址。scheme 仅支持 `mysql`。
- `config`：可选，从 v8.5.9 起支持。指定 Changefeed 配置文件（TOML 格式），用于读取 `sink` 和 `case-sensitive` 配置。如果需要在 redo log 回放时保持指定表的事务提交顺序，请通过 `--config=changefeed.toml` 传入包含 `sink.mysql-config.txn-order-tables` 的配置文件。

在 TiCDC 新架构中，如果 redo log 使用了表路由，并且记录了上游库表信息，回放时 `txn-order-tables` 按上游库表名匹配。

回放旧版本 redo log 前，请从回放配置文件中移除 `sink.mysql-config.txn-order-tables`。如果日志未记录上游库表信息，还需移除表路由规则。回放时，同一张表内不同事务的提交顺序可能与上游不同。
