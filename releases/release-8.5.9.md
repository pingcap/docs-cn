---
title: TiDB 8.5.9 Release Notes
summary: 了解 TiDB 8.5.9 中的功能特性、兼容性变更、改进和缺陷修复。
---

# TiDB 8.5.9 Release Notes

发布日期：202x 年 xx 月 xx 日

TiDB 版本：8.5.9

快速入口：[快速开始](https://docs.pingcap.com/tidb/v8.5/quick-start-with-tidb) | [生产环境部署](https://docs.pingcap.com/tidb/v8.5/production-deployment-using-tiup)

## 功能特性

### 性能

* 支持在创建索引时自动预切分 Region（实验特性） [#69399](https://github.com/pingcap/tidb/issues/69399) @[expxiaoli](https://github.com/expxiaoli) **tw@qiancai** **fd@expxiaoli** <!--2401--> <!-- doc pr: https://github.com/pingcap/docs/pull/24591 -->

    为大表添加索引时，你可以让 TiDB 根据索引前导列的统计信息自动确定 Region 切分边界。自动预切分既省去了手动指定切分边界的步骤，也有助于减少写入热点，尤其是在创建索引期间有并发 DML 操作时。

    要启用 Region 自动预切分，请在 `CREATE INDEX` 或 `ALTER TABLE ... ADD INDEX` 中指定 `PRE_SPLIT_REGIONS AUTO`。如果表或其统计信息不满足前提条件，或者预切分失败或超时，TiDB 仍会继续创建索引。

    启用快速索引创建时，TiDB 仅对用于记录并发 DML 变更的临时索引 Region 进行预切分。在此模式下，如果没有并发 DML 写入，预计预切分不会提升索引回填性能。

    从 v8.5.9 开始，`AUTO` 是非保留关键字。使用 `auto` 作为角色名时，需要用反引号将其括起来，例如 ``CREATE ROLE `auto`;``。

    更多信息，参见[文档](/sql-statements/sql-statement-add-index.md#automatic-region-pre-splitting)。

* 新增可选的 changefeed 级低延时性能模式（实验特性）[#5705](https://github.com/pingcap/ticdc/issues/5705) @[asddongmen](https://github.com/asddongmen) **tw@lilin90** **fd@ginkgoch** <!--2490-->

    TiCDC 现已支持 `performance-mode = "low-latency"`，可在复制链路中协调更高频率的调度，从而显著降低对延时敏感的下游消费者的 checkpoint-ts 延迟（测试显示提升 45–70%）。你可以在 changefeed 复制配置中设置该选项来启用此模式；默认的 `throughput` 模式保持不变，但启用低延时模式会带来适度更高的 CPU 开销。该开关目前为实验特性，未来版本中可能会发生变化。

    更多信息，参见[文档](https://docs.pingcap.com/zh/tidb/v8.5/ticdc-low-latency)。

### SQL

* 支持数据库级只读模式 [#62122](https://github.com/pingcap/tidb/issues/62122) @[expxiaoli](https://github.com/expxiaoli) **tw@qiancai** **fd@expxiaoli** <!--2259--> <!-- doc pr: https://github.com/pingcap/docs/pull/24769 -->

    你可以将单个数据库设为只读，同时让同一 TiDB 集群中的其他数据库保持可写。这样，在迁移切换、回滚或数据校验期间，你可以暂停应用对特定数据库的写入，而不影响对其他数据库的写入。

    要启用只读模式，请执行 `ALTER DATABASE ... READ ONLY = 1`。在此模式下，TiDB 会限制写入和大多数 DDL 操作，但允许普通查询。修改只读设置需要具备该数据库上的 `ALTER` 权限。

    启用只读模式时，TiDB 会等待访问过该数据库中表的现有事务结束，包括其他 TiDB 节点上的读事务。在继续执行切换或校验前，请等待该语句执行完成。要恢复写入，请执行 `ALTER DATABASE ... READ ONLY = 0`。

    启用该功能前，所有 TiDB 节点都必须支持此特性。被显式授予 `RESTRICTED_REPLICA_WRITER_ADMIN` 的用户可以绕过这些限制。通过 TiDB Lightning 进行的物理导入，以及已经开始执行的物理 `IMPORT INTO` 操作，仍然可以修改数据，因此需要单独控制。

    更多信息，参见[文档](/database-read-only.md)。

### 数据库运维

* 支持在使用 BR 恢复备份时指定新的数据库名或表名（实验特性） [#51711](https://github.com/pingcap/tidb/issues/51711) @[LykxSassinator](https://github.com/LykxSassinator) **tw@qiancai** **fd@ginkgoch** <!--2007--> <!-- doc pr: https://github.com/pingcap/docs-cn/pull/21936 -->

    使用 BR 恢复数据库或表时，你可以指定不同的名称。例如，你可以在保留原表的同时恢复该表的历史副本，用于比较数据或恢复误删的记录，而不影响原表。

    使用 `--rename` 选项指定数据库名或表名的映射关系，例如 `--rename 'source_db:target_db'` 或 `--rename 'source_db.orders:target_db.orders_backup'`。首次恢复前，请确保目标表不存在。此外，还需要指定 `--with-sys-table=false`，因为 `--rename` 不支持恢复系统表。

    该功能支持快照恢复和按时间点恢复 (PITR)，包括仅恢复日志。该功能不支持增量快照恢复。

    更多信息，参见[文档](/br/br-snapshot-manual.md)。

* 为 BR 快照备份引入仓库布局 (repository layout) [#67964](https://github.com/pingcap/tidb/issues/67964) @[YuJuncen](https://github.com/YuJuncen) **tw@lilin90** **fd@ginkgoch** <!--2491-->

    为 BR 和 Log-Backup 新增 repository 布局（`--storage-layout=repo`），通过重构 S3 路径，使用带 store-id 前缀的目录，从而启用 S3 自动分区，并解决大规模集群中的 503 Slow Down 限流问题。

    更多信息，参见[文档](https://docs.pingcap.com/zh/tidb/v8.5/br-snapshot-repository-layout)。

* 支持以 TOML 格式查询 TiCDC changefeed 的详细信息 [#4936](https://github.com/pingcap/ticdc/issues/4936) @[JesseZhuang](https://github.com/JesseZhuang) **tw@qiancai** **fd@ginkgoch** <!--2494--> <!-- doc pr: https://github.com/pingcap/docs/pull/24723 -->

    使用 [TiCDC 新架构](/ticdc/ticdc-architecture.md) 时，你可以通过 TiCDC Open API 以 TOML 格式查询 changefeed 的详细信息。这样，在创建新的 changefeed 时，你可以更方便地查看和复用现有 changefeed 的同步配置。

    调用 `GET /api/v2/changefeeds/{changefeed_id}` 时，将 `Accept` 请求头设为 `application/toml`，即可获取 TOML 格式的响应。`[config]` 表及其子表包含 changefeed 的配置信息。TiCDC 默认返回 JSON 格式的响应。

    更多信息，参见[文档](/ticdc/ticdc-open-api-v2.md#return-toml)。

### 可观测性

* 增强 statement summary 的聚合与持久化能力 [#67924](https://github.com/pingcap/tidb/issues/67924) @[nolouch](https://github.com/nolouch) **tw@lilin90** **fd@huoyao1125** <!--2470--> <!-- doc pr: https://github.com/pingcap/docs/pull/23001 -->

    <!-- WIP placeholder: Provide a concise overview of what the feature is, the value it offers to users, and include a brief sentence on how to use it effectively. If there are any particularly important aspects of this feature, be sure to mention them as well. -->

    更多信息，参见[文档](https://docs.pingcap.com/zh/tidb/v8.5/statement-summary-tables/#参数配置)。

* 支持在 Top SQL 中分别分析逻辑读、逻辑写和 RocksDB 块读取 [#19867](https://github.com/tikv/tikv/issues/19867) @[jiong-nba](https://github.com/jiong-nba) **tw@qiancai** **fd@huoyao1125** <!--2506--> <!-- doc pr: https://github.com/pingcap/docs/pull/23532, https://github.com/pingcap/docs/pull/23539 -->

    在 TiDB Dashboard 中，你可以使用 Top SQL 找出 TiKV 节点上读取数据最多、写入数据最多或触发 RocksDB 块读取次数最多的 SQL 语句。此前，Top SQL 将逻辑读写量合并排名，可能让你难以区分读密集型语句和写密集型语句。

    启用详细 TiKV I/O 维度后，Top SQL 会分别按 **Logical Read**（字节）、**Logical Write**（字节）和 **Read IOPS** 对 SQL 语句进行排名。这三个维度会取代原先合并的 **Logical IO** 维度。**Read IOPS** 统计前台 TiKV 请求触发的 RocksDB 块读取次数，并不代表底层存储设备的实际 IOPS。

    要使用这些维度，需要在所有 TiKV 节点上同时启用 TiKV 网络 I/O 采集和详细 TiKV I/O 维度。启用详细 I/O 维度会增加监控数据量和存储开销。

    更多信息，参见[文档](/dashboard/top-sql.md#optional-enable-detailed-tikv-io-dimensions)。

### 安全

* 支持列级数据脱敏策略 [#65744](https://github.com/pingcap/tidb/issues/65744) @[tiancaiamao](https://github.com/tiancaiamao) **tw@qiancai** **fd@expxiaoli** <!--2423--> <!-- doc pr: https://github.com/pingcap/docs/pull/24770 -->

    TiDB 现已支持列级脱敏策略，可根据当前用户或已激活的角色，控制敏感数据在查询结果中的显示方式。例如，你可以设置脱敏策略，让客服人员只能看到电话号码的后四位，而授权用户可以看到完整号码。

    TiDB 将脱敏策略应用于查询结果，不修改已存储的数据。普通的过滤、连接、分组和排序仍然使用原始值。操作限制默认关闭。如需限制某些写操作使用受保护列值的方式，请使用 `RESTRICT ON`。

    你可以使用 SQL 创建和管理脱敏策略。TiDB 还提供了四个内置脱敏函数 `MASK_FULL()`、`MASK_PARTIAL()`、`MASK_NULL()` 和 `MASK_DATE()`，分别用于对整个值脱敏、保留部分字符、返回 `NULL` 和对日期的组成部分进行脱敏。拥有策略管理权限并不意味着用户可以直接查看原始值，能否查看原始值仍由策略表达式决定。

    更多信息，参见[文档](/masking-policy.md)。

### 数据迁移

* Changefeed Debezium 协议支持在输出消息中携带 start_ts [#5904](https://github.com/pingcap/ticdc/issues/5904) @[ekexium](https://github.com/ekexium) **tw@lilin90** **fd@ginkgoch** <!--2483--> <!-- doc pr: https://github.com/pingcap/docs/pull/23614 -->

    TiCDC Debezium JSON DML 消息现在可以在携带 `commit_ts` 的同时携带源事务的 `start_ts`，从而为下游消费者提供一个稳定键，用于将变更事件与应用侧归因记录进行关联。你可以通过 sink URI 参数 `debezium-include-start-ts=true` 或 `[sink.debezium] include-start-ts = true` 启用该功能；出于兼容性考虑，该功能默认关闭。

    更多信息，参见[文档](https://docs.pingcap.com/zh/tidb/v8.5/ticdc-debezium/#包含事务开始-tso)。

* 支持使用 Dumpling 将数据导出为 Apache Parquet 文件 [#68069](https://github.com/pingcap/tidb/issues/68069) @[D3Hunter](https://github.com/D3Hunter) **tw@qiancai** **fd@alastori** <!--2504--> <!-- doc pr: https://github.com/pingcap/docs/pull/23933 -->

    你可以使用 Dumpling 将表数据直接导出为 Apache Parquet 文件，用于下游分析，无需先导出为 CSV 文件再单独转换为 Parquet。

    要以 Parquet 格式导出数据，请指定 `--filetype parquet`。Dumpling 会将表结构导出为 SQL 文件，并默认使用 Snappy 压缩 Parquet 文件。你可以使用 `--parquet-compress` 更改压缩算法或禁用压缩。

    要导入这些文件，请使用 TiDB Lightning v8.5.9 或更高版本。更早版本无法正确识别默认生成的压缩 Parquet 文件名。

    更多信息，参见[文档](/dumpling-overview.md#export-to-parquet-files)。

* 支持向 Kafka 同步较大的行变更，而无需提高批量编码阈值 [#1405](https://github.com/pingcap/ticdc/issues/1405) @[3AceShowHand](https://github.com/3AceShowHand) **tw@qiancai** **fd@ginkgoch** <!--2484-->  <!-- doc pr: https://github.com/pingcap/docs-cn/pull/21832 -->

    使用 [TiCDC 新架构](/ticdc/ticdc-architecture.md) 时，即使单条行变更编码后的消息超过 `max-message-bytes`，只要未超过 Kafka 的消息大小限制，TiCDC 仍可将其作为独立的 Kafka 消息发送。此前，消息超过 `max-message-bytes` 也会触发大消息处理，或在未配置大消息处理时导致同步失败。

    这样，你可以同步较大的行变更，同时保持较小行变更的批次大小不变。使用 Open Protocol 时，TiCDC 会取 `max-message-bytes` 和 Kafka 消息大小限制中的较小值作为批量编码阈值。

    请确保 changefeed 使用的 Kafka 账号能够读取 topic 和 broker 的消息大小配置。否则，TiCDC 会改用 `max-message-bytes` 作为本地消息大小限制。

    更多信息，参见[文档](/ticdc/ticdc-sink-to-kafka.md#kafka-消息大小限制)。

* 为 TiCDC Kafka sink 引入 Debezium Avro 协议 [#5476](https://github.com/pingcap/ticdc/issues/5476) @[wk989898](https://github.com/wk989898) **tw@lilin90** **fd@ginkgoch** <!--2480-->

    为 Kafka sink 新增 `debezium-avro` 协议，将 Debezium envelope 字段（before、after、source、op、ts_ms）与 Confluent Avro wire format 及 Schema Registry 集成结合起来，使使用基于 Debezium 的 Avro 生态的用户能够直接消费 TiCDC 数据。

    更多信息，参见[文档](link)。

* 支持对 TiCDC changefeed 进行事件级和列级过滤 [#5269](https://github.com/pingcap/ticdc/issues/5269) @[lidezhu](https://github.com/lidezhu) **tw@lilin90** **fd@ginkgoch** <!--2486--> <!-- doc pr: https://github.com/pingcap/docs/pull/23523 -->

    为 TiCDC Kafka Sink changefeed 新增按表配置的 column-selectors，支持 include/exclude 模式（例如 `a`、`*`、`!b`、`column*`），以便有选择地复制列，防止敏感或不需要的数据流入下游。未匹配的表保持当前行为不变。

    更多信息，参见[文档](/ticdc/ticdc-filter.md#event-filter-rules)。

* 支持为 TiCDC MySQL sink 可选启用单表事务顺序保证 [#12971](https://github.com/pingcap/tiflow/issues/12971) @[wk989898](https://github.com/wk989898) **tw@lilin90** **fd@ginkgoch** <!--2507-->

    TiCDC 现已为 MySQL-compatible sink 支持可选的 `txn-order-tables` 选项，可保证匹配表上的事务按上游提交顺序写入下游，从而让下游读取方获得一致的单表历史记录，不再需要自行实现排序或去重逻辑。你可以使用常规 table-filter 语法设置 `sink.mysql-config.txn-order-tables` 来选择表；该选项默认值为空，因此现有 changefeed 会保持当前行为。

    更多信息，参见[文档](link)。

## 兼容性变更

### 行为变更

- BR v4.0.8 及更早版本曾存在 GCS 路径问题：当备份地址为 `gcs://bucket/prefix`（末尾没有 `/`）时，`backupmeta` 会被写入 `gcs://bucket/prefixbackupmeta`，而 SST 文件位于 `gcs://bucket/prefix/` 下。该问题通过 [BR #647](https://github.com/pingcap/br/pull/647) 修复后，BR 又通过 [BR #677](https://github.com/pingcap/br/pull/677) 增加了旧备份路径兼容逻辑，在恢复时回退查找旧路径。详细背景见 [BR #675](https://github.com/pingcap/br/issues/675)。

  从 v8.5.9 开始，SQL `RESTORE` 仅查找 `<prefix>/backupmeta`，不再查找旧路径 `<prefix>backupmeta`。因此，如果旧备份中的对象名为 `<prefix>backupmeta`，执行 SQL `RESTORE` 时会因找不到 `backupmeta` 而报错 `ERROR 8125`。其中，`<prefix>` 指 bucket 内的对象前缀，例如上述地址中的 `prefix`。相关问题见 [TiDB #73047](https://github.com/pingcap/tidb/issues/73047)。

  如果需要恢复此类旧备份，建议使用保留该 workaround 且与目标 TiDB 版本兼容的较低版本 BR 完成恢复；也可以使用已修复上述 GCS path 问题的 BR，从源集群重新生成备份，再使用新版本恢复。如果只有旧备份，可以先使用兼容的 BR 将其恢复到兼容的 TiDB 集群，再使用已修复 GCS path 问题的 BR 重新备份。

### MySQL 兼容性

### 系统变量

| 变量名 | 变更类型 | 描述 |
|--------|------------------------------|------|
|  |  |  |
|  |  |  |
|  |  |  |

### 配置参数

| 配置文件或组件 | 配置参数 | 变更类型 | 描述 |
| -------- | -------- | -------- | -------- |
|  |  |  |  |
|  |  |  |  |
|  |  |  |  |

### 系统表

### 其他变更

## 改进

+ TiDB

    - (WIP) 改进索引选择和谓词下推 [#58361](https://github.com/pingcap/tidb/issues/58361) @[time-and-fate](https://github.com/time-and-fate) **tw@qiancai** **fd@zhaoshangzi** <!--2334-->
    - (WIP) 从 OR 条件中移除冗余谓词 [#58998](https://github.com/pingcap/tidb/issues/58998) @[time-and-fate](https://github.com/time-and-fate) **tw@qiancai** **fd@zhaoshangzi** <!--2333-->

## 缺陷修复