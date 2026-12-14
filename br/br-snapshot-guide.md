---
title: TiDB 快照备份与恢复使用指南
summary: 了解如何使用 br 命令行工具进行 TiDB 快照备份与恢复。
aliases: ['/zh/tidb/dev/br-usage-backup/','/zh/tidb/dev/br-usage-restore/','/zh/tidb/dev/br-usage-restore-for-maintain/', '/zh/tidb/dev/br-usage-backup-for-maintain/']
---

# TiDB 快照备份与恢复使用指南

本文介绍如何使用 br 命令行工具进行 TiDB 快照备份和恢复。使用前，请先[安装 br 命令行工具](/br/br-use-overview.md#部署和使用-br)。

快照备份是集群全量备份的一种实现。它基于 TiDB 的[多版本并发控制 (MVCC)](/tidb-storage.md#mvcc) 实现，将指定快照包含的所有数据备份到目标存储中。备份下来的数据大小约等于集群（压缩后的）单副本数据大小。备份完成之后，你可以在一个空集群或不存在数据冲突（相同 schema 或 table）的集群执行快照备份恢复，将集群恢复到快照备份时的数据状态，同时恢复功能会依据集群副本设置恢复出多副本。

除了基础的备份和恢复功能，快照备份和恢复还提供以下功能：

* 备份指定时间点的快照数据
* [恢复指定数据库或表的数据](#恢复备份数据中指定库表的数据)

## 对集群进行快照备份

> **注意：**
>
> - 以下场景采用 Amazon S3 Access key 和 Secret key 授权方式来进行模拟。如果使用 IAM Role 授权，需要设置 `--send-credentials-to-tikv` 为 `false`。
> - 如果使用不同存储或者其他授权方式，请参考[备份存储](/br/backup-and-restore-storages.md)来进行参数调整。

使用 `tiup br backup full` 可以进行一次快照备份。该命令的详细使用帮助可以通过执行 `tiup br backup full --help` 查看。

```shell
tiup br backup full --pd "${PD_IP}:2379" \
    --backupts '2022-09-08 13:30:00 +08:00' \
    --storage "s3://backup-101/snapshot-202209081330?access-key=${access-key}&secret-access-key=${secret-access-key}" \
```

以上命令中：

- `--backupts`：快照对应的物理时间点，格式可以是 [TSO](/tso.md) 或者时间戳，例如 `400036290571534337` 或者 `2018-05-11 01:42:23 +08:00`。如果该快照的数据被垃圾回收 (GC) 了，那么 `tiup br backup` 命令会报错并退出。使用日期方式备份时，建议同时指定时区，否则 br 默认使用本地时间构造时间戳，可能导致备份时间点错误。如果你没有指定该参数，那么 br 会选取备份开始的时间点所对应的快照。
- `--storage`：数据备份到的存储地址。快照备份支持以 Amazon S3、Google Cloud Storage、Azure Blob Storage 为备份存储，以上命令以 Amazon S3 为示例。详细存储地址格式请参考[外部存储服务的 URI 格式](/external-storage-uri.md)。

在快照备份过程中，终端会显示备份进度条。在备份完成后，会输出备份耗时、速度、备份数据大小等信息。其中：

- `total-ranges`：备份的文件总数量
- `ranges-succeed`：备份成功的文件数量
- `ranges-failed`：备份失败的文件数量
- `backup-total-ranges`：备份的表（包括分区表）与索引的数量
- `write-CF-files`：备份文件中含有 `write CF` 数据的 SST 文件数量
- `default-CF-files`：备份文件中含有 `default CF` 数据的 SST 文件数量

```shell
Full Backup <-------------------------------------------------------------------------------> 100.00%
Checksum <----------------------------------------------------------------------------------> 100.00%
*** ["Full Backup success summary"] *** [total-ranges=20] [ranges-succeed=20] [ranges-failed=0] [backup-checksum=3.597416ms] [backup-fast-checksum=2.36975ms] [backup-total-ranges=11] [backup-total-regions=10] [write-CF-files=14] [default-CF-files=6] [total-take=4.715509333s] [BackupTS=435844546560000000] [total-kv=1131] [total-kv-size=250kB] [average-speed=53.02kB/s] [backup-data-size(after-compressed)=71.33kB] [Size=71330]
```

## 查询快照备份的时间点信息

出于管理备份数的需要，如果你需要查看某个快照备份对应的快照物理时间点，可以执行下面的命令：

```shell
tiup br validate decode --field="end-version" \
--storage "s3://backup-101/snapshot-202209081330?access-key=${access-key}&secret-access-key=${secret-access-key}" | tail -n1
```

结果输出如下，对应物理时间 `2022-09-08 13:30:00 +0800 CST`：

```
435844546560000000
```

## 恢复快照备份数据

> **注意：**
>
> - 在 BR v7.5.0 及之前版本中，每个 TiKV 节点的快照恢复速度约为 100 MiB/s。
> - 从 BR v7.6.0 开始，为了解决大规模 Region 场景下可能出现的恢复瓶颈问题，BR 支持通过粗粒度打散 Region 的算法加速恢复（实验特性）。可以通过指定命令行参数 `--granularity="coarse-grained"` 来启用此功能。
> - 从 BR v8.0.0 开始，通过粗粒度打散 Region 算法进行快照恢复的功能正式 GA，并默认启用。通过采用粗粒度打散 Region 算法、批量创建库表、降低 SST 文件下载和 Ingest 操作之间的相互影响、加速表统计信息恢复等改进措施，快照恢复的速度有大幅提升。在实际案例中，快照恢复的 SST 文件下载速度最高提升约 10 倍，单个 TiKV 节点的数据恢复速度稳定在 1.2 GiB/s，端到端的恢复速度大约提升 1.5 到 3 倍，并且能够在 1 小时内完成对 100 TiB 数据的恢复。
> - 从 BR v8.2.0 开始，命令行参数 `--granularity` 被废弃，粗粒度打散 Region 算法默认启用。
> - 从 BR v8.3.0 开始，快照恢复增加了对 TiKV 和 TiFlash 可用磁盘空间的检查，包括在开始阶段会根据需要恢复的 SST 文件大小检查 TiKV 和 TiFlash 是否有足够的磁盘空间，以及在 TiKV（v8.3.0 或之后的版本）下载每个 SST 文件前会检查 TiKV 是否有足够的磁盘空间。如果任一阶段检测到可用空间不足，恢复任务会报错失败。你可以通过设置 `--check-requirements=false` 来选择跳过恢复任务开始阶段的检查，但 TiKV 在下载 SST 文件前的磁盘空间检查无法跳过。

如果你需要恢复备份的快照数据，则可以使用 `tiup br restore full`。该命令的详细使用帮助可以通过执行 `tiup br restore full --help` 查看。

将[上文备份的快照数据](#对集群进行快照备份)恢复到目标集群：

```shell
tiup br restore full --pd "${PD_IP}:2379" \
--storage "s3://backup-101/snapshot-202209081330?access-key=${access-key}&secret-access-key=${secret-access-key}"
```

在恢复快照备份数据过程中，终端会显示恢复进度条。在完成恢复后，会输出恢复耗时、速度、恢复数据大小等信息。其中：

- `total-ranges`：恢复的文件总数量
- `ranges-succeed`：恢复成功的文件数量
- `ranges-failed`：恢复失败的文件数量
- `merge-ranges`：合并数据范围的耗时
- `split-region`：切分和打散 Region 的耗时
- `restore-files`： TiKV 恢复 SST 文件的耗时
- `write-CF-files`：恢复文件中含有 `write CF` 数据的 SST 文件数量
- `default-CF-files`：恢复文件中含有 `default CF` 数据的 SST 文件数量
- `split-keys`：生成的用于切分 Region 的 key 数量

```shell
Split&Scatter Region <--------------------------------------------------------------------> 100.00%
Download&Ingest SST <---------------------------------------------------------------------> 100.00%
Restore Pipeline <------------------------------------------------------------------------> 100.00%
*** ["Full Restore success summary"] [total-ranges=20] [ranges-succeed=20] [ranges-failed=0] [merge-ranges=7.546971ms] [split-region=343.594072ms] [restore-files=1.57662s] [default-CF-files=6] [write-CF-files=14] [split-keys=9] [total-take=4.344617542s] [total-kv=5] [total-kv-size=327B] [average-speed=75.27B/s] [restore-data-size(after-compressed)=4.813kB] [Size=4813] [BackupTS=435844901803917314]
```

在数据恢复期间，目标表的 Table Mode 会自动设置为 `restore`，处于 `restore` 模式的表禁止用户执行任何读写操作。当数据恢复完成后，Table Mode 会自动切换为 `normal` 状态，用户可以正常读写该表，从而确保数据恢复期间的任务稳定性和数据一致性。

### 恢复备份数据中指定库表的数据

br 命令行工具支持只恢复备份数据中指定库、表的部分数据，该功能用于在恢复过程中过滤不需要的数据。

**恢复单个数据库的数据**

要将备份数据中的某个数据库恢复到集群中，可以使用 `tiup br restore db` 命令。以下示例只恢复 `test` 库的数据：

```shell
tiup br restore db \
--pd "${PD_IP}:2379" \
--db "test" \
--storage "s3://backup-101/snapshot-202209081330?access-key=${access-key}&secret-access-key=${secret-access-key}"
```

以上命令中 `--db` 选项指定了需要恢复的数据库名。

**恢复单张表的数据**

要将备份数据中的某张数据表恢复到集群中，可以使用 `tiup br restore table` 命令。以下示例只恢复 `test.usertable` 表的数据：

```shell
tiup br restore table --pd "${PD_IP}:2379" \
--db "test" \
--table "usertable" \
--storage "s3://backup-101/snapshot-202209081330?access-key=${access-key}&secret-access-key=${secret-access-key}"
```

以上命令中 `--db` 选项指定了需要恢复的数据库名，`--table` 选项指定了需要恢复的表名。

**使用表库过滤功能恢复部分数据**

要通过复杂的过滤条件恢复多个表，可以使用 `tiup br restore full` 命令，并用 `--filter` 或 `-f` 指定[表库过滤](/table-filter.md)的条件。以下示例恢复符合 `db*.tbl*` 条件的表的数据：

```shell
tiup br restore full \
--pd "${PD_IP}:2379" \
--filter 'db*.tbl*' \
--storage "s3://backup-101/snapshot-202209081330?access-key=${access-key}&secret-access-key=${secret-access-key}"
```

**恢复到不同的库表名（实验特性）**

从 TiDB v8.5.9 和 v9.0.0 开始，你可以使用 `--rename` 在恢复时修改目标库表名。使用该参数时，必须设置 `--with-sys-table=false` 跳过系统表恢复。以下示例只恢复 `test` 库，并将其恢复到 `test_restore` 库：

```shell
tiup br restore full \
--pd "${PD_IP}:2379" \
--with-sys-table=false \
--filter 'test.*' \
--rename 'test:test_restore' \
--storage "s3://backup-101/snapshot-202209081330?access-key=${access-key}&secret-access-key=${secret-access-key}"
```

也可以只恢复一张表并修改表名，例如把 `test.usertable` 恢复为 `test.usertable_restore`：

```shell
tiup br restore full \
--pd "${PD_IP}:2379" \
--with-sys-table=false \
--filter 'test.usertable' \
--rename 'test.usertable:test.usertable_restore' \
--storage "s3://backup-101/snapshot-202209081330?access-key=${access-key}&secret-access-key=${secret-access-key}"
```

`--rename` 可以指定多个，且表级规则优先于库级规则。该功能目前为实验特性，不建议在生产环境中使用。详细说明和注意事项参见[恢复到不同的库表名](/br/br-snapshot-manual.md#恢复到不同的库表名)。

### 恢复 `mysql` 数据库下的表

在使用快照备份功能备份集群时，BR 会将系统表备份为库名带有 `__TiDB_BR_Temporary_` 前缀的表。例如，`mysql.user` 表会被备份为 `__TiDB_BR_Temporary_mysql.user`。因此，在执行快照恢复时，BR 会首先恢复这些带有 `__TiDB_BR_Temporary_` 前缀的表，避免与目标集群中现有的系统表数据发生冲突。在恢复系统表时，BR 会通过 `REPLACE INTO` 语句将数据从带有 `__TiDB_BR_Temporary_` 前缀的表写入对应的系统表。

- `br` v5.1.0 开始，快照备份时默认自动备份 **mysql schema 下的系统表数据**，但恢复数据时默认不恢复系统表数据。
- `br` v6.2.0 开始，增加恢复参数 `--with-sys-table` 支持恢复数据的同时恢复**部分系统表相关数据**。
- `br` v7.6.0 开始，恢复参数 `--with-sys-table` 默认开启，即默认支持恢复数据的同时恢复**部分系统表相关数据**。
- `br` v8.5.5 和 v9.0.0 开始，增加恢复参数 `--fast-load-sys-tables` 支持物理恢复系统表。通过 `RENAME TABLE` DDL 将 `__TiDB_BR_Temporary_mysql` 下的系统表和 `mysql` 库下的系统表进行原子交换。与通过 `REPLACE INTO` SQL 写入的逻辑恢复系统表方式不同，物理恢复系统表将会完全覆盖系统表中原有的数据。

**可通过 `--with-sys-table` 恢复的部分系统表**：

```
+----------------------------------+
| mysql.columns_priv               |
| mysql.db                         |
| mysql.default_roles              |
| mysql.global_grants              |
| mysql.global_priv                |
| mysql.role_edges                 |
| mysql.tables_priv                |
| mysql.user                       |
| mysql.bind_info                  |
+----------------------------------+
```

**`--with-sys-table` 不能恢复的系统表**：

- 系统变量表 (`mysql.tidb`、`mysql.global_variables`)
- 其他系统表

```
+-----------------------------------------------------+
| advisory_locks                                      |
| analyze_jobs                                        |
| analyze_options                                     |
| capture_plan_baselines_blacklist                    |
| column_stats_usage                                  |
| dist_framework_meta                                 |
| gc_delete_range                                     |
| gc_delete_range_done                                |
| global_variables                                    |
| help_topic                                          |
| index_advisor_results                               |
| plan_replayer_status                                |
| plan_replayer_task                                  |
| request_unit_by_group                               |
| stats_buckets                                       |
| stats_extended                                      |
| stats_feedback                                      |
| stats_fm_sketch                                     |
| stats_histograms                                    |
| stats_history                                       |
| stats_meta                                          |
| stats_meta_history                                  |
| stats_table_locked                                  |
| stats_top_n                                         |
| table_cache_meta                                    |
| tidb                                                |
| tidb_background_subtask                             |
| tidb_background_subtask_history                     |
| tidb_ddl_history                                    |
| tidb_ddl_job                                        |
| tidb_ddl_notifier                                   |
| tidb_ddl_reorg                                      |
| tidb_global_task                                    |
| tidb_global_task_history                            |
| tidb_import_jobs                                    |
| tidb_mdl_info                                       |
| tidb_mdl_view                                       |
| tidb_pitr_id_map                                    |
| tidb_runaway_queries                                |
| tidb_runaway_watch                                  |
| tidb_runaway_watch_done                             |
| tidb_timers                                         |
| tidb_ttl_job_history                                |
| tidb_ttl_table_status                               |
| tidb_ttl_task                                       |
+-----------------------------------------------------+
```

当恢复系统权限相关数据的时候，请注意：在恢复数据前 BR 会检查目标集群的系统表是否跟备份数据中的系统表兼容。这里的兼容是指满足以下所有条件：

- 目标集群需要存在备份中的系统权限表。
- 目标集群系统权限表**列数**需要与备份数据中一致，列的顺序可以有差异。
- 目标集群系统权限表的列需要与备份数据兼容。如果为带长度类型（包括整型、字符串等类型），前者长度需大于或等于后者，如果为 `ENUM` 类型，则应该为后者超集。

**恢复统计信息**

统计信息是查询优化器用于估算行数和选择执行计划的数据，存储在统计信息表（例如 `mysql.stats_histograms`、`mysql.stats_buckets`）中。统计信息的恢复由 `--load-stats` 控制（默认为 `true`），与上述 `--with-sys-table` 的系统表恢复范围无关。

采用逻辑导入方式恢复统计信息时，需要在备份时设置 `--ignore-stats=false`，将统计信息导出为 JSON 并写入备份。在满足物理恢复条件时，BR 也可以通过 `--fast-load-sys-tables` 恢复备份中的相关统计信息表，该方式不要求备份时设置 `--ignore-stats=false`。具体条件和恢复方式参见[备份统计信息](/br/br-snapshot-manual.md#备份统计信息)。

## 性能与影响

### 快照备份的性能与影响

TiDB 备份功能对集群性能（事务延迟和 QPS）有一定的影响，但是可以通过调整备份的线程数 [`backup.num-threads`](/tikv-configuration-file.md#num-threads-1)，以及增加集群配置，来降低备份对集群性能的影响。

为了更加具体说明备份对集群的影响，下面列举了多次快照备份测试结论来说明影响的范围：

- （使用 5.3 及之前版本）在默认配置下，单 TiKV 存储节点上备份线程数量是节点 CPU 总数量的 75% 时，QPS 会下降到备份之前的 35% 左右。
- （使用 5.4 及以后版本）单 TiKV 存储节点上备份的线程数量不大于 `8`、集群总 CPU 利用率不超过 80% 时，备份任务对集群（无论读写负载）影响最大在 20% 左右。
- （使用 5.4 及以后版本）单 TiKV 存储节点上备份的线程数量不大于 `8`、集群总 CPU 利用率不超过 75% 时，备份任务对集群（无论读写负载）影响最大在 10% 左右。
- （使用 5.4 及以后版本）单 TiKV 存储节点上备份的线程数量不大于 `8`、集群总 CPU 利用率不超过 60% 时，备份任务对集群（无论读写负载）几乎没有影响。

你可以通过如下方案手动控制备份对集群性能带来的影响。但是，这两种方案在减少备份对集群的影响的同时，也会降低备份任务的速度。

- 优先推荐: 调节 TiKV 配置项 [`backup.num-threads`](/tikv-configuration-file.md#num-threads-1)，该配置用于限制备份任务使用的工作线程数。由于备份过程属于 CPU 密集型操作，通过控制线程数可以更精确地限制备份对 TiKV 的 CPU 使用，从而实现更可控、更可预测的资源隔离。在绝大多数场景中，仅调整 `num-threads` 就足以控制备份对集群的影响。内部测试表明，当线程数小于或等于 8、且集群总 CPU 利用率小于 60% 时，备份对业务负载的影响可忽略不计。

- 次选方案：如果你已将 `num-threads` 设置为较低值（如 `1`），但仍希望进一步降低备份对集群的影响，此时可以考虑使用 `--ratelimit` 参数。该参数限制的是备份文件写入外部存储的带宽，单位为 MiB/s。实际限速效果取决于压缩后的数据体积。详情请参考日志中的 `backup data size (after compressed)` 字段。启用后，BR 会自动将 `--concurrency` 调整为 `1`，以减少并发请求数量。

> **注意：** 
>
> 开启 `--ratelimit` 会进一步降低备份速度。在大多数情况下，如果你在业务低峰期执行备份，并且已经将 `num-threads` 降为 `1`，但仍然担心备份影响业务，通常说明**集群资源已接近瓶颈**。此时，建议考虑以下替代方案：
>
> - [扩容 TiKV 节点](/tiup/tiup-cluster.md#扩容节点)以提升可用资源。
> - 开启日志备份 [`Log Backup`](/br/br-log-architecture.md)，以降低对在线业务的干扰。

通过限制备份的线程数量可以降低备份对集群性能的影响，但是这会影响到备份的性能，以上的多次备份测试结果显示，单 TiKV 存储节点上备份速度和备份线程数量呈正比。在线程数量较少的时候，备份速度约为 20 MiB/线程数。例如，单 TiKV 节点 5 个备份线程可达到 100 MiB/s 的备份速度。

### 快照恢复的性能与影响

- TiDB 恢复的时候会尽可能打满 TiKV CPU、磁盘 IO、网络带宽等资源，所以推荐在空的集群上执行备份数据的恢复，避免对正在运行的业务产生影响。
- 备份数据的恢复速度与集群配置、部署、运行的业务都有比较大的关系。在不同用户场景下，快照恢复的性能和影响应以实际测试结论为准。
- BR 提供了粗粒度的 Region 打散算法，用于提升大规模 Region 场景下的 Region 恢复速度。在这个方式下每个 TiKV 节点会得到均匀稳定的下载任务，从而充分利用每个 TiKV 节点的所有资源实现并行快速恢复。在实际案例中，大规模 Region 场景下，集群快照恢复速度最高提升约 3 倍。
- 从 v8.0.0 起，`br` 命令行工具新增 `--tikv-max-restore-concurrency` 参数，用于控制每个 TiKV 节点的最大 download 和 ingest 文件数量。此外，通过调整此参数，可以控制作业队列的最大长度（作业队列的最大长度 = 32 \* TiKV 节点数量 \* `--tikv-max-restore-concurrency`），进而控制 BR 节点的内存消耗。

    通常情况下，`--tikv-max-restore-concurrency` 会根据集群配置自动调整，无需手动设置。如果通过 Grafana 中的 **TiKV-Details** > **Backup & Import** > **Import RPC count** 监控指标发现 download 文件数量长时间接近于 0，而 ingest 文件数量一直处于上限时，说明 ingest 文件任务存在堆积，并且作业队列已达到最大长度。此时，可以采取以下措施来缓解任务堆积问题：

    - 设置 `--ratelimit` 参数来限制下载速度，以确保 ingest 文件任务有足够的资源。例如，当任意 TiKV 节点的硬盘吞吐量为 `x MiB/s` 且下载备份文件的网络带宽大于 `x/2 MiB/s`，可以设置参数 `--ratelimit x/2`。如果任意 TiKV 节点的硬盘吞吐量为 `x MiB/s` 且下载备份文件的网络带宽小于或等于 `x/2 MiB/s`，可以不设置参数 `--ratelimit`。
    - 调高 `--tikv-max-restore-concurrency` 来增加作业队列的最大长度。

## 探索更多

* [TiDB 集群备份与恢复实践示例](/br/backup-and-restore-use-cases.md)
* [`br` 命令行手册](/br/use-br-command-line-tool.md)
* [快照备份与恢复架构设计](/br/br-snapshot-architecture.md)
