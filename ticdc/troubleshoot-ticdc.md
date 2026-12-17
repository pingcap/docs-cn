---
title: TiCDC 故障处理
summary: 了解如何解决使用 TiCDC 时经常遇到的问题。
aliases: ['/docs-cn/dev/ticdc/troubleshoot-ticdc/','/docs-cn/dev/reference/tools/ticdc/troubleshoot/']
---

# TiCDC 故障处理

本文档总结了使用 TiCDC 过程中常见的运行故障及解决方案。

> **注意：**
>
> 本文档 `cdc cli` 命令中指定 TiCDC Server 地址为 `--server=http://127.0.0.1:8300`，在使用时需根据实际地址进行替换。

## TiCDC 同步任务出现中断

### 如何判断 TiCDC 同步任务出现中断？

- 通过 Grafana 检查同步任务的 `changefeed checkpoint` 监控项。注意选择正确的 `changefeed id`。如果该值不发生变化或者查看 `checkpoint lag` 是否不断增大，可能同步任务出现中断。
- 通过 Grafana 检查 `exit error count` 监控项，该监控项大于 0 代表同步任务出现错误。
- 通过 `cdc cli changefeed list` 和 `cdc cli changefeed query` 命令查看同步任务的状态信息。任务状态为 `stopped` 代表同步中断，`error` 项会包含具体的错误信息。任务出错后可以在 TiCDC server 日志中搜索 `error on running processor` 查看错误堆栈，帮助进一步排查问题。
- 部分极端异常情况下 TiCDC 出现服务重启，可以在 TiCDC server 日志中搜索 `FATAL` 级别的日志排查问题。

### 如何查看 TiCDC 同步任务是否被人为终止？

可以使用 `cdc cli` 查询同步任务是否被人为终止。例如：

```shell
cdc cli changefeed query --server=http://127.0.0.1:8300 --changefeed-id 28c43ffc-2316-4f4f-a70b-d1a7c59ba79f
```

