---
title: TiDB 8.5.9 Release Notes
summary: 了解 TiDB 8.5.9 版本的新功能、兼容性变更、改进提升，以及错误修复。
---

# TiDB 8.5.9 Release Notes

发布日期：2026 年 12 月 29 日

TiDB 版本：8.5.9

试用链接：[快速体验](https://docs.pingcap.com/zh/tidb/v8.5/quick-start-with-tidb) | [生产部署](https://docs.pingcap.com/zh/tidb/v8.5/production-deployment-using-tiup) | [下载离线包](https://pingkai.cn/download#tidb-community)

## 新功能

### 性能

* 支持在创建索引时自动预切分 Region（实验特性） [#69399](https://github.com/pingcap/tidb/issues/69399) @[expxiaoli](https://github.com/expxiaoli) **tw@qiancai** **fd@expxiaoli** <!--2401--> <!-- doc pr: https://github.com/pingcap/docs/pull/24591 -->

    为大表添加索引时，你可以让 TiDB 根据索引前导列的统计信息自动确定 Region 切分边界。自动预切分既省去了手动指定切分边界的步骤，也有助于减少写入热点，尤其是在创建索引期间有并发 DML 操作时。

    要启用 Region 自动预切分，请在 `CREATE INDEX` 或 `ALTER TABLE ... ADD INDEX` 中指定 `PRE_SPLIT_REGIONS AUTO`。如果表或其统计信息不满足前提条件，或者预切分失败或超时，TiDB 仍会继续创建索引。

    启用快速索引创建时，TiDB 仅对用于记录并发 DML 变更的临时索引 Region 进行预切分。在此模式下，如果没有并发 DML 写入，预计预切分不会提升索引回填性能。

    从 v8.5.9 开始，`AUTO` 是非保留关键字。使用 `auto` 作为角色名时，需要用反引号将其括起来，例如 ``CREATE ROLE `auto`;``。

    更多信息，请参考[用户文档](https://docs.pingcap.com/zh/tidb/v8.5/sql-statement-add-index#自动-region-预切分)。

* 新增可选的 changefeed 级低延时性能模式（实验特性）[#5705](https://github.com/pingcap/ticdc/issues/5705) @[asddongmen](https://github.com/asddongmen) **tw@lilin90** **fd@ginkgoch** <!--2490--> <!-- pr: https://github.com/pingcap/ticdc/pull/6393 -->

    使用 [TiCDC 新架构](https://docs.pingcap.com/zh/tidb/v8.5/ticdc-architecture) 时，你可以在 changefeed 配置中设置 `performance-mode = "low-latency"`，启用实验性的低延时模式。该模式可降低 checkpoint 延迟，但会增加 CPU 使用量。实际改善程度取决于工作负载。默认模式仍为 `"throughput"`。

    更多信息，请参考[用户文档](https://docs.pingcap.com/zh/tidb/v8.5/ticdc-low-latency)。

### SQL

* 支持数据库级只读模式 [#62122](https://github.com/pingcap/tidb/issues/62122) [#73642](https://github.com/pingcap/tidb/issues/73642) @[expxiaoli](https://github.com/expxiaoli) **tw@qiancai** **fd@expxiaoli** <!--2259--> <!-- doc pr: https://github.com/pingcap/docs/pull/24769 --> <!-- pr: https://github.com/pingcap/tidb/pull/73575 --> <!-- pr: https://github.com/pingcap/tidb/pull/73801 -->

    你可以将单个数据库设为只读，同时让同一 TiDB 集群中的其他数据库保持可写。这样，在迁移切换、回滚或数据校验期间，你可以暂停应用对特定数据库的写入，而不影响对其他数据库的写入。

    要启用只读模式，请执行 `ALTER DATABASE ... READ ONLY = 1`。在此模式下，TiDB 会限制写入和大多数 DDL 操作，但允许普通查询。修改只读设置需要具备该数据库上的 `ALTER` 权限。

    启用只读模式时，TiDB 会等待访问过该数据库中表的现有事务结束，包括其他 TiDB 节点上的读事务。在继续执行切换或校验前，请等待该语句执行完成。要恢复写入，请执行 `ALTER DATABASE ... READ ONLY = 0`。

    启用该功能前，所有 TiDB 节点都必须支持此特性。被显式授予 `RESTRICTED_REPLICA_WRITER_ADMIN` 的用户可以绕过这些限制。通过 TiDB Lightning 进行的物理导入，以及已经开始执行的物理 `IMPORT INTO` 操作，仍然可以修改数据，因此需要单独控制。

    更多信息，请参考[用户文档](https://docs.pingcap.com/zh/tidb/v8.5/database-read-only)。

### 数据库运维

* 支持在使用 BR 恢复备份时指定新的数据库名或表名（实验特性）[#51711](https://github.com/pingcap/tidb/issues/51711) [#65911](https://github.com/pingcap/tidb/issues/65911) @[LykxSassinator](https://github.com/LykxSassinator) **tw@qiancai** **fd@ginkgoch** <!--2007--> <!-- doc pr: https://github.com/pingcap/docs-cn/pull/21936 --> <!-- component: br --> <!-- pr: https://github.com/pingcap/tidb/pull/72580 --> <!-- exported-on-2026-12-14 -->

    使用 BR 恢复数据库或表时，你可以指定不同的名称。例如，你可以在保留原表的同时恢复该表的历史副本，用于比较数据或恢复误删的记录，而不影响原表。

    使用 `--rename` 选项指定数据库名或表名的映射关系，例如 `--rename 'source_db:target_db'` 或 `--rename 'source_db.orders:target_db.orders_backup'`。`--rename` 只修改目标名称，不限制恢复范围。如需只恢复部分数据库或表，请同时指定 `--filter`，例如 `--filter 'source_db.orders'`。首次恢复前，请确保所有待恢复的目标表均不存在。此外，还需要指定 `--with-sys-table=false`，因为 `--rename` 不支持恢复系统表。

    该功能支持快照恢复和按时间点恢复 (PITR)，包括仅恢复日志。该功能不支持增量快照恢复。BR 还可避免路由恢复时的恢复冲突和 checkpoint 不匹配。

    更多信息，请参考[用户文档](https://docs.pingcap.com/zh/tidb/v8.5/br-snapshot-manual)。

* 为 BR 快照备份引入仓库布局 (repository layout)（实验特性）[#67964](https://github.com/pingcap/tidb/issues/67964) @[YuJuncen](https://github.com/YuJuncen) **tw@lilin90** **fd@ginkgoch** <!--2491-->

    设置 `--storage-layout=repo` 后，你可以在同一存储路径下创建、恢复和管理多份快照备份。你可以使用 `br repo snapshot` 列出备份、查看备份元数据并删除指定备份。在多次备份中复用存储前缀，有助于降低向 Amazon S3 等对象存储写入大量数据时发生限流和超时的风险。

    你可以使用仓库中已完成的全量快照备份作为按时间点恢复 (PITR) 的基线。日志备份仍使用独立的存储路径。默认布局仍为 `legacy`。

    更多信息，请参考[用户文档](https://docs.pingcap.com/zh/tidb/v8.5/br-snapshot-repository-layout)。

* 支持以 TOML 格式查询 TiCDC changefeed 的详细信息 [#4936](https://github.com/pingcap/ticdc/issues/4936) @[asynccommit](https://github.com/asynccommit) **tw@qiancai** **fd@ginkgoch** <!--2494--> <!-- doc pr: https://github.com/pingcap/docs/pull/24723 --> <!-- pr: https://github.com/pingcap/ticdc/pull/6793 -->

    使用 [TiCDC 新架构](https://docs.pingcap.com/zh/tidb/v8.5/ticdc-architecture) 时，你可以通过 TiCDC Open API 以 TOML 格式查询 changefeed 的详细信息。这样，在创建新的 changefeed 时，你可以更方便地查看和复用现有 changefeed 的同步配置。

    调用 `GET /api/v2/changefeeds/{changefeed_id}` 时，将 `Accept` 请求头设为 `application/toml`，即可获取 TOML 格式的响应。`[config]` 表及其子表包含 changefeed 的配置信息。TiCDC 默认返回 JSON 格式的响应。

    更多信息，请参考[用户文档](https://docs.pingcap.com/zh/tidb/v8.5/ticdc-open-api-v2#返回-toml)。

### 可观测性

* 增强 statement summary 的聚合与持久化能力 [#67924](https://github.com/pingcap/tidb/issues/67924) @[nolouch](https://github.com/nolouch) **tw@lilin90** **fd@huoyao1125** <!--2470--> <!-- doc pr: https://github.com/pingcap/docs/pull/23001 --> <!-- pr: https://github.com/pingcap/tidb/pull/69129 -->

    从 v8.5.9 开始，TiDB 新增两个可手动启用的系统变量，以完善 statement summary 的记录。将 `tidb_stmt_summary_group_by_user` 设为 `ON`，可将不同用户执行的相同 SQL digest 分别聚合为独立记录，便于区分不同用户的查询性能。修改该变量会清空现有的内存 statement summary 数据，但不影响已持久化的历史记录。

    启用 [`tidb_stmt_summary_enable_persistent`](https://docs.pingcap.com/zh/tidb/v8.5/system-variables#tidb_stmt_summary_enable_persistent-从-v660-版本开始引入) 后，将 `tidb_stmt_summary_persist_evicted` 设为 `ON`，可将持久化 statement summary 中被 LRU 缓存驱逐的每条记录写入日志，并标记为 `"evicted": true`，避免丢失单条语句的详细信息。驱逐记录会异步写入，缓冲区满时可能被丢弃。statement summary 历史表不会返回这些记录。

    这两个变量默认均为 `OFF`。按用户分组可能增加内存使用，持久化驱逐记录可能增加日志量。TiDB 还新增了 statement summary 窗口记录和驱逐记录的监控指标，便于监控 statement summary 的记录情况。

    更多信息，请参考[用户文档](https://docs.pingcap.com/zh/tidb/v8.5/statement-summary-tables#参数配置)。

* 支持在 Top SQL 中分别分析逻辑读、逻辑写和 RocksDB 块读取 [#19867](https://github.com/tikv/tikv/issues/19867) [#1507](https://github.com/pingcap/kvproto/issues/1507) @[jiong-nba](https://github.com/jiong-nba) **tw@qiancai** **fd@huoyao1125** <!--2506--> <!-- doc pr: https://github.com/pingcap/docs/pull/23532, https://github.com/pingcap/docs/pull/23539 --> <!-- pr: https://github.com/tikv/tikv/pull/20047 --> <!-- pr: https://github.com/pingcap/kvproto/pull/1524 -->

    在 TiDB Dashboard 中，你可以使用 Top SQL 找出 TiKV 节点上读取数据最多、写入数据最多或触发 RocksDB 块读取次数最多的 SQL 语句。此前，Top SQL 将逻辑读写量合并排名，可能让你难以区分读密集型语句和写密集型语句。

    启用详细 TiKV I/O 维度后，Top SQL 会分别按 **Logical Read**（字节）、**Logical Write**（字节）和 **Read IOPS** 对 SQL 语句进行排名。这三个维度会取代原先合并的 **Logical IO** 维度。**Read IOPS** 统计前台 TiKV 请求触发的 RocksDB 块读取次数，并不代表底层存储设备的实际 IOPS。

    要使用这些维度，需要在所有 TiKV 节点上同时启用 TiKV 网络 I/O 采集和详细 TiKV I/O 维度。启用详细 I/O 维度会增加监控数据量和存储开销。

    更多信息，请参考[用户文档](https://docs.pingcap.com/zh/tidb/v8.5/top-sql#optional-enable-detailed-tikv-io-dimensions)。

### 安全

* 支持列级数据脱敏策略 [#65744](https://github.com/pingcap/tidb/issues/65744) [#67136](https://github.com/pingcap/tidb/issues/67136) [#73990](https://github.com/pingcap/tidb/issues/73990) [#73758](https://github.com/pingcap/tidb/issues/73758) @[tiancaiamao](https://github.com/tiancaiamao) @[expxiaoli](https://github.com/expxiaoli) @[qw4990](https://github.com/qw4990) **tw@qiancai** **fd@expxiaoli** <!--2423--> <!-- doc pr: https://github.com/pingcap/docs/pull/24770 --> <!-- pr: https://github.com/pingcap/tidb/pull/72854 --> <!-- pr: https://github.com/pingcap/tidb/pull/74059 --> <!-- pr: https://github.com/pingcap/tidb/pull/73759 -->

    TiDB 现已支持列级脱敏策略，可根据当前用户或已激活的角色，控制敏感数据在查询结果中的显示方式。例如，你可以设置脱敏策略，让客服人员只能看到电话号码的后四位，而授权用户可以看到完整号码。

    TiDB 将脱敏策略应用于查询结果，不修改已存储的数据。普通的过滤、连接、分组和排序仍然使用原始值。操作限制默认关闭。如需限制某些写操作使用受保护列值的方式，请使用 `RESTRICT ON`。

    你可以使用 SQL 创建和管理脱敏策略。TiDB 还提供了四个内置脱敏函数 `MASK_FULL()`、`MASK_PARTIAL()`、`MASK_NULL()` 和 `MASK_DATE()`，分别用于对整个值脱敏、保留部分字符、返回 `NULL` 和对日期的组成部分进行脱敏。拥有策略管理权限并不意味着用户可以直接查看原始值，能否查看原始值仍由策略表达式决定。

    更多信息，请参考[用户文档](https://docs.pingcap.com/zh/tidb/v8.5/column-masking-policy)。

### 数据迁移

* Changefeed Debezium 协议支持在输出消息中携带 `start_ts` [#5904](https://github.com/pingcap/ticdc/issues/5904) @[ekexium](https://github.com/ekexium) **tw@lilin90** **fd@ginkgoch** <!--2483--> <!-- doc pr: https://github.com/pingcap/docs/pull/23614 --> <!-- pr: https://github.com/pingcap/ticdc/pull/6039 -->

    使用 [TiCDC 新架构](https://docs.pingcap.com/zh/tidb/v8.5/ticdc-architecture) 时，你可以在 Debezium JSON DML 消息中同时携带 `source.start_ts` 和 `source.commit_ts`，以便将变更事件与应用记录关联起来。在 sink URI 中设置 `debezium-include-start-ts=true`，或在 changefeed 配置文件的 `[sink.debezium]` 下设置 `include-start-ts = true`，即可启用该选项。该选项默认关闭。

    更多信息，请参考[用户文档](https://docs.pingcap.com/zh/tidb/v8.5/ticdc-debezium#包含事务开始-tso)。

* 支持使用 Dumpling 将数据导出为 Apache Parquet 文件 [#68069](https://github.com/pingcap/tidb/issues/68069) @[D3Hunter](https://github.com/D3Hunter) **tw@qiancai** **fd@alastori** <!--2504--> <!-- doc pr: https://github.com/pingcap/docs/pull/23933 -->

    你可以使用 Dumpling 将表数据直接导出为 Apache Parquet 文件，用于下游分析，无需先导出为 CSV 文件再单独转换为 Parquet。

    要以 Parquet 格式导出数据，请指定 `--filetype parquet`。Dumpling 会将表结构导出为 SQL 文件，并默认使用 Snappy 压缩 Parquet 文件。你可以使用 `--parquet-compress` 更改压缩算法或禁用压缩。

    要导入这些文件，请使用 TiDB Lightning v8.5.9 或更高版本。更早版本无法正确识别默认生成的压缩 Parquet 文件名。

    更多信息，请参考[用户文档](https://docs.pingcap.com/zh/tidb/v8.5/dumpling-overview#导出为-parquet-文件)。

* 支持向 Kafka 同步较大的行变更，而无需提高批量编码阈值 [#1405](https://github.com/pingcap/ticdc/issues/1405) [#6513](https://github.com/pingcap/ticdc/issues/6513) @[3AceShowHand](https://github.com/3AceShowHand) **tw@qiancai** **fd@ginkgoch** <!--2484-->  <!-- doc pr: https://github.com/pingcap/docs-cn/pull/21832 --> <!-- pr: https://github.com/pingcap/ticdc/pull/6400 -->

    使用 [TiCDC 新架构](https://docs.pingcap.com/zh/tidb/v8.5/ticdc-architecture) 时，即使单条行变更编码后的消息超过 `max-message-bytes`，只要未超过 Kafka 的消息大小限制，TiCDC 仍可将其作为独立的 Kafka 消息发送。此前，消息超过 `max-message-bytes` 也会触发大消息处理，或在未配置大消息处理时导致同步失败。

    这样，你可以同步较大的行变更，同时保持较小行变更的批次大小不变。使用 Open Protocol 时，TiCDC 会取 `max-message-bytes` 和 Kafka 消息大小限制中的较小值作为批量编码阈值。

    请确保 changefeed 使用的 Kafka 账号能够读取 topic 和 broker 的消息大小配置。否则，TiCDC 会改用 `max-message-bytes` 作为本地消息大小限制。

    更多信息，请参考[用户文档](https://docs.pingcap.com/zh/tidb/v8.5/ticdc-sink-to-kafka#kafka-消息大小限制)。

* 为 TiCDC Kafka sink 引入 Debezium Avro 协议 [#5476](https://github.com/pingcap/ticdc/issues/5476) @[wk989898](https://github.com/wk989898) **tw@lilin90** **fd@ginkgoch** <!--2480--> <!-- pr: https://github.com/pingcap/ticdc/pull/5809 -->

    使用 [TiCDC 新架构](https://docs.pingcap.com/zh/tidb/v8.5/ticdc-architecture) 时，你可以为 Kafka sink 使用 `debezium-avro` 协议。该协议将 Debezium envelope 字段（`before`、`after`、`source`、`op` 和 `ts_ms`）与 Confluent Avro wire format 及 Schema Registry 集成结合起来，使现有的 Debezium Avro 消费者可以直接读取 TiCDC 事件。

    更多信息，请参考[用户文档](https://docs.pingcap.com/zh/tidb/v8.5/ticdc-debezium-avro-protocol)。

* 支持根据变更列过滤 Kafka `UPDATE` 事件 [#5269](https://github.com/pingcap/ticdc/issues/5269) @[lidezhu](https://github.com/lidezhu) **tw@lilin90** **fd@ginkgoch** <!--2486--> <!-- doc pr: https://github.com/pingcap/docs/pull/23523 --> <!-- pr: https://github.com/pingcap/ticdc/pull/6943 -->

    使用 [TiCDC 新架构](https://docs.pingcap.com/zh/tidb/v8.5/ticdc-architecture) 时，你可以为 Kafka changefeed 设置 `ignore-update-only-columns`，当只有列表中指定的非键列发生变化时，跳过整个 `UPDATE` 事件。如果事件修改了主键列、唯一键列或任何未列出的列，则仍会保留该事件。

    更多信息，请参考[用户文档](https://docs.pingcap.com/zh/tidb/v8.5/ticdc-changefeed-config/#ignore-update-only-columns-从-v859-版本开始引入)。

* 支持为 TiCDC MySQL sink 可选启用单表事务顺序保证 [#12971](https://github.com/pingcap/tiflow/issues/12971) [#12936](https://github.com/pingcap/tiflow/issues/12936) [#6827](https://github.com/pingcap/ticdc/issues/6827) @[wk989898](https://github.com/wk989898) **tw@lilin90** **fd@ginkgoch** <!--2507--> <!-- pr: https://github.com/pingcap/tiflow/pull/12990 --> <!-- pr: https://github.com/pingcap/ticdc/pull/6929 -->

    对于兼容 MySQL 的下游，可以设置 `sink.mysql-config.txn-order-tables`，在每张匹配的表内保留事务边界和上游提交顺序。该列表默认为空。如果规则匹配到正在同步的分区表，TiCDC 会拒绝该规则。恢复和回放语义保持不变。

    更多信息，请参考[用户文档](https://docs.pingcap.com/zh/tidb/v8.5/ticdc-changefeed-config#txn-order-tables-从-v859-版本开始引入)。

## 兼容性变更

> **注意：**
>
> 本节介绍从 v8.5.8 升级至当前版本 (v8.5.9) 时需要了解的兼容性变更。如果从更早的版本升级，还需要留意中间版本的兼容性变更。

### 行为变更

* SQL `RESTORE` 不再查找 GCS 上的旧路径 `<prefix>backupmeta` [#73047](https://github.com/pingcap/tidb/issues/73047) @[YuJuncen](https://github.com/YuJuncen) <!-- pr: https://github.com/pingcap/tidb/pull/72543 -->

    BR v4.0.8 及更早版本存在一个 GCS 路径问题：当备份地址为 `gcs://bucket/prefix`（末尾没有 `/`）时，`backupmeta` 会被写入 `gcs://bucket/prefixbackupmeta`，而 SST 文件位于 `gcs://bucket/prefix/` 下。该问题在 [BR #647](https://github.com/pingcap/br/pull/647) 中修复后，BR 又在 [BR #677](https://github.com/pingcap/br/pull/677) 中增加了旧备份路径的兼容逻辑，在恢复时回退查找旧路径。关于该问题的背景，参见 [BR #675](https://github.com/pingcap/br/issues/675)。

    从 v8.5.9 开始，SQL `RESTORE` 语句仅查找 `<prefix>/backupmeta`，不再查找旧路径 `<prefix>backupmeta`。因此，如果旧备份中的对象名为 `<prefix>backupmeta`，执行 `RESTORE` 语句会因找不到 `backupmeta` 而报错 `ERROR 8125`。这里 `<prefix>` 指 bucket 中的对象前缀，例如上述地址中的 `prefix`。

    如果需要恢复此类旧备份，建议使用保留该 workaround 且与目标 TiDB 版本兼容的较早版本 BR 完成恢复。也可以使用修复了上述 GCS 路径问题的 BR 版本从源集群重新生成备份，再使用新版本进行恢复。如果只有旧备份，可以先使用兼容的 BR 将其恢复到兼容的 TiDB 集群，再使用修复了 GCS 路径问题的 BR 版本重新备份。

* `UPPER()` 和 `LOWER()` 使用 Unicode 17 大小写映射 [#20340](https://github.com/tikv/tikv/issues/20340) @[YangKeao](https://github.com/YangKeao) <!-- component: tikv --> <!-- pr: https://github.com/tikv/tikv/pull/20335 --> <!-- exported-on-2026-12-14 -->

    从 v8.5.9 开始，TiDB 和 TiKV 的 `UPPER()` 和 `LOWER()` 使用 Unicode 17 大小写映射。部分字符的结果在升级后可能发生变化。例如，`UPPER('ƛ')` 现在返回 `Ƛ`。

    滚动升级期间，在 TiDB 中求值的表达式和下推到 TiKV 求值的表达式，在这些字符上可能返回不同的结果，直到两个组件都完成升级。

* 引入非保留关键字 `AUTO` [#69399](https://github.com/pingcap/tidb/issues/69399) @[expxiaoli](https://github.com/expxiaoli) <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22171/files --> <!-- pr: https://github.com/pingcap/tidb/pull/73106 -->

    从 v8.5.9 开始，为支持通过 `PRE_SPLIT_REGIONS AUTO` 自动预切分 Region，TiDB 引入非保留关键字 `AUTO`。使用 `AUTO` 作为角色名时，需要用反引号将其括起来，例如 ``CREATE ROLE `auto`;`` 或 ``SET ROLE `auto`;``。

    更多信息，参见[关键字](https://docs.pingcap.com/zh/tidb/v8.5/keywords)。

* 使用 `DEFAULT` 重置已持久化的 `ANALYZE` 配置 [#69853](https://github.com/pingcap/tidb/issues/69853) @[mjonss](https://github.com/mjonss) <!-- tw:qiancai; doc-pr: https://github.com/pingcap/docs/pull/24861/files --> <!-- pr: https://github.com/pingcap/tidb/pull/71689 -->

    由于每条 `ANALYZE` 语句只会覆盖其显式指定的配置，已持久化的配置会一直生效，直到被其他值替换。

    从 v8.5.9 开始，对于 `BUCKETS`、`TOPN`、`SAMPLES` 或 `SAMPLERATE`，你可以指定 `DEFAULT` 而不是数字，以重置已持久化的配置。当前的 `ANALYZE` 操作会使用系统默认值，相应的值会从 `mysql.analyze_options` 中清除，后续手动和自动执行的 `ANALYZE` 操作会重新使用系统默认值。

    如果 `ANALYZE` 配置持久化功能被禁用（`tidb_persist_analyze_options = OFF`），`DEFAULT` 只会让当前操作使用系统默认值，之前记录的配置保持不变。

    更多信息，参见[重置持久化的配置](https://docs.pingcap.com/zh/tidb/v8.5/statistics#重置持久化的配置)。

* PD 默认 store 限制的升级和降级注意事项 [#10898](https://github.com/tikv/pd/issues/10898) @[King-Dylan](https://github.com/King-Dylan) <!-- pr: https://github.com/tikv/pd/pull/11172 -->

    在升级到 v8.5.9 之前或升级期间，通过 PD Control 命令 `store limit all <limit>` 设置的默认 store 限制可能不会应用到升级后新增的 TiKV 节点。要确保这些限制对新增节点生效，请在所有 PD 节点及已部署的调度节点完成升级后，再次执行该命令。

    修改持久化默认 store 限制后，PD 和调度服务均不支持降级到尚未实现此功能的版本。

* 移除旧版 Cascades planner，忽略 `USE_CASCADES` Hint [#66613](https://github.com/pingcap/tidb/issues/66613) @[AilinKid](https://github.com/AilinKid) <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22237/files --> <!-- pr: https://github.com/pingcap/tidb/pull/71361 -->

    在 v8.5.0 至 v8.5.8 中，旧版 Cascades planner 为实验特性。从 v8.5.9 开始，TiDB 已移除该功能。包含 `USE_CASCADES(TRUE)` 或 `USE_CASCADES(FALSE)` 的 SQL 语句仍可执行，但 TiDB 会忽略该 Hint。

    更多信息，请参考[用户文档](https://docs.pingcap.com/zh/tidb/v8.5/optimizer-hints#use_cascadesboolean_value)。

* `FLUSH STATUS` 支持清零当前会话的 Key 检查计数 [#66925](https://github.com/pingcap/tidb/issues/66925) @[Tema](https://github.com/Tema) <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22181/files; doc-pr: https://github.com/pingcap/docs/pull/24867/files --> <!-- pr: https://github.com/pingcap/tidb/pull/72494 -->

    在 v8.5.8 及更早版本中，执行 `FLUSH STATUS` 不会重置任何状态变量。从 v8.5.9 开始，该语句将当前会话中状态变量 `tidb_keys_examined` 的值重置为 `0`，但不会改变 `tidb_max_keys_read` 的设置。执行 `FLUSH STATUS` 需要 `RELOAD` 权限。

    更多信息，请参考[用户文档](https://docs.pingcap.com/zh/tidb/v8.5/sql-statement-flush-status)。

### MySQL 兼容性

* 引入索引级 `PRE_SPLIT_REGIONS` 选项 [#69399](https://github.com/pingcap/tidb/issues/69399) @[expxiaoli](https://github.com/expxiaoli) <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22171/files --> <!-- pr: https://github.com/pingcap/tidb/pull/73106 -->

    为支持在索引回填开始前将索引键范围切分为多个 Region，以减少写入热点，TiDB 引入索引级 `PRE_SPLIT_REGIONS` 选项（包括 `AUTO`）。该选项是 TiDB 对 MySQL 语法的扩展。该索引级选项不同于 `CREATE TABLE` 中的表级 `PRE_SPLIT_REGIONS` 选项。

    更多信息，参见 [Region 预切分](https://docs.pingcap.com/zh/tidb/v8.5/sql-statement-add-index#region-预切分)。

* 数据库级只读模式会限制本地临时表 [#62122](https://github.com/pingcap/tidb/issues/62122) @[expxiaoli](https://github.com/expxiaoli) <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22226/files --> <!-- pr: https://github.com/pingcap/tidb/pull/73575 -->

    `ALTER DATABASE` 中的 `READ ONLY` 选项支持 `0`、`1` 和 `DEFAULT`，与 MySQL 8.0 一致。但是，TiDB 还会限制只读数据库中的本地临时表，并且可能在 `PREPARE` 期间拒绝写语句。对受限的写操作执行 `EXPLAIN` 也可能返回错误 `3989`。

    要绕过数据库级只读限制，必须直接为用户授予 `RESTRICTED_REPLICA_WRITER_ADMIN`，或通过其当前激活的角色授予。仅有 `SUPER` 权限无法绕过这些限制。

    更多信息，参见[数据库级只读模式](https://docs.pingcap.com/zh/tidb/v8.5/database-read-only#兼容性和限制)。

* 引入脱敏策略语句 [#65744](https://github.com/pingcap/tidb/issues/65744) @[expxiaoli](https://github.com/expxiaoli) <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22220/files --> <!-- pr: https://github.com/pingcap/tidb/pull/72854 -->

    为控制敏感列值在查询结果中的显示方式，TiDB 引入 `CREATE MASKING POLICY`、`ALTER TABLE` 的脱敏策略子句以及 `SHOW MASKING POLICIES`。这些语句和子句是 TiDB 对 MySQL 语法的扩展。

    `SHOW CREATE TABLE` 会为每个带脱敏策略的列添加 SQL 注释，注释中显示策略名称和状态。回放返回的 `CREATE TABLE` 语句重建表时不会包含脱敏策略，需要单独使用策略 DDL 重新创建。

    更多信息，参见[脱敏策略注释](https://docs.pingcap.com/zh/tidb/v8.5/sql-statement-show-create-table#脱敏策略注释)。

### 系统变量

| 变量名 | 修改类型 | 描述 |
|--------|------------------------------|------|
| [`tidb_enable_cascades_planner`](https://docs.pingcap.com/zh/tidb/v8.5/system-variables#tidb_enable_cascades_planner) | 废弃 | 从 v8.5.9 开始废弃。执行 `SET tidb_enable_cascades_planner = ON` 仍会成功，但 TiDB 会返回废弃警告，该变量的会话值和全局值始终为 `OFF`。你也无法通过 `SET_VAR` Hint 启用旧版 Cascades planner。 <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22237/files --> |
| [`tidb_redact_log`](https://docs.pingcap.com/zh/tidb/v8.5/system-variables#tidb_redact_log) | 修改 | 对于新建集群，默认值从 `OFF` 修改为 `ON`。该变量用于控制在记录 TiDB 日志和慢查询日志时，是否对 SQL 语句中的用户信息进行脱敏。从早期版本升级到当前版本时，该变量的持久化值保持不变，例如，升级前 `tidb_redact_log` 为 `OFF`，升级后仍为 `OFF`。 <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22185/files --> |
| [`tidb_wait_split_region_timeout`](https://docs.pingcap.com/zh/tidb/v8.5/system-variables#tidb_wait_split_region_timeout) | 修改 | 从 v8.5.9 开始，TiDB 还使用该变量计算 `PRE_SPLIT_REGIONS AUTO` 的时间预算。同一 DDL 任务中的所有 `AUTO` 索引默认共享 330 秒，包括 DDL worker 内部会话中该变量的值（默认 300 秒）和为加载统计信息固定预留的 30 秒。在提交 `ADD INDEX` 或 `CREATE INDEX` 的会话中修改该变量不会影响此预算。 <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22171/files --> |
| [`tidb_enable_adaptive_limit_scan`](https://docs.pingcap.com/zh/tidb/v8.5/system-variables#tidb_enable_adaptive_limit_scan-从-v859-版本开始引入) | 新增 | 用于控制是否对部分有序 `LIMIT` 查询启用自适应准入控制。启用后，TiDB 会根据查询仍需处理的行数动态调整扫描工作量，以减少不必要的资源消耗。新建集群的默认值为 `ON`。升级时保留原有值，如果此前未设置则设为 `OFF`。 <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22193/files --> |
| [`tidb_enable_connection_event_log`](https://docs.pingcap.com/zh/tidb/v8.5/system-variables#tidb_enable_connection_event_log-从-v859-版本开始引入) | 新增 | 用于控制 TiDB 是否将客户端成功登录和通过 `COM_QUIT` 命令断开连接的事件写入 TiDB 日志。默认值为 `OFF`。如果客户端频繁建立和关闭连接，启用该变量可能会产生大量日志。 <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22215/files --> |
| [`tidb_max_keys_read`](https://docs.pingcap.com/zh/tidb/v8.5/system-variables#tidb_max_keys_read-从-v859-版本开始引入) | 新增 | 限制单条 `SELECT` 语句通过 Coprocessor 请求读取的 Key 数量。默认值为 `0`，表示不限制。 <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22181/files; doc-pr: https://github.com/pingcap/docs/pull/24867/files --> |
| [`tidb_stmt_summary_group_by_user`](https://docs.pingcap.com/zh/tidb/v8.5/system-variables#tidb_stmt_summary_group_by_user) | 新增 | 用于控制是否将执行 SQL 语句的用户纳入 statement summary 表的聚合维度。在 TiDB Self-Managed 中，默认值为 `OFF`。修改该变量会清空内存中的 statement summary 数据，但不影响已持久化到磁盘的历史数据。启用后，随着同一 SQL digest 对应的执行用户增多，statement summary 记录数可能会增加，从而占用更多内存。 <!-- tw:lilin90; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/21694/files --> <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/21694/files --> |
| [`tidb_stmt_summary_persist_evicted`](https://docs.pingcap.com/zh/tidb/v8.5/system-variables#tidb_stmt_summary_persist_evicted) | 新增 | 用于控制启用 statement summary 持久化后，是否将 LRU 驱逐的每条记录异步写入 statement summary 日志。默认值为 `OFF`。 <!-- tw:lilin90; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/21694/files --> <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/21694/files --> |

### 状态变量

| 变量名 | 修改类型 | 描述 |
|--------|------------------------------|------|
| [`tidb_keys_examined`](https://docs.pingcap.com/zh/tidb/v8.5/status-variables#tidb_keys_examined-从-v859-版本开始引入) | 新增 | 用于记录当前会话中通过 Coprocessor 请求累计检查的 Key 数量。 <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22181/files; doc-pr: https://github.com/pingcap/docs/pull/24867/files --> |

### 配置参数

| 配置文件或组件 | 配置项 | 修改类型 | 描述 |
| -------- | -------- | -------- | -------- |
| TiKV | [`gc.auto-compaction.bottommost-level-force`](https://docs.pingcap.com/zh/tidb/v8.5/tikv-configuration-file#bottommost-level-force-从-v757-和-v854-版本开始引入) | 修改 | 从 v8.5.9 开始，当 `gc.auto-compaction.redundant-bytes-threshold` 大于 `0` 且 Region 的预估可回收空间达到该阈值时，即使此配置项为 `false`，TiKV 仍会在自动 compaction 时强制对 RocksDB 最底层文件进行 compaction。默认值仍为 `false`。 <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22217/files --> |
| TiKV | [`security.redact-info-log`](https://docs.pingcap.com/zh/tidb/v8.5/tikv-configuration-file#redact-info-log-从-v408-版本开始引入) | 修改 | 默认值从 `false` 修改为 `true`。未设置该配置项时，TiKV 默认启用日志脱敏，升级后同样生效。从 v8.5.9 开始支持在线修改该配置项。在线修改可能会将该值持久化为字符串 `"true"` 或 `"false"`，导致 TiKV v8.5.8 及更早的 v8.5 版本无法启动。 <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22185/files --> |
| TiKV | [`gc.auto-compaction.redundant-bytes-threshold`](https://docs.pingcap.com/zh/tidb/v8.5/tikv-configuration-file#redundant-bytes-threshold-从-v859-版本开始引入) | 新增 | 用于指定单个 Region 的预估可回收空间阈值，默认值为 `"384MiB"`，支持在线修改。 <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22217/files --> |
| TiKV | [`import.use-direct-io-for-ingest`](https://docs.pingcap.com/zh/tidb/v8.5/tikv-configuration-file#use-direct-io-for-ingest-从-v859-版本开始引入) | 新增 | 用于控制 TiKV 在 DDL 数据导入时是否使用直接 I/O，默认值为 `false`。 <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22217/files --> |
| TiKV | [`resource-metering.enable-detailed-io-collection`](https://docs.pingcap.com/zh/tidb/v8.5/tikv-configuration-file#enable-detailed-io-collection) | 新增 | 用于控制是否为 Top SQL 启用 TiKV 详细 I/O 维度，默认值为 `false`。该配置项仅在同时启用 `resource-metering.enable-network-io-collection` 时生效。 <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22216/files --> |
| PD | [`security.redact-info-log`](https://docs.pingcap.com/zh/tidb/v8.5/pd-configuration-file#redact-info-log-从-v50-版本开始引入) | 修改 | 默认值从 `false` 修改为 `true`。未设置该配置项时，PD 默认启用日志脱敏，升级后同样生效。如需保留未脱敏的日志，请将该配置项设为 `false`。该配置项不支持在线修改，修改后需重启 PD。 <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22185/files --> |
| TiFlash | [`security.redact-info-log`](https://docs.pingcap.com/zh/tidb/v8.5/tiflash-configuration#配置文件-tiflash-learnertoml) | 修改 | `tiflash-learner.toml` 中的默认值从 `false` 修改为 `true`。未设置该配置项时，升级后也会默认启用日志脱敏。如需保留未脱敏的 learner 日志，请将该配置项设为 `false` 或 `"off"`。修改后需重启 TiFlash。 <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22185/files --> |
| TiFlash | [`security.redact_info_log`](https://docs.pingcap.com/zh/tidb/v8.5/tiflash-configuration#配置文件-tiflashtoml) | 修改 | `tiflash.toml` 中的默认值从 `false` 修改为 `true`。未设置该配置项时，升级后也会默认启用日志脱敏。如需保留未脱敏的 server 日志，请将该配置项设为 `false` 或 `"off"`。修改后需重启 TiFlash。 <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22185/files --> |
| DM | [`redact-info-log`](https://docs.pingcap.com/zh/tidb/v8.5/dm-worker-configuration-file#redact-info-log-从-v859-和-v900-版本开始引入) | 新增 | 用于控制是否启用日志脱敏，默认值为 `true`。启用后，DM-worker 会将日志中的敏感信息（包括详细的查询参数）替换为 `?`。如需禁用日志脱敏，请将该配置项设为 `false` 或指定 `--redact-info-log=false`。 <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22185/files --> |
| BR | [`--use-checkpoint`](https://docs.pingcap.com/zh/tidb/v8.5/br-snapshot-repository-layout) | 修改 | 新增对仓库布局快照备份的续传支持，默认值为 `true`。BR 会使用原 backup ID 和快照时间点续传唯一匹配的未完成备份。 <!-- tw:lilin90; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22154/files --> |
| BR | [`--yes`](https://docs.pingcap.com/zh/tidb/v8.5/br-snapshot-repository-layout) | 修改 | 新增对仓库布局操作的支持，可跳过快照备份续传或执行 `br repo snapshot delete` 时的交互式确认。默认值仍为 `false`。 <!-- tw:lilin90; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22154/files --> |
| BR | [`--backup-id`](https://docs.pingcap.com/zh/tidb/v8.5/br-snapshot-repository-layout) | 新增 | 用于指定仓库中快照备份的十进制 backup ID。采用仓库布局时，恢复、中止、校验备份以及执行 `br repo snapshot get` 和 `br repo snapshot delete` 都必须指定该参数。 <!-- tw:lilin90; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22154/files --> |
| BR | [`--rename`](https://docs.pingcap.com/zh/tidb/v8.5/br-snapshot-manual#恢复到不同的库表名) | 新增 | 用于在恢复时将备份中的数据库和表映射到不同的目标库名和表名（实验特性）。首次恢复前，目标表必须不存在，否则即使目标表为空，恢复也会因表冲突而失败。使用 `--rename` 时必须设置 `--with-sys-table=false`，且不能同时使用 `--no-schema`。 <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22219/files --> |
| BR | [`--s3.sse-kms-context`](https://docs.pingcap.com/zh/tidb/v8.5/encryption-at-rest#br-s3-服务端加密) | 新增 | 用于指定自定义 AWS KMS 加密上下文，需配合 `--s3.sse aws:kms` 或 `--s3.sse aws:kms:dsse` 使用。取值为 UTF-8 编码的 JSON 对象，键名必须唯一，值必须为字符串。 <!-- tw:lilin90; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22198/files --> |
| BR | [`--storage-layout`](https://docs.pingcap.com/zh/tidb/v8.5/br-snapshot-repository-layout) | 新增 | 用于指定快照备份的存储布局，默认值为 `legacy`（传统布局），现有脚本仍使用该布局。使用实验性的 `repo`（仓库布局）时，请使用 v8.5.9 或更高版本的 BR，且不要在同一存储路径下混用传统备份和仓库数据。 <!-- tw:lilin90; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22154/files --> |
| BR | [`--view`](https://docs.pingcap.com/zh/tidb/v8.5/br-snapshot-repository-layout) | 新增 | 用于指定 `br repo snapshot get` 的元数据输出视图，默认值为 `basic`，也可选择 `tables` 或 `files`。 <!-- tw:lilin90; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22154/files --> |
| TiCDC | [`avro-bigint-unsigned-handling-mode`](https://docs.pingcap.com/zh/tidb/v8.5/ticdc-debezium-avro-protocol#配置) | 修改 | 新增对 `debezium-avro` 协议的支持，用于指定 Avro 如何处理 `BIGINT UNSIGNED` 字段。默认值仍为 `long`。 <!-- tw:lilin90; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22169/files --> |
| TiCDC | [`avro-decimal-handling-mode`](https://docs.pingcap.com/zh/tidb/v8.5/ticdc-debezium-avro-protocol#配置) | 修改 | 新增对 `debezium-avro` 协议的支持，用于指定 Avro 如何处理 `DECIMAL` 字段。默认值仍为 `precise`。 <!-- tw:lilin90; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22169/files --> |
| TiCDC | [`max-message-bytes`](https://docs.pingcap.com/zh/tidb/v8.5/ticdc-sink-to-kafka#kafka-消息大小限制) | 修改 | 从 v8.5.9 开始，TiCDC 新架构取该值与 Kafka 消息大小限制中的较小值作为 Open Protocol 批量编码阈值。单条行变更编码后的消息可以超过该阈值，但不能超过 Kafka 消息大小限制。默认值仍为 `10 MB`。 <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/21832/files --> |
| TiCDC | [`protocol`](https://docs.pingcap.com/zh/tidb/v8.5/ticdc-debezium-avro-protocol#配置) | 修改 | 使用 TiCDC 新架构的 Kafka sink 新增 `debezium-avro` 选项。使用 Debezium Avro 时，需指定 Schema Registry 端点。 <!-- tw:lilin90; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22169/files --> |
| TiCDC | [`security.redact-info-log`](https://docs.pingcap.com/zh/tidb/v8.5/ticdc-server-config#redact-info-log-从-v856-版本开始引入) | 修改 | 默认值从 `false` 修改为 `true`。仅 TiCDC 新架构支持日志脱敏，未设置该配置项时，升级后也会默认启用日志脱敏。如需保留未脱敏的日志，请将该配置项设为 `false`。修改后需重启 TiCDC。 <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22185/files --> |
| TiCDC | [`sink.encoder-concurrency`](https://docs.pingcap.com/zh/tidb/v8.5/ticdc-changefeed-config#encoder-concurrency) | 修改 | 从 v8.5.9 开始，对于 TiCDC 新架构的存储服务下游，编码器线程数由该配置项指定，默认值为 `32`，此前固定为 `8`。已有存储服务任务未设置该配置项或将其设为 `0` 时，仍使用 `8` 个编码器线程。 <!-- tw:lilin90; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22194/files --> |
| TiCDC | [`filter.event-filters.ignore-update-only-columns`](https://docs.pingcap.com/zh/tidb/v8.5/ticdc-changefeed-config#ignore-update-only-columns-从-v859-版本开始引入) | 新增 | 用于指定一组列名，仅对 Kafka 下游生效。对于匹配 `matcher` 的表，如果 `UPDATE` 事件中值发生变化的列都在列表中，且不包含主键列或唯一键列，TiCDC 会过滤掉该事件。 <!-- tw:lilin90; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22182/files --> |
| TiCDC | [`performance-mode`](https://docs.pingcap.com/zh/tidb/v8.5/ticdc-changefeed-config#performance-mode) | 新增 | 用于单独指定每个 changefeed 的性能模式，仅 TiCDC 新架构支持该配置项。默认值为 `"throughput"`。设为 `"low-latency"` 可启用实验性的低延时模式，但会增加 CPU 开销。 <!-- tw:lilin90; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22199/files --> |
| TiCDC | [`redo apply --config`](https://docs.pingcap.com/zh/tidb/v8.5/ticdc-sink-to-mysql#灾难场景的最终一致性复制) | 新增 | 用于指定 `cdc redo apply` 使用的 changefeed 配置文件（TOML 格式），以读取 `sink` 和 `case-sensitive` 配置。回放早期版本生成的 redo 日志前，请移除配置文件中的 `sink.mysql-config.txn-order-tables` 规则。 <!-- tw:lilin90; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22196/files --> |
| TiCDC | [`sink.debezium.include-start-ts`](https://docs.pingcap.com/zh/tidb/v8.5/ticdc-debezium#包含事务开始-tso) | 新增 | 用于控制 Debezium JSON DML 消息是否包含 `source.start_ts`（源事务的原始 PD TSO），默认值为 `false`。仅 TiCDC 新架构中使用 `protocol = "debezium"` 的 MQ sink 支持该配置项。 <!-- tw:lilin90; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22183/files --> |
| TiCDC | [`sink.mysql-config.txn-order-tables`](https://docs.pingcap.com/zh/tidb/v8.5/ticdc-changefeed-config#txn-order-tables-从-v859-版本开始引入) | 新增 | 用于指定需要按上游事务提交顺序同步的表，默认值为 `[]`，表示不启用该功能。TiCDC 新老架构均支持对 MySQL 兼容下游启用该功能。匹配的表不能是分区表，也不能是已拆分到多个节点的表，且必须将 `scheduler.enable-table-across-nodes` 设为 `false`。 <!-- tw:lilin90; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22196/files --> |
| TiCDC | [`sink.simple.include-start-ts`](https://docs.pingcap.com/zh/tidb/v8.5/ticdc-simple-protocol#包含事务开始-tso) | 新增 | 用于控制 Simple JSON DML 消息是否包含顶层字段 `startTs`（源事务的原始 PD TSO），默认值为 `false`。仅 TiCDC 新架构中使用 `protocol = "simple"` 和 JSON 编码的 MQ sink 支持该配置项。 <!-- tw:lilin90; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22183/files --> |
| TiDB Lightning | [`security.redact-info-log`](https://docs.pingcap.com/zh/tidb/v8.5/tidb-lightning-configuration#redact-info-log) | 修改 | 默认值从 `false` 修改为 `true`。如果全局配置中未设置该配置项，也未显式指定 `--redact-info-log`，则默认启用日志脱敏，升级后同样生效。显式指定的命令行参数值现在会覆盖全局配置文件中的设置。 <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22185/files --> |
| Dumpling | [`--filetype`](https://docs.pingcap.com/zh/tidb/v8.5/dumpling-overview#导出为-parquet-文件) | 修改 | 新增导出文件类型 `parquet`，默认值仍为 `sql`。如需导入这些 Parquet 文件，请使用 v8.5 系列中 v8.5.9 或更高版本的 TiDB Lightning。更早版本无法正确识别默认生成的压缩 Parquet 文件名。 <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22222/files --> |
| Dumpling | [`--parquet-compress`](https://docs.pingcap.com/zh/tidb/v8.5/dumpling-overview#dumpling-主要选项表) | 新增 | 用于指定 Parquet 文件的压缩算法，支持 `no-compression`、`snappy`、`gzip` 和 `zstd`。默认值为 `snappy`。 <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22222/files --> |
| Dumpling | [`--parquet-page-size`](https://docs.pingcap.com/zh/tidb/v8.5/dumpling-overview#dumpling-主要选项表) | 新增 | 用于指定 Parquet 文件的目标数据页大小。默认值为 `1MiB`。 <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22222/files --> |
| Dumpling | [`--parquet-row-group-size`](https://docs.pingcap.com/zh/tidb/v8.5/dumpling-overview#dumpling-主要选项表) | 新增 | 用于指定 Parquet 文件的行组刷新阈值，默认值为 `120MiB`。 <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22222/files --> |
| sync-diff-inspector | [`redact-info-log`](https://docs.pingcap.com/zh/tidb/v8.5/sync-diff-inspector-overview#日志脱敏-v859-和-v900-新增) | 新增 | 用于控制是否启用日志脱敏，默认启用。发送到数据库的查询、checkpoint 和生成的修复 SQL 均保留原始值。早期版本无法识别该配置项。 <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22185/files --> |

### 系统表

* 新增 `INFORMATION_SCHEMA.SCHEMATA_EXTENSIONS` [#62122](https://github.com/pingcap/tidb/issues/62122) @[expxiaoli](https://github.com/expxiaoli) <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22226/files --> <!-- pr: https://github.com/pingcap/tidb/pull/73575 -->

    新增 `INFORMATION_SCHEMA.SCHEMATA_EXTENSIONS` 表，用于查看哪些数据库启用了数据库级只读模式。该表仅列出当前用户可见的数据库。如果数据库为只读，`OPTIONS` 列的值为 `READ ONLY=1`；如果数据库可写，该列的值为空字符串。

    更多信息，参见 [SCHEMATA_EXTENSIONS](https://docs.pingcap.com/zh/tidb/v8.5/information-schema-schemata-extensions)。

* 新增 `mysql.tidb_masking_policy` [#65744](https://github.com/pingcap/tidb/issues/65744) @[expxiaoli](https://github.com/expxiaoli) <!-- tw:qiancai; docs-cn-pr: https://github.com/pingcap/docs-cn/pull/22220/files --> <!-- pr: https://github.com/pingcap/tidb/pull/72854 -->

    新增 `mysql.tidb_masking_policy` 表，用于存储脱敏策略的定义和列绑定，包括脱敏表达式、操作限制和策略状态。记录中引用了表和列的 ID，而这些 ID 在恢复过程中可能发生变化，直接复制该表中的行无法保留这些绑定关系。

    更多信息，参见[脱敏策略系统表](https://docs.pingcap.com/zh/tidb/v8.5/mysql-schema#脱敏策略系统表)。

## 改进提升

+ TiDB

    - 将 `ALTER DATABASE` 语句纳入关键操作日志，与其他数据库级 DDL 操作保持一致 [#69847](https://github.com/pingcap/tidb/issues/69847) @[gengliqi](https://github.com/gengliqi) <!-- component: ddl --> <!-- pr: https://github.com/pingcap/tidb/pull/69866 --> <!-- exported-on-2026-12-14 -->
    - 新增全局系统变量 `tidb_enable_connection_event_log`，用于控制是否记录客户端成功登录和主动断开连接的事件，默认关闭 [#69846](https://github.com/pingcap/tidb/issues/69846) @[gengliqi](https://github.com/gengliqi) <!-- component: sql-infra --> <!-- pr: https://github.com/pingcap/tidb/pull/69866 --> <!-- exported-on-2026-12-14 -->
    - 减少在线 DDL 重组操作（如 `ADD INDEX`）对 TiKV block cache 的污染：重组 coprocessor 扫描时跳过 block cache 填充 [#69875](https://github.com/pingcap/tidb/issues/69875) @[wjhuang2016](https://github.com/wjhuang2016) <!-- component: ddl --> <!-- pr: https://github.com/pingcap/tidb/pull/73402 --> <!-- exported-on-2026-12-14 -->
    - 改进分布式 local-sort `ADD INDEX`：在本地排序开始前检查各参与 TiDB 节点的磁盘空间，并在空间不足时报告受影响的节点 [#68293](https://github.com/pingcap/tidb/issues/68293) @[expxiaoli](https://github.com/expxiaoli) <!-- component: ddl --> <!-- pr: https://github.com/pingcap/tidb/pull/70778 --> <!-- exported-on-2026-12-14 -->
    - 提升 Top SQL By Query 在分析大量 SQL 语句和执行计划时的性能和稳定性，并减少请求取消后不必要的资源占用 [#372](https://github.com/pingcap/ng-monitoring/issues/372) [#421](https://github.com/pingcap/ng-monitoring/issues/421) @[jiong-nba](https://github.com/jiong-nba) <!-- component: ng-monitoring --> <!-- pr: https://github.com/pingcap/ng-monitoring/pull/376 --> <!-- exported-on-2026-12-14 --> <!-- pr: https://github.com/pingcap/ng-monitoring/pull/439 -->
    - 支持按详细的 I/O 维度（包括 `logical_read`、`logical_write` 和 `block_read`）对 TopSQL 汇总结果排序，同时保持与现有 `logical_io`、`order_by` 和旧版 `orderBy` 参数的兼容性 [#356](https://github.com/pingcap/ng-monitoring/issues/356) [#448](https://github.com/pingcap/ng-monitoring/issues/448) @[jiong-nba](https://github.com/jiong-nba) <!-- component: ng-monitoring --> <!-- pr: https://github.com/pingcap/ng-monitoring/pull/362 --> <!-- exported-on-2026-12-14 --> <!-- pr: https://github.com/pingcap/ng-monitoring/pull/450 -->
    - 提升仅查询部分列时持久化 `STATEMENTS_SUMMARY_HISTORY` 的查询性能，减少不必要的 SQL 和执行计划文本解码 [#71814](https://github.com/pingcap/tidb/issues/71814) @[jiong-nba](https://github.com/jiong-nba) <!-- component: observability --> <!-- pr: https://github.com/pingcap/tidb/pull/72556 --> <!-- pr: https://github.com/pingcap/tidb/pull/72531 --> <!-- exported-on-2026-12-14 -->
    - 优化 statement summary 历史记录查找，减少根据 SQL digest 查找时不必要的扫描和解码开销，提升持久化 statement summary 数据的查询性能 [#71452](https://github.com/pingcap/tidb/issues/71452) @[jiong-nba](https://github.com/jiong-nba) <!-- component: observability, execution --> <!-- pr: https://github.com/pingcap/tidb/pull/72531 --> <!-- pr: https://github.com/pingcap/tidb/pull/72528 --> <!-- exported-on-2026-12-14 -->
    - 当 `tidb_default_string_match_selectivity` 为 `0` 时，改进 `utf8mb4_general_ci` 和 `utf8_general_ci` 列上 `LIKE`、`NOT LIKE` 和 `ILIKE` 模式的行数估算，并为无法根据统计信息估算的模式提供估算 [#74213](https://github.com/pingcap/tidb/issues/74213) @[terry1purcell](https://github.com/terry1purcell) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/74323 --> <!-- exported-on-2026-12-14 -->
    - 废弃历史统计信息：设置 `tidb_enable_historical_stats`、`tidb_enable_historical_stats_for_capture` 或 `tidb_historical_stats_duration`，或执行 `PLAN REPLAYER DUMP WITH STATS AS OF TIMESTAMP` 时会增加警告，提示该功能将在未来版本中移除 [#52826](https://github.com/pingcap/tidb/issues/52826) @[0xPoe](https://github.com/0xPoe) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/73134 --> <!-- exported-on-2026-12-14 -->
    - 优化谓词简化，移除 `OR` 条件中的冗余分支，在保证排序规则不同的表达式结果正确的同时，提升查询规划效率 [#58998](https://github.com/pingcap/tidb/issues/58998) @[time-and-fate](https://github.com/time-and-fate) <!-- component: planner --> <!--2333--> <!-- pr: https://github.com/pingcap/tidb/pull/73045 --> <!-- exported-on-2026-12-14 -->
    - 改进 OR 类型 IndexMerge 计划的生成，使 TiDB 能够为带额外 `AND` 过滤条件的查询使用更多适用的索引组合，并更好地满足多值索引的 `ORDER BY` 需求 [#58361](https://github.com/pingcap/tidb/issues/58361) @[time-and-fate](https://github.com/time-and-fate) <!-- component: planner --> <!--2334--> <!-- pr: https://github.com/pingcap/tidb/pull/72835 --> <!-- exported-on-2026-12-14 -->
    - 改进计划缓存性能，避免在预处理语句未命中计划缓存时重复匹配 SQL 绑定 [#65100](https://github.com/pingcap/tidb/issues/65100) @[hawkingrei](https://github.com/hawkingrei) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/72681 --> <!-- pr: https://github.com/pingcap/tidb/pull/72683 --> <!-- exported-on-2026-12-14 -->
    - 当索引本身没有统计信息、但索引列有统计信息时，改进行数估算和索引选择，帮助优化器在禁用 `tidb_opt_prefer_range_scan` 时也能选择更优的计划 [#71999](https://github.com/pingcap/tidb/issues/71999) @[terry1purcell](https://github.com/terry1purcell) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/73025 --> <!-- exported-on-2026-12-14 -->
    - 降低编译期 CPU 开销：跳过对使用 `VALUES` 或 `SET` 的 `INSERT` 或 `REPLACE` 语句的 SQL 绑定匹配，同时保持 `INSERT ... SELECT` 和 `REPLACE ... SELECT` 的现有行为 [#69928](https://github.com/pingcap/tidb/issues/69928) @[windtalker](https://github.com/windtalker) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/72598 --> <!-- exported-on-2026-12-14 -->
    - 当 `stats` 配置为 Resource Control 的后台任务类型时，仅对 `ANALYZE` 进行限流，不再限流统计信息加载，以避免增加查询延迟 [#69472](https://github.com/pingcap/tidb/issues/69472) [#74182](https://github.com/pingcap/tidb/issues/74182) @[0xPoe](https://github.com/0xPoe) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/74376 --> <!-- pr: https://github.com/pingcap/tidb/pull/70658 --> <!-- exported-on-2026-12-14 -->
    - 通过使用主键谓词缩小非唯一二级索引上的扫描范围，提升带复合主键的聚簇表的查询性能 [#69744](https://github.com/pingcap/tidb/issues/69744) @[terry1purcell](https://github.com/terry1purcell) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/72220 --> <!-- exported-on-2026-12-14 -->
    - 支持 `TIFLASH_LM_FILTER` 优化器 Hint，用于控制 TiFlash 延迟物化过滤下推 [#70186](https://github.com/pingcap/tidb/issues/70186) @[windtalker](https://github.com/windtalker) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/72679 --> <!-- exported-on-2026-12-14 -->
    - 废弃将 `performance.enable-stats-cache-mem-quota` 设置为 `false`：该设置被禁用时会在启动阶段记录警告 [#68528](https://github.com/pingcap/tidb/issues/68528) @[0xPoe](https://github.com/0xPoe) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/73414 --> <!-- exported-on-2026-12-14 -->
    - 废弃 `tidb_enable_async_merge_global_stats` 系统变量：修改该变量时会给出警告，因为异步合并将在未来版本中始终启用 [#63439](https://github.com/pingcap/tidb/issues/63439) @[0xPoe](https://github.com/0xPoe) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/73365 --> <!-- exported-on-2026-12-14 -->
    - 支持 `ANALYZE TABLE ... WITH DEFAULT <option>`（`option` 可为 `BUCKETS`、`TOPN`、`SAMPLES` 和 `SAMPLERATE`），用于重置已持久化的 analyze 选项，使当前和后续的 analyze 操作重新遵循系统默认值 [#69853](https://github.com/pingcap/tidb/issues/69853) @[mjonss](https://github.com/mjonss) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/71689 --> <!-- exported-on-2026-12-14 -->
    - 改进统计信息版本 2 的分区表全局统计信息合并，使 `ANALYZE` 更快、减少内存使用，并提供更准确的全局直方图桶和等值估算 [#66220](https://github.com/pingcap/tidb/issues/66220) @[mjonss](https://github.com/mjonss) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/71687 --> <!-- exported-on-2026-12-14 -->
    - 优化仅从 `INFORMATION_SCHEMA.TABLES` 或 `INFORMATION_SCHEMA.PARTITIONS` 查询 `TABLE_ROWS` 的语句，避免不必要的 `mysql.stats_histograms` 读取，减少表数量庞大的集群上的延迟和内存占用 [#69818](https://github.com/pingcap/tidb/issues/69818) @[mjonss](https://github.com/mjonss) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/70742 --> <!-- exported-on-2026-12-14 -->
    - 新增系统变量 `tidb_opt_always_keep_join_key`，用于在常量传播期间保留连接等值谓词，以获得更好的连接优化效果，默认关闭 [#60076](https://github.com/pingcap/tidb/issues/60076) [#63314](https://github.com/pingcap/tidb/issues/63314) @[qw4990](https://github.com/qw4990) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/64799 --> <!-- exported-on-2026-12-14 -->
    - 移除对旧版 Cascades planner 的支持：设置 `tidb_enable_cascades_planner` 现在只会返回废弃警告且不再生效，读取始终返回 `OFF`，`USE_CASCADES()` Hint 被忽略 [#66613](https://github.com/pingcap/tidb/issues/66613) @[AilinKid](https://github.com/AilinKid) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/71361 --> <!-- exported-on-2026-12-14 -->
    - 通过支持抽样 NDV 估算减少 NDV 收集开销，提升大表的 `ANALYZE` 性能 [#67449](https://github.com/pingcap/tidb/issues/67449) @[0xPoe](https://github.com/0xPoe) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tipb/pull/438 --> <!-- exported-on-2026-12-14 -->
    - 改进预处理执行计划缓存在无关 schema 变更后的复用，并避免在所引用的表被重命名并替换后，缓存的预处理语句返回错误结果 [#72732](https://github.com/pingcap/tidb/issues/72732) [#74503](https://github.com/pingcap/tidb/issues/74503) @[qw4990](https://github.com/qw4990) <!-- component: spm, planner --> <!-- pr: https://github.com/pingcap/tidb/pull/73450 --> <!-- exported-on-2026-12-14 --> <!-- pr: https://github.com/pingcap/tidb/pull/74769 -->
    - 改进构建集成，允许 CI 系统在构建时从外部提供 TiDB 的 Git hash、Git 分支和发布版本元数据 [#67478](https://github.com/pingcap/tidb/issues/67478) @[Tema](https://github.com/Tema) <!-- component: sql-infra --> <!-- pr: https://github.com/pingcap/tidb/pull/73282 --> <!-- exported-on-2026-12-14 -->
    - 改进客户端断连处理：中断显式事务中正在执行的语句，并更快释放锁 [#68682](https://github.com/pingcap/tidb/issues/68682) @[YangKeao](https://github.com/YangKeao) <!-- component: sql-infra --> <!-- pr: https://github.com/pingcap/tidb/pull/70777 --> <!-- exported-on-2026-12-14 -->
    - 通过缩小常用栈帧，减少 coprocessor 请求、语句执行和连接处理中的栈增长开销 [#73942](https://github.com/pingcap/tidb/issues/73942) @[YangKeao](https://github.com/YangKeao) <!-- component: sql-infra --> <!-- pr: https://github.com/pingcap/tidb/pull/74800 --> <!-- exported-on-2026-12-22 -->
    - 将 Go 构建工具链升级到 1.27.3，并提升与新标准库的兼容性；压缩字节输出和 Unicode 大小写映射可能发生变化，但现有压缩数据仍可读取 [#72448](https://github.com/pingcap/tidb/issues/72448) @[YangKeao](https://github.com/YangKeao) <!-- component: sql-infra --> <!-- pr: https://github.com/pingcap/tidb/pull/72435 --> <!-- exported-on-2026-12-14 -->
    - 通过在基于代价的优化器中考虑延迟物化，改进 TiFlash 计划选择，帮助优化器为带高选择性过滤条件的查询选择更高效的计划 [#73273](https://github.com/pingcap/tidb/issues/73273) [#74485](https://github.com/pingcap/tidb/issues/74485) [#74555](https://github.com/pingcap/tidb/issues/74555) @[qw4990](https://github.com/qw4990) @[AilinKid](https://github.com/AilinKid) <!-- component: storage, planner --> <!-- pr: https://github.com/pingcap/tidb/pull/73276 --> <!-- exported-on-2026-12-14 --> <!-- pr: https://github.com/pingcap/tidb/pull/74838 -->
    - 提升 TiDB 及相关工具对 Go 1.27.3 的构建兼容性，包括运行时 map ABI 处理、Bazel 工具链以及 Dumpling 中旧版 MySQL TLS 兼容性的更新 [#70069](https://github.com/pingcap/tidb/issues/70069) @[dillon-zheng](https://github.com/dillon-zheng) @[YangKeao](https://github.com/YangKeao) @[GMHDBJD](https://github.com/GMHDBJD) <!-- component: build --> <!-- pr: https://github.com/pingcap/tidb/pull/72405 --> <!-- pr: https://github.com/pingcap/tidb/pull/72406 --> <!-- pr: https://github.com/pingcap/tidb/pull/72435 --> <!-- pr: https://github.com/pingcap/tidb/pull/72512 --> <!-- pr: https://github.com/tikv/tikv/pull/20335 --> <!-- exported-on-2026-12-14 -->
    - 通过将 OpenTelemetry trace exporter 依赖升级到 v1.45.0 并保留外部插件构建的兼容性，提升安全性 [#72629](https://github.com/pingcap/tidb/issues/72629) @[dillon-zheng](https://github.com/dillon-zheng) @[wjhuang2016](https://github.com/wjhuang2016) <!-- component: build --> <!-- pr: https://github.com/pingcap/tidb/pull/72640 --> <!-- exported-on-2026-12-14 -->
    - 通过新增系统变量 `tidb_enable_adaptive_limit_scan`，减少符合条件的有序 `LIMIT` 查询的不必要扫描和处理 [#66658](https://github.com/pingcap/tidb/issues/66658) @[solotzg](https://github.com/solotzg) <!-- component: planner, execution --> <!-- pr: https://github.com/pingcap/tidb/pull/73165 --> <!-- exported-on-2026-12-14 -->
    - 改进 `EXPLAIN EXPLORE` 和 `EXPLAIN EXPLORE ANALYZE` 的权限校验：在探索计划前检查调用者对目标语句的权限 [#75411](https://github.com/pingcap/tidb/issues/75411) @[qw4990](https://github.com/qw4990) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/75417 --> <!-- exported-on-2026-12-25 -->
    - 在连接事件日志中新增 `connectionType`、`tlsVersion` 和 `cipherSuite` 字段，帮助识别连接是否使用 TLS 及其 TLS 版本和加密套件 [#75325](https://github.com/pingcap/tidb/issues/75325) @[bb7133](https://github.com/bb7133) <!-- component: sql-infra --> <!-- pr: https://github.com/pingcap/tidb/pull/75363 --> <!-- exported-on-2026-12-25 -->
    - 加强非相关子查询预求值前的权限检查，防止权限不足的用户通过错误消息、警告、时序或布尔侧信道获取数据 [#75262](https://github.com/pingcap/tidb/issues/75262) @[ChangRui-Ryan](https://github.com/ChangRui-Ryan) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/75412 -->

+ TiKV

    - 升级 Azure SDK，防止敏感的 Azure 请求详情出现在 TiKV 调试日志和 trace 日志中。TiKV 现在使用 Key Vault API 7.2 和 Managed HSM API 7.3，并继续支持 Shared Key 认证 [#20061](https://github.com/tikv/tikv/issues/20061) [#20409](https://github.com/tikv/tikv/issues/20409) @[hujiatao0](https://github.com/hujiatao0) @[exit-code-1](https://github.com/exit-code-1) <!-- component: tikv --> <!-- pr: https://github.com/tikv/tikv/pull/20410 --> <!-- pr: https://github.com/tikv/tikv/pull/20066 --> <!-- exported-on-2026-12-14 -->
    - 减少 TiKV 移除 Region 副本时的 Raftstore 卡顿，并避免在副本移除与 Region 分裂同时发生时重复清理或发生 panic [#20321](https://github.com/tikv/tikv/issues/20321) @[LykxSassinator](https://github.com/LykxSassinator) <!-- component: tikv --> <!-- pr: https://github.com/tikv/tikv/pull/20325 --> <!-- exported-on-2026-12-14 -->
    - 升级 TiKV 依赖（包括 XML 和压缩库）以修复安全问题。缓解 `h2` 中的 RUSTSEC-2026-0258 [#20006](https://github.com/tikv/tikv/issues/20006) [#20326](https://github.com/tikv/tikv/issues/20326) [#20333](https://github.com/tikv/tikv/issues/20333) @[exit-code-1](https://github.com/exit-code-1) @[YangKeao](https://github.com/YangKeao) <!-- component: tikv --> <!-- pr: https://github.com/tikv/tikv/pull/20066 --> <!-- pr: https://github.com/tikv/tikv/pull/20335 --> <!-- exported-on-2026-12-14 -->
    - 支持为快照备份和日志备份自定义 S3 SSE-KMS 加密上下文。使用 `--s3.sse-kms-context` 需要将 BR 和所有 TiKV 节点升级到 v8.5.9 或更高版本 [#20194](https://github.com/tikv/tikv/issues/20194) @[RidRisR](https://github.com/RidRisR) <!-- component: tikv --> <!-- pr: https://github.com/tikv/tikv/pull/20360 --> <!-- exported-on-2026-12-14 -->
    - 在未设置 `security.redact-info-log` 时默认启用 TiKV 日志脱敏，包括升级后也是如此。该设置现在支持在线修改。如需保留未脱敏的日志，请显式将其设为 `false` [#20323](https://github.com/tikv/tikv/issues/20323) @[hbisheng](https://github.com/hbisheng) <!-- component: tikv --> <!-- pr: https://github.com/tikv/tikv/pull/20344 --> <!-- exported-on-2026-12-14 -->
    - 新增 `import.use-direct-io-for-ingest`，减少 DDL ingest 对前台读的影响。启用后，TiKV 在为 DDL 操作写入 SST 文件及验证文件校验和时会绕过操作系统页缓存 [#19917](https://github.com/tikv/tikv/issues/19917) @[LykxSassinator](https://github.com/LykxSassinator) <!-- component: tikv --> <!-- pr: https://github.com/tikv/tikv/pull/20408 --> <!-- exported-on-2026-12-14 -->
    - 减少 Raft 传输背压、快照追赶和 unsafe range 删除期间的过量 TiKV 日志，同时通过指标保持可观测性 [#19644](https://github.com/tikv/tikv/issues/19644) @[hujiatao0](https://github.com/hujiatao0) <!-- component: tikv --> <!-- pr: https://github.com/tikv/tikv/pull/20396 --> <!-- exported-on-2026-12-14 -->
    - 在自动 compaction 时优先处理可回收空间更大的 Region。如果 TiKV 找不到有效的 split key，可在下次定时扫描之前重新检查 compaction 候选 [#20015](https://github.com/tikv/tikv/issues/20015) @[LykxSassinator](https://github.com/LykxSassinator) <!-- component: tikv --> <!-- pr: https://github.com/tikv/tikv/pull/20092 --> <!-- exported-on-2026-12-14 -->
    - 支持使用 `tidb_max_keys_read` 限制 TiKV coprocessor 请求扫描的 key 数量。超过限制时，TiKV 返回错误 8274，不返回部分结果 [#19557](https://github.com/tikv/tikv/issues/19557) [#20443](https://github.com/tikv/tikv/issues/20443) @[Tema](https://github.com/Tema) <!-- component: transaction --> <!-- pr: https://github.com/tikv/tikv/pull/20442 --> <!-- pr: https://github.com/tikv/tikv/pull/20211 --> <!-- exported-on-2026-12-14 -->

+ PD

    - 在 PD 未设置 `security.redact-info-log` 时默认启用日志脱敏，包括升级后也是如此。如需保持之前不启用日志脱敏的行为，请将 `security.redact-info-log` 设为 `false` [#11401](https://github.com/tikv/pd/issues/11401) @[JmPotato](https://github.com/JmPotato) <!-- component: pd --> <!-- pr: https://github.com/tikv/pd/pull/11522 --> <!-- exported-on-2026-12-14 -->
    - 通过减少重复的 Region 扫描，改进大量 TiKV 节点同时加入时的 PD 性能 [#9574](https://github.com/tikv/pd/issues/9574) @[lhy1024](https://github.com/lhy1024) @[bufferflies](https://github.com/bufferflies) <!-- component: pd --> <!-- pr: https://github.com/tikv/pd/pull/11158 --> <!-- pr: https://github.com/tikv/pd/pull/11159 --> <!-- exported-on-2026-12-14 -->
    - 持久化通过 PD Control 命令 `store limit all <limit>` 设置的默认 store 限制，使之后新增的 TiKV 节点在 PD 重启或 PD leader 切换后仍使用这些限制。在升级到 v8.5.9 之前或升级期间设置的限制可能不会应用到升级后新增的 TiKV 节点，除非在所有 PD 节点（以及调度节点，如已部署）升级完成后再次执行该命令 [#10898](https://github.com/tikv/pd/issues/10898) @[King-Dylan](https://github.com/King-Dylan) <!-- component: pd --> <!-- pr: https://github.com/tikv/pd/pull/11172 --> <!-- exported-on-2026-12-14 -->
    - 改进 PD 中 TiDB Dashboard 的诊断目标校验、性能分析请求处理和日志搜索任务处理 [#12010](https://github.com/tikv/pd/issues/12010) @[yibin87](https://github.com/yibin87) <!-- component: pd --> <!-- pr: https://github.com/tikv/pd/pull/12011 --> <!-- exported-on-2026-12-25 -->

+ TiFlash

    - 在未配置 `security.redact_info_log` 时默认启用 TiFlash server 日志脱敏；如需保留未脱敏的 server 日志，请将 `security.redact_info_log` 设为 `false` [#11160](https://github.com/pingcap/tiflash/issues/11160) @[3pointer](https://github.com/3pointer) <!-- component: storage --> <!-- pr: https://github.com/pingcap/tiflash/pull/11170 --> <!-- exported-on-2026-12-14 -->
    - 缓解 Linux ThinLTO 构建中分支对齐在受影响的 Intel x86-64 处理器上造成的 TiFlash 扫描延迟波动 [#11476](https://github.com/pingcap/tiflash/issues/11476) @[windtalker](https://github.com/windtalker) <!-- component: tiflash --> <!-- pr: https://github.com/pingcap/tiflash/pull/11478 --> <!-- exported-on-2026-12-25 -->

+ Tools

    + Backup & Restore (BR)

        - 在 Region 分裂后使过期的 Region 缓存条目失效，提升 BR 快照恢复时校验和计算的并行度 [#74479](https://github.com/pingcap/tidb/issues/74479) @[RidRisR](https://github.com/RidRisR) <!-- component: br --> <!-- pr: https://github.com/pingcap/tidb/pull/74825 --> <!-- exported-on-2026-12-22 -->
        - 支持为 BR 备份和恢复存储配置自定义 S3 SSE-KMS 加密上下文，可与要求特定加密上下文值的 KMS 策略配合使用 [#71717](https://github.com/pingcap/tidb/issues/71717) @[RidRisR](https://github.com/RidRisR) <!-- component: br --> <!-- pr: https://github.com/pingcap/tidb/pull/73386 --> <!-- exported-on-2026-12-14 -->
        - 通过默认启用 `--redact-info-log`，增强 BR 日志隐私 [#72428](https://github.com/pingcap/tidb/issues/72428) @[YuJuncen](https://github.com/YuJuncen) <!-- component: br --> <!-- pr: https://github.com/pingcap/tidb/pull/72445 --> <!-- exported-on-2026-12-14 -->
        - 改进 BR 系统表的备份和恢复：扩展不可恢复表的列表，并允许更准确地恢复可恢复的系统表 [#52530](https://github.com/pingcap/tidb/issues/52530) @[Leavrth](https://github.com/Leavrth) <!-- component: br --> <!-- pr: https://github.com/pingcap/tidb/pull/69947 --> <!-- exported-on-2026-12-14 -->
        - 跳过已注册到元数据但无法处理 TiDB RPC 请求的独立 BR 节点，提升集群内存表查询的性能和健壮性，避免 `INFORMATION_SCHEMA.CLUSTER_SLOW_QUERY` 等查询出现超时延迟 [#36546](https://github.com/pingcap/tidb/issues/36546) @[Leavrth](https://github.com/Leavrth) <!-- component: br, diagnosis --> <!-- pr: https://github.com/pingcap/tidb/pull/72217 --> <!-- exported-on-2026-12-14 -->
        - 改进 BR 恢复，在未指定 `--sys-check-collation` 时默认检查系统表排序规则，减少手动配置并帮助自动检测排序规则不匹配 [#70308](https://github.com/pingcap/tidb/issues/70308) @[Leavrth](https://github.com/Leavrth) <!-- component: br --> <!-- pr: https://github.com/pingcap/tidb/pull/70314 --> <!-- exported-on-2026-12-14 -->

    + TiCDC

        - 通过在 bootstrap 后立即发布 changefeed checkpoint 指标，避免指标短暂缺失，改进 TiCDC 滚动重启期间的 checkpoint 指标连续性 [#6459](https://github.com/pingcap/ticdc/issues/6459) @[lidezhu](https://github.com/lidezhu) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6623 --> <!-- exported-on-2026-12-14 -->
        - 通过为瞬时 Region 错误后的 Region 恢复重试增加有界退避，减少不必要的重试流量，缓解负载下的延迟尖峰，提升 TiCDC log puller 的稳定性 [#6014](https://github.com/pingcap/ticdc/issues/6014) @[lidezhu](https://github.com/lidezhu) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6600 --> <!-- exported-on-2026-12-14 -->
        - 新增 HTTP 调试 API，用于检查 TiCDC 中缓慢的 log puller 订阅和 Region 详情 [#6318](https://github.com/pingcap/ticdc/issues/6318) @[lidezhu](https://github.com/lidezhu) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6610 --> <!-- exported-on-2026-12-14 -->
        - 在新 TiCDC 架构中新增 `simple-include-start-ts` 选项，用于在 Simple JSON DML 消息中包含事务开始的 TSO [#6106](https://github.com/pingcap/ticdc/issues/6106) @[ekexium](https://github.com/ekexium) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6553 --> <!-- exported-on-2026-12-14 -->
        - 在新 TiCDC 架构中支持存储 sink 的列选择器，允许 TiCDC 为文件和云存储 changefeed 过滤输出列，并通过校验确保保留主键或唯一键列 [#5592](https://github.com/pingcap/ticdc/issues/5592) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/5742 --> <!-- exported-on-2026-12-14 -->
        - 在新 TiCDC 架构中新增 MySQL sink 选项 `async-ddl-timeout`，用于控制下游 TiDB 上异步 `ADD INDEX` 执行的超时时间，并将默认值设为 2 分钟以减少同步延迟 [#5711](https://github.com/pingcap/ticdc/issues/5711) [#1926](https://github.com/pingcap/ticdc/issues/1926) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6477 --> <!-- pr: https://github.com/pingcap/ticdc/pull/5933 --> <!-- exported-on-2026-12-14 -->
        - 减少 TiCDC changefeed 在初始化 schema 时的内存使用，尤其是在创建或重启包含大量表的 changefeed 时 [#6103](https://github.com/pingcap/ticdc/issues/6103) @[lidezhu](https://github.com/lidezhu) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6608 --> <!-- exported-on-2026-12-14 -->
        - 支持在上游 keyspace 删除后查询、列举、暂停和删除已有的 changefeed [#6246](https://github.com/pingcap/ticdc/issues/6246) @[lidezhu](https://github.com/lidezhu) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6612 --> <!-- exported-on-2026-12-14 -->
        - 在新 TiCDC 架构中，Cloud Storage sink 遵循 `sink.encoder-concurrency` 的配置，使编码器 worker 的实际并发数与配置一致 [#6709](https://github.com/pingcap/ticdc/issues/6709) @[wlwilliamx](https://github.com/wlwilliamx) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6740 --> <!-- exported-on-2026-12-14 -->
        - 在新 TiCDC 架构中，当启用客户端用户认证时，要求对 changefeed 详情、表检查和日志级别变更（`POST /api/v1/log` 和 `POST /api/v2/log`）进行认证。TiCDC 还会校验 keyspace 访问权限 [#6584](https://github.com/pingcap/ticdc/issues/6584) [#6900](https://github.com/pingcap/ticdc/issues/6900) @[lidezhu](https://github.com/lidezhu) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6637 --> <!-- pr: https://github.com/pingcap/ticdc/pull/6912 --> <!-- exported-on-2026-12-14 -->
        - 在新 TiCDC 架构中将 `security.redact-info-log` 的默认值从 `OFF` 修改为 `ON`。显式设置的值保持不变 [#6789](https://github.com/pingcap/ticdc/issues/6789) @[asddongmen](https://github.com/asddongmen) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6798 --> <!-- exported-on-2026-12-14 -->
        - 通过 sink URI 参数 `kafka-client=franz`，在新 TiCDC 架构中支持将 franz-go 作为可选的 Kafka sink 客户端 [#6338](https://github.com/pingcap/ticdc/issues/6338) @[3AceShowHand](https://github.com/3AceShowHand) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6411 --> <!-- exported-on-2026-12-14 -->
        - 新增 Kafka broker 级别的限流时长监控，帮助识别导致同步延迟或吞吐量下降的 broker 限流 [#6013](https://github.com/pingcap/ticdc/issues/6013) @[3AceShowHand](https://github.com/3AceShowHand) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6411 -->
        - 新增 `ticdc_maintainer_syncpoint_ts` 和 `ticdc_maintainer_syncpoint_ts_lag` 指标，帮助监控启用 syncpoint 的 changefeed 的 syncpoint 进度 [#6446](https://github.com/pingcap/ticdc/issues/6446) @[shreyasp-db](https://github.com/shreyasp-db) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6942 --> <!-- exported-on-2026-12-14 -->
        - 通过在内存压力下限制新的 Region 扫描，并在压力达到上限时暂停所有新扫描（包括高优先级扫描），减少 TiCDC log puller 的内存增长 [#5519](https://github.com/pingcap/ticdc/issues/5519) [#6320](https://github.com/pingcap/ticdc/issues/6320) @[lidezhu](https://github.com/lidezhu) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6599 --> <!-- pr: https://github.com/pingcap/ticdc/pull/6619 --> <!-- exported-on-2026-12-14 -->
        - 改进 TiCDC EventService 的调度，避免扫描队列繁忙时阻塞进度更新 [#6309](https://github.com/pingcap/ticdc/issues/6309) @[lidezhu](https://github.com/lidezhu) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6615 --> <!-- exported-on-2026-12-14 -->
        - 升级 TiCDC 新老架构中的依赖，修复已知的安全漏洞 [#12982](https://github.com/pingcap/tiflow/issues/12982) [#6883](https://github.com/pingcap/ticdc/issues/6883) @[lidezhu](https://github.com/lidezhu) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/tiflow/pull/12985 --> <!-- pr: https://github.com/pingcap/ticdc/pull/6885 --> <!-- exported-on-2026-12-14 -->
        - 在新 TiCDC 架构中，支持通过 `avro-include-before-value` 在 Avro 消息中包含修改前的行值。该功能帮助下游消费者区分插入、更新和删除 [#5153](https://github.com/pingcap/ticdc/issues/5153) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/7077 --> <!-- exported-on-2026-12-14 -->
        - 支持在 EventBroker 扫描期间拆分大事务，降低同步超大上游事务时 TiCDC 内存耗尽的风险 [#5596](https://github.com/pingcap/ticdc/issues/5596) @[asddongmen](https://github.com/asddongmen) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6392 --> <!-- exported-on-2026-12-14 -->
        - 在新 TiCDC 架构中新增可配置的 Debezium 处理模式，为 JSON `DECIMAL` 和 `BIGINT UNSIGNED` 值保留精度，并控制二进制列的编码 [#6253](https://github.com/pingcap/ticdc/issues/6253) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6281 --> <!-- exported-on-2026-12-14 -->
        - 通过在 maintainer 切换和网络分区期间拒绝来自过期 coordinator 或 maintainer 的陈旧 `CheckpointTsMessage` 消息，改进 TiCDC checkpoint 更新的安全性，同时保持滚动升级兼容性 [#7040](https://github.com/pingcap/ticdc/issues/7040) @[3AceShowHand](https://github.com/3AceShowHand) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/7080 --> <!-- exported-on-2026-12-14 -->
        - 通过在 DDL 和 DML 编码器之间共享 schema manager，改进 TiCDC Debezium Avro 和 Avro sink 的稳定性，降低 schema registry 压力，避免 schema 注册失败（如状态 500 错误） [#6097](https://github.com/pingcap/ticdc/issues/6097) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6157 --> <!-- exported-on-2026-12-14 -->

    + sync-diff-inspector

        - 默认启用 sync-diff-inspector 的日志脱敏。如需禁用，请设置 `redact-info-log = false` [#12887](https://github.com/pingcap/tiflow/issues/12887) @[Tema](https://github.com/Tema) <!-- component: sync_diff --> <!-- pr: https://github.com/pingcap/tiflow/pull/12949 --> <!-- exported-on-2026-12-14 -->
        - 为 sync-diff-inspector 新增 `splitter-strategy` 选项。默认值为 `"auto"`。对于 TiDB chunk 校验和计算，该模式先尝试按 bucket 切分，必要时回退到随机切分。当 bucket 统计信息不可用时，可设置 `splitter-strategy = "limit"`，将大表切分为更均匀的 chunk，降低超时风险 [#12492](https://github.com/pingcap/tiflow/issues/12492) [#12803](https://github.com/pingcap/tiflow/issues/12803) @[joechenrh](https://github.com/joechenrh) <!-- component: sync_diff --> <!-- pr: https://github.com/pingcap/tiflow/pull/13053 --> <!-- exported-on-2026-12-14 -->

## 错误修复

+ TiDB

    - 修复独立运行的 TiDB 使用 UniStore 时，在启用 fast reorganization 的情况下拒绝部分索引的问题。部分索引谓词中 `TIMESTAMP` 列的比较仍不支持，但支持 `IS NULL` 和 `IS NOT NULL` [#73648](https://github.com/pingcap/tidb/issues/73648) @[D3Hunter](https://github.com/D3Hunter) <!-- component: ddl --> <!-- pr: https://github.com/pingcap/tidb/pull/73742 --> <!-- exported-on-2026-12-14 -->
    - 修复统计信息同步加载超时、但未报告加载失败时，基于伪统计信息构建的计划可能进入计划缓存的问题 [#67629](https://github.com/pingcap/tidb/issues/67629) @[0xPoe](https://github.com/0xPoe) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/72682 --> <!-- exported-on-2026-12-14 -->
    - 修复 `ADD COLUMN` 操作后，InfoSchema v2 垃圾回收可能对现有事务中的查询错误地返回 `Table doesn't exist` 或 `Schema change caused error` 的问题 [#66527](https://github.com/pingcap/tidb/issues/66527) @[fzzf678](https://github.com/fzzf678) <!-- component: ddl --> <!-- pr: https://github.com/pingcap/tidb/pull/68662 --> <!-- pr: https://github.com/pingcap/tidb/pull/72652 --> <!-- exported-on-2026-12-14 -->
    - 修复将带 `AUTO_ID_CACHE=1` 的聚簇 `AUTO_INCREMENT` 主键转换为 `AUTO_RANDOM` 时，可能复用已有主键并静默覆盖行数据的问题 [#70091](https://github.com/pingcap/tidb/issues/70091) @[wjhuang2016](https://github.com/wjhuang2016) <!-- component: ddl --> <!-- pr: https://github.com/pingcap/tidb/pull/72685 --> <!-- exported-on-2026-12-14 -->
    - 修复多表 `RENAME TABLE` 语句在中间表名被复用时，可能将外键绑定到错误的父表的问题 [#70087](https://github.com/pingcap/tidb/issues/70087) @[wjhuang2016](https://github.com/wjhuang2016) <!-- component: ddl --> <!-- pr: https://github.com/pingcap/tidb/pull/72727 --> <!-- exported-on-2026-12-14 -->
    - 修复并发执行 DDL 时，由于跳过 DDL 会话的处理逻辑不一致，TiDB 可能向 PD 报告错误的最小起始时间戳的问题 [#72093](https://github.com/pingcap/tidb/issues/72093) @[D3Hunter](https://github.com/D3Hunter) <!-- component: ddl --> <!-- pr: https://github.com/pingcap/tidb/pull/72092 --> <!-- exported-on-2026-12-14 -->
    - 修复取消正在排队的重复 `ADD INDEX` 作业时，可能移除其他作业已创建的索引的问题 [#71046](https://github.com/pingcap/tidb/issues/71046) @[wjhuang2016](https://github.com/wjhuang2016) <!-- component: ddl --> <!-- pr: https://github.com/pingcap/tidb/pull/72670 --> <!-- exported-on-2026-12-14 -->
    - 修复使用 `PRE_SPLIT_REGIONS` 添加索引可能无法避免写热点，并可能导致全局索引的 TiCDC 同步失败的问题 [#57551](https://github.com/pingcap/tidb/issues/57551) @[tangenta](https://github.com/tangenta) <!-- component: ddl --> <!-- pr: https://github.com/pingcap/tidb/pull/64750 --> <!-- pr: https://github.com/pingcap/tidb/pull/64751 --> <!-- exported-on-2026-12-14 -->
    - 通过在 TiDB 特殊注释中恢复 `PRE_SPLIT_REGIONS` 选项，修复使用该选项添加索引可能无法通过 TiCDC 同步的问题 [#57552](https://github.com/pingcap/tidb/issues/57552) @[tangenta](https://github.com/tangenta) <!-- component: ddl --> <!-- pr: https://github.com/pingcap/tidb/pull/64750 --> <!-- pr: https://github.com/pingcap/tidb/pull/64751 --> <!-- exported-on-2026-12-14 -->
    - 修复 `KILL CONNECTION` 或 `KILL QUERY` 可能无法取消正在运行的 DDL 作业或 BRIE 任务、批量 `ALTER DATABASE ... SET TIFLASH REPLICA` 可能在仅部分操作生效后返回成功，以及已取消的 `BACKUP` 或 `RESTORE` 操作可能报告备份或恢复失败而不是查询中断的问题 [#69520](https://github.com/pingcap/tidb/issues/69520) @[expxiaoli](https://github.com/expxiaoli) <!-- component: ddl --> <!-- pr: https://github.com/pingcap/tidb/pull/70627 --> <!-- exported-on-2026-12-14 -->
    - 修复 `MODIFY COLUMN` 语句失败后，回滚可能丢失原有 `NOT NULL` 约束的问题 [#70787](https://github.com/pingcap/tidb/issues/70787) @[expxiaoli](https://github.com/expxiaoli) <!-- component: ddl --> <!-- pr: https://github.com/pingcap/tidb/pull/71440 --> <!-- exported-on-2026-12-14 -->
    - 修复 `RENAME TABLE` 和 `EXCHANGE PARTITION` 的权限检查可能不完整，以及 `EXCHANGE PARTITION` 可能错误地允许与系统表交换的问题 [#71547](https://github.com/pingcap/tidb/issues/71547) @[bb7133](https://github.com/bb7133) <!-- component: ddl --> <!-- pr: https://github.com/pingcap/tidb/pull/72885 --> <!-- exported-on-2026-12-14 -->
    - 修复被引用的键包含 `NULL` 时，`ADD FOREIGN KEY` 可能成功并发布约束，但子表中已有的孤立记录仍然存在的问题 [#70102](https://github.com/pingcap/tidb/issues/70102) @[wjhuang2016](https://github.com/wjhuang2016) <!-- component: ddl --> <!-- pr: https://github.com/pingcap/tidb/pull/73007 --> <!-- exported-on-2026-12-14 -->
    - 修复分布式 `ADD INDEX` 在瞬时 TSO 错误后可能发布不完整索引的问题 [#69789](https://github.com/pingcap/tidb/issues/69789) @[D3Hunter](https://github.com/D3Hunter) <!-- component: ddl --> <!-- pr: https://github.com/pingcap/tidb/pull/72653 --> <!-- exported-on-2026-12-14 -->
    - 修复在集群升级或滚动重启期间发生瞬时 PD Region 加载错误时，`MODIFY COLUMN` 或 `CHANGE COLUMN` 重组作业可能回滚的问题 [#67254](https://github.com/pingcap/tidb/issues/67254) @[fzzf678](https://github.com/fzzf678) <!-- component: ddl --> <!-- pr: https://github.com/pingcap/tidb/pull/67952 --> <!-- exported-on-2026-12-14 -->
    - 修复 `EXCHANGE PARTITION` 之后添加列，可能返回已删除列的值的问题 [#72478](https://github.com/pingcap/tidb/issues/72478) @[D3Hunter](https://github.com/D3Hunter) <!-- component: ddl --> <!-- pr: https://github.com/pingcap/tidb/pull/72541 --> <!-- exported-on-2026-12-14 -->
    - 修复被引用的原表已被替换时，单独执行 `RECOVER TABLE` 或 `FLASHBACK TABLE` 可能以不安全的方式恢复外键关系、导致恢复的子表记录绑定到另一个同名父表的问题 [#69777](https://github.com/pingcap/tidb/issues/69777) @[wjhuang2016](https://github.com/wjhuang2016) <!-- component: ddl --> <!-- pr: https://github.com/pingcap/tidb/pull/72905 --> <!-- exported-on-2026-12-14 -->
    - 修复按 `TABLE_ID` 过滤查询 `INFORMATION_SCHEMA.TIKV_REGION_STATUS` 时，可能返回表元数据为 NULL 的额外行、与按表名过滤的结果不一致的问题 [#57477](https://github.com/pingcap/tidb/issues/57477) @[wjhuang2016](https://github.com/wjhuang2016) <!-- component: ddl --> <!-- pr: https://github.com/pingcap/tidb/pull/72875 --> <!-- exported-on-2026-12-14 -->
    - 修复回填期间下调 DDL worker 并发数、且正在执行的 worker 返回的错误被遗漏时，`ADD INDEX` 可能发布不完整索引的问题 [#69776](https://github.com/pingcap/tidb/issues/69776) @[wjhuang2016](https://github.com/wjhuang2016) <!-- component: ddl --> <!-- pr: https://github.com/pingcap/tidb/pull/72765 --> <!-- exported-on-2026-12-14 -->
    - 修复启用外键检查时，多表 `DROP TABLE` 语句在后面的子表被并发重命名时，可能留下孤儿子表的问题 [#70092](https://github.com/pingcap/tidb/issues/70092) @[wjhuang2016](https://github.com/wjhuang2016) <!-- component: ddl --> <!-- pr: https://github.com/pingcap/tidb/pull/72752 --> <!-- exported-on-2026-12-14 -->
    - 修复发生瞬时 PD TSO stream 创建或关闭错误后，`ADD INDEX` 重组作业可能回滚而不是重试的问题 [#70025](https://github.com/pingcap/tidb/issues/70025) @[wjhuang2016](https://github.com/wjhuang2016) <!-- component: ddl --> <!-- pr: https://github.com/pingcap/tidb/pull/72893 --> <!-- exported-on-2026-12-14 -->
    - 修复并发执行 DDL 语句时，由于元数据锁在 DDL 调度启动后才初始化，TiDB 升级可能被阻塞的问题 [#70383](https://github.com/pingcap/tidb/issues/70383) @[YangKeao](https://github.com/YangKeao) <!-- component: ddl --> <!-- pr: https://github.com/pingcap/tidb/pull/73073 --> <!-- exported-on-2026-12-14 -->
    - 修复 `TRUNCATE PARTITION` 可能错误删除并发插入其他分区的行对应的全局唯一多值索引项、导致基于索引的查询缺行以及唯一约束未被正确执行的问题 [#71286](https://github.com/pingcap/tidb/issues/71286) @[YangKeao](https://github.com/YangKeao) <!-- component: ddl, sql-infra --> <!-- pr: https://github.com/pingcap/tidb/pull/72759 --> <!-- exported-on-2026-12-14 -->
    - 修复系统变量重载后，`CLUSTER_STATEMENTS_SUMMARY` 可能返回上一个时间区间的过期 `Others` 行，或错误地驱逐热点语句的问题 [#69913](https://github.com/pingcap/tidb/issues/69913) @[nolouch](https://github.com/nolouch) <!-- component: execution --> <!-- pr: https://github.com/pingcap/tidb/pull/72738 --> <!-- exported-on-2026-12-14 -->
    - 修复在 `INSERT` 或 `UPDATE` 期间本地检测到冲突时，duplicate-key 错误消息包含原始二进制字节的问题 [#72748](https://github.com/pingcap/tidb/issues/72748) @[expxiaoli](https://github.com/expxiaoli) <!-- component: execution --> <!-- pr: https://github.com/pingcap/tidb/pull/73275 --> <!-- exported-on-2026-12-14 -->
    - 修复 MPP 任务在取消后仍可能被调度，导致其 TiFlash store 未包含在取消请求中的问题 [#70685](https://github.com/pingcap/tidb/issues/70685) @[King-Dylan](https://github.com/King-Dylan) <!-- component: execution --> <!-- pr: https://github.com/pingcap/tidb/pull/70914 --> <!-- exported-on-2026-12-14 -->
    - 修复与 MySQL 不兼容的 JSON 格式化问题，包括浮点值丢失小数部分的 `.0`，以及错误地转义退格和换页符 [#49513](https://github.com/pingcap/tidb/issues/49513) [#57068](https://github.com/pingcap/tidb/issues/57068) @[YangKeao](https://github.com/YangKeao) <!-- component: execution --> <!-- pr: https://github.com/pingcap/tidb/pull/72888 --> <!-- exported-on-2026-12-14 -->
    - 修复 TiDB 在 MPP 规划期间可能向 TiFlash 发起大量 gRPC 调用的问题 [#65701](https://github.com/pingcap/tidb/issues/65701) @[xzhangxian1008](https://github.com/xzhangxian1008) <!-- component: execution --> <!-- pr: https://github.com/pingcap/tidb/pull/69403 --> <!-- exported-on-2026-12-14 -->
    - 通过新增系统变量 `tidb_max_keys_read`、`SET_VAR` 支持和会话状态变量 `tidb_keys_examined`，修复 TiDB 不支持用户配置 `SELECT` 语句检查的存储引擎 key 数量上限的问题 [#66925](https://github.com/pingcap/tidb/issues/66925) @[Tema](https://github.com/Tema) <!-- component: execution --> <!-- pr: https://github.com/pingcap/tidb/pull/72494 --> <!-- pr: https://github.com/pingcap/tidb/pull/72708 --> <!-- exported-on-2026-12-14 -->
    - 修复带 `ORDER BY` 和下推 `LIMIT` 的 IndexMerge union 查询最多返回 1024 行的问题 [#70910](https://github.com/pingcap/tidb/issues/70910) @[AhmadBilalDSA](https://github.com/AhmadBilalDSA) <!-- component: execution --> <!-- pr: https://github.com/pingcap/tidb/pull/71114 --> <!-- exported-on-2026-12-14 -->
    - 修复内表使用 hash 聚合的 IndexMergeJoin 查询，可能返回不确定的不完整结果的问题 [#71168](https://github.com/pingcap/tidb/issues/71168) @[wjhuang2016](https://github.com/wjhuang2016) <!-- component: execution --> <!-- pr: https://github.com/pingcap/tidb/pull/71207 --> <!-- exported-on-2026-12-14 -->
    - 修复当 `allow_auto_random_explicit_insert` 禁用时，向 `AUTO_RANDOM` 列插入显式值，`LOAD DATA LOCAL INFILE` 返回运行时错误而不是预期的 `Invalid auto random` 错误的问题 [#65585](https://github.com/pingcap/tidb/issues/65585) @[Milad93R](https://github.com/Milad93R) <!-- component: execution, execution --> <!-- pr: https://github.com/pingcap/tidb/pull/72889 --> <!-- exported-on-2026-12-14 -->
    - 修复对非聚簇分区表执行多表 `UPDATE` 时，一行匹配多个连接行可能导致索引不一致、误报 duplicate entry 错误或变更行数统计偏大的问题 [#71951](https://github.com/pingcap/tidb/issues/71951) @[mjonss](https://github.com/mjonss) <!-- component: execution, execution --> <!-- pr: https://github.com/pingcap/tidb/pull/72890 --> <!-- exported-on-2026-12-14 -->
    - 修复 `EXCHANGE PARTITION` 之后，对非聚簇分区表执行多表 `UPDATE` 可能更新错误的行，进而可能导致索引不一致、误报 duplicate entry 错误或受影响行数不正确的问题 [#71952](https://github.com/pingcap/tidb/issues/71952) @[mjonss](https://github.com/mjonss) <!-- component: execution, execution --> <!-- pr: https://github.com/pingcap/tidb/pull/72890 --> <!-- exported-on-2026-12-14 -->
    - 修复会话内存跟踪器收到 kill 信号后，TiDB 在事务提交清理期间可能 panic 的问题 [#69304](https://github.com/pingcap/tidb/issues/69304) @[wjhuang2016](https://github.com/wjhuang2016) <!-- component: execution, execution, transaction --> <!-- pr: https://github.com/pingcap/tidb/pull/73335 --> <!-- exported-on-2026-12-14 -->
    - 修复 TiDB 收到不含任务元数据的 MPP 任务状态报告时可能 panic 的问题 [#73053](https://github.com/pingcap/tidb/issues/73053) @[D3Hunter](https://github.com/D3Hunter) <!-- component: execution, sql-infra, execution --> <!-- pr: https://github.com/pingcap/tidb/pull/73060 --> <!-- exported-on-2026-12-14 -->
    - 修复单语句死锁重试日志中的 `lockKey` 字段不遵循会话 `tidb_redact_log` 设置的问题 [#73191](https://github.com/pingcap/tidb/issues/73191) @[cfzjywxk](https://github.com/cfzjywxk) <!-- component: execution, transaction --> <!-- pr: https://github.com/pingcap/tidb/pull/73241 --> <!-- exported-on-2026-12-14 -->
    - 通过升级 Go 依赖（包括 `golang.org/x/crypto` 和 VictoriaMetrics），修复已报告的 ng-monitoring 依赖安全问题 [#390](https://github.com/pingcap/ng-monitoring/issues/390) [#395](https://github.com/pingcap/ng-monitoring/issues/395) @[yibin87](https://github.com/yibin87) <!-- component: ng-monitoring --> <!-- pr: https://github.com/pingcap/ng-monitoring/pull/391 --> <!-- pr: https://github.com/pingcap/ng-monitoring/pull/397 --> <!-- exported-on-2026-12-14 -->
    - 修复 statement summary 视图中的 `AVG_ROCKSDB_*` 列可能返回次正规浮点值而不是有意义的平均值的问题 [#69018](https://github.com/pingcap/tidb/issues/69018) @[idle-lab](https://github.com/idle-lab) <!-- component: observability --> <!-- pr: https://github.com/pingcap/tidb/pull/72736 --> <!-- exported-on-2026-12-14 -->
    - 修复时间范围使用绑定参数的 `FROM_UNIXTIME()` 表达式时，对 `information_schema.statements_summary_history` 的预处理查询可能扫描无关历史文件，以及某些交叉边界或带小数秒的边界可能错误地裁剪匹配记录的问题 [#71706](https://github.com/pingcap/tidb/issues/71706) @[jiong-nba](https://github.com/jiong-nba) <!-- component: observability --> <!-- pr: https://github.com/pingcap/tidb/pull/72566 --> <!-- exported-on-2026-12-14 -->
    - 修复执行计划编码失败时 statement summary 收集可能 panic，以及并发读取 v1 和 v2 的 statement summary 驱逐记录表时可能触发数据竞争的问题 [#70166](https://github.com/pingcap/tidb/issues/70166) @[jiong-nba](https://github.com/jiong-nba) <!-- component: observability, diagnosis --> <!-- pr: https://github.com/pingcap/tidb/pull/70749 --> <!-- exported-on-2026-12-14 -->
    - 修复持久化 statement summary 初始化失败时，TiDB 静默丢弃持久化 statement summary 数据或可能崩溃的问题；以及 `tidb_stmt_summary_filename` 配置为绝对路径时，对持久化 statement summary 文件的历史查询可能泄漏文件描述符或扫描不必要的文件的问题 [#70174](https://github.com/pingcap/tidb/issues/70174) @[jiong-nba](https://github.com/jiong-nba) <!-- component: observability, diagnosis --> <!-- pr: https://github.com/pingcap/tidb/pull/71422 --> <!-- exported-on-2026-12-14 -->
    - 修复 statement summary 历史查询可能返回错误的时间范围或过期时间区间的问题，以及某些平均耗时列、`TABLE_NAMES` 和 v2 `DIGEST_TEXT` 可能显示错误的问题 [#70161](https://github.com/pingcap/tidb/issues/70161) @[jiong-nba](https://github.com/jiong-nba) <!-- component: observability, diagnosis --> <!-- pr: https://github.com/pingcap/tidb/pull/70828 --> <!-- exported-on-2026-12-14 -->
    - 修复 Top SQL 可能将发送失败报告为成功或超出语句统计信息收集限制的问题，并减少瞬时背压期间的上报数据丢失；持续背压仍可能导致上报数据丢失 [#70168](https://github.com/pingcap/tidb/issues/70168) @[jiong-nba](https://github.com/jiong-nba) <!-- component: observability, diagnosis --> <!-- pr: https://github.com/pingcap/tidb/pull/70583 --> <!-- exported-on-2026-12-14 -->
    - 修复会话在空闲一段时间后，可能因绑定的资源组已被删除而报 `ERROR 8249 (HY000): Unknown resource group` 并失败的问题，并使这些会话自动切换到用户当前的资源组或 `default`，同时给出警告 [#70642](https://github.com/pingcap/tidb/issues/70642) @[JmPotato](https://github.com/JmPotato) <!-- component: pd --> <!-- pr: https://github.com/pingcap/tidb/pull/72948 --> <!-- exported-on-2026-12-14 -->
    - 修复多个表达式索引共享同一表达式时查询计划不稳定、TiDB 可能遗漏适用于 `ORDER BY` 的索引的问题 [#70708](https://github.com/pingcap/tidb/issues/70708) @[qw4990](https://github.com/qw4990) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/73369 --> <!-- exported-on-2026-12-14 -->
    - 修复统计信息后台任务 panic 可能导致 TiDB 在重启前无法更新统计信息的问题 [#72741](https://github.com/pingcap/tidb/issues/72741) @[0xPoe](https://github.com/0xPoe) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/73076 --> <!-- exported-on-2026-12-14 -->
    - 修复对包含数千列的表执行 `SELECT *` 的查询规划缓慢的问题 [#72830](https://github.com/pingcap/tidb/issues/72830) @[terry1purcell](https://github.com/terry1purcell) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/72998 --> <!-- pr: https://github.com/pingcap/tidb/pull/72951 --> <!-- exported-on-2026-12-14 -->
    - 修复当查询在表达式索引上使用 `FORCE INDEX`、按虚拟生成列 `ORDER BY` 并带 `LIMIT` 时，TiDB 可能返回 `ERROR 1105 (HY000): runtime error: invalid memory address or nil pointer dereference` 的问题 [#67055](https://github.com/pingcap/tidb/issues/67055) @[hawkingrei](https://github.com/hawkingrei) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/70709 --> <!-- exported-on-2026-12-14 -->
    - 修复被终止的 `ANALYZE` 语句在 `SHOW ANALYZE STATUS` 中可能保持 `running` 状态的问题 [#66373](https://github.com/pingcap/tidb/issues/66373) @[flaky-claw](https://github.com/flaky-claw) @[mjonss](https://github.com/mjonss) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/70321 --> <!-- pr: https://github.com/pingcap/tidb/pull/72871 --> <!-- exported-on-2026-12-14 -->
    - 修复对索引覆盖的查询（尤其是连接查询，或查询过滤条件匹配 `IS NOT NULL` 部分索引条件时），TiDB 可能执行不必要的回表操作而未采用单次索引扫描的问题 [#73738](https://github.com/pingcap/tidb/issues/73738) @[terry1purcell](https://github.com/terry1purcell) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/74149 --> <!-- pr: https://github.com/pingcap/tidb/pull/74155 --> <!-- exported-on-2026-12-14 -->
    - 修复使用大量表初始化 auto-analyze 优先级队列时，TiDB 可能内存耗尽的问题 [#72184](https://github.com/pingcap/tidb/issues/72184) @[0xPoe](https://github.com/0xPoe) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/72423 --> <!-- exported-on-2026-12-14 -->
    - 修复启用 `tidb_opt_enable_alternative_logical_plans` 时，包含 `LIMIT` 的 `IN` 子查询可能返回空结果的问题 [#73169](https://github.com/pingcap/tidb/issues/73169) @[ngaut](https://github.com/ngaut) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/73181 --> <!-- exported-on-2026-12-14 -->
    - 修复 `LATERAL` 连接的行数被低估，可能导致 Apply 缓存被禁用，使相关子查询对外表的每一行执行一次，而不是对每个不同的相关值执行一次的问题 [#70246](https://github.com/pingcap/tidb/issues/70246) @[terry1purcell](https://github.com/terry1purcell) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/70347 --> <!-- exported-on-2026-12-14 -->
    - 修复对 `mysql.stats_meta` 的查询使用全表扫描而不是索引，导致统计信息缓存更新缓慢的问题 [#64571](https://github.com/pingcap/tidb/issues/64571) @[mjonss](https://github.com/mjonss) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/71024 --> <!-- exported-on-2026-12-14 -->
    - 修复 TiFlash 在查询分区表时可能错误处理虚拟生成列的罕见问题 [#59831](https://github.com/pingcap/tidb/issues/59831) @[joechenrh](https://github.com/joechenrh) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/68060 --> <!-- exported-on-2026-12-14 -->
    - 修复当 TiDB 使用索引扫描而不是显式排序时，对可空列按反向表达式排序的查询可能返回错误的 `NULL` 顺序的问题 [#69480](https://github.com/pingcap/tidb/issues/69480) @[wjhuang2016](https://github.com/wjhuang2016) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/72493 --> <!-- exported-on-2026-12-14 -->
    - 修复在查询带复合主键的聚簇表时，使用主键列谓词和非唯一二级索引可能导致内部错误或扫描过多索引项的问题 [#70532](https://github.com/pingcap/tidb/issues/70532) @[terry1purcell](https://github.com/terry1purcell) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/72220 --> <!-- exported-on-2026-12-14 -->
    - 修复保存统计信息失败时，分区表上的 `ANALYZE` 可能挂起的问题 [#65915](https://github.com/pingcap/tidb/issues/65915) @[0xPoe](https://github.com/0xPoe) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/71686 --> <!-- exported-on-2026-12-14 -->
    - 修复当连接键不是显式的 `GROUP BY` 列（包括仅出现在分组表达式内部）时，内表带聚合的 `INL_JOIN` 可能返回错误结果的问题 [#66167](https://github.com/pingcap/tidb/issues/66167) [#71737](https://github.com/pingcap/tidb/issues/71737) @[guo-shaoge](https://github.com/guo-shaoge) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/71332 --> <!-- exported-on-2026-12-14 -->
    - 修复 TiDB 可能为 `IndexJoin` 选择不合适的内表索引，导致部分连接查询在从早期版本升级后性能回退的问题 [#70757](https://github.com/pingcap/tidb/issues/70757) @[qw4990](https://github.com/qw4990) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/70881 --> <!-- exported-on-2026-12-14 -->
    - 修复 TiDB 无法在 anti semi join 查询中传播常量，可能导致 `NOT EXISTS` 查询中的过滤条件无法下推的问题 [#62536](https://github.com/pingcap/tidb/issues/62536) @[hawkingrei](https://github.com/hawkingrei) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/72509 --> <!-- exported-on-2026-12-14 -->
    - 通过在计划选择时考虑扫描范围数量和 seek 成本，修复优化器可能为包含大量 `IN` 或等值谓词的查询选择低效访问路径的问题，并新增系统变量 `tidb_opt_range_max_count` 控制该行为 [#70684](https://github.com/pingcap/tidb/issues/70684) @[terry1purcell](https://github.com/terry1purcell) @[King-Dylan](https://github.com/King-Dylan) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/73435 --> <!-- pr: https://github.com/pingcap/tidb/pull/73486 --> <!-- exported-on-2026-12-14 -->
    - 修复统计信息增量持久化缓慢时，部分 TiDB 节点可能遗漏 `SHOW STATS_META` 中的表修改信息更新并跳过 auto-analyze 的问题 [#72742](https://github.com/pingcap/tidb/issues/72742) @[0xPoe](https://github.com/0xPoe) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/72874 --> <!-- exported-on-2026-12-14 -->
    - 修复删除 schema 后，分区统计信息可能未被垃圾回收的问题 [#69394](https://github.com/pingcap/tidb/issues/69394) @[0xPoe](https://github.com/0xPoe) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/69487 --> <!-- exported-on-2026-12-14 -->
    - 修复相关子查询对索引前缀列使用等值条件时，可能使用 `TopN` 而不是 `Limit`，导致 `MIN()` 或 `ORDER BY ... LIMIT` 查询产生不必要排序的问题 [#70216](https://github.com/pingcap/tidb/issues/70216) @[terry1purcell](https://github.com/terry1purcell) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/70324 --> <!-- exported-on-2026-12-14 -->
    - 修复在 common-handle 表上执行包含大量重复值的大 `IN` 列表查询时，可能显著延迟 stop-the-world 操作并影响 TiDB 响应的问题 [#70381](https://github.com/pingcap/tidb/issues/70381) @[gengliqi](https://github.com/gengliqi) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/70510 --> <!-- exported-on-2026-12-14 -->
    - 修复查询在 `GROUP BY` 中使用 `SELECT` 别名时，全局绑定对预处理语句不生效的问题 [#57992](https://github.com/pingcap/tidb/issues/57992) @[qw4990](https://github.com/qw4990) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/69964 --> <!-- exported-on-2026-12-14 -->
    - 修复在主键采用 common-handle 的聚簇表上，通过二级索引扫描并按主键列执行 `ORDER BY` 的查询可能使用不必要的 `TopN` 或 `Sort` 算子、导致执行计划效率降低的问题 [#66644](https://github.com/pingcap/tidb/issues/66644) @[takaidohigasi](https://github.com/takaidohigasi) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/70460 --> <!-- exported-on-2026-12-14 -->
    - 修复使用并行 apply 且带 `ORDER BY` 或 `LIMIT` 的查询，可能丢失所需的行顺序并生成效率更低的执行计划的问题 [#66716](https://github.com/pingcap/tidb/issues/66716) @[terry1purcell](https://github.com/terry1purcell) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/71257 --> <!-- exported-on-2026-12-14 -->
    - 修复聚合谓词下推处理混合合取条件时，语义等价的 `HAVING` 查询和派生表过滤条件可能返回不一致结果的问题 [#66922](https://github.com/pingcap/tidb/issues/66922) @[hawkingrei](https://github.com/hawkingrei) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/67302 --> <!-- pr: https://github.com/pingcap/tidb/pull/72680 --> <!-- exported-on-2026-12-14 -->
    - 修复子查询中包含聚合布尔表达式的语义等价查询，与 `HAVING` 查询相比可能返回不一致结果的问题 [#66947](https://github.com/pingcap/tidb/issues/66947) @[hawkingrei](https://github.com/hawkingrei) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/67302 --> <!-- exported-on-2026-12-14 -->
    - 修复 `ANALYZE TABLE` 后，当全局直方图桶边界拆分了取值相同的行时，分区表上的等值行数估算可能被低估的问题 [#73119](https://github.com/pingcap/tidb/issues/73119) @[qw4990](https://github.com/qw4990) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/73398 --> <!-- exported-on-2026-12-14 -->
    - 修复统计信息中零值或越界的 `TIMESTAMP` 边界在执行计划估算阶段可能产生意外的 `ERROR` 日志或导致基数估算不准确的问题 [#69440](https://github.com/pingcap/tidb/issues/69440) @[winoros](https://github.com/winoros) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/72701 --> <!-- exported-on-2026-12-14 -->
    - 修复高级贪心连接重排算法因只选择一个起始表而可能生成次优执行计划的问题 [#72083](https://github.com/pingcap/tidb/issues/72083) @[winoros](https://github.com/winoros) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/72077 --> <!-- exported-on-2026-12-14 -->
    - 修复连接存活探测与数据包读取并发进行时，TiDB 可能因 `slice bounds out of range` 而发生 panic 的问题 [#71852](https://github.com/pingcap/tidb/issues/71852) @[D3Hunter](https://github.com/D3Hunter) <!-- component: sql-infra --> <!-- pr: https://github.com/pingcap/tidb/pull/71908 --> <!-- exported-on-2026-12-14 -->
    - 修复即使当前 Region 已满足 `LIMIT`，TTL key 有序扫描仍可能反复预取并扫描 TiKV 上的下一个 Region 的问题 [#74423](https://github.com/pingcap/tidb/issues/74423) @[joechenrh](https://github.com/joechenrh) <!-- component: sql-infra --> <!-- pr: https://github.com/pingcap/tidb/pull/74469 --> <!-- exported-on-2026-12-14 -->
    - 修复启用 `require_secure_transport` 并执行 `ALTER INSTANCE RELOAD TLS` 后，当配置了 `ssl-ca` 时，无客户端证书的 TLS 连接失败的问题 [#69870](https://github.com/pingcap/tidb/issues/69870) @[YangKeao](https://github.com/YangKeao) <!-- component: sql-infra --> <!-- pr: https://github.com/pingcap/tidb/pull/73430 --> <!-- exported-on-2026-12-14 -->
    - 修复带括号的日期时间 `INTERVAL` 表达式（如 `date_value + INTERVAL (expression) QUARTER`）无法正确解析的问题，提升 MySQL 兼容性 [#46476](https://github.com/pingcap/tidb/issues/46476) @[D3Hunter](https://github.com/D3Hunter) <!-- component: sql-infra --> <!-- pr: https://github.com/pingcap/tidb/pull/70531 --> <!-- exported-on-2026-12-14 -->
    - 修复部分认证插件在执行 `CHANGE USER` 时的认证检查逻辑不一致、可能导致错误的认证行为或认证失败后无法恢复原会话的问题 [#72988](https://github.com/pingcap/tidb/issues/72988) @[D3Hunter](https://github.com/D3Hunter) <!-- component: sql-infra --> <!-- pr: https://github.com/pingcap/tidb/pull/73015 --> <!-- exported-on-2026-12-14 -->
    - 修复某些配置下会话令牌可能认证到错误账户的问题，并通过保留旧版令牌支持直到集群中所有 TiDB 服务器都达到所需版本，提升升级期间的兼容性 [#72995](https://github.com/pingcap/tidb/issues/72995) @[D3Hunter](https://github.com/D3Hunter) <!-- component: sql-infra --> <!-- pr: https://github.com/pingcap/tidb/pull/73253 --> <!-- exported-on-2026-12-14 -->
    - 修复对 `INFORMATION_SCHEMA` 的查询应用区分大小写的 `LIKE` 谓词时，模式提取可能导致错误结果的问题 [#70825](https://github.com/pingcap/tidb/issues/70825) @[wjhuang2016](https://github.com/wjhuang2016) <!-- component: sql-infra --> <!-- pr: https://github.com/pingcap/tidb/pull/72656 --> <!-- exported-on-2026-12-14 -->
    - 通过升级内置依赖（包括 `golang.org/x/net`、`golang.org/x/crypto`、`golang.org/x/text`、Thrift、JOSE、Brotli、`klauspost/compress` 和 etcd client 包），修复已知的安全漏洞 [#72982](https://github.com/pingcap/tidb/issues/72982) @[D3Hunter](https://github.com/D3Hunter) <!-- component: sql-infra --> <!-- pr: https://github.com/pingcap/tidb/pull/73008 --> <!-- pr: https://github.com/pingcap/tidb/pull/73049 --> <!-- exported-on-2026-12-14 -->
    - 修复按 `table_id` 过滤 `INFORMATION_SCHEMA.TIKV_REGION_STATUS` 时，未包含指定表的索引 Region 的问题 [#67442](https://github.com/pingcap/tidb/issues/67442) @[YangKeao](https://github.com/YangKeao) <!-- component: sql-infra --> <!-- pr: https://github.com/pingcap/tidb/pull/72398 --> <!-- exported-on-2026-12-14 -->
    - 修复一个权限绕过问题：没有 `SELECT` 权限的用户可以使用仅包含常量的查询（如 `SELECT 1 FROM t` 或 `SELECT COUNT(*) FROM t`）读取表，可能暴露表是否存在或行数 [#71495](https://github.com/pingcap/tidb/issues/71495) @[YangKeao](https://github.com/YangKeao) <!-- component: sql-infra --> <!-- pr: https://github.com/pingcap/tidb/pull/71490 --> <!-- exported-on-2026-12-14 -->
    - 修复 TiDB Lightning 全局排序导入在内存压力下可能停滞的问题：内存可用后重试外部数据加载 [#68173](https://github.com/pingcap/tidb/issues/68173) @[D3Hunter](https://github.com/D3Hunter) <!-- component: sql-infra --> <!-- pr: https://github.com/pingcap/tidb/pull/73463 --> <!-- exported-on-2026-12-14 -->
    - 修复使用去重机制的预处理语句在客户端字符集为非 UTF8，或字符集在多次预处理之间发生变化时，可能返回错误字面值和结果元数据的问题 [#69909](https://github.com/pingcap/tidb/issues/69909) @[wjhuang2016](https://github.com/wjhuang2016) <!-- component: sql-infra --> <!-- pr: https://github.com/pingcap/tidb/pull/72997 --> <!-- exported-on-2026-12-14 -->
    - 修复 AutoID leader 故障转移或重启期间，`AUTO_INCREMENT` 插入的写入延迟可能飙升的问题 [#61987](https://github.com/pingcap/tidb/issues/61987) @[mittalrishabh](https://github.com/mittalrishabh) <!-- component: sql-infra --> <!-- pr: https://github.com/pingcap/tidb/pull/73211 --> <!-- exported-on-2026-12-14 -->
    - 修复并发执行 `KILL` 和关闭同一连接时，`KILL` 语句可能因 `runtime error: invalid memory address or nil pointer dereference` 失败或丢失较新的 kill 信号的问题 [#70545](https://github.com/pingcap/tidb/issues/70545) @[YangKeao](https://github.com/YangKeao) <!-- component: sql-infra --> <!-- pr: https://github.com/pingcap/tidb/pull/70776 --> <!-- exported-on-2026-12-14 -->
    - 修复 JSON 函数处理 JSON 数组或对象中的科学计数法数字和 Unicode 路径表达式时，可能 panic、返回截断的输出或拒绝有效的非 ASCII JSON 路径键的问题 [#71829](https://github.com/pingcap/tidb/issues/71829) @[YangKeao](https://github.com/YangKeao) <!-- component: sql-infra --> <!-- pr: https://github.com/pingcap/tidb/pull/72888 --> <!-- exported-on-2026-12-14 -->
    - 修复 `COM_CHANGE_USER` 切换到绑定非默认资源组的用户后，资源组的 `tidb_server_connections` 指标变得不准确的问题 [#71969](https://github.com/pingcap/tidb/issues/71969) @[justin0u0](https://github.com/justin0u0) <!-- component: sql-infra --> <!-- pr: https://github.com/pingcap/tidb/pull/72909 --> <!-- exported-on-2026-12-14 -->
    - 修复不带 `REQUIRE` 子句的 `ALTER USER` 语句，会静默清除现有 TLS 要求（如 `SUBJECT`、`SAN`、`ISSUER` 和 `CIPHER`）的问题 [#70269](https://github.com/pingcap/tidb/issues/70269) @[rohitbanga-db](https://github.com/rohitbanga-db) <!-- component: sql-infra --> <!-- pr: https://github.com/pingcap/tidb/pull/72655 --> <!-- exported-on-2026-12-14 -->
    - 修复启用 `tidb_redact_log` 时，慢事务日志可能使用错误的 SQL 脱敏行为并增加额外的语句规范化开销的问题 [#74291](https://github.com/pingcap/tidb/issues/74291) @[D3Hunter](https://github.com/D3Hunter) <!-- component: sql-infra --> <!-- pr: https://github.com/pingcap/tidb/pull/74392 --> <!-- exported-on-2026-12-14 -->
    - 修复由于 map ABI 处理不兼容，TiDB 无法使用 Go 1.26 构建的问题 [#65761](https://github.com/pingcap/tidb/issues/65761) @[hawkingrei](https://github.com/hawkingrei) <!-- component: sql-infra --> <!-- pr: https://github.com/pingcap/tidb/pull/72048 --> <!-- exported-on-2026-12-14 -->
    - 修复 TiDB 收到不支持的 TiKV RPC 请求时 panic 而不是返回 `Unimplemented` 错误的问题 [#73050](https://github.com/pingcap/tidb/issues/73050) @[wjhuang2016](https://github.com/wjhuang2016) <!-- component: sql-infra --> <!-- pr: https://github.com/pingcap/tidb/pull/73075 --> <!-- exported-on-2026-12-14 -->
    - 修复在 `EXCHANGE PARTITION ... WITHOUT VALIDATION` 之后为分区表添加全局唯一索引，可能错误地成功并遗漏索引项的问题，这会导致查询结果不一致和 `ADMIN CHECK TABLE` 报错 [#70932](https://github.com/pingcap/tidb/issues/70932) @[expxiaoli](https://github.com/expxiaoli) <!-- component: sql-infra, ddl --> <!-- pr: https://github.com/pingcap/tidb/pull/72100 --> <!-- exported-on-2026-12-14 -->
    - 修复列出目录或解码元数据失败时，BR 从对象存储加载元数据可能 panic 或丢失原始错误的问题 [#67704](https://github.com/pingcap/tidb/issues/67704) @[wjhuang2016](https://github.com/wjhuang2016) <!-- component: dumpling --> <!-- pr: https://github.com/pingcap/tidb/pull/71503 --> <!-- exported-on-2026-12-14 -->
    - 通过升级 Go 和 UI 依赖，修复 TiDB Dashboard 中已报告的依赖安全问题 [#1995](https://github.com/pingcap/tidb-dashboard/issues/1995) [#2002](https://github.com/pingcap/tidb-dashboard/issues/2002) @[yibin87](https://github.com/yibin87) <!-- component: tidb-dashboard --> <!-- pr: https://github.com/pingcap/tidb-dashboard/pull/1998 --> <!-- pr: https://github.com/pingcap/tidb-dashboard/pull/1999 --> <!-- pr: https://github.com/pingcap/tidb-dashboard/pull/1996 --> <!-- pr: https://github.com/pingcap/tidb-dashboard/pull/2001 --> <!-- exported-on-2026-12-14 -->
    - 修复协商使用 HTTP/2 时，TiDB Dashboard 可能无法通过 TLS 经由 PD 列出 TiKV store，并报告 HTTP 响应格式错误的问题 [#1941](https://github.com/pingcap/tidb-dashboard/issues/1941) @[yibin87](https://github.com/yibin87) <!-- component: tidb-dashboard --> <!-- pr: https://github.com/pingcap/tidb-dashboard/pull/1943 --> <!-- exported-on-2026-12-14 -->
    - 修复 TiDB Dashboard 中只读的分享码 (share-code) 会话，可以通过创建和删除 API 修改语句计划绑定的问题 [#1930](https://github.com/pingcap/tidb-dashboard/issues/1930) @[yibin87](https://github.com/yibin87) <!-- component: tidb-dashboard --> <!-- pr: https://github.com/pingcap/tidb-dashboard/pull/1936 --> <!-- exported-on-2026-12-14 -->
    - 修复 TiDB Dashboard 性能分析可能允许已认证用户通过特制分析目标执行操作系统命令的问题，并要求用户具备写权限才能启动性能分析组 [#1931](https://github.com/pingcap/tidb-dashboard/issues/1931) @[yibin87](https://github.com/yibin87) <!-- component: tidb-dashboard --> <!-- pr: https://github.com/pingcap/tidb-dashboard/pull/1936 --> <!-- exported-on-2026-12-14 -->
    - 修复 TiDB Dashboard 日志搜索中的路径遍历漏洞，该漏洞可能使已认证用户通过特制目标名称在配置的日志存储目录之外创建或覆盖 ZIP 压缩包 [#1933](https://github.com/pingcap/tidb-dashboard/issues/1933) @[yibin87](https://github.com/yibin87) <!-- component: tidb-dashboard --> <!-- pr: https://github.com/pingcap/tidb-dashboard/pull/1936 --> <!-- exported-on-2026-12-14 -->
    - 修复启用异步 BatchGet 时，取消查询可能导致后续对 TiKV 的请求挂起或超时的问题 [#70160](https://github.com/pingcap/tidb/issues/70160) @[cfzjywxk](https://github.com/cfzjywxk) <!-- component: transaction --> <!-- pr: https://github.com/pingcap/tidb/pull/73663 --> <!-- exported-on-2026-12-14 -->
    - 修复查询 kill 信号可能中断悲观锁回滚，并留下孤儿锁直到锁 TTL 过期的问题 [#70974](https://github.com/pingcap/tidb/issues/70974) @[King-Dylan](https://github.com/King-Dylan) <!-- component: transaction --> <!-- pr: https://github.com/pingcap/tidb/pull/72514 --> <!-- exported-on-2026-12-14 -->
    - 修复瞬时 DNS 或网络故障导致首次 etcd 端点同步超时，进而使 TiDB 和 BR 可能启动失败的问题 [#73443](https://github.com/pingcap/tidb/issues/73443) [#2107](https://github.com/tikv/client-go/issues/2107) @[ekexium](https://github.com/ekexium) <!-- component: transaction --> <!-- pr: https://github.com/pingcap/tidb/pull/73441 --> <!-- exported-on-2026-12-14 -->
    - 修复查询被取消或超出内存限制时，TiDB 在语句回滚期间可能 panic 的问题 [#71966](https://github.com/pingcap/tidb/issues/71966) @[King-Dylan](https://github.com/King-Dylan) <!-- component: transaction, execution --> <!-- pr: https://github.com/pingcap/tidb/pull/72018 --> <!-- exported-on-2026-12-14 -->
    - 修复对带无符号聚簇主键的表进行有序表扫描时，可能遗漏同一事务中未提交行的问题（尤其是在使用索引 Hint 时） [#72432](https://github.com/pingcap/tidb/issues/72432) @[qw4990](https://github.com/qw4990) <!-- component: transaction, execution --> <!-- pr: https://github.com/pingcap/tidb/pull/72891 --> <!-- exported-on-2026-12-14 -->
    - 修复优化器某些表达式重写路径中的列权限检查不一致，可能错误地拒绝某些查询（如包含 `GROUP BY` 表达式或涉及生成列的语句）并报 `ErrColumnaccessDenied` 的问题 [#75239](https://github.com/pingcap/tidb/issues/75239) @[expxiaoli](https://github.com/expxiaoli) <!-- component: ddl, sql-infra --> <!-- pr: https://github.com/pingcap/tidb/pull/75240 --> <!-- exported-on-2026-12-25 -->
    - 修复当复合索引具有相同的前导列时，优化器可能因为高估 union `IndexMerge` 的行数，而不为 `AND` 和 `OR` 条件选择 `IndexMerge` 的问题 [#75052](https://github.com/pingcap/tidb/issues/75052) @[time-and-fate](https://github.com/time-and-fate) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/75168 --> <!-- exported-on-2026-12-25 -->
    - 修复末尾非数组列的扫描范围简化为单个值时，`IndexMerge` 无法使用复合多值索引、导致查询回退到另一个索引或全表扫描的问题 [#75062](https://github.com/pingcap/tidb/issues/75062) @[time-and-fate](https://github.com/time-and-fate) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/75202 --> <!-- exported-on-2026-12-25 -->
    - 修复 TiDB 对一些可空索引列上的 `ORDER BY` 查询不必要地添加 `Sort` 算子的问题，例如 `ORDER BY col IS NULL, col`、`ORDER BY CASE WHEN col IS NULL THEN 1 ELSE 0 END, col`，以及 `ORDER BY -col DESC` 等反向表达式 [#72473](https://github.com/pingcap/tidb/issues/72473) @[terry1purcell](https://github.com/terry1purcell) <!-- component: planner --> <!-- pr: https://github.com/pingcap/tidb/pull/75179 --> <!-- pr: https://github.com/pingcap/tidb/pull/74885 --> <!-- exported-on-2026-12-25 -->
    - 修复当多个账户使用相同的用户名但 host 模式不同时，权限、角色和默认角色查找可能匹配到意外账户的问题 [#75247](https://github.com/pingcap/tidb/issues/75247) @[YangKeao](https://github.com/YangKeao) <!-- component: sql-infra --> <!-- pr: https://github.com/pingcap/tidb/pull/75391 --> <!-- exported-on-2026-12-25 -->
    - 修复 LDAP SASL 认证不校验绑定的 LDAP DN 是否与预期的用户 DN 匹配的问题 [#75245](https://github.com/pingcap/tidb/issues/75245) @[YangKeao](https://github.com/YangKeao) <!-- component: sql-infra --> <!-- pr: https://github.com/pingcap/tidb/pull/75312 --> <!-- exported-on-2026-12-25 -->
    - 修复通过旧版兼容路径设置实例级系统变量（不使用 `SET GLOBAL`）时，可能绕过必需的 `SUPER` 或 `SYSTEM_VARIABLES_ADMIN` 权限检查的问题 [#75255](https://github.com/pingcap/tidb/issues/75255) @[expxiaoli](https://github.com/expxiaoli) <!-- component: sql-infra, execution --> <!-- pr: https://github.com/pingcap/tidb/pull/75401 --> <!-- exported-on-2026-12-25 -->
    - 修复查询 TiFlash 系统表时可能未正确转义 `tidb_database` 和 `tidb_table` 谓词值，导致特制输入可能绕过预期过滤条件并暴露非预期元数据的问题 [#75196](https://github.com/pingcap/tidb/issues/75196) @[JaySon-Huang](https://github.com/JaySon-Huang) <!-- component: storage --> <!-- pr: https://github.com/pingcap/tidb/pull/75205 --> <!-- exported-on-2026-12-25 -->
    - 修复 TiDB Dashboard 日志搜索和手动性能分析接受无效诊断目标，或在性能分析请求期间跟随 HTTP 重定向，可能导致意外访问不属于集群的端点的问题 [#2036](https://github.com/pingcap/tidb-dashboard/issues/2036) @[yibin87](https://github.com/yibin87) <!-- component: tidb-dashboard --> <!-- pr: https://github.com/pingcap/tidb-dashboard/pull/2038 --> <!-- exported-on-2026-12-25 -->

+ TiKV

    - 修复使用 `gcp_v2` 后端的 Google Cloud Storage 上传停滞，可能导致 TiKV 节点上的日志备份无限期阻塞的问题。现在每个对象上传在 15 分钟后超时 [#20227](https://github.com/tikv/tikv/issues/20227) @[madhavramesh](https://github.com/madhavramesh) <!-- component: tikv --> <!-- pr: https://github.com/tikv/tikv/pull/20417 --> <!-- exported-on-2026-12-14 -->
    - 修复分裂产生的 Region 没有持久化的初始 Raft 状态时，BR 快照恢复在元数据收集期间失败的问题 [#20093](https://github.com/tikv/tikv/issues/20093) @[YuJuncen](https://github.com/YuJuncen) <!-- component: br --> <!-- pr: https://github.com/tikv/tikv/pull/20365 --> <!-- exported-on-2026-12-14 -->
    - 修复拆分 Region 可能导致 TiKV 延迟尖峰的问题 [#18256](https://github.com/tikv/tikv/issues/18256) @[overvenus](https://github.com/overvenus) <!-- component: tikv --> <!-- pr: https://github.com/tikv/tikv/pull/18739 --> <!-- exported-on-2026-12-14 -->
    - 修复 `compact-log-backup` 日志可能显示无效或误导性的 `shift_date`、`from_date` 和 `until_date` 时间戳的问题 [#20037](https://github.com/tikv/tikv/issues/20037) @[hbisheng](https://github.com/hbisheng) <!-- component: tikv --> <!-- pr: https://github.com/tikv/tikv/pull/20043 --> <!-- exported-on-2026-12-14 -->
    - 修复扫描大量空范围的 Coprocessor 请求，可能独占统一读线程池 (unified read pool) 的 worker 并延迟较短请求的问题 [#20204](https://github.com/tikv/tikv/issues/20204) @[overvenus](https://github.com/overvenus) <!-- component: tikv --> <!-- pr: https://github.com/tikv/tikv/pull/20336 --> <!-- exported-on-2026-12-14 -->
    - 修复 TiKV 优雅退出会等待进行中的手动 compaction 完成，导致重启延迟数分钟的问题 [#20202](https://github.com/tikv/tikv/issues/20202) @[vldmit](https://github.com/vldmit) <!-- component: tikv --> <!-- pr: https://github.com/tikv/tikv/pull/20214 --> <!-- exported-on-2026-12-14 -->
    - 修复读请求在等待 TiKV 获取快照时可能无限期挂起的问题。TiKV 现在在请求超过截止时间时返回超时错误 [#19758](https://github.com/tikv/tikv/issues/19758) @[NasitSony](https://github.com/NasitSony) <!-- component: tikv --> <!-- pr: https://github.com/tikv/tikv/pull/20172 --> <!-- exported-on-2026-12-14 -->
    - 修复 peer 变更或 Region 元数据更新后，Region 的 resolved-ts 可能停止推进、导致 TiCDC 同步停滞的问题 [#19768](https://github.com/tikv/tikv/issues/19768) @[hbisheng](https://github.com/hbisheng) <!-- component: tikv --> <!-- pr: https://github.com/tikv/tikv/pull/20097 --> <!-- exported-on-2026-12-14 -->
    - 修复启用公平锁 (fair locking) 时，大量事务在热点 key 上竞争，可能导致 TiKV 内存耗尽的问题 [#19846](https://github.com/tikv/tikv/issues/19846) @[ekexium](https://github.com/ekexium) <!-- component: tikv --> <!-- pr: https://github.com/tikv/tikv/pull/20025 --> <!-- exported-on-2026-12-14 -->
    - 修复 TiKV 在写入流量突增后可能不必要地对写入限流，并一直持续到同一列族下一次 flush 的问题 [#20444](https://github.com/tikv/tikv/issues/20444) @[LykxSassinator](https://github.com/LykxSassinator) <!-- component: tikv --> <!-- pr: https://github.com/tikv/tikv/pull/20463 --> <!-- exported-on-2026-12-14 -->
    - 修复 TiKV 重新排队悲观锁请求时取消该请求，可能导致死锁、阻塞事务调度并触发重复 `ServerIsBusy` 错误的问题 [#20074](https://github.com/tikv/tikv/issues/20074) @[ekexium](https://github.com/ekexium) <!-- component: tikv --> <!-- pr: https://github.com/tikv/tikv/pull/20110 --> <!-- exported-on-2026-12-14 -->
    - 修复清理事务锁时，如果另一个事务在原主锁的 key 上持有共享锁，可能返回意外的 `PrimaryMismatch` 错误的问题 [#20117](https://github.com/tikv/tikv/issues/20117) @[wfxr](https://github.com/wfxr) <!-- component: transaction --> <!-- pr: https://github.com/tikv/tikv/pull/20121 --> <!-- exported-on-2026-12-14 -->
    - 修复启用公平锁时，恢复执行的请求在未获取锁的情况下失败后，等待该 key 上锁的悲观锁请求可能一直阻塞到 `wait-for-lock-timeout` 的问题 [#20339](https://github.com/tikv/tikv/issues/20339) @[madhavramesh](https://github.com/madhavramesh) <!-- component: transaction --> <!-- pr: https://github.com/tikv/tikv/pull/20416 --> <!-- exported-on-2026-12-14 -->
    - 修复 TiKV 中垃圾回收与 Raft 快照应用重叠时，已删除数据可能重新出现的问题 [#20503](https://github.com/tikv/tikv/issues/20503) @[jiadebin](https://github.com/jiadebin) <!-- component: tikv --> <!-- pr: https://github.com/tikv/tikv/pull/20530 --> <!-- exported-on-2026-12-25 -->
    - 修复日志备份在重试上传或两次 flush 完成时间相近时，发布的 checkpoint 可能超前于已持久化的备份数据，进而可能导致按时间点恢复遗漏已提交数据的问题 [#19897](https://github.com/tikv/tikv/issues/19897) @[YuJuncen](https://github.com/YuJuncen) <!-- component: br --> <!-- pr: https://github.com/tikv/tikv/pull/20547 -->
    - 修复 Region 在观测重试期间发生分裂后，日志备份的 checkpoint 可能停止推进的问题 [#20455](https://github.com/tikv/tikv/issues/20455) @[YuJuncen](https://github.com/YuJuncen) <!-- component: tikv --> <!-- pr: https://github.com/tikv/tikv/pull/20547 -->
    - 修复日志备份任务在查找 checkpoint 期间被暂停、随后恢复时，可能遗漏记录的问题 [#20502](https://github.com/tikv/tikv/issues/20502) @[YuJuncen](https://github.com/YuJuncen) <!-- component: tikv --> <!-- pr: https://github.com/tikv/tikv/pull/20547 -->

+ PD

    - 通过升级 gRPC、OpenTelemetry 和其他第三方依赖，修复 PD 的已知安全漏洞 [#11455](https://github.com/tikv/pd/issues/11455) [#11583](https://github.com/tikv/pd/issues/11583) @[JmPotato](https://github.com/JmPotato) @[rleungx](https://github.com/rleungx) <!-- component: pd --> <!-- pr: https://github.com/tikv/pd/pull/11459 --> <!-- pr: https://github.com/tikv/pd/pull/11579 --> <!-- exported-on-2026-12-14 -->
    - 修复 PD 配置文件中 `schedule.max-store-preparing-time` 设置为 `0s` 不生效、使用默认值 `48h` 的问题 [#10262](https://github.com/tikv/pd/issues/10262) @[bufferflies](https://github.com/bufferflies) <!-- component: pd --> <!-- pr: https://github.com/tikv/pd/pull/11157 --> <!-- exported-on-2026-12-14 -->
    - 缓解启用 split scatter（`schedule.split-scatter-schedule-limit` 大于 `0`）后，基于负载的 Region 分裂可能导致查询性能下降的问题，该问题是由于 PD 可能将 leader 转移到统一读线程池已经繁忙的 TiKV 节点所致 [#10830](https://github.com/tikv/pd/issues/10830) @[lhy1024](https://github.com/lhy1024) <!-- component: pd --> <!-- pr: https://github.com/tikv/pd/pull/11604 --> <!-- exported-on-2026-12-14 -->
    - 修复已移除 TiKV 节点的监控指标可能残留在 PD 中，直到下次 PD leader 切换的问题 [#11126](https://github.com/tikv/pd/issues/11126) @[bufferflies](https://github.com/bufferflies) <!-- component: pd --> <!-- pr: https://github.com/tikv/pd/pull/11605 --> <!-- pr: https://github.com/tikv/pd/pull/11173 --> <!-- exported-on-2026-12-14 -->
    - 修复 PD 可能将热点 Region 调度到被检测为慢或正在退出的 TiKV 节点，导致这些节点恢复时出现延迟尖峰的问题 [#10936](https://github.com/tikv/pd/issues/10936) @[LykxSassinator](https://github.com/LykxSassinator) <!-- component: pd --> <!-- pr: https://github.com/tikv/pd/pull/10972 --> <!-- exported-on-2026-12-14 -->
    - 修复启用 `security.redact-info-log` 时，PD 日志中某些敏感信息（如 Region key、请求参数和 placement rule 数据）未脱敏的问题 [#8419](https://github.com/tikv/pd/issues/8419) @[Tema](https://github.com/Tema) <!-- component: pd --> <!-- pr: https://github.com/tikv/pd/pull/11441 --> <!-- exported-on-2026-12-14 -->
    - 修复被阻塞的 etcd 成员可能导致 PD 无法保存 TSO 并中断 TSO 服务的问题 [#9981](https://github.com/tikv/pd/issues/9981) @[bufferflies](https://github.com/bufferflies) <!-- component: pd --> <!-- pr: https://github.com/tikv/pd/pull/11327 -->

+ TiFlash

    - 修复 `GetTiFlashSystemTable` 可能读取 `system` 数据库之外的表的问题 [#11198](https://github.com/pingcap/tiflash/issues/11198) @[JaySon-Huang](https://github.com/JaySon-Huang) <!-- component: storage --> <!-- pr: https://github.com/pingcap/tiflash/pull/11287 --> <!-- pr: https://github.com/pingcap/tiflash/pull/11230 --> <!-- exported-on-2026-12-14 -->
    - 修复配置 profile 包含未知或已删除的设置时，TiFlash 拒绝启动的问题 [#11174](https://github.com/pingcap/tiflash/issues/11174) @[JinheLin](https://github.com/JinheLin) <!-- component: storage --> <!-- pr: https://github.com/pingcap/tiflash/pull/11178 --> <!-- exported-on-2026-12-14 -->
    - 修复列变更 DDL 后，应用带有额外列 ID 的历史行时，TiFlash 反复同步表结构的问题 [#11163](https://github.com/pingcap/tiflash/issues/11163) @[JinheLin](https://github.com/JinheLin) <!-- component: storage --> <!-- pr: https://github.com/pingcap/tiflash/pull/11179 --> <!-- pr: https://github.com/pingcap/tiflash/pull/11243 --> <!-- exported-on-2026-12-14 -->
    - 修复 compaction 或后台 GC 期间读取 DMFile 中的空子文件时，TiFlash 可能因 `Integer divide by zero` 错误崩溃的问题，尤其是在处理 `VECTOR(N) DEFAULT NULL` 数据时 [#10809](https://github.com/pingcap/tiflash/issues/10809) @[JinheLin](https://github.com/JinheLin) <!-- component: storage --> <!-- pr: https://github.com/pingcap/tiflash/pull/11359 --> <!-- exported-on-2026-12-14 -->
    - 修复全局 `LIMIT` 提前终止右、全外、右半或右反半哈希连接的探测 (probe) 阶段时，MPP 查询可能挂起的问题 [#11088](https://github.com/pingcap/tiflash/issues/11088) @[windtalker](https://github.com/windtalker) <!-- component: tiflash --> <!-- pr: https://github.com/pingcap/tiflash/pull/11276 --> <!-- exported-on-2026-12-14 -->
    - 修复 TiFlash 处理无效 decimal scale 设置、无效 MPP 连接或分区输入、无效 `TRIM` 方向或截断的 UTF-8 `LIKE` 输入时，可能崩溃或进行过多处理的问题 [#11305](https://github.com/pingcap/tiflash/issues/11305) @[windtalker](https://github.com/windtalker) <!-- component: tiflash --> <!-- pr: https://github.com/pingcap/tiflash/pull/11324 --> <!-- exported-on-2026-12-14 -->
    - 修复 TiFlash 处理格式错误的 `IN` 或 `GROUP_CONCAT` 表达式、无效的 DAG 响应 chunk 大小、格式错误的 Join 执行器，或接收者数量或并发数为 0 时，可能挂起或崩溃的问题 [#11234](https://github.com/pingcap/tiflash/issues/11234) @[windtalker](https://github.com/windtalker) <!-- component: tiflash --> <!-- pr: https://github.com/pingcap/tiflash/pull/11270 --> <!-- exported-on-2026-12-14 -->
    - 修复 TiFlash 未正确拒绝无效的 `Expand` 计划，在分组列引用格式错误或越界时可能表现出意外行为的问题 [#11182](https://github.com/pingcap/tiflash/issues/11182) @[windtalker](https://github.com/windtalker) <!-- component: tiflash --> <!-- pr: https://github.com/pingcap/tiflash/pull/11266 --> <!-- exported-on-2026-12-14 -->
    - 修复 TiFlash 在解码或跳过格式错误的 compact byte 和 float32 vector 数据时，可能越界读取或尝试分配过多内存的问题 [#11228](https://github.com/pingcap/tiflash/issues/11228) @[windtalker](https://github.com/windtalker) <!-- component: tiflash --> <!-- pr: https://github.com/pingcap/tiflash/pull/11271 --> <!-- exported-on-2026-12-14 -->
    - 修复 TiFlash 诊断 RPC 未能始终遵循服务端安全配置，导致在自定义设置下请求处理不正确的问题 [#11180](https://github.com/pingcap/tiflash/issues/11180) @[windtalker](https://github.com/windtalker) <!-- component: tiflash --> <!-- pr: https://github.com/pingcap/tiflash/pull/11269 --> <!-- exported-on-2026-12-14 -->
    - 修复 TiFlash 在排序规则操作和模式匹配中可能错误处理截断的 UTF-8 输入，导致序列化 key 缓冲区大小错误的问题 [#11134](https://github.com/pingcap/tiflash/issues/11134) [#11439](https://github.com/pingcap/tiflash/issues/11439) @[windtalker](https://github.com/windtalker) <!-- component: tiflash --> <!-- pr: https://github.com/pingcap/tiflash/pull/11146 --> <!-- exported-on-2026-12-14 --> <!-- pr: https://github.com/pingcap/tiflash/pull/11443 -->
    - 修复 CHBlock 行数格式错误，或 decimal 字符串转换的精度或小数位数过大时，可能分配过多内存或导致 TiFlash 崩溃的问题 [#11297](https://github.com/pingcap/tiflash/issues/11297) @[windtalker](https://github.com/windtalker) <!-- component: tiflash --> <!-- pr: https://github.com/pingcap/tiflash/pull/11302 --> <!-- exported-on-2026-12-14 -->
    - 修复解析深度嵌套的 SQL 时可能发生的 TiFlash 崩溃问题：现在返回受控的递归深度错误 [#11231](https://github.com/pingcap/tiflash/issues/11231) @[windtalker](https://github.com/windtalker) <!-- component: tiflash --> <!-- pr: https://github.com/pingcap/tiflash/pull/11273 --> <!-- exported-on-2026-12-14 -->
    - 修复 TiFlash 未能始终拒绝格式错误的执行请求和无效的 JSON 或 chunk 数据，可能导致意外失败的问题 [#11282](https://github.com/pingcap/tiflash/issues/11282) @[windtalker](https://github.com/windtalker) <!-- component: tiflash --> <!-- pr: https://github.com/pingcap/tiflash/pull/11303 --> <!-- exported-on-2026-12-14 -->
    - 修复填充 (padding) 函数处理截断的 UTF-8 填充字符串时，可能返回意外结果的问题 [#11132](https://github.com/pingcap/tiflash/issues/11132) @[windtalker](https://github.com/windtalker) <!-- component: tiflash --> <!-- pr: https://github.com/pingcap/tiflash/pull/11145 --> <!-- exported-on-2026-12-14 -->
    - 修复 TiFlash 未正确拒绝格式错误的二进制 JSON 输入，在处理截断的对象键或数值时可能出现意外行为的问题 [#11194](https://github.com/pingcap/tiflash/issues/11194) @[windtalker](https://github.com/windtalker) <!-- component: tiflash --> <!-- pr: https://github.com/pingcap/tiflash/pull/11267 --> <!-- exported-on-2026-12-14 -->
    - 修复格式错误的 DAG/MPP 或 CTE 请求包含无效的最终投影输出偏移时，可能发生的 TiFlash 崩溃问题 [#11252](https://github.com/pingcap/tiflash/issues/11252) @[windtalker](https://github.com/windtalker) <!-- component: tiflash --> <!-- pr: https://github.com/pingcap/tiflash/pull/11275 --> <!-- exported-on-2026-12-14 -->
    - 修复对格式错误的 UTF-8 输入使用起始位置参数时，`REGEXP_INSTR()`、`REGEXP_SUBSTR()` 和 `REGEXP_REPLACE()` 可能返回错误结果或越界访问内存的问题 [#11176](https://github.com/pingcap/tiflash/issues/11176) @[windtalker](https://github.com/windtalker) <!-- component: tiflash --> <!-- pr: https://github.com/pingcap/tiflash/pull/11265 --> <!-- exported-on-2026-12-14 -->
    - 修复解码格式错误的 Arrow chunk 时，TiFlash 可能越界读取或崩溃的问题 [#11223](https://github.com/pingcap/tiflash/issues/11223) @[windtalker](https://github.com/windtalker) <!-- component: tiflash --> <!-- pr: https://github.com/pingcap/tiflash/pull/11272 --> <!-- exported-on-2026-12-14 -->
    - 修复 `ELT()` 收到超大的无符号索引，或 DAG 请求包含无效 `JOIN` 或排序参数时，TiFlash 可能崩溃的问题 [#11241](https://github.com/pingcap/tiflash/issues/11241) @[windtalker](https://github.com/windtalker) <!-- component: tiflash --> <!-- pr: https://github.com/pingcap/tiflash/pull/11274 --> <!-- exported-on-2026-12-14 -->

+ Tools

    + Backup & Restore (BR)

        - 修复 BR 可能在启动日志、PITR checkpoint 日志以及存储或 master-key 校验错误中暴露凭证的问题 [#71858](https://github.com/pingcap/tidb/issues/71858) @[pingyu](https://github.com/pingyu) <!-- component: br --> <!-- pr: https://github.com/pingcap/tidb/pull/72586 --> <!-- exported-on-2026-12-14 -->
        - 修复 BR PITR 使用 `--rename` 恢复到不同 schema 后，使用 `AUTO_ID_CACHE=1` 的表第一次 `INSERT` 可能因 duplicate entry 错误失败的问题 [#72933](https://github.com/pingcap/tidb/issues/72933) @[LykxSassinator](https://github.com/LykxSassinator) <!-- component: br --> <!-- pr: https://github.com/pingcap/tidb/pull/72942 --> <!-- exported-on-2026-12-14 -->
        - 修复备份或 KV 数据恢复期间移除 PD 调度器失败时，BR 可能报告成功但备份目录为空的问题 [#70034](https://github.com/pingcap/tidb/issues/70034) @[wjhuang2016](https://github.com/wjhuang2016) <!-- component: br --> <!-- pr: https://github.com/pingcap/tidb/pull/73130 --> <!-- exported-on-2026-12-14 -->
        - 修复当 TiCDC changefeed 的有效 checkpoint 时间戳早于恢复时间戳而阻塞恢复时，BR 错误消息具有误导性的问题，并澄清仅暂停 changefeed 无法解决冲突 [#70719](https://github.com/pingcap/tidb/issues/70719) @[Leavrth](https://github.com/Leavrth) <!-- component: br --> <!-- pr: https://github.com/pingcap/tidb/pull/73388 --> <!-- exported-on-2026-12-14 -->
        - 修复当上游和下游排序规则相同时，SQL `RESTORE` 使用 `WITH_SYS_TABLE = TRUE` 将权限表恢复到已升级的集群可能失败的问题 [#73048](https://github.com/pingcap/tidb/issues/73048) @[Leavrth](https://github.com/Leavrth) <!-- component: br --> <!-- pr: https://github.com/pingcap/tidb/pull/73389 --> <!-- exported-on-2026-12-14 -->
        - 修复 BR 无法恢复从早期 TiDB 版本升级的集群的系统表的问题：可空的 `mysql.user` 权限列导致 `incompatible system table` 错误 [#67210](https://github.com/pingcap/tidb/issues/67210) @[lohmag](https://github.com/lohmag) <!-- component: br --> <!-- pr: https://github.com/pingcap/tidb/pull/73387 --> <!-- exported-on-2026-12-14 -->
        - 修复元数据加载过程中获取对象存储目录列表失败时，BR 可能 panic 或错误地报告迭代结束的问题 [#70807](https://github.com/pingcap/tidb/issues/70807) @[wjhuang2016](https://github.com/wjhuang2016) <!-- component: br --> <!-- pr: https://github.com/pingcap/tidb/pull/71503 --> <!-- exported-on-2026-12-14 -->
        - 修复 BR 读取损坏或截断的日志备份元数据、加密的元数据或日志 KV 条目时可能 panic 的问题，现在改为返回错误 [#73544](https://github.com/pingcap/tidb/issues/73544) @[Leavrth](https://github.com/Leavrth) <!-- component: br --> <!-- pr: https://github.com/pingcap/tidb/pull/73627 --> <!-- exported-on-2026-12-14 -->
        - 修复 TiKV 从网络故障恢复后，由于 TiDB advancer 的锁清理延迟，BR 按时间点恢复的 checkpoint 追赶缓慢的问题 [#68892](https://github.com/pingcap/tidb/issues/68892) @[Leavrth](https://github.com/Leavrth) <!-- component: br --> <!-- pr: https://github.com/pingcap/tidb/pull/72575 --> <!-- exported-on-2026-12-14 -->
        - 修复 BR PITR 恢复在查找 leader 时，PD 未返回过期 Region 的信息可能导致 panic 的问题 [#70494](https://github.com/pingcap/tidb/issues/70494) @[Leavrth](https://github.com/Leavrth) <!-- component: br --> <!-- pr: https://github.com/pingcap/tidb/pull/70843 --> <!-- exported-on-2026-12-14 -->
        - 修复 BR PITR 在日志回放后同步自增 ID 分配器失败仍可能报告成功、进而可能导致恢复的 ID 被复用和恢复的行被覆盖的问题 [#70093](https://github.com/pingcap/tidb/issues/70093) @[wjhuang2016](https://github.com/wjhuang2016) <!-- component: br --> <!-- pr: https://github.com/pingcap/tidb/pull/73338 --> <!-- exported-on-2026-12-14 -->
        - 修复当 `backupmeta` 文件小于 16 字节时，BR 读取或恢复 AES 加密的备份元数据可能 panic 的问题，现在改为返回错误 [#73431](https://github.com/pingcap/tidb/issues/73431) @[Leavrth](https://github.com/Leavrth) <!-- component: br --> <!-- pr: https://github.com/pingcap/tidb/pull/73448 --> <!-- exported-on-2026-12-14 -->
        - 修复同一 meta key 存在多个符合条件的版本，且恢复流程丢弃已提交写入所引用的默认列族值时，BR 按时间点恢复可能得到不可读元数据的问题 [#68539](https://github.com/pingcap/tidb/issues/68539) @[Leavrth](https://github.com/Leavrth) <!-- component: br --> <!-- pr: https://github.com/pingcap/tidb/pull/74524 --> <!-- exported-on-2026-12-22 -->
        - 修复失败的 BR 快照恢复可能发布指向缺失元数据的引用，并阻塞后续按时间点恢复的问题 [#70105](https://github.com/pingcap/tidb/issues/70105) @[wjhuang2016](https://github.com/wjhuang2016) <!-- component: br --> <!-- pr: https://github.com/pingcap/tidb/pull/73132 --> <!-- exported-on-2026-12-14 -->
        - 修复 BR 升级后无法读取旧版日志恢复黑名单文件、使重复执行按时间点恢复和 `br log truncate` 无法正常工作的问题 [#70137](https://github.com/pingcap/tidb/issues/70137) @[RidRisR](https://github.com/RidRisR) <!-- component: br --> <!-- pr: https://github.com/pingcap/tidb/pull/73133 --> <!-- exported-on-2026-12-14 -->
        - 修复 BR 恢复在 schema 或数据文件元数据读取错误后可能错误地报告成功、进而可能导致恢复的表不完整的问题 [#70128](https://github.com/pingcap/tidb/issues/70128) [#70135](https://github.com/pingcap/tidb/issues/70135) @[wjhuang2016](https://github.com/wjhuang2016) <!-- component: br --> <!-- pr: https://github.com/pingcap/tidb/pull/73131 --> <!-- exported-on-2026-12-14 -->
        - 修复小规模 BR 按时间点恢复在加载大量已导入 SST 的元数据对象时速度缓慢的问题，并改进日志截断，使其在瞬时元数据读取错误后不再停滞 [#74882](https://github.com/pingcap/tidb/issues/74882) @[YuJuncen](https://github.com/YuJuncen) <!-- component: br --> <!-- pr: https://github.com/pingcap/tidb/pull/74788 --> <!-- exported-on-2026-12-25 -->

    + TiCDC

        - 通过将 Sarama 升级到 v1.61.1，修复 Kafka 消息在重试期间可能乱序发送的问题 [#6515](https://github.com/pingcap/ticdc/issues/6515) @[3AceShowHand](https://github.com/3AceShowHand) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6411 --> <!-- exported-on-2026-12-14 -->
        - 修复视图 DDL 可能导致 TiCDC 在同步期间 panic、同步停滞或保留过期 schema 元数据的问题 [#6548](https://github.com/pingcap/ticdc/issues/6548) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6801 --> <!-- exported-on-2026-12-14 -->
        - 修复下游故障后 changefeed 可能停留在 `warning` 状态，无法在下游集群恢复后自动恢复的问题 [#6134](https://github.com/pingcap/ticdc/issues/6134) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6150 --> <!-- exported-on-2026-12-14 -->
        - 修复 TiCDC redo log changefeed 使用外部存储时，在大事务或大量 DDL 负载期间 checkpoint 延迟增加、吞吐量降低的问题 [#5936](https://github.com/pingcap/ticdc/issues/5936) [#3957](https://github.com/pingcap/ticdc/issues/3957) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6555 --> <!-- exported-on-2026-12-14 -->
        - 修复 TiCDC 允许在上游集群运行 Lightning 物理导入、BR 恢复或 `IMPORT INTO` 任务时创建 changefeed，可能导致同步不完整的问题 [#1616](https://github.com/pingcap/ticdc/issues/1616) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6629 --> <!-- exported-on-2026-12-14 -->
        - 修复 TiCDC 老架构中瞬时 Kafka 错误可能导致 Kafka sink 停滞并阻止 checkpoint 推进的问题。该修复将 Sarama 升级到 v1.61.1 [#6041](https://github.com/pingcap/ticdc/issues/6041) [#12874](https://github.com/pingcap/tiflow/issues/12874) @[3AceShowHand](https://github.com/3AceShowHand) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/tiflow/pull/12877 --> <!-- exported-on-2026-12-14 -->
        - 修复 TiCDC 在 MySQL sink 中重试仅部分语句已执行的批次时，可能跳过剩余的 `CREATE TABLE` 语句、导致后续 DML 同步失败的问题 [#6725](https://github.com/pingcap/ticdc/issues/6725) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6797 --> <!-- exported-on-2026-12-14 -->
        - 修复 TiCDC 存储消费者发现比全局 checkpoint 更新的数据文件并跳过较旧 DML 文件时，可能产生数据不一致的问题 [#4885](https://github.com/pingcap/ticdc/issues/4885) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/5939 --> <!-- exported-on-2026-12-14 -->
        - 修复删除 changefeed 的操作与暂停或 checkpoint 更新竞争时可能丢失，导致 changefeed 在 coordinator 故障转移后被恢复的问题 [#6244](https://github.com/pingcap/ticdc/issues/6244) @[lidezhu](https://github.com/lidezhu) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6611 --> <!-- exported-on-2026-12-14 -->
        - 修复指定的 changefeed ID 已存在时，`POST /api/v2/changefeeds` 返回 HTTP 500 而不是 HTTP 400 的问题 [#5427](https://github.com/pingcap/ticdc/issues/5427) @[rajneesh2k10](https://github.com/rajneesh2k10) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6554 --> <!-- exported-on-2026-12-14 -->
        - 修复 TiCDC 自动拆分带 `NONCLUSTERED PRIMARY KEY` 的表时，乱序的 `DELETE` 和 `INSERT` 操作可能删除复用同一主键的新插入行，从而导致潜在下游数据丢失的问题 [#6418](https://github.com/pingcap/ticdc/issues/6418) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6652 --> <!-- exported-on-2026-12-14 -->
        - 修复当传入的 `Host` 头包含无效或不可达地址时，某些 TiCDC OpenAPI v2 changefeed 元数据请求返回 HTTP 500 的问题 [#6217](https://github.com/pingcap/ticdc/issues/6217) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6396 --> <!-- exported-on-2026-12-14 -->
        - 修复将表从系统 schema 重命名到普通 schema 时导致 TiCDC 发生 panic 的问题 [#2983](https://github.com/pingcap/ticdc/issues/2983) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6631 --> <!-- exported-on-2026-12-14 -->
        - 修复 TiCDC changefeed 在 sync point 进行中发生 maintainer 迁移后，可能停止推进的问题 [#6711](https://github.com/pingcap/ticdc/issues/6711) @[madhavramesh](https://github.com/madhavramesh) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6812 --> <!-- exported-on-2026-12-14 -->
        - 修复 TiCDC 在大型 changefeed bootstrap 期间可能用过量的增量扫描请求压垮 TiKV，导致持续的 `ServerIsBusy("too many pending incremental scans")` 错误并阻止 resolved-ts 和 checkpoint-ts 推进的问题 [#5748](https://github.com/pingcap/ticdc/issues/5748) @[lidezhu](https://github.com/lidezhu) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6597 --> <!-- exported-on-2026-12-14 -->
        - 修复与旧架构相比，TiCDC 为配置的分区列中含 `NULL` 值的行生成不同的分区哈希和分区分配的问题 [#6776](https://github.com/pingcap/ticdc/issues/6776) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6806 --> <!-- exported-on-2026-12-14 -->
        - 修复 TiCDC 处理单表 `RENAME TABLE` DDL 事件时可能使用错误的旧表元数据，导致过滤行为不正确、表名阻塞，或同 schema/跨 schema 重命名期间下游表名处理错误的问题 [#5946](https://github.com/pingcap/ticdc/issues/5946) @[lidezhu](https://github.com/lidezhu) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6603 --> <!-- exported-on-2026-12-14 -->
        - 修复 TiCDC 重启后重新加载由 `FLASHBACK DATABASE` 恢复的空数据库时可能 panic 的问题 [#6898](https://github.com/pingcap/ticdc/issues/6898) @[lidezhu](https://github.com/lidezhu) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6904 --> <!-- exported-on-2026-12-14 -->
        - 修复对分区表执行 `ADD PARTITION`、`DROP PARTITION`、`REORGANIZE PARTITION` 或 `TRUNCATE PARTITION` 后，TiCDC SchemaStore 为剩余分区返回过期表元数据的问题 [#5965](https://github.com/pingcap/ticdc/issues/5965) @[lidezhu](https://github.com/lidezhu) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6606 --> <!-- exported-on-2026-12-14 -->
        - 修复失败、停止或卡住的 changefeed 可能导致上游 GC 被阻塞的时间超过 `gc-ttl` 的问题 [#5057](https://github.com/pingcap/ticdc/issues/5057) @[asddongmen](https://github.com/asddongmen) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6260 --> <!-- exported-on-2026-12-14 -->
        - 修复 dispatcher 在本地进度追上之前，从远程 EventService 切换回进度落后的本地 EventService 时，TiCDC 同步可能暂停的问题 [#6322](https://github.com/pingcap/ticdc/issues/6322) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6635 --> <!-- exported-on-2026-12-14 -->
        - 修复来自已移除 TiCDC 节点的延迟 changefeed 报告，可能在日志 coordinator 中留下过期的 resolved timestamp 和错误的延迟信息的问题 [#6730](https://github.com/pingcap/ticdc/issues/6730) @[lazyplus](https://github.com/lazyplus) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6852 --> <!-- exported-on-2026-12-14 -->
        - 修复 `RegisterTable` 与 DDL 处理并发运行并读取到不一致的 schema store 快照时，TiCDC 可能崩溃的问题 [#5958](https://github.com/pingcap/ticdc/issues/5958) @[lidezhu](https://github.com/lidezhu) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6604 --> <!-- exported-on-2026-12-14 -->
        - 修复 DDL 将原本不符合同步条件的表变为可同步表后，再执行 `CREATE TABLE LIKE` 可能导致 TiCDC 同步停滞的问题 [#6243](https://github.com/pingcap/ticdc/issues/6243) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6270 --> <!-- exported-on-2026-12-14 -->
        - 修复 dispatcher 或 maintainer 在迁移后从过期 checkpoint 恢复时，TiCDC 可能不必要地重放事件的问题 [#6454](https://github.com/pingcap/ticdc/issues/6454) [#6283](https://github.com/pingcap/ticdc/issues/6283) @[lidezhu](https://github.com/lidezhu) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6622 --> <!-- pr: https://github.com/pingcap/ticdc/pull/6614 --> <!-- exported-on-2026-12-14 -->
        - 修复 TiCDC 可能忽略 redo 日志轮换错误和 MySQL sink DDL 状态查询错误，导致已 flush 的事件或 DDL 在尚未可靠持久化或尚未在下游执行时可能被错误报告为成功的问题 [#6557](https://github.com/pingcap/ticdc/issues/6557) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6558 --> <!-- exported-on-2026-12-14 -->
        - 修复 maintainer 切换期间 move 操作被拒绝时，TiCDC balance 调度器可能空转并产生过量日志的问题 [#6936](https://github.com/pingcap/ticdc/issues/6936) [#6068](https://github.com/pingcap/ticdc/issues/6068) @[madhavramesh](https://github.com/madhavramesh) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6941 --> <!-- exported-on-2026-12-14 -->
        - 修复 MySQL sink 执行多语句 DML 时，上报的受影响行数指标不准确的问题 [#5832](https://github.com/pingcap/ticdc/issues/5832) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6653 --> <!-- exported-on-2026-12-14 -->
        - 修复上报的 checkpoint 回退时，TiCDC 可能忽略 maintainer 错误，无法自动触发告警或退避恢复的问题 [#5709](https://github.com/pingcap/ticdc/issues/5709) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/5899 --> <!-- exported-on-2026-12-14 -->
        - 修复 maintainer 故障转移可能创建重复的表 dispatcher 并导致 changefeed 重启的问题 [#6202](https://github.com/pingcap/ticdc/issues/6202) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6471 --> <!-- exported-on-2026-12-14 -->
        - 修复数据库级 DDL 期间，dispatcher 重试的 `WAITING` 状态被阻塞且 barrier 无法解除时，TiCDC changefeed 可能卡住的问题 [#6719](https://github.com/pingcap/ticdc/issues/6719) @[asddongmen](https://github.com/asddongmen) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6786 --> <!-- exported-on-2026-12-14 -->
        - 修复 TiCDC 在计算来自其他节点的 DML batch 大小或事件处理期间移除路径时，可能低估内存使用的问题。TiCDC 现在将编码后的行数据计入 batch 字节数 [#5959](https://github.com/pingcap/ticdc/issues/5959) [#6537](https://github.com/pingcap/ticdc/issues/6537) @[wlwilliamx](https://github.com/wlwilliamx) @[lidezhu](https://github.com/lidezhu) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/5978 --> <!-- pr: https://github.com/pingcap/ticdc/pull/6626 --> <!-- exported-on-2026-12-14 -->
        - 修复 MySQL 兼容 sink 在 safe-mode 回放期间，事务在涉及排序规则下相等的值、唯一前缀索引或生成列的二级唯一键上发生冲突时，可能丢失数据的问题 [#6656](https://github.com/pingcap/ticdc/issues/6656) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6892 --> <!-- exported-on-2026-12-14 -->
        - 修复 MySQL sink 为包含 NUL 字节的不同复合键批量处理事件时，TiCDC 可能静默丢失 DML 的问题（影响两种 safe mode 设置） [#6638](https://github.com/pingcap/ticdc/issues/6638) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6661 --> <!-- exported-on-2026-12-14 -->
        - 修复 TiCDC 在 capture 与集群隔离后可能向下游写入旧数据的问题，并减少滚动重启期间的 capture 移除延迟 [#6045](https://github.com/pingcap/ticdc/issues/6045) [#6203](https://github.com/pingcap/ticdc/issues/6203) @[asddongmen](https://github.com/asddongmen) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6171 --> <!-- exported-on-2026-12-14 -->
        - 修复自适应扫描窗口缩小到事务恢复游标以下时，TiCDC dispatcher 可能停滞的问题 [#6022](https://github.com/pingcap/ticdc/issues/6022) @[asddongmen](https://github.com/asddongmen) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6391 --> <!-- exported-on-2026-12-14 -->
        - 修复回放 `ALTER TABLE ... PARTITION BY` 或 `REMOVE PARTITIONING` DDL 后，TiCDC schema 元数据仍然不一致的问题 [#5977](https://github.com/pingcap/ticdc/issues/5977) @[lidezhu](https://github.com/lidezhu) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6609 --> <!-- exported-on-2026-12-14 -->
        - 修复 changefeed 使用区分大小写的路由规则或特定路由规则组合时，TiCDC 可能应用错误的表路由、MQ 分发、列选择和 `CREATE VIEW` 重写，以及 `EXCHANGE PARTITION` 之后的 DML 可能被路由到错误的表的问题 [#6264](https://github.com/pingcap/ticdc/issues/6264) @[3AceShowHand](https://github.com/3AceShowHand) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6408 --> <!-- exported-on-2026-12-14 -->
        - 修复 TiCDC 接受错误大小写的 `sink.date-separator` 值（如 `DAY`）但在云存储 sink 中忽略它们的问题：现在这些值与其小写形式处理方式相同，无效值会被拒绝并报告配置错误 [#6077](https://github.com/pingcap/ticdc/issues/6077) @[kennytm](https://github.com/kennytm) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6148 --> <!-- exported-on-2026-12-14 -->
        - 修复 TiCDC redo 日志上传到外部存储时可能因 `BadDigest` 失败，以及上传未按顺序完成或回放生成列和名称含下划线的 keyspace 时，redo 回放可能产生错误结果的问题 [#6593](https://github.com/pingcap/ticdc/issues/6593) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6679 --> <!-- exported-on-2026-12-14 -->
        - 修复 TiCDC 初始化 schema 快照或等待 schema resolved timestamp 推进（发生在表注册期间）时，可能超出优雅退出超时时间的问题 [#6199](https://github.com/pingcap/ticdc/issues/6199) [#6333](https://github.com/pingcap/ticdc/issues/6333) @[wk989898](https://github.com/wk989898) @[lidezhu](https://github.com/lidezhu) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6632 --> <!-- pr: https://github.com/pingcap/ticdc/pull/6617 --> <!-- exported-on-2026-12-14 -->
        - 修复启用数据共享时，TiCDC EventStore 可能跨不同 BDR 模式错误共享订阅，导致事件被错误过滤或保留的问题 [#6341](https://github.com/pingcap/ticdc/issues/6341) @[lidezhu](https://github.com/lidezhu) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6621 --> <!-- exported-on-2026-12-14 -->
        - 修复从 etcd 读取 changefeed 状态失败时，暂停 changefeed 可能 panic 并导致暂停操作意外失败的问题 [#6639](https://github.com/pingcap/ticdc/issues/6639) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6802 --> <!-- exported-on-2026-12-14 -->
        - 修复启用批量 DML 且 `DELETE` 事件被过滤掉时，TiCDC 可能在 MySQL 兼容 sink 中 panic 的问题 [#5695](https://github.com/pingcap/ticdc/issues/5695) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6865 --> <!-- exported-on-2026-12-14 -->
        - 修复 `DROP DATABASE` 后，TiCDC 可能将被删除的表视为有效表，导致恢复或 dispatcher 重置期间返回过期表元数据的问题 [#5962](https://github.com/pingcap/ticdc/issues/5962) @[lidezhu](https://github.com/lidezhu) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6605 --> <!-- exported-on-2026-12-14 -->
        - 修复 TiCDC 在 dispatcher 创建、表迁移或合并操作期间，可能过早推进 checkpoint 并导致数据丢失的问题 [#7030](https://github.com/pingcap/ticdc/issues/7030) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/7065 --> <!-- exported-on-2026-12-14 -->
        - 修复 TiCDC 复用正在关闭或已关闭的 dispatcher manager 时，maintainer 故障转移后 changefeed checkpoint 可能停滞的问题 [#6519](https://github.com/pingcap/ticdc/issues/6519) @[3AceShowHand](https://github.com/3AceShowHand) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6714 --> <!-- exported-on-2026-12-14 -->
        - 修复 `CommitTs = ReplicatingTs` 时，TiCDC MySQL sink 可能生成错误的回放 safe-mode SQL，导致同步时间戳边界上的回放事件在某些批量写入中使用普通 `INSERT` 语义的问题 [#6779](https://github.com/pingcap/ticdc/issues/6779) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6805 --> <!-- exported-on-2026-12-14 -->
        - 修复不同的 dispatcher 以不同的起始时间戳同步同一张表的不同 span 时，TiCDC 云存储 sink 可能丢弃有效 DML 事件的问题 [#6658](https://github.com/pingcap/ticdc/issues/6658) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6870 --> <!-- exported-on-2026-12-14 -->
        - 修复 TiCDC 在溢写或关闭迭代器失败后重试扫描大事务时，可能发生数据丢失的问题 [#6415](https://github.com/pingcap/ticdc/issues/6415) @[asddongmen](https://github.com/asddongmen) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6825 --> <!-- exported-on-2026-12-14 -->
        - 修复虚拟生成列在 Debezium 消息 schema 中重复，以及被列选择器排除后仍可能保留在 schema 中的问题 [#6594](https://github.com/pingcap/ticdc/issues/6594) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6678 --> <!-- exported-on-2026-12-14 -->
        - 修复大规模动态创建 Topic 时，新创建的 Topic 暂时未出现在 broker 元数据中，Kafka changefeed 可能停滞的问题 [#6076](https://github.com/pingcap/ticdc/issues/6076) @[3AceShowHand](https://github.com/3AceShowHand) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6405 --> <!-- exported-on-2026-12-14 -->
        - 修复上游执行 `DROP FOREIGN KEY`、`ADD FOREIGN KEY`、`ADD FULLTEXT INDEX` 或 `CREATE HYBRID INDEX` 时，带事件过滤器的 TiCDC changefeed 停止推进 checkpoint 的问题 [#6275](https://github.com/pingcap/ticdc/issues/6275) @[3AceShowHand](https://github.com/3AceShowHand) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6404 --> <!-- exported-on-2026-12-14 -->
        - 修复启用行级校验和及完整性检查时，TiCDC 在 DML 事件中丢弃行校验和元数据的问题 [#6342](https://github.com/pingcap/ticdc/issues/6342) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6520 --> <!-- exported-on-2026-12-14 -->
        - 修复 TiCDC 依次处理 `FLASHBACK DATABASE` 和 `DROP DATABASE` 时可能崩溃的问题，并支持继续同步已恢复的数据库及其表 [#6095](https://github.com/pingcap/ticdc/issues/6095) @[lidezhu](https://github.com/lidezhu) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6613 --> <!-- exported-on-2026-12-14 -->
        - 修复 TiCDC 为 TiDB 下游批量处理 `UPDATE` 语句时忽略 `max-multi-update-row-size` 的问题 [#6747](https://github.com/pingcap/ticdc/issues/6747) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6800 --> <!-- exported-on-2026-12-14 -->
        - 修复校验时，如果靠后的匹配规则排除了主键、唯一键或分区列，即使第一个匹配规则有效，重叠的列选择器规则也可能错误地拒绝有效的 TiCDC changefeed 配置的问题 [#6640](https://github.com/pingcap/ticdc/issues/6640) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6682 --> <!-- exported-on-2026-12-14 -->
        - 修复 dispatcher 拆分或迁移后，可能导致 TiCDC changefeed checkpoint 和下游同步停滞的竞态条件问题 [#6072](https://github.com/pingcap/ticdc/issues/6072) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6091 --> <!-- exported-on-2026-12-14 -->
        - 修复当 `cert-allowed-cn` 匹配的是中间 CA 或根 CA 证书的 Common Name 而不是对端叶证书时，TiCDC 仍接受客户端证书的问题 [#6896](https://github.com/pingcap/ticdc/issues/6896) @[lidezhu](https://github.com/lidezhu) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6911 --> <!-- exported-on-2026-12-14 -->
        - 修复 TiCDC 将第一个注册的 changefeed 的完整性配置用于共享同一上游集群的其他 changefeed 的问题 [#6334](https://github.com/pingcap/ticdc/issues/6334) @[asddongmen](https://github.com/asddongmen) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6835 --> <!-- exported-on-2026-12-14 -->
        - 修复 EventCollector 在等待 syncpoint 或 redo watermark 期间耗尽内存时，TiCDC 同步可能停滞或吞吐量下降的问题 [#4605](https://github.com/pingcap/ticdc/issues/4605) @[asddongmen](https://github.com/asddongmen) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/6824 --> <!-- exported-on-2026-12-14 -->
        - 修复 TiCDC 新架构中的 changefeed 可能同步时间戳超过所配置 `target-ts` 的事件，或无法在该时间点完成的问题 [#7054](https://github.com/pingcap/ticdc/issues/7054) @[asddongmen](https://github.com/asddongmen) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/7106 -->
        - 修复在包含虚拟生成列的表上使用 `ignore-update-only-columns` 时，TiCDC 可能错误过滤业务更新或 panic 的问题 [#7158](https://github.com/pingcap/ticdc/issues/7158) @[lidezhu](https://github.com/lidezhu) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/7176 --> <!-- exported-on-2026-12-25 -->
        - 修复 TiCDC 对受保护 API 和诊断端点的认证校验不一致、无效的管理作业类型可能导致 owner 崩溃，以及滚动升级期间已升级的 capture 之间的伪造 P2P 流可能绕过对等节点身份检查的问题 [#13043](https://github.com/pingcap/tiflow/issues/13043) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/tiflow/pull/13121 --> <!-- exported-on-2026-12-25 -->
        - 修复 TiCDC 老架构在内存压力下，当连续事务共享同一提交时间戳时，即使禁用事务拆分也可能拆分单表事务的问题 [#13083](https://github.com/pingcap/tiflow/issues/13083) @[wk989898](https://github.com/wk989898) <!-- component: cdc --> <!-- pr: https://github.com/pingcap/tiflow/pull/13107 --> <!-- exported-on-2026-12-25 -->
        - 修复 TiCDC 在同步带 `PRE_SPLIT_REGIONS = AUTO` 的 `ADD INDEX` 语句时停滞的问题 [#75045](https://github.com/pingcap/tidb/issues/75045) @[expxiaoli](https://github.com/expxiaoli) <!-- component: ddl, cdc --> <!-- pr: https://github.com/pingcap/ticdc/pull/7155 --> <!-- exported-on-2026-12-25 -->

    + TiDB Data Migration (DM)

        - 修复畸形的 OpenAPI 文档或对 DM OpenAPI 端点的特制请求可能导致 DM-master 或 DataFlow engine jobmaster 崩溃的安全问题，以及某些请求可能绕过 OpenAPI 安全要求的问题 [#12937](https://github.com/pingcap/tiflow/issues/12937) @[GMHDBJD](https://github.com/GMHDBJD) <!-- component: dm --> <!-- pr: https://github.com/pingcap/tiflow/pull/13013 --> <!-- exported-on-2026-12-14 -->
        - 修复当校验链中 CA 或中间证书的 Common Name 匹配允许列表时，即使叶证书的 Common Name 不匹配，mTLS `cert-allowed-cn` 也可能错误地允许客户端证书的问题 [#12983](https://github.com/pingcap/tiflow/issues/12983) @[GMHDBJD](https://github.com/GMHDBJD) <!-- component: dm --> <!-- pr: https://github.com/pingcap/tiflow/pull/12988 --> <!-- exported-on-2026-12-14 -->
        - 修复增量同步期间，DM 将数值为整数的 JSON `DOUBLE` 值（如 `2500.0`）同步为 JSON `INTEGER`，导致 TiDB 中的 JSON 值类型与源端不同的问题 [#12878](https://github.com/pingcap/tiflow/issues/12878) @[joechenrh](https://github.com/joechenrh) <!-- component: dm --> <!-- pr: https://github.com/pingcap/tiflow/pull/12886 --> <!-- exported-on-2026-12-14 -->
        - 修复可重试错误或连接重置失败期间，DM 日志可能暴露敏感查询参数值的问题 [#11489](https://github.com/pingcap/tiflow/issues/11489) @[db-will](https://github.com/db-will) @[wjhuang2016](https://github.com/wjhuang2016) <!-- component: dm --> <!-- pr: https://github.com/pingcap/tiflow/pull/12976 --> <!-- pr: https://github.com/pingcap/tiflow/pull/12918 --> <!-- exported-on-2026-12-14 -->
        - 修复未配置 `redact-info-log` 时，DM-worker 默认以未脱敏形式记录敏感信息的问题，可显式将 `redact-info-log` 设为 `false` 以禁用脱敏 [#12935](https://github.com/pingcap/tiflow/issues/12935) @[D3Hunter](https://github.com/D3Hunter) <!-- component: dm --> <!-- pr: https://github.com/pingcap/tiflow/pull/12952 --> <!-- exported-on-2026-12-14 -->

    + TiDB Lightning

        - 修复 TiDB Lightning 在 `conflict.strategy = "replace"` 冲突处理期间遇到无需删除任何 key 的数据页时，可能跳过后续 replace 冲突并报告成功、进而可能导致数据和索引项不一致的问题 [#70134](https://github.com/pingcap/tidb/issues/70134) @[wjhuang2016](https://github.com/wjhuang2016) <!-- component: lightning --> <!-- pr: https://github.com/pingcap/tidb/pull/72693 --> <!-- exported-on-2026-12-14 -->
        - 修复未关闭的元数据读取器耗尽 HTTP 连接，导致 TiDB Lightning 从 S3 加载 Parquet 文件时可能停滞的问题 [#70929](https://github.com/pingcap/tidb/issues/70929) @[vuphamwa-del](https://github.com/vuphamwa-del) @[wjhuang2016](https://github.com/wjhuang2016) <!-- component: lightning --> <!-- pr: https://github.com/pingcap/tidb/pull/71775 --> <!-- pr: https://github.com/pingcap/tidb/pull/70937 --> <!-- exported-on-2026-12-14 -->
        - 修复从 S3 导入超过 2,048 个 Parquet 文件时，`IMPORT INTO` 任务可能保持 `pending` 状态的问题 [#71774](https://github.com/pingcap/tidb/issues/71774) @[vuphamwa-del](https://github.com/vuphamwa-del) <!-- component: lightning --> <!-- pr: https://github.com/pingcap/tidb/pull/71775 --> <!-- exported-on-2026-12-14 -->
        - 修复导入 Parquet 文件时可能错误解析逻辑时间戳值，或在分布式 `IMPORT INTO` 任务中丢失会话时区的问题 [#68139](https://github.com/pingcap/tidb/issues/68139) @[D3Hunter](https://github.com/D3Hunter) <!-- component: lightning, lightning --> <!-- pr: https://github.com/pingcap/tidb/pull/72788 --> <!-- exported-on-2026-12-14 -->
        - 为新建的 TiDB 集群和 TiDB Lightning 默认启用日志脱敏。升级保留现有的 `tidb_redact_log` 设置，Lightning 遵循显式的 `redact-info-log` 设置 [#72665](https://github.com/pingcap/tidb/issues/72665) @[D3Hunter](https://github.com/D3Hunter) <!-- component: sql-infra, lightning --> <!-- pr: https://github.com/pingcap/tidb/pull/72722 --> <!-- exported-on-2026-12-14 -->
        - 修复 TiDB 对 `IMPORT INTO` 和远程 `LOAD DATA` 的云存储端点限制不一致的问题：新增全局系统变量 `tidb_cloud_storage_allowed_endpoints` 控制允许的端点，并在禁用安全增强模式 (Security Enhanced Mode) 时保留升级期间对自定义端点的访问 [#75041](https://github.com/pingcap/tidb/issues/75041) @[D3Hunter](https://github.com/D3Hunter) <!-- component: lightning --> <!-- pr: https://github.com/pingcap/tidb/pull/75249 --> <!-- exported-on-2026-12-25 -->

    + Dumpling

        - 修复表在指定快照时间之后被删除时，带 `--snapshot` 的 Dumpling 可能不导出该表数据的问题 [#63600](https://github.com/pingcap/tidb/issues/63600) @[wjhuang2016](https://github.com/wjhuang2016) <!-- component: dumpling --> <!-- pr: https://github.com/pingcap/tidb/pull/63727 --> <!-- exported-on-2026-12-14 -->
        - 修复使用 Go 1.27 构建的 Dumpling 与要求 RSA 密钥交换的旧版 MySQL 服务器 TLS 握手失败的问题 [#72440](https://github.com/pingcap/tidb/issues/72440) @[GMHDBJD](https://github.com/GMHDBJD) <!-- component: dumpling --> <!-- pr: https://github.com/pingcap/tidb/pull/72512 --> <!-- exported-on-2026-12-14 -->

    + sync-diff-inspector

        - 修复 sync-diff-inspector 在生成修复 SQL 文件时可能存在 SQL 注释注入或输出路径遍历漏洞的问题，并为 DM API 请求新增私有 CA 和双向 TLS 支持 [#12946](https://github.com/pingcap/tiflow/issues/12946) @[joechenrh](https://github.com/joechenrh) <!-- component: sync_diff --> <!-- pr: https://github.com/pingcap/tiflow/pull/12958 --> <!-- exported-on-2026-12-14 -->
