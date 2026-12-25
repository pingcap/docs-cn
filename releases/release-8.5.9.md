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

* 支持为索引创建自动进行 Region 预切分（实验特性）[#69399](https://github.com/pingcap/tidb/issues/69399) @[expxiaoli](https://github.com/expxiaoli) **tw@qiancai** **fd@expxiaoli** <!--2401--> <!-- doc pr: https://github.com/pingcap/docs/pull/24591 -->

    在 `CREATE INDEX` 或 `ALTER TABLE ... ADD INDEX` 中指定 `PRE_SPLIT_REGIONS AUTO`，即可让 TiDB 根据前导列统计信息推导 Region 切分边界。该功能默认关闭，可减少手动配置，并有助于在创建索引期间降低写热点，尤其是在存在并发 DML 写入时。

    自动预切分要求表为非分区表，且根据统计信息至少有一百万行数据、统计信息健康度评分至少为 80，并且索引前导列上存在可用的 Version 2 统计信息。启用快速索引创建时，该功能会对并发 DML 使用的临时索引 Region 进行预切分；如果没有并发 DML，则预计不会提升回填性能。如果统计信息不满足条件，或者预切分失败或超时，索引创建仍会继续执行。

    更多信息，参见[文档](/sql-statements/sql-statement-add-index.md#automatic-region-pre-splitting)。

* 新增可选的 changefeed 级低延时性能模式（实验特性）[#5705](https://github.com/pingcap/ticdc/issues/5705) @[asddongmen](https://github.com/asddongmen) **tw@lilin90** **fd@ginkgoch** <!--2490-->

    TiCDC 现已支持 `performance-mode = "low-latency"`，可在复制链路中协调更高频率的调度，从而显著降低对延时敏感的下游消费者的 checkpoint-ts 延迟（测试显示提升 45–70%）。你可以在 changefeed 复制配置中设置该选项来启用此模式；默认的 `throughput` 模式保持不变，但启用低延时模式会带来适度更高的 CPU 开销。该开关目前为实验特性，未来版本中可能会发生变化。

    更多信息，参见[文档](https://docs.pingcap.com/zh/tidb/v8.5/ticdc-low-latency)。

### SQL

* 支持用于迁移和校验的数据库级只读模式 [#62122](https://github.com/pingcap/tidb/issues/62122) @[expxiaoli](https://github.com/expxiaoli) **tw@qiancai** **fd@expxiaoli** <!--2259--> <!-- doc pr: https://github.com/pingcap/docs/pull/24769 -->

    TiDB 支持使用 `ALTER DATABASE ... READ ONLY = 1` 将单个数据库设置为只读。该模式会限制 SQL 写入和大多数 DDL 操作，同时保留普通查询可用，并且其他数据库仍可写。在迁移切换、回滚或数据校验期间，你可以暂停对特定分片或租户数据库的应用写入，而无需将整个集群设为只读。

    启用只读模式需要具备该数据库上的 `ALTER` 权限，并且会等待所有 TiDB 节点上已访问该数据库的现有事务结束。请在继续执行切换或校验前，等待该语句执行完成。你可以通过 `INFORMATION_SCHEMA.SCHEMATA_EXTENSIONS` 或 `SHOW CREATE DATABASE` 检查该设置，并使用 `ALTER DATABASE ... READ ONLY = 0` 恢复写访问。

    启用该功能前，所有 TiDB 节点都必须支持此特性。被显式授予 `RESTRICTED_REPLICA_WRITER_ADMIN` 的用户可以绕过这些限制。通过 TiDB Lightning 进行的物理导入，以及已经开始执行的物理 `IMPORT INTO` 操作，仍然可以修改数据，因此需要单独控制。

    更多信息，参见[文档](/database-read-only.md)。

### 数据库运维

* 支持将备份恢复到不同的数据库名或表名 [#51711](https://github.com/pingcap/tidb/issues/51711) @[LykxSassinator](https://github.com/LykxSassinator) **tw@qiancai** **fd@ginkgoch** <!--2007--> <!-- doc pr: https://github.com/pingcap/docs-cn/pull/21936 -->

    BR 现已支持将备份恢复到不同的数据库模式名或表名，因此可以将一份数据集副本以新名称恢复出来，而不会覆盖当前正在使用的表。现有表不会受到影响，恢复后的数据会直接写入重命名后的数据库模式或表中。

    更多信息，参见[文档](/br/br-snapshot-manual.md)。

* 为 BR 快照备份引入仓库布局 (repository layout) [#67964](https://github.com/pingcap/tidb/issues/67964) @[YuJuncen](https://github.com/YuJuncen) **tw@lilin90** **fd@ginkgoch** <!--2491-->

    为 BR 和 Log-Backup 新增 repository 布局（`--storage-layout=repo`），通过重构 S3 路径，使用带 store-id 前缀的目录，从而启用 S3 自动分区，并解决大规模集群中的 503 Slow Down 限流问题。

    更多信息，参见[文档](https://docs.pingcap.com/zh/tidb/v8.5/br-snapshot-repository-layout)。

* 支持以 TOML 格式查询 TiCDC changefeed 配置 [#4936](https://github.com/pingcap/ticdc/issues/4936) @[JesseZhuang](https://github.com/JesseZhuang) **tw@qiancai** **fd@ginkgoch** <!--2494--> <!-- doc pr: https://github.com/pingcap/docs/pull/24723 -->

    TiCDC 现已支持通过 API 以 TOML 格式查询 changefeed 配置——在 `GET /api/v2/changefeeds/{id}` 请求中添加 `Accept: application/toml` 请求头即可；如果不添加，请求响应仍与之前一样为 JSON。TOML 输出使用与 `changefeed create --config` 相同的字段名，因此导出的配置可以直接用于在另一个集群中重新创建一个完全相同的 changefeed。

    更多信息，参见[文档](/ticdc/ticdc-open-api-v2.md#return-toml)。

### 可观测性

* 增强 statement summary 的聚合与持久化能力 [#67924](https://github.com/pingcap/tidb/issues/67924) @[nolouch](https://github.com/nolouch) **tw@lilin90** **fd@huoyao1125** <!--2470--> <!-- doc pr: https://github.com/pingcap/docs/pull/23001 -->

    <!-- WIP placeholder: Provide a concise overview of what the feature is, the value it offers to users, and include a brief sentence on how to use it effectively. If there are any particularly important aspects of this feature, be sure to mention them as well. -->

    更多信息，参见[文档](https://docs.pingcap.com/zh/tidb/v8.5/statement-summary-tables/#参数配置)。

* 为 Top SQL 新增独立的逻辑读、逻辑写和 RocksDB block 读维度 [#19867](https://github.com/tikv/tikv/issues/19867) @[jiong-nba](https://github.com/jiong-nba) **tw@qiancai** **fd@huoyao1125** <!--2506--> <!-- doc pr: https://github.com/pingcap/docs/pull/23532, https://github.com/pingcap/docs/pull/23539 -->

    <!-- WIP placeholder: Provide a concise overview of what the feature is, the value it offers to users, and include a brief sentence on how to use it effectively. If there are any particularly important aspects of this feature, be sure to mention them as well. -->

    更多信息，参见[文档](/dashboard/top-sql.md#optional-enable-detailed-tikv-io-dimensions-从-v859-版本开始引入)。

### 安全

* 支持服务端列级脱敏策略 [#65744](https://github.com/pingcap/tidb/issues/65744) @[tiancaiamao](https://github.com/tiancaiamao) **tw@qiancai** **fd@expxiaoli** <!--2423--> <!-- doc pr: https://github.com/pingcap/docs/pull/24770 -->

    从 v8.5.9 开始，TiDB 支持服务端列级脱敏策略。你可以定义策略，根据当前用户或激活角色返回原始列值或脱敏后的列值。这样一来，当多个应用或角色共享同一个数据库时，你可以集中控制电话号码、卡号等敏感信息在查询结果中的展示方式。

    你可以使用 SQL 创建、修改、启用、禁用和查看脱敏策略。内置的 `MASK_FULL()`、`MASK_PARTIAL()`、`MASK_NULL()` 和 `MASK_DATE()` 函数分别支持全量脱敏、部分脱敏、替换为 `NULL` 以及日期组成部分脱敏。策略管理权限不会自动让用户免于脱敏；用户是否能看到原始值由策略表达式决定。

    脱敏不会修改已存储的数据。普通的过滤、连接、分组和排序仍然使用原始值。操作限制默认关闭。如需阻止某些写操作读取受保护列，请配置 `RESTRICT ON`。

    更多信息，参见[文档](/masking-policy.md)。

### 数据迁移

* Changefeed Debezium 协议支持在输出消息中携带 start_ts [#5904](https://github.com/pingcap/ticdc/issues/5904) @[ekexium](https://github.com/ekexium) **tw@lilin90** **fd@ginkgoch** <!--2483--> <!-- doc pr: https://github.com/pingcap/docs/pull/23614 -->

    TiCDC Debezium JSON DML 消息现在可以在携带 `commit_ts` 的同时携带源事务的 `start_ts`，从而为下游消费者提供一个稳定键，用于将变更事件与应用侧归因记录进行关联。你可以通过 sink URI 参数 `debezium-include-start-ts=true` 或 `[sink.debezium] include-start-ts = true` 启用该功能；出于兼容性考虑，该功能默认关闭。

    更多信息，参见[文档](https://docs.pingcap.com/zh/tidb/v8.5/ticdc-debezium/#包含事务开始-tso)。

* 支持使用 Dumpling 将数据导出为 Parquet 文件 [#68069](https://github.com/pingcap/tidb/issues/68069) @[D3Hunter](https://github.com/D3Hunter) **tw@qiancai** **fd@alastori** <!--2504--> <!-- doc pr: https://github.com/pingcap/docs/pull/23933 -->

    支持使用 Dumpling 直接以 Apache Parquet 格式导出表数据，避免为下游分析额外执行 CSV 到 Parquet 的转换步骤。

    更多信息，参见[文档](/dumpling-overview.md#export-to-parquet-files)。

* 将 TiCDC Kafka batch size 与 Kafka 消息大小限制解耦 [#1405](https://github.com/pingcap/ticdc/issues/1405) @[3AceShowHand](https://github.com/3AceShowHand) **tw@qiancai** **fd@ginkgoch** <!--2484-->  <!-- doc pr: https://github.com/pingcap/docs-cn/pull/21832 -->

    将 Kafka sink 的批量阈值与 Kafka 的消息大小限制解耦，因此提高 Kafka topic 或 broker 的限制后，可以放行较大的行事件，而无需修改 TiCDC changefeed 配置。

    更多信息，参见[文档](/ticdc/ticdc-sink-to-kafka.md#configure-sink-uri-for-kafka)。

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