上述命令的输出中 `state` 标志这个同步任务的状态，状态的值和含义参考 [TiCDC 同步任务状态](/ticdc/ticdc-changefeed-overview.md#changefeed-状态流转)。

### 如何处理 TiCDC 同步任务的中断？

目前已知可能发生的同步中断包括以下场景：

- 下游持续异常，TiCDC 多次重试后仍然失败。

    - 该场景下 TiCDC 会保存任务信息，由于 TiCDC 已经在 PD 中设置的 service GC safepoint，在 `gc-ttl` 的有效期内，同步任务 checkpoint 之后的数据不会被 TiKV GC 清理掉。
    - 处理方法：在下游恢复正常后，通过 `cdc cli changefeed resume` 恢复同步任务。

- 因下游存在不兼容的 SQL 语句，导致同步不能继续。

    - 该场景下 TiCDC 会保存任务信息，由于 TiCDC 已经在 PD 中设置的 service GC safepoint，在 `gc-ttl` 的有效期内，同步任务 checkpoint 之后的数据不会被 TiKV GC 清理掉。
    - 处理方法：
        1. 先通过 `cdc cli changefeed query` 查询同步任务状态信息，记录 `checkpoint-ts` 值。
        2. 使用新的任务配置文件，增加 `ignore-txn-start-ts` 参数跳过指定 `start-ts` 对应的事务。
        3. 通过 `cdc cli changefeed pause -c <changefeed-id>` 暂停同步任务。
        4. 通过 `cdc cli changefeed update -c <changefeed-id> --config <config-file-path>` 指定新的任务配置文件。
        5. 通过 `cdc cli changefeed resume -c <changefeed-id>` 恢复同步任务。

### 同步任务中断，尝试再次启动后 TiCDC 发生 OOM，应该如何处理？

升级 TiDB 集群和 TiCDC 集群到最新版本。该 OOM 问题在 **v4.0.14 及之后的 v4.0 版本，v5.0.2 及之后的 v5.0 版本，更新的版本**上已得到缓解。

## 如何处理 TiCDC 创建同步任务或同步到 MySQL 时遇到 `Error 1298: Unknown or incorrect time zone: 'UTC'` 错误？

这是因为下游 MySQL 没有加载时区，可以通过 [mysql_tzinfo_to_sql](https://dev.mysql.com/doc/refman/8.0/en/mysql-tzinfo-to-sql.html) 命令加载时区，加载后就可以正常创建任务或同步任务。

```shell
mysql_tzinfo_to_sql /usr/share/zoneinfo | mysql -u root mysql -p
```

显示类似于下面的输出则表示导入已经成功：

```shell
Enter password:
Warning: Unable to load '/usr/share/zoneinfo/iso3166.tab' as time zone. Skipping it.
Warning: Unable to load '/usr/share/zoneinfo/leap-seconds.list' as time zone. Skipping it.
Warning: Unable to load '/usr/share/zoneinfo/zone.tab' as time zone. Skipping it.
Warning: Unable to load '/usr/share/zoneinfo/zone1970.tab' as time zone. Skipping it.
```

如果下游是特殊的 MySQL 环境（某种公有云 RDS 或某些 MySQL 衍生版本等），使用上述方式导入时区失败，则可以通过在 Sink URI 中设置 `time-zone` 为空值来使用下游默认时区，例如：`time-zone=""`。注意该参数仅对 `mysql` 和 `tidb` 类型的 sink 生效。

在使用 MySQL 和 TiDB sink 时，建议显式指定时区，例如：`time-zone="Asia/Shanghai"`。同时，请确保 TiCDC Server 的 `tz` 时区配置、Sink URI 中的 `time-zone` 时区配置和下游数据库的时区配置保持一致。这样可以避免因时区不一致导致数据不一致的问题。

## 如何处理升级 TiCDC 后配置文件不兼容的问题？

请参阅[配置文件兼容注意事项](/ticdc/ticdc-compatibility.md#命令行参数和配置文件兼容性)。

## TiCDC 启动任务的 start-ts 时间戳与当前时间差距较大，任务执行过程中同步中断，出现错误 `[CDC:ErrBufferReachLimit]`，怎么办？

自 v4.0.9 起可以尝试开启 unified sorter 特性进行同步；或者使用 BR 工具进行一次增量备份和恢复，然后从新的时间点开启 TiCDC 同步任务。TiCDC 将会在后续版本中对该问题进行优化。

## 当 changefeed 的下游为类 MySQL 数据库时，TiCDC 执行了一个耗时较长的 DDL 语句，阻塞了所有其他 changefeed，应该怎样处理？

1. 首先暂停执行耗时较长的 DDL 的 changefeed。此时可以观察到，这个 changefeed 暂停后，其他的 changefeed 不再阻塞了。
2. 在 TiCDC log 中搜寻 `apply job` 字段，确认耗时较长的 DDL 的 `start-ts`。
3. 手动在下游执行该 DDL 语句，执行完毕后进行下面的操作。
4. 修改 changefeed 配置，将上述 `start-ts` 添加到 `ignore-txn-start-ts` 配置项中。
5. 恢复被暂停的 changefeed。

## 使用 TiCDC 创建 changefeed 时报错 `[tikv:9006]GC life time is shorter than transaction duration, transaction starts at xx, GC safe point is yy`，该如何处理？

执行 `pd-ctl service-gc-safepoint --pd <pd-addrs>` 命令查询当前的 GC safepoint 与 service GC safepoint。如果 GC safepoint 小于 TiCDC changefeed 同步任务的开始时间戳 `start-ts`，可以直接在 `cdc cli create changefeed` 命令后加上 `--disable-gc-check` 参数创建 changefeed。

如果 `pd-ctl service-gc-safepoint --pd <pd-addrs>` 的结果中没有 `gc_worker service_id`：

- 如果 PD 的版本 <= v4.0.8，详见 [PD issue #3128](https://github.com/tikv/pd/issues/3128)。
- 如果 PD 是由 v4.0.8 或更低版本滚动升级到新版，详见 [PD issue #3366](https://github.com/tikv/pd/issues/3366)。
- 对于其他情况，请将上述命令执行结果反馈到 [AskTUG 论坛](https://pingkai.cn/tidbcommunity/forum/tags/ticdc)。

## Kafka Sink 返回 `ErrMessageTooLarge` 时，如何处理？

这条报错表示待发送消息超过了 Kafka 或 TiCDC 本地的消息大小限制。处理方式取决于 TiCDC 使用的架构和版本。你可以通过 TiCDC Server 配置中的 [`newarch`](/ticdc/ticdc-server-config.md#newarch-从-v854-release1-版本开始引入) 判断是否启用了新架构。

Kafka Topic 的 `max.message.bytes` 限制接收的记录批次（record batch）的大小（启用压缩时为压缩后的大小），未单独设置时使用 broker 的 `message.max.bytes`。从 v8.5.9 开始，使用[新架构](/ticdc/ticdc-architecture.md)的 TiCDC 会在 Kafka Sink 启动或重建时读取默认 Topic 的 `max.message.bytes`（未设置时读取 broker 的 `message.max.bytes`），并将其作为单条消息的发送上限。如果配置了 [Topic 分发器](/ticdc/ticdc-sink-to-kafka.md#topic-分发器)，数据可能发送到其他 Topic；默认 Topic 和实际接收消息的 Topic 都必须允许该消息大小。

**使用新架构的 TiCDC v8.5.9 及之后版本**：

1. 根据错误信息确认待发送消息的大小。
2. 将默认 Topic 和所有可能接收消息的 Topic 的 `max.message.bytes` 调整为不小于该消息大小。

无需修改 changefeed 的 `max-message-bytes`。Kafka Sink 重建后会重新读取 Kafka 当前生效的消息大小限制，changefeed 会自动重试并恢复同步；如果 changefeed 因重试超时进入 `failed` 状态，需要执行 `cdc cli changefeed resume` 恢复任务。

如果 changefeed 在重试过程中未自动恢复，请确认其使用的 Kafka 账号具有读取 Topic 和 broker 配置的权限。如果 Kafka Sink 因权限等原因从 Topic 和 broker 均无法读取消息大小配置，会使用 changefeed 的 `max-message-bytes` 作为本地消息大小限制，此时还需要将 `max-message-bytes` 设置为不小于待发送消息的大小，或授予读取配置的权限。更多信息参见[Kafka 消息大小限制](/ticdc/ticdc-sink-to-kafka.md#kafka-消息大小限制)。

**使用老架构的 TiCDC，或使用新架构的 TiCDC v8.5.9 之前版本**：

1. 根据错误信息确认待发送消息的大小。
2. 将默认 Topic 和实际接收消息的 Topic 的 `max.message.bytes` 调整为至少比该消息大小大 128 字节，为 TiCDC 预留的协议开销留出空间。
3. 暂停 changefeed，将 `max-message-bytes` 设置为与调整后的 `max.message.bytes` 相同的值，然后恢复 changefeed。

先使用 `cdc cli changefeed query` 查看当前 Sink URI 中的默认 Topic，并检查 changefeed 配置中的 Topic 分发规则，确认默认 Topic 和所有可能接收消息的 Topic：

```shell
cdc cli changefeed query --server=http://127.0.0.1:8300 --changefeed-id=test-cf
```

以下以 10 MiB（`10485760` 字节）为例，将默认 Topic `default-topic` 和一个分发后的 Topic `routed-topic` 的上限设置为该值。请根据错误信息中的消息大小和现有配置确定目标上限；如果现有上限更高，不要直接将其降低为示例值。将命令中的 Kafka 地址、Topic 名称和上限值替换为实际值。如果 Topic 分发器会将消息发送到多个 Topic，需要修改默认 Topic 和所有可能接收消息的 Topic；如果没有配置 Topic 分发器，只需修改默认 Topic。

```shell
bin/kafka-configs.sh --bootstrap-server localhost:9092 \
  --entity-type topics --entity-name default-topic \
  --alter --add-config max.message.bytes=10485760

bin/kafka-configs.sh --bootstrap-server localhost:9092 \
  --entity-type topics --entity-name routed-topic \
  --alter --add-config max.message.bytes=10485760
```

查询默认 Topic 和所有可能接收消息的分发 Topic，确认各 Topic 的 `max.message.bytes` 已更新为目标值。以下命令对应上述示例；未配置 Topic 分发器时，只需查询默认 Topic。

```shell
bin/kafka-configs.sh --bootstrap-server localhost:9092 \
  --entity-type topics --entity-name default-topic --describe

bin/kafka-configs.sh --bootstrap-server localhost:9092 \
  --entity-type topics --entity-name routed-topic --describe
```

如果通过 broker 的 `message.max.bytes` 调整默认限制，还需要确保 broker 的 `replica.fetch.max.bytes` 和消费者的 `fetch.message.max.bytes` 不小于对应的消息大小限制，否则副本同步或消费可能失败。

对于老架构、v8.5.9 之前的新架构，或新架构因权限等原因无法读取 Kafka 消息大小配置的情况，需要修改 changefeed 的 Sink URI。`--sink-uri` 接收完整 URI，更新时需要保留原有的协议、认证和其他参数。以下示例将 `max-message-bytes` 设置为 `10485760`；实际使用时请替换为确定的目标值。

若 changefeed 正在运行，先暂停任务，再查询并确认其状态为 `stopped`。若任务已处于 `stopped` 或 `failed` 状态，可直接执行更新命令。

```shell
cdc cli changefeed pause --server=http://127.0.0.1:8300 --changefeed-id=test-cf
```

```shell
cdc cli changefeed query --server=http://127.0.0.1:8300 --changefeed-id=test-cf
```

执行更新命令，检查输出的配置差异，并按提示确认应用：

```shell
cdc cli changefeed update --server=http://127.0.0.1:8300 --changefeed-id=test-cf \
  --sink-uri='kafka://127.0.0.1:9092/default-topic?protocol=canal-json&max-message-bytes=10485760'
```

确认更新成功后，再恢复任务：

```shell
cdc cli changefeed resume --server=http://127.0.0.1:8300 --changefeed-id=test-cf
```

恢复任务后，执行以下命令，确认查询结果中的 Sink URI 包含更新后的 `max-message-bytes` 参数，且 changefeed 状态恢复为 `normal`：

```shell
cdc cli changefeed query --server=http://127.0.0.1:8300 --changefeed-id=test-cf
```

间隔一段时间重复查询，确认 `checkpoint-ts` 持续推进，并检查 TiCDC 日志中是否再次出现消息过大的错误。

如果不希望调大 Kafka 的消息大小限制，可以配置 `large-message-handle-option`，使用 Claim-Check 或只输出 Handle Key 的方式处理大消息。更多信息参见[处理超过 Kafka Topic 限制的消息](/ticdc/ticdc-sink-to-kafka.md#处理超过-kafka-topic-限制的消息)。

## TiCDC 同步时，在下游执行 DDL 语句失败会有什么表现，如何恢复？

如果某条 DDL 语句执行失败，同步任务 (changefeed) 会自动停止，checkpoint-ts 断点时间戳为该条出错 DDL 语句的结束时间戳 (finish-ts)。如果希望让 TiCDC 在下游重试执行这条 DDL 语句，可以使用 `cdc cli changefeed resume` 恢复同步任务。例如：

```shell
cdc cli changefeed resume -c test-cf --server=http://127.0.0.1:8300
```

如果希望跳过这条出错的 DDL 语句，可以通过配置 `ignore-txn-start-ts` 参数跳过指定的 `start-ts` 对应的事务。例如：

1. 首先在 TiCDC 日志中搜寻 `apply job` 字段，确认耗时较长的 DDL 操作的 `start-ts`。
2. 修改 changefeed 配置，将上述 `start-ts` 添加到 `ignore-txn-start-ts` 配置项中。
3. 恢复被暂停的 changefeed。

> **注意：**
>
> 虽然将 changefeed 的 `start-ts` 设为报错时的 `checkpoint-ts` 值加上 1，然后重建任务也可以跳过该 DDL 语句，但同时会导致 TiCDC 丢失 `checkpointTs+1` 时刻对应的 DML 数据变更。严禁在生产环境执行这样的操作。

```shell
cdc cli changefeed remove --server=http://127.0.0.1:8300 --changefeed-id simple-replication-task
cdc cli changefeed create --server=http://127.0.0.1:8300 --sink-uri="mysql://root:123456@127.0.0.1:3306/" --changefeed-id="simple-replication-task" --sort-engine="unified" --start-ts 415241823337054210
```

## 使用 TiCDC 同步消息到 Kafka 时报错 `kafka: client has run out of available brokers to talk to: EOF`，该如何处理？

该问题通常是由于 TiCDC 与 Kafka 集群连接失败导致。你可以通过检查 Kafka 的日志以及网络状况来排查。一个常见的原因是在创建同步任务时没有指定正确的 `kafka-version` 参数，导致 TiCDC 内部的 Kafka client 在访问 Kafka server 时使用了错误的 Kafka API 版本。你可以通过配置 [`--sink-uri`](/ticdc/ticdc-sink-to-kafka.md#sink-uri-配置-kafka) 指定正确的 `kafka-version` 参数来修复。例如：

```shell
cdc cli changefeed create --server=http://127.0.0.1:8300 --sink-uri "kafka://127.0.0.1:9092/test?topic=test&protocol=open-protocol&kafka-version=2.4.0"
```
