---
title: 物化视图
summary: 了解 TiDB 物化视图的概念、适用场景，以及创建、刷新、使用限制和兼容性等内容。
---

# 物化视图

TiDB 物化视图将查询结果存储为可重复使用的对象，以避免反复计算相同结果。本文介绍物化视图的核心概念、使用流程和限制。

## 使用场景

物化视图适用于需要反复读取相同查询结果的工作负载。

- 重复使用计算开销较高的分析查询结果。
- 减少读密集型工作负载中的重复计算。
- 为下游使用方提供稳定的结果集，无需每次重新执行基表查询。

## 前提条件

- 要创建物化视图或物化视图日志，请将 [`tidb_mview_enable`](/system-variables.md#tidb_mview_enable) 设置为 `ON`。该变量默认为 `OFF`。
- <!-- TODO: confirm the minimum TiDB version. -->
- <!-- TODO: confirm whether the feature depends on specific storage engines or cluster settings. -->

## 工作原理

TiDB 物化视图存储从查询派生的数据。本文介绍如何创建、刷新、查询和管理物化视图。

## 创建和管理物化视图

### 创建物化视图

在 `FAST` 模式下，物化视图只能读取同一数据库中的一张非分区表或一个物化视图。要创建嵌套物化视图，请等待父视图完成初始构建，再使用 `CREATE MATERIALIZED VIEW LOG` 为父视图创建日志。日志必须包含子视图在 `SELECT`、`WHERE` 和 `GROUP BY` 中引用的所有父视图列。每条依赖链最多包含 16 层物化视图，基表不计入层数。

如果指定名称已被使用，可以通过 `IF NOT EXISTS` 跳过创建。

该语句的语法参见 [`CREATE MATERIALIZED VIEW`](/sql-statements/sql-statement-create-materialized-view.md)。

### 创建物化视图日志

如果基表上已存在物化视图日志，可以通过 `IF NOT EXISTS` 跳过创建。

该语句的语法参见 [`CREATE MATERIALIZED VIEW LOG`](/sql-statements/sql-statement-create-materialized-view-log.md)。

### 控制物化视图维护

TiDB 使用内部维护会话构建物化视图。你可以通过以下系统变量控制该会话使用的资源和存储引擎：

- [`tidb_mview_maintain_mem_quota`](/system-variables.md#tidb_mview_maintain_mem_quota)：设置物化视图维护会话的内存配额。
- [`tidb_mview_maintain_isolation_read_engines`](/system-variables.md#tidb_mview_maintain_isolation_read_engines)：指定维护会话可以用于读取数据的存储引擎。
- [`tidb_mview_maintain_import_threads`](/system-variables.md#tidb_mview_maintain_import_threads)：设置物化视图初始构建时 `IMPORT INTO` 操作使用的线程数。值为 `0` 时，TiDB 不显式设置线程数。
- [`tidb_mview_maintain_import_disk_quota`](/system-variables.md#tidb_mview_maintain_import_disk_quota)：设置物化视图初始构建时 `IMPORT INTO` 操作使用的磁盘配额。空值表示 TiDB 不显式设置磁盘配额。

提交 `CREATE MATERIALIZED VIEW` 时，TiDB 会在 DDL 任务中记录这些变量的当前值，并将其用于初始构建。

### 配置后台维护

TiDB 根据服务器的本地时钟判断何时执行刷新或日志清理任务。请使用 NTP 等方式保持各 TiDB 服务器的时钟同步。时钟偏差可能导致任务提前或延后执行。

TiDB 在后台调度物化视图自动刷新和物化视图日志清理任务。可以使用以下全局系统变量控制每个 TiDB 服务器上的任务并发度：

- [`tidb_mview_task_max`](/system-variables.md#tidb_mview_task_max)：设置刷新和清理任务的总并发上限。默认值 `0` 表示使用 Go 运行时的 `GOMAXPROCS` 值，最小值为 `2`。将该变量设置为 `1` 时，有效上限也为 `2`。
- [`tidb_mview_task_refresh_ratio`](/system-variables.md#tidb_mview_task_refresh_ratio)：设置分配给刷新任务的并发度比例，默认值为 `0.6`。TiDB 将剩余并发度分配给清理任务，并为每类任务至少分配一个执行槽位。

例如，以下配置允许每个 TiDB 服务器最多同时运行 6 个后台刷新任务和 4 个后台清理任务：

```sql
SET GLOBAL tidb_mview_task_max = 10;
SET GLOBAL tidb_mview_task_refresh_ratio = 0.6;
```

你还可以在资源使用率较高时延迟启动新的后台任务：

- [`tidb_mview_task_threshold_cpu`](/system-variables.md#tidb_mview_task_threshold_cpu)：设置 CPU 使用率阈值，其值相对于 TiDB 进程可用的 CPU 容量计算。默认值为 `0.8` (80%)。
- [`tidb_mview_task_threshold_memory`](/system-variables.md#tidb_mview_task_threshold_memory)：设置 TiDB 实例堆内存使用量相对于主机或容器可用总内存的比例阈值。默认值为 `0.8` (80%)。

当任一已启用的阈值被触发时，TiDB 会暂停启动新的后台刷新、清理和物化视图日志统计信息收集任务。正在运行的任务会继续执行。将阈值设置为 `0` 可以禁用对应的资源检查。

### 刷新物化视图

使用 [`REFRESH MATERIALIZED VIEW`](/sql-statements/sql-statement-refresh-materialized-view.md) 手动刷新物化视图。你可以使用 `FAST` 刷新应用物化视图日志中的变更，或使用 `COMPLETE` 刷新重新计算物化视图查询的完整结果。

要将基表变更传递到嵌套物化视图，请先刷新父视图，等刷新成功后再刷新子视图。刷新子视图时，TiDB 读取父视图已提交的数据，不会触发父视图刷新。自动调度不保证按依赖顺序刷新。

`COMPLETE` 刷新需要指定以下方法之一。虽然 `DELTA APPLY` 只修改存在差异的行，但 TiDB 会先重新执行完整的物化视图查询，再应用差异，因此它仍属于全量刷新方法。

| 方法 | 物化视图的刷新方式 | 事务行为 |
| --- | --- | --- |
| `COMPLETE IN PLACE` | 删除物化视图中的所有现有行，然后插入重新计算的完整结果。 | 删除和插入操作在同一事务中执行。 |
| `COMPLETE DELTA APPLY` | 重新计算完整结果，按分组键与当前物化视图比较，仅应用新增、删除和变更的行。物化视图必须显式定义 `PRIMARY KEY` 或 `UNIQUE KEY`，以便 TiDB 唯一定位现有行。 | 比较和行变更在同一事务中执行。 |
| `COMPLETE OUT OF PLACE` | 创建影子表，在其中构建重新计算的完整结果，然后将物化视图切换到替代表。 | 整个过程不在单个事务中执行。构建影子表期间，现有物化视图仍然可用。如果在切换前构建失败，现有物化视图不会改变。 |

如果 `COMPLETE OUT OF PLACE` 刷新失败后遗留了废弃的影子表，当表名中编码的创建时间戳有效且距今至少 7 天时，可以手动删除该表。详情参见 [`COMPLETE OUT OF PLACE`](/sql-statements/sql-statement-refresh-materialized-view.md#complete-out-of-place)。

使用 `DRY RUN` 可以查看计划执行的刷新步骤，而不实际刷新物化视图。使用 `WITH PROFILE` 可以执行刷新并返回各步骤的运行时信息。要取消正在运行的刷新，请使用 [`CANCEL MATERIALIZED VIEW REFRESH JOB`](/sql-statements/sql-statement-cancel-materialized-view-refresh-job.md)，并指定 [`mysql.tidb_mview_refresh_hist`](/mysql-schema/mysql-schema-tidb-mview-refresh-hist.md) 中的任务 ID。

### 查询物化视图

本节将介绍查询如何访问已存储的结果，以及相关的优化器行为。<!-- TODO: fill in from the spec. -->

### 查看和比较物化视图

使用以下语句可以查看物化视图及其日志，并比较物化视图与其定义查询的结果。

| 语句 | 说明 |
| --- | --- |
| [`SHOW MATERIALIZED VIEWS`](/sql-statements/sql-statement-show-materialized-views.md) | 列出数据库中的物化视图。 |
| [`SHOW MATERIALIZED VIEW LOGS`](/sql-statements/sql-statement-show-materialized-view-logs.md) | 列出数据库中的物化视图日志。 |
| [`SHOW CREATE MATERIALIZED VIEW`](/sql-statements/sql-statement-show-create-materialized-view.md) | 查看物化视图的创建语句。 |
| [`SHOW CREATE MATERIALIZED VIEW LOG`](/sql-statements/sql-statement-show-create-materialized-view-log.md) | 查看基表上物化视图日志的创建语句。 |
| [`SHOW MATERIALIZED VIEW ... REMAIN_LOGS`](/sql-statements/sql-statement-show-materialized-view-remain-logs.md) | 查看物化视图尚未处理的刷新日志。 |
| [`SHOW MATERIALIZED VIEW LOG ... WAIT_PURGE`](/sql-statements/sql-statement-show-materialized-view-log-wait-purge.md) | 查看物化视图日志中待清理的日志积压量。 |
| [`COMPARE MATERIALIZED VIEW`](/sql-statements/sql-statement-compare-materialized-view.md) | 将物化视图与其定义查询结果的快照进行比较。 |

`COMPARE MATERIALIZED VIEW` 在 TiDB 上执行，不支持 MPP。对于大型物化视图，比较可能因内存不足 (OOM) 而失败。

### 修改物化视图

该语句的语法参见 [`ALTER MATERIALIZED VIEW`](/sql-statements/sql-statement-alter-materialized-view.md)。

### 修改物化视图日志

该语句的语法参见 [`ALTER MATERIALIZED VIEW LOG`](/sql-statements/sql-statement-alter-materialized-view-log.md)。

### 清理物化视图日志

使用 [`PURGE MATERIALIZED VIEW LOG`](/sql-statements/sql-statement-purge-materialized-view-log.md) 手动清理物化视图日志。使用 [`CANCEL MATERIALIZED VIEW LOG PURGE JOB`](/sql-statements/sql-statement-cancel-materialized-view-log-purge-job.md) 取消清理任务。

#### 清理限速

TiDB 使用自适应限速机制，将物化视图日志清理工作分散到可用时间窗口内。删除行之前，TiDB 会统计可清理的行数并计算清理截止时间。对于定时清理，截止时间不会晚于下一次计划运行的时间。对于手动触发的清理，TiDB 使用内部有上限的时间窗口；如果下一次计划运行时间更早，则会缩短此窗口。

TiDB 通过以下公式计算目标删除速率：

```text
delete time budget = time until deadline * tidb_mlog_purge_rate_budget_ratio
target delete rate = max(pending rows / delete time budget, tidb_mlog_purge_min_rate)
```

目标删除速率以行/秒为单位。TiDB 分批删除行；当删除进度超过目标速率时，会在批次之间等待，使平均删除速率接近计算出的目标值。

例如，假设有 120,000 行待清理，距离截止时间还有 60 秒，`tidb_mlog_purge_rate_budget_ratio` 为 `0.5`，`tidb_mlog_purge_min_rate` 为 `2000`。TiDB 会将删除时间预算设为 30 秒，并将目标删除速率设为每秒 4,000 行。在相同设置下，如果只有 20,000 行待清理，计算出的速率约为每秒 667 行，此时 TiDB 会采用每秒 2,000 行的最低目标速率。

> **注意：**
>
> 自适应限速采用尽力而为的方式。TiDB 会先通过 TiFlash 查询统计待清理行数并计算清理计划。如果无法获取待清理行数、限速配置或清理截止时间，TiDB 会继续执行不受限速约束的普通分批删除，而不会使清理任务失败。

你可以通过以下系统变量配置物化视图日志清理任务：

- [`tidb_mlog_purge_batch_size`](/system-variables.md#tidb_mlog_purge_batch_size)：设置每批清理删除的最大行数。
- [`tidb_mlog_purge_min_rate`](/system-variables.md#tidb_mlog_purge_min_rate)：设置自适应清理目标删除速率的下限。
- [`tidb_mlog_purge_rate_budget_ratio`](/system-variables.md#tidb_mlog_purge_rate_budget_ratio)：设置从当前时间到清理截止时间之间可用时间中，用于删除操作的比例。
- [`tidb_mlog_purge_delete_tiflash_threads`](/system-variables.md#tidb_mlog_purge_delete_tiflash_threads)：设置清理过程中 `DELETE` 语句使用的 TiFlash 线程数。
- [`tidb_mlog_log_slow_purge`](/system-variables.md#tidb_mlog_log_slow_purge)：控制 TiDB 是否在慢查询日志中记录清理语句。

### 收集物化视图日志统计信息

TiDB 会自动收集物化视图日志的统计信息。对于已分析过的日志，[`tidb_mlog_auto_analyze_ratio`](/system-variables.md#tidb_mlog_auto_analyze_ratio) 控制 TiDB 何时更新其统计信息：

```text
modification ratio = modifications since the last analysis / row count at the last analysis
```

如果上次分析的行数不可用或为零，TiDB 会使用当前估算行数作为分母。当修改比例大于 `tidb_mlog_auto_analyze_ratio` 时，TiDB 会调度分析。默认值 `10` 表示修改次数必须超过行数的 10 倍。降低该值会使统计信息收集更频繁。

TiDB 会跳过估算行数少于 1,000 的日志。对于从未分析过的日志，只要达到此最小行数即可进行初次分析，不受修改比例限制。后台统计信息收集还受 [CPU 和内存阈值](#配置后台维护) 的约束。

### 删除物化视图

这些语句的语法参见 [`DROP MATERIALIZED VIEW`](/sql-statements/sql-statement-drop-materialized-view.md) 和 [`DROP MATERIALIZED VIEW LOG`](/sql-statements/sql-statement-drop-materialized-view-log.md)。

## 系统表

TiDB 将物化视图维护元数据存储在 `mysql` 数据库中。以下表用于维护物化视图及其日志：

- `mysql.tidb_mview_refresh_info`：存储每个物化视图当前的刷新调度信息。该表供自动刷新调度器内部使用。
- `mysql.tidb_mlog_purge_info`：存储每个物化视图日志当前的清理调度信息。该表供自动清理调度器内部使用。
- `mysql.tidb_mvservice_schedule_sync_state` 记录物化视图刷新计划和物化视图日志清理计划的变更是否已生效。TiDB 根据该表中的记录重试尚未完成的更新。
- [`mysql.tidb_mview_refresh_alert`](/mysql-schema/mysql-schema-tidb-mview-refresh-alert.md)：存储每个物化视图当前的刷新告警级别。
- [`mysql.tidb_mview_refresh_hist`](/mysql-schema/mysql-schema-tidb-mview-refresh-hist.md)：存储可供用户查询的物化视图刷新历史记录。
- [`mysql.tidb_mlog_purge_hist`](/mysql-schema/mysql-schema-tidb-mlog-purge-hist.md)：存储可供用户查询的物化视图日志清理历史记录。

以 `_info` 结尾的表和 `tidb_mvservice_schedule_sync_state` 表存储 TiDB 内部使用的调度元数据。请勿直接修改 TiDB 系统表。

### 配置历史记录保留时间

使用以下全局系统变量控制 TiDB 保留任务历史记录的时间：

- [`tidb_mview_refresh_hist_time`](/system-variables.md#tidb_mview_refresh_hist_time)：设置物化视图刷新历史记录的保留时间。
- [`tidb_mlog_purge_hist_time`](/system-variables.md#tidb_mlog_purge_hist_time)：设置物化视图日志清理历史记录的保留时间。

两个变量的默认值均为 `168` 小时（7 天），取值范围均为 `1` 到 `8760` 小时。TiDB 会定期删除已停止运行任务的过期历史记录。当任一历史表超过 1,000,000 行时，TiDB 还会删除最早的非运行中任务记录，因此记录可能在配置的保留时间到期前被删除。这些设置仅控制任务历史记录的保留时间；物化视图日志数据由[清理任务](#清理物化视图日志)管理。

## 故障排查

物化视图维护使用以下错误码：

| 错误码 | 原因 | 处理方法 |
| --- | --- | --- |
| `8182` | 物化视图维护操作遇到咨询锁 (advisory lock) 冲突或并发日志表结构变更。刷新、创建或修改物化视图日志、清理日志，以及 `COMPLETE OUT OF PLACE` 刷新切换时都可能出现此错误。 | 等待冲突操作完成后重试。 |
| `8183` | 源日志缺失，或当前输入日志与上次成功刷新登记的基线不同，导致 `FAST` 刷新无法使用输入日志。 | 确认所需源日志存在，并通过支持的 `COMPLETE` 刷新方法重建基线，然后重试 `FAST` 刷新。 |

例如，上游物化视图执行 `COMPLETE OUT OF PLACE` 时，TiDB 会替换其输出日志。依赖该视图的物化视图在执行 `FAST` 刷新时会返回错误 `8183`，需要执行 `COMPLETE` 刷新。请按依赖顺序刷新受影响的物化视图。如果物化视图带有自身的日志，请使用 `COMPLETE DELTA APPLY` 或 `COMPLETE OUT OF PLACE` 重建；带有日志的物化视图不支持 `COMPLETE IN PLACE`。

行锁等待超时和死锁仍使用原有错误码。详情参见[错误码与故障诊断](/error-codes.md)。

### 自动刷新或日志清理停止

TiDB 计算下次执行时间时，如果 `NEXT` 的求值结果为 `NULL`，就会停止调度该对象的自动刷新或日志清理任务。调度定义中仍保留 `NEXT` 表达式。排查时，请在 TiDB 服务端日志中查找包含 `evaluated to NULL` 的 `ERROR` 级别日志。`SHOW WARNINGS` 不会提示调度已停止。

例如，如果指定 `NEXT CAST(NULL AS DATETIME)` 并省略 `START WITH`，TiDB 会接受该语句，但不会安排自动执行。如果首次执行时间由 `START WITH` 指定，首次任务仍可成功执行。随后，如果 `NEXT` 求值为 `NULL`，TiDB 就不再安排下一次任务。

要恢复自动刷新或日志清理，请使用 `ALTER MATERIALIZED VIEW` 或 `ALTER MATERIALIZED VIEW LOG` 重新指定一个返回未来时间的 `NEXT` 表达式，例如 `DATE_ADD(NOW(), INTERVAL 1 HOUR)`。

## 使用限制

- 对 `FLOAT` 或 `DOUBLE` 类型的列执行 `SUM` 或 `AVG` 时，`FAST` 刷新的结果可能与直接查询的结果相差很大。例如，`1e30` 和 `1e7` 的和会舍入为 `1e30`。如果刷新后删除 `1e30`，即使还剩下 `1e7`，下次 `FAST` 刷新得到的和与平均值也可能都是 `0`。后续增量刷新可能保留这一偏差。需要精确求和时，请使用精度和小数位数足够的 `DECIMAL`。要消除累积误差，可以执行全量刷新，例如 `REFRESH MATERIALIZED VIEW mv COMPLETE DELTA APPLY`。重新计算的浮点结果仍是近似值。
- 你不能删除、重命名物化视图分组列上自动创建的索引，也不能将其设置为不可见，即使该索引是主键也不例外。刷新操作需要使用此索引。你可以管理额外的用户创建的非唯一索引。详情参见[索引限制](/sql-statements/sql-statement-create-materialized-view.md#索引限制)。
- <!-- TODO: list unsupported DDL, DML, replication, or optimizer cases from the spec. -->
- <!-- TODO: add size, freshness, or compatibility limits if they exist. -->

## 兼容性

<!-- TODO: describe MySQL compatibility gaps or version-specific behavior. -->

### TiCDC

<!-- Source: pingcap/ticdc feature/release-8.5-materialized-view-8.5.8 at 7176bbdcd21f5ce46d491b065a2510d546b065e2; pingcap/tiflow release-8.5-20261109-v8.5.8. -->

TiCDC 对物化视图的支持取决于架构和下游类型：

| TiCDC 架构 | 下游 | 物化视图处理方式 |
| --- | --- | --- |
| 新架构 | Kafka | 将物化视图的创建和删除作为普通的 `CREATE TABLE` 和 `DROP TABLE` 事件发送，并发送物化视图的行变更。 |
| 新架构 | MySQL、TiDB 及其他非 Kafka sink | 跳过物化视图 DDL 和行变更，同时继续推进复制进度。物化视图事件也不会写入 redo 日志。 |
| 经典架构 | 所有下游类型 | 不复制物化视图、物化视图日志和影子表，即使已启用 `force-replicate` 也不例外。 |

对于使用新架构的 Kafka changefeed，物化视图遵循与普通表相同的表过滤规则和[有效索引要求](/ticdc/ticdc-overview.md#有效索引)。除非启用了 `force-replicate`，否则物化视图需要具有主键，或所有列均为 `NOT NULL` 的唯一索引。生成的 `CREATE TABLE` 包含可见列、主键和唯一键，但不会在下游重建物化视图查询或刷新计划。

物化视图日志和影子表属于内部对象，不会被复制。执行 `COMPLETE OUT OF PLACE` 刷新时，TiCDC 会在切换时将复制目标切换到新的物理表。切换事件不会发送到下游。

> **注意：**
>
> TiCDC 不会复制物化视图初始构建产生的数据，也不会回填 `COMPLETE OUT OF PLACE` 切换前写入影子表的行。如果下游使用方需要初始数据或 `COMPLETE OUT OF PLACE` 刷新的完整结果，需要单独导入这些数据。

基表仍可按 TiCDC 的常规要求参与复制。如果需要在下游 TiDB 集群中维护物化视图，请复制基表，并在该集群中单独创建和维护物化视图。

### BR 快照恢复

<!-- Source: pingcap/tidb feature/release-8.5-materialized-view at ee39593a63a2896f447fa2a718f39a987283de2f, including PR #72903. -->

从完整快照备份恢复时，[BR 快照恢复](/br/br-snapshot-guide.md)支持物化视图及其日志。BR 会先恢复基表，然后按依赖顺序自动重新创建物化视图日志和物化视图，包括嵌套物化视图。BR 根据恢复后的基表重新构建它们的内容，而不是导入备份中的物化视图行和日志行。影子表会被跳过。

BR 会保留物化视图及其日志的定义、用户创建的索引、刷新和清理计划定义，以及定义物化视图时记录的 SQL 设置。BR 会分配新的依赖 ID 并初始化新的维护元数据，不恢复原有的刷新和清理进度、历史记录及告警状态。

仅会重新创建处于 public 状态的物化视图日志，以及已完成初始构建的物化视图。使用表过滤规则时，请包含依赖链所需的基表、日志和物化视图。增量快照恢复不支持恢复物化视图。

### 时间点恢复 (PITR)

使用完整快照备份和日志备份进行恢复时，[PITR](/br/br-pitr-guide.md) 支持重建物化视图及其日志。恢复基表数据并回放日志后，BR 会使用恢复时间点的定义，按依赖顺序重新创建物化视图日志和物化视图。在该时间点之前已删除的物化视图不会被重新创建。

启用断点恢复后，你可以通过重新运行同一恢复任务来继续被中断的重建过程。BR 会复用已完成的对象，并等待未完成的物化视图构建。物化视图恢复不支持串联执行多次仅日志恢复。

对于快照恢复和 PITR，BR 都会在构建物化视图之前等待基表已配置的 TiFlash 副本就绪。启用 `--wait-tiflash-ready` 时，BR 还会等待重建的物化视图及日志的 TiFlash 副本就绪。

> **注意：**
>
> 恢复的物化视图会根据备份或恢复时间点的基表数据重新计算。如果源集群中的物化视图在该时间点尚未刷新，其重建后的内容可能与源集群存储的结果不同。重建后的物化视图具有新的维护进度，后续可以使用 `FAST` 刷新。

## 另请参阅

- [视图](/views.md)
