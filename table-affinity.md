---
title: 表级数据亲和性
summary: 通过为表或分区配置亲和性约束，控制 Region 副本的分布并查看调度状态。
---

# 表级数据亲和性 <span class="version-mark">从 v8.5.5 和 v9.0.0 开始引入</span>

> **警告：**
>
> 该功能为实验特性，不建议在生产环境中使用。该功能可能会在未事先通知的情况下发生变化或删除。如果发现 bug，请在 GitHub 上提 [issue](https://github.com/pingcap/tidb/issues) 反馈。

表级数据亲和性是 PD 在表级别上的数据分布调度机制，用于控制同一个表或分区中 Region 的 Leader 和 Voter 副本在 TiKV 集群中的分布。

开启 PD 数据亲和性调度，并将表的 `AFFINITY` 选项设置为 `table` 或 `partition` 后，PD 会将同一张表或同一个分区的 Region 归入同一个亲和性分组，并在调度过程中优先将这些 Region 的 Leader 和 Voter 副本放置到相同的少数 TiKV 节点上，从而减少查询过程中跨节点访问带来的网络延迟，提升查询性能。

## 使用限制

使用表级数据亲和性前，请注意以下限制：

- 当 PD 部署在[微服务模式](/pd-microservices.md) 时，要使用此功能，TiDB 版本须为 v8.5.7 或更高。在更早的版本中，此功能在该部署模式下存在限制。
- [临时表](/temporary-tables.md)和[视图](/views.md)不支持配置数据亲和性。
- 为[分区表](/partitioned-table.md)配置数据亲和性后，**不支持修改该表的分区方案**，包括新增、删除、重组或交换分区。如需调整分区配置，请先移除该表的亲和性设置。
- **数据量较大时需提前评估磁盘容量**：开启数据亲和性后，PD 会优先将表或分区的 Region 调度到相同的少数 TiKV 节点上。对于数据量较大的表或分区，可能导致这些节点的磁盘使用率显著升高。建议提前评估磁盘容量并做好监控。
- 数据亲和性调度仅影响 Leader 和 Voter 副本的分布。如果表有 Learner 副本（如 TiFlash），Learner 副本的分布不受亲和性配置影响。

## 前提条件

PD 亲和性调度特性默认关闭。在设置表或分区的亲和性前，请开启并配置该特性。

1. 将 PD 配置项 [`schedule.affinity-schedule-limit`](/pd-configuration-file.md#affinity-schedule-limit-从-v855-和-v900-版本开始引入) 设置为大于 `0` 的值，以开启 PD 的亲和性调度。

    例如，执行以下命令将该配置项设置为 `4`，表示允许 PD 最多同时执行 4 个亲和性调度任务：

    ```bash
    pd-ctl config set schedule.affinity-schedule-limit 4
    ```

2. （可选）根据需要设置 PD 配置项 [`schedule.max-affinity-merge-region-size`](/pd-configuration-file.md#max-affinity-merge-region-size-从-v855-和-v900-版本开始引入)，用于控制属于同一亲和性分组中相邻小 Region 自动合并的阈值以及自动分裂抑制阈值：

    - 经典 TiDB 架构：默认值为 `256` MiB（按 `10,000` keys/MiB 换算），自动推导的分裂抑制阈值为 `(256 + 10) * 4 = 1064` MiB（`10,640,000` keys）。
    - TiDB X（NextGen）架构：默认值为 `1024` MiB（按 `100,000` keys/MiB 换算），自动推导的分裂抑制阈值为 `(1024 + 10) * 4 = 4136` MiB（`413,600,000` keys）。
    - 将 `schedule.max-affinity-merge-region-size` 设置为 `0` 表示关闭亲和性分组中相邻小 Region 的自动合并以及自动分裂抑制。

## 使用方法

本节介绍如何配置表或分区的亲和性、配置亲和性均衡策略，以及如何查看亲和性调度状态。

### 配置表或分区的亲和性

你可以通过 `CREATE TABLE` 或 `ALTER TABLE` 语句中的 `AFFINITY` 选项配置表或分区的亲和性。

| 亲和性等级 | 适用范围 | 效果 |
|---|---|---|
| `AFFINITY='table'` | 非分区表 | 开启该表的亲和性，PD 会为此表的所有 Region 创建一个亲和性分组。 |
| `AFFINITY='partition'` | 分区表 | 开启该表中每个分区的亲和性，PD 会为此表的**每个分区**对应的 Region 分别创建独立的亲和性分组。例如，当表包含 4 个分区时，PD 将为该表创建 4 个相互独立的亲和性分组。 |
| `AFFINITY=''` 或 `AFFINITY='none'` | 已设置 `AFFINITY='table'` 或 `AFFINITY='partition'` 的表 | 关闭该表或分区的亲和性。设置后，PD 会删除对应表或分区的亲和性分组，表或分区的 Region 将不再受到亲和性调度约束。TiKV 上 Region 的自动分裂将在最长 10 分钟内恢复为默认状态。 |

**示例**：

创建非分区表时开启该表的亲和性：

```sql
CREATE TABLE t1 (a INT) AFFINITY = 'table';
```

创建分区表时开启该表中每个分区的亲和性：

```sql
CREATE TABLE tp1 (a INT)
  AFFINITY = 'partition'
  PARTITION BY HASH(a) PARTITIONS 4;
```

为现有非分区表开启亲和性：

```sql
CREATE TABLE t2 (a INT);
ALTER TABLE t2 AFFINITY = 'table';
```

关闭表的亲和性：

```sql
ALTER TABLE t1 AFFINITY = '';
```

### 配置亲和性均衡策略 <span class="version-mark">从 v9.0.0 开始引入</span>

从 v9.0.0 开始，表或分区开启亲和性后，你可以通过 `ALTER TABLE` 语句中的 `AFFINITY_POLICY` 选项配置亲和性分组的均衡策略，控制 PD 是否在后台自动调整亲和性分组的目标 Store：

- 表级语法（对该表全部亲和性分组生效，适用于已开启 `AFFINITY = 'table'` 或 `AFFINITY = 'partition'` 的表）：

    ```sql
    ALTER TABLE <table_name> AFFINITY_POLICY = '<auto|fixed>';
    ```

- 分区级语法（仅支持已开启 `AFFINITY = 'partition'` 的分区表；对未开启亲和性或非分区级亲和性的表执行会报错）：

    ```sql
    ALTER TABLE <table_name> PARTITION <partition_name> AFFINITY_POLICY = '<auto|fixed>';
    ```

语句中的等号（`=`）可省略，策略值不区分大小写，合法取值如下：

| 策略取值 | 效果 |
|---|---|
| `'auto'`（默认） | 允许 PD 在后台按表级均衡策略自动调整亲和性分组的目标 Store，以平衡各节点间的分布。 |
| `'fixed'` | 固定亲和性分组当前的目标 Store，不参与 PD 后台亲和性分组重均衡（节点故障、下线等不可用场景除外）。 |

> **注意：**
>
> - `AFFINITY_POLICY` 必须作为 `ALTER TABLE` 的唯一操作执行，不能与其他 `ALTER TABLE` 变更合并在同一条语句中（支持在语句中前置 `ALGORITHM = ...`）。
> - 对分区表执行表级 `ALTER TABLE <table_name> AFFINITY_POLICY = '<auto|fixed>'` 时，TiDB 会分批向 PD 提交策略更新。若中途因 PD 异常导致语句报错，可能出现部分批次成功的状态：已提交的分区保留新策略，其余分区仍保留原策略。此时可执行 [`SHOW AFFINITY`](/sql-statements/sql-statement-show-affinity.md) 检查各分区的 `Balance_policy`，待故障排除后重新执行同一条幂等的 `ALTER TABLE ... AFFINITY_POLICY` 语句，使全部分区收敛至目标策略。

**示例**：

将非分区表 `t2` 的亲和性均衡策略设置为 `'fixed'`：

```sql
ALTER TABLE t2 AFFINITY_POLICY = 'fixed';
```

将分区表 `tp1` 的分区 `p0` 的亲和性均衡策略设置为 `'fixed'`：

```sql
ALTER TABLE tp1 PARTITION p0 AFFINITY_POLICY = 'fixed';
```

将分区表 `tp1` 全部亲和性分组的均衡策略恢复为 `'auto'`：

```sql
ALTER TABLE tp1 AFFINITY_POLICY = 'auto';
```

### 查看亲和性

可以通过以下方式查看表或分区的亲和性信息：

- 执行 [`SHOW AFFINITY`](/sql-statements/sql-statement-show-affinity.md) 语句，查看已开启亲和性的表或分区的调度状态（`Status` 列）以及亲和性均衡策略（`Balance_policy` 列，从 v9.0.0 开始引入，取值为 `auto`、`fixed`，或在对应 PD 亲和性分组不存在或不可用时为 `NULL`；在 v9.0.0 之前的版本如 v8.5.5 中，该语句仅返回前 8 列，不包含 `Balance_policy` 列）。其中，`Status` 列的值含义如下：

    - `Pending`：PD 尚未对该表或分区进行亲和性调度，比如未确定 Leader 或 Voter 时。
    - `Preparing`：PD 正在调度 Region 以满足亲和性要求。
    - `Stable`：所有 Region 已达到目标分布。

- 查询 [`INFORMATION_SCHEMA.TABLES`](/information-schema/information-schema-tables.md) 表的 `TIDB_AFFINITY` 列查看表的亲和性等级。
- 查询 [`INFORMATION_SCHEMA.PARTITIONS`](/information-schema/information-schema-partitions.md) 表的 `TIDB_AFFINITY` 列查看分区的亲和性等级。

## 注意事项

- **Region 的自动分裂与分裂抑制**：当 Region 属于某个亲和性分组且亲和性生效时，PD 会根据 [`schedule.max-affinity-merge-region-size`](/pd-configuration-file.md#max-affinity-merge-region-size-从-v855-和-v900-版本开始引入) 自动推导 Region 的分裂抑制阈值（计算公式为 `(max-affinity-merge-region-size + 10) * 4` MiB），默认抑制自动分裂以避免产生过多 Region 影响亲和性效果：

    - 经典 TiDB 架构：`schedule.max-affinity-merge-region-size` 默认为 `256` MiB（按 `10,000` keys/MiB 换算），自动推导的分裂抑制阈值为 `(256 + 10) * 4 = 1064` MiB（`10,640,000` keys）。
    - TiDB X（NextGen）架构：`schedule.max-affinity-merge-region-size` 默认为 `1024` MiB（按 `100,000` keys/MiB 换算），自动推导的分裂抑制阈值为 `(1024 + 10) * 4 = 4136` MiB（`413,600,000` keys）。
    - 只有当 Region 大小或 Key 数量超过上述阈值时，才会触发自动分裂。将 `schedule.max-affinity-merge-region-size` 设置为 `0` 会同时关闭亲和性 Region 自动合并与自动分裂抑制。需要注意的是，非 TiKV 或 PD 自动触发的 Region 分裂（例如手动执行的 [`SPLIT TABLE`](/sql-statements/sql-statement-split-region.md)）不受此限制。

- **降级与过期机制**：如果亲和性分组中目标 Leader 或 Voter 所在的 TiKV 节点处于不可用状态（例如节点宕机或磁盘空间不足）、Leader 被驱逐，或与现有放置规则发生冲突时，PD 会将该亲和性分组标记为降级状态。在降级期间，对应表或分区的亲和性调度将暂停。

    - 若相关节点在 10 分钟内恢复正常，PD 会继续按照原有亲和性设置进行调度。
    - 若超过 10 分钟仍未恢复，该亲和性分组将被标记为过期。此时 PD 会先恢复常规调度行为（[`SHOW AFFINITY`](/sql-statements/sql-statement-show-affinity.md) 的状态会回到 `Pending`），然后自动更新亲和性分组中的 Leader 和 Voter，以重新启用亲和性调度。

- **亲和性均衡策略的生命周期与兼容性**：

    - 亲和性均衡策略保存在 PD 的运行时亲和性分组元数据中，不会持久化到 TiDB 表结构定义中。因此，[`SHOW CREATE TABLE`](/sql-statements/sql-statement-show-create-table.md)、`CREATE TABLE ... LIKE` 与 [Dumpling](/dumpling-overview.md) 不会包含或复制该运行时策略。
    - 执行 `TRUNCATE TABLE` 或 `TRUNCATE PARTITION` 重建亲和性分组时，新亲和性分组会继承原亲和性分组的均衡策略（`Balance_policy`）。
    - 通过 `ALTER TABLE ... AFFINITY = ''`（或 `'none'`）关闭亲和性后再重新开启时，新亲和性分组的均衡策略会重置为 `'auto'`。
    - **[`FLASHBACK CLUSTER`](/sql-statements/sql-statement-flashback-cluster.md)**：在经典 TiDB 架构中，`FLASHBACK CLUSTER` 不会回滚 PD 中运行时的 `Balance_policy` 变更（例如，回闪到设置 `'fixed'` 之前的时间点不会自动恢复为 `'auto'`）。回闪完成后，请通过 `SHOW AFFINITY` 检查各表及分区的 `Balance_policy`，并按需使用 `ALTER TABLE ... AFFINITY_POLICY` 重新调整。在 TiDB X（NextGen）架构中，不支持 `FLASHBACK CLUSTER`，执行该语句会返回 MySQL 错误 `1235`。
    - **备份与恢复（BR / PITR 与快照备份）**：
        - TiDB Cloud NextGen（TiDB X）快照备份与恢复会自动保留 PD 亲和性分组、均衡策略以及 Key Range 规则。
        - 经典 [BR](/br/backup-and-restore-overview.md) 与 [PITR](/br/br-pitr-guide.md) 会恢复表的 `AFFINITY` 表结构定义，而 PD 运行时亲和性分组会由 TiDB DDL Owner 的后台协调任务在 5 到 10 分钟内自动重建，并统一采用默认策略 `'auto'`。如需保留 `'fixed'` 配置，请在备份前通过 `SHOW AFFINITY` 记录各表及分区的策略，并在日志备份期间记录后续策略变更及其时间点。恢复完成后，请先通过 `SHOW AFFINITY` 确认目标表或分区的分组已经重建，再按恢复目标时间点的策略记录在目标表或分区上重新执行 `ALTER TABLE ... AFFINITY_POLICY = 'fixed'`，并通过 `SHOW AFFINITY` 校验。
    - **数据同步与迁移（[DM](/dm/dm-overview.md) 与 [TiCDC](/ticdc/ticdc-overview.md)）**：
        - **TiCDC**：根据 v8.5.5 与 v9.0.0 的 [TiCDC DDL 同步白名单](/ticdc/ticdc-ddl.md)，对于满足同步条件且未通过事件过滤器过滤 `CREATE TABLE` 事件的表，`CREATE TABLE` 位于白名单中；当 TiCDC（v8.5.5 或 v9.0.0 及以上版本）与下游 TiDB（v8.5.5 或 v9.0.0 及以上版本）均支持 `AFFINITY` 时，`CREATE TABLE` 中的 `AFFINITY` 表选项会随建表语句同步至下游，下游新建分组默认使用 `'auto'` 策略。`ALTER TABLE ... AFFINITY` 与 `ALTER TABLE ... AFFINITY_POLICY`（TiDB v9.0.0 引入）不在 v8.5.5 及 v9.0.0 的 TiCDC DDL 同步白名单中，因此在上述版本中 TiCDC 不会将这些 `ALTER TABLE` 变更同步到下游。
        - **DM**：DM 主要从上游 MySQL 或 MariaDB 迁移数据（上游原生无 `AFFINITY` 与 `AFFINITY_POLICY` 语法）。对于携带 TiDB 专属 `AFFINITY` 语法的 `CREATE TABLE` 语句，DM（v8.5.5 或 v9.0.0 及以上版本）在同步至下游 TiDB（v8.5.5 或 v9.0.0 及以上版本）时可解析并转发 `AFFINITY` 建表选项（下游新建分组默认使用 `'auto'` 策略）；但当前 DM（含 v8.5.5 与 v9.0.0）内置的 TiDB 解析器与 Schema Tracker 尚未支持跟踪 `ALTER TABLE ... AFFINITY` 或解析 `ALTER TABLE ... AFFINITY_POLICY` 语法，即使下游 TiDB 为 v9.0.0 及以上版本也无法通过 DM 同步这两类 `ALTER TABLE` 语句。建议在迁移或同步后通过 `SHOW AFFINITY` 检查下游表状态，并直接在下游 TiDB 集群上按需执行 `ALTER TABLE ... AFFINITY` 或 `ALTER TABLE ... AFFINITY_POLICY`。
    - 升级集群以使用 `AFFINITY_POLICY` 功能时，需先升级 PD，再升级 TiDB。

## 相关语句与配置

- [`CREATE TABLE`](/sql-statements/sql-statement-create-table.md) 的 `AFFINITY` 选项，以及 [`ALTER TABLE`](/sql-statements/sql-statement-alter-table.md) 的 `AFFINITY` 和 `AFFINITY_POLICY` 选项
- [`SHOW AFFINITY`](/sql-statements/sql-statement-show-affinity.md)
- PD 配置项：[`schedule.affinity-schedule-limit`](/pd-configuration-file.md#affinity-schedule-limit-从-v855-和-v900-版本开始引入) 和 [`schedule.max-affinity-merge-region-size`](/pd-configuration-file.md#max-affinity-merge-region-size-从-v855-和-v900-版本开始引入)