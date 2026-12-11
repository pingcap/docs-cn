---
title: 从 Amazon Aurora 迁移数据到 TiDB
summary: 介绍如何使用快照从 Amazon Aurora 迁移数据到 TiDB。
aliases: ['/zh/tidb/dev/migrate-from-aurora-using-lightning/','/docs-cn/dev/migrate-from-aurora-mysql-database/','/docs-cn/dev/how-to/migrate/from-mysql-aurora/','/docs-cn/dev/how-to/migrate/from-aurora/','/zh/tidb/dev/migrate-from-aurora-mysql-database/','/zh/tidb/dev/migrate-from-mysql-aurora','/zh/tidb/stable/migrate-from-aurora-using-lightning/']
---

# 从 Amazon Aurora 迁移数据到 TiDB

本文档介绍如何从 Amazon Aurora 迁移数据到 TiDB，迁移过程采用 [DB snapshot](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/Aurora.Managing.Backups.html)，可以节约大量的空间和时间成本。整个迁移包含两个过程：

- 使用 TiDB Lightning 导入全量数据到 TiDB
- 使用 DM 持续增量同步到 TiDB（可选）

## 前提条件

- [安装 Dumpling 和 TiDB Lightning](/migration-tools.md)。如果你要在目标端手动创建相应的表，则无需安装 Dumpling。
- [获取 Dumpling 所需上游数据库权限](/dumpling-overview.md#需要的权限)。
- [获取 TiDB Lightning 所需下游数据库权限](/tidb-lightning/tidb-lightning-faq.md#tidb-lightning-对下游数据库的账号权限要求是怎样的)。

## 导入全量数据到 TiDB

### 第 1 步：配置源数据库以支持增量同步

如需使用 DM 同步增量数据到 TiDB，请在创建快照前完成以下配置。如果仅需迁移全量数据，直接从[第 2 步：准备迁移快照](#第-2-步准备迁移快照) 开始执行。

1. 为 Aurora 集群配置 binlog。

    为 Aurora 集群启用 binary logging，并设置 `binlog_format=ROW` 和 `binlog_row_image=FULL`。对于 Aurora MySQL 3，还需要设置 `binlog_transaction_compression=OFF`。详情参见[为 Aurora MySQL 设置二进制日志复制](https://docs.aws.amazon.com/zh_cn/AmazonRDS/latest/AuroraUserGuide/AuroraMySQL.Replication.MySQL.SettingUp.html)和 [TiDB Data Migration 任务前置检查](/dm/dm-precheck.md)。

    使用自定义集群参数组 (DB cluster parameter group)，并按需重启写入实例 (writer instance) 使配置生效。详情参见[配置 Aurora MySQL 二进制日志记录](https://docs.aws.amazon.com/zh_cn/AmazonRDS/latest/AuroraUserGuide/USER_LogAccess.MySQL.BinaryFormat.html)。

    > **警告：**
    >
    > 将 `binlog_format` 从 `OFF` 改为 `ROW` 后，需要重启写入实例。重启会导致该实例短暂不可用，请在业务低峰期或维护窗口内执行。

2. 设置 binlog 保留时间，覆盖从创建快照到 DM 追平上游的整个过程，包括快照导出和 TiDB Lightning 导入，并预留额外时间。以下示例设置为 144 小时（6 天），并显示配置结果；请根据迁移耗时和 Aurora 版本支持的上限调整：

    ```sql
    CALL mysql.rds_set_configuration('binlog retention hours', 144);
    CALL mysql.rds_show_configuration;
    ```

3. 如果源集群启用了 enhanced binlog（`aurora_enhanced_binlog=1`）并使用早于 3.14.0 的 Aurora MySQL 3 版本，请先升级到 3.14.0 或更高版本，再创建迁移快照。这些早期版本在存在回滚事务时，可能返回错误的快照 binlog 位点。仅迁移全量数据时无需为此升级。详情参见 [Aurora MySQL 3.14.0 发布说明](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraMySQLReleaseNotes/AuroraMySQL.Updates.3140.html)。

4. 如果计划在 DM 中设置 `enable-gtid: true`，请在创建快照前[启用原始源集群的 GTID 模式](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/mysql-replication-gtid.configuring-aurora.html)。

### 第 2 步：准备迁移快照

1. [创建 Aurora 集群快照](https://docs.aws.amazon.com/zh_cn/AmazonRDS/latest/AuroraUserGuide/USER_CreateSnapshotCluster.html)。记录所选快照的名称和创建时间，后续 schema 和数据迁移都以该快照为准。

2. 如需使用 DM 同步增量数据到 TiDB，请进行以下操作获取同步起点。如果仅需迁移全量数据，请跳过此步骤。

    1. 确保创建快照时[第 1 步](#第-1-步配置源数据库以支持增量同步)中的 binlog 配置已生效
    2. 获取同步起点：

        - 将快照恢复到临时 Aurora 集群，使用与源集群相同的参数组。
        - 在临时集群写入实例的 **Recent Events** 中找到 `Binlog position from crash recovery is <binlog-file-name> <binlog-position>` 消息，记录 binlog 文件名和位置。
        - 在原始源集群执行 `SHOW BINARY LOGS;`，确认该文件仍然存在。保留从该位置开始的全部 binlog，直到 DM 处理完成。如果文件已被清理，请调整保留时间并重新创建快照。

        详细操作参见[为 Aurora MySQL 设置二进制日志复制](https://docs.aws.amazon.com/zh_cn/AmazonRDS/latest/AuroraUserGuide/AuroraMySQL.Replication.MySQL.SettingUp.html)。DM 仍连接原始源集群。记录位点并完成所需的 schema 导出后，才能删除临时集群。

        > **注意：**
        >
        > 不要用 `SHOW MASTER STATUS` 返回的当前位点代替快照位点，否则可能遗漏或重复同步变更。如果更换快照，请重新记录位点，并确保[第 3 步](#第-3-步导出和导入-schema-文件)准备的 schema 与新快照一致。

### 第 3 步：导出和导入 schema 文件

导入快照数据前，需要先在目标 TiDB 中创建相应的表。表结构必须与[第 2 步](#第-2-步准备迁移快照)所选快照创建时的表结构一致。

- 如果你已手动创建好这些表，可以跳过本节，直接执行[第 4 步](#第-4-步导出和导入-amazon-aurora-快照文件)。
- 否则，请按照本节中的步骤使用 Dumpling 导出建表语句（schema），再用 TiDB Lightning 在目标 TiDB 中建表。

#### 3.1 导出 schema 文件

根据快照创建后待迁移表的结构是否发生变化，选择导出来源：

- **表结构未变化**：可以直接从原始 Aurora 源集群导出。请确保从快照创建到导出完成期间，不修改待迁移表的结构。
- **表结构已变化**（例如新增或删除了列）：将所选快照恢复到临时 Aurora 集群，再从临时集群导出，以获取创建快照时的表结构。导出完成前，不要修改临时集群中待迁移表的结构。

使用以下命令导出 schema 文件，其中 `${host}` 为所选源集群的地址。建议使用 `--filter` 参数仅导出所需表的 schema。命令中所用参数描述，请参考 [Dumpling 主要选项表](/dumpling-overview.md#dumpling-主要选项表)。

```shell
export AWS_ACCESS_KEY_ID=${access_key}
export AWS_SECRET_ACCESS_KEY=${secret_key}
tiup dumpling --host ${host} --port 3306 --user root --password ${password} --filter 'my_db1.table[12],mydb.*' --consistency none --no-data --output 's3://my-bucket/schema-backup'
```

记录上面命令中导出的 schema 的 URI，例如 's3://my-bucket/schema-backup'，后续导入 schema 时要用到。

为了获取 Amazon S3 的访问权限，可以将该 Amazon S3 的 Secret Access Key 和 Access Key 作为环境变量传入 Dumpling 或 TiDB Lightning。另外，Dumpling 或 TiDB Lightning 也可以通过 `~/.aws/credentials` 读取凭证文件。使用凭证文件可以让这台机器上所有的 Dumpling 或 TiDB Lightning 任务无需再次传入相关 Secret Access Key 和 Access Key。

#### 3.2 编写用于导入 schema 文件的 TiDB Lightning 配置文件

新建 `tidb-lightning-schema.toml` 文件，将以下内容复制到文件中并替换对应的内容。

```toml
[tidb]

# 目标 TiDB 集群信息。
host = "${host}"
port = "${port}"
user = "${user_name}"
password = "${password}"
status-port = "${status-port}"  # TiDB 的“状态端口”，通常为 10080
pd-addr = "${ip}:${port}"       # 集群 PD 的地址，port 通常为 2379

[tikv-importer]
# 采用默认的物理导入模式 ("local")。注意该模式在导入期间下游 TiDB 无法对外提供服务。
# 关于后端模式更多信息，请参阅：https://docs.pingcap.com/zh/tidb/stable/tidb-lightning-overview
backend = "local"

# 设置排序的键值对的临时存放地址，目标路径必须是一个空目录，目录空间须大于待导入数据集的大小。
# 建议设为与 `data-source-dir` 不同的磁盘目录并使用闪存介质，独占 IO 会获得更好的导入性能。
sorted-kv-dir = "${path}"

[mydumper]
# 设置从 Amazon Aurora 导出的 schema 文件的地址
data-source-dir = "s3://my-bucket/schema-backup"
```

如果需要在 TiDB 开启 TLS，请参考 [TiDB Lightning 配置参数](/tidb-lightning/tidb-lightning-configuration.md)。

#### 3.3 导入 schema 文件

使用 TiDB Lightning 导入 schema 到下游的 TiDB。

```shell
export AWS_ACCESS_KEY_ID=${access_key}
export AWS_SECRET_ACCESS_KEY=${secret_access_key}
nohup tiup tidb-lightning -config tidb-lightning-schema.toml > nohup.out 2>&1 &
```

### 第 4 步：导出和导入 Amazon Aurora 快照文件

本节介绍如何导出和导入 Amazon Aurora 快照文件。

#### 4.1 导出 Amazon Aurora 快照文件到 Amazon S3

将[第 2 步](#第-2-步准备迁移快照)选定的快照导出到 Amazon S3。详细步骤参见[将 Aurora 集群快照数据导出到 Amazon S3](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/aurora-export-snapshot.html)。导出的数据以快照创建时间为准，与导出任务的启动时间无关。

#### 4.2 编写用于导入快照文件的 TiDB Lightning 配置文件

新建 `tidb-lightning-data.toml` 文件，将以下内容复制到文件中并替换对应的内容。

```toml
[tidb]

# 目标 TiDB 集群信息。
host = "${host}"
port = "${port}"
user = "${user_name}"
password = "${password}"
status-port = "${status-port}"  # TiDB 的“状态端口”，通常为 10080
pd-addr = "${ip}:${port}"       # 集群 PD 的地址，port 通常为 2379

[tikv-importer]
# 采用默认的物理导入模式 ("local")。注意该模式在导入期间下游 TiDB 无法对外提供服务。
# 关于后端模式更多信息请参阅：https://docs.pingcap.com/zh/tidb/stable/tidb-lightning-overview
backend = "local"

# 设置排序的键值对的临时存放地址，目标路径必须是一个空目录，目录空间须大于待导入数据集的大小。
# 建议设为与 `data-source-dir` 不同的磁盘目录并使用闪存介质，独占 IO 会获得更好的导入性能。
sorted-kv-dir = "${path}"

[mydumper]
# 设置从 Amazon Aurora 导出的快照文件的地址
data-source-dir = "s3://my-bucket/sql-backup"

[[mydumper.files]]
# 解析 Parquet 文件所需的表达式
pattern = '(?i)^(?:[^/]*/)*([a-z0-9_]+)\.([a-z0-9_]+)/(?:[^/]*/)*(?:[a-z0-9\-_.]+\.(parquet))$'
schema = '$1'
table = '$2'
type = '$3'
```

如果需要在 TiDB 开启 TLS，请参考 [TiDB Lightning 配置参数](/tidb-lightning/tidb-lightning-configuration.md)。

#### 4.3 导入全量数据到 TiDB

1. 使用 TiDB Lightning 导入 Aurora Snapshot 的数据到 TiDB。 

    ```shell
    export AWS_ACCESS_KEY_ID=${access_key}
    export AWS_SECRET_ACCESS_KEY=${secret_access_key}
    nohup tiup tidb-lightning -config tidb-lightning-data.toml > nohup.out 2>&1 &
    ```

2. 导入开始后，可以采用以下任意方式查看进度：

    - 通过 `grep` 日志关键字 `progress` 查看进度，默认 5 分钟更新一次。
    - 通过监控面板查看进度，请参考 [TiDB Lightning 监控](/tidb-lightning/monitor-tidb-lightning.md)。

3. 导入完毕后，TiDB Lightning 会自动退出。查看 `tidb-lightning.log` 日志末尾是否有 `the whole procedure completed` 信息，如果有，表示导入成功。如果没有，则表示导入遇到了问题，可根据日志中的 error 提示解决遇到的问题。

> **注意：**
>
> 无论导入成功与否，最后一行都会显示 `tidb lightning exit`。它只是表示 TiDB Lightning 正常退出，不代表任务完成。

如果导入过程中遇到问题，请参见 [TiDB Lightning 常见问题](/tidb-lightning/tidb-lightning-faq.md)。

## 验证数据

全量导入完成后，你可以使用 [sync-diff-inspector](/sync-diff-inspector/sync-diff-inspector-overview.md) 来验证 Amazon Aurora 和 TiDB 中的数据是否一致。如果你不使用 DM 复制增量数据，请从快照导出开始到验证完成期间保持 Amazon Aurora 不变。否则，在快照导出之后对 Amazon Aurora 执行的写入会被报告为差异。

如果你还使用 DM 复制增量数据，请停止向 Amazon Aurora 写入，等待增量复制追平后，再执行验证。在长时间运行的增量迁移场景中，由于 Amazon Aurora 和 TiDB 中的数据持续变化，因此很难对所有表执行完整的数据验证。在这种情况下，你可以使用 [DM 增量数据校验](/dm/dm-continuous-data-validation.md) 来验证迁移期间发生变化的行。它不会验证全量导入中未发生变化的行。

## 持续增量同步数据到 TiDB（可选）

### 前提条件

- [安装 DM 集群](/dm/deploy-a-dm-cluster-using-tiup.md)
- [获取 DM 所需上下游数据库权限](/dm/dm-worker-intro.md)

### 第 1 步：创建数据源

1. 新建 `source1.yaml` 文件，写入以下内容：

    ```yaml
    # 唯一命名，不可重复。
    source-id: "mysql-01"

    # DM-worker 是否使用全局事务标识符 (GTID) 拉取 binlog。使用前提是上游 MySQL 已开启 GTID 模式。若上游存在主从自动切换，则必须使用 GTID 模式。
    enable-gtid: false

    from:
      host: "${host}"         # 例如：172.16.10.81
      user: "root"
      password: "${password}" # 支持但不推荐使用明文密码，建议使用 dmctl encrypt 对明文密码进行加密后使用
      port: 3306
    ```

2. 在终端中执行下面的命令，使用 `tiup dmctl` 将数据源配置加载到 DM 集群中:

    ```shell
    tiup dmctl --master-addr ${advertise-addr} operate-source create source1.yaml
    ```

    该命令中的参数描述如下：

    | 参数           | 描述 |
    | -              | - |
    | `--master-addr` | dmctl 要连接的集群的任意 DM-master 节点的 `{advertise-addr}`，例如：172.16.10.71:8261 |
    | `operate-source create` |向 DM 集群加载数据源 |

### 第 2 步：创建迁移任务

新建 `task1.yaml` 文件。请将 `meta.binlog-name` 和 `meta.binlog-pos` 设置为你在[第 2 步：准备迁移快照](#第-2-步准备迁移快照)中记录的、与快照对齐的值，并将 DM 配置为从原始源端 Aurora 集群读取数据。

如果你设置了 `enable-gtid: true`，还需要将 `meta.binlog-gtid` 设置为与所记录快照位点对应的 GTID 集。Aurora 不提供对 binlog 文件的直接访问，请使用具有 `REPLICATION SLAVE` 权限的账号，通过 [`mysqlbinlog`](https://dev.mysql.com/doc/refman/8.0/en/mysqlbinlog.html) 远程读取原始源端 writer instance 的 binlog。将以下命令中的 `${binlog_file}` 和 `${binlog_position}` 替换为记录的快照位点，从该 binlog 文件开头读取到快照位点：

```shell
mysqlbinlog --read-from-remote-server --host=${host} --port=3306 --user=${user_name} --password --stop-position=${binlog_position} ${binlog_file}
```

将输出中的 `Previous-GTIDs` 集与快照位点之前已提交事务的 GTID 合并。例如，`Previous-GTIDs` 为 `09bec856-ba95-11ea-850a-58f2b4af5188:1-100`，该文件中快照位点之前已提交事务的 GTID 为同一 UUID 下的 `101` 和 `102`，则将 `meta.binlog-gtid` 设置为 `09bec856-ba95-11ea-850a-58f2b4af5188:1-102`。如果涉及多个 UUID，请分别合并各 UUID 下的事务区间，并用逗号分隔。不要直接使用源端当前的 `gtid_executed` 值，因为它可能包含快照创建之后的事务。配置要求请参见 [DM 任务完整配置文件介绍](/dm/task-configuration-file-full.md)。

迁移任务配置如下：

{{< copyable "" >}}

```yaml
# 任务名，多个同时运行的任务不能重名。
name: "test"
# 任务模式，可设为
# full：只进行全量数据迁移
# incremental： binlog 实时同步
# all： 全量 + binlog 迁移
task-mode: "incremental"
# 下游 TiDB 配置信息。
target-database:
  host: "${host}"                   # 例如：172.16.10.83
  port: 4000
  user: "root"
  password: "${password}"           # 支持但不推荐使用明文密码，建议使用 dmctl encrypt 对明文密码进行加密后使用

# 黑白名单全局配置，各实例通过配置项名引用。
block-allow-list:                     # 如果 DM 版本早于 v2.0.0-beta.2 则使用 black-white-list。
  listA:                              # 名称
    do-tables:                        # 需要迁移的上游表的白名单。
    - db-name: "test_db"              # 需要迁移的表的库名。
      tbl-name: "test_table"          # 需要迁移的表的名称。

# 配置数据源
mysql-instances:
  - source-id: "mysql-01"               # 数据源 ID，即 source1.yaml 中的 source-id
    block-allow-list: "listA"           # 引入上面黑白名单配置。
#    syncer-config-name: "global"        # syncer 配置的名称
    meta:                               # `task-mode` 为 `incremental` 且下游数据库的 `checkpoint` 不存在时 binlog 迁移开始的位置; 如果 checkpoint 存在，则以 `checkpoint` 为准。如果 `meta` 项和下游数据库的 `checkpoint` 都不存在，则从上游当前最新的 binlog 位置开始迁移。
      binlog-name: "mysql-bin-changelog.018128" # 仅为示例值。请替换为所选快照对应的 binlog 文件名；当上游存在主从切换时，必须使用 GTID。
      binlog-pos: 52806 # 仅为示例值。请替换为所选快照对应的 binlog 位置。
      # binlog-gtid: "09bec856-ba95-11ea-850a-58f2b4af5188:1-9"

# 【可选配置】 如果增量数据同步需要重复同步已经在全量数据迁移中完成迁移的数据，则需要开启 safe mode，避免增量数据同步报错。
   ##  该场景多见于以下情况：全量迁移的数据不属于数据源的一个一致性快照，随后从一个早于全量迁移数据之前的位置开始同步增量数据。
   # syncers:            # sync 处理单元的运行配置参数。
   #  global:           # 配置名称。
   #    safe-mode: true # 设置为 true，会将来自数据源的 INSERT 改写为 REPLACE，将 UPDATE 改写为 DELETE 与 REPLACE，从而保证在表结构中存在主键或唯一索引的条件下迁移数据时可以重复导入 DML。在启动或恢复增量同步任务的前 1 分钟内 TiDB DM 会自动启动 safe mode。
```

以上内容为执行迁移的最小任务配置。关于任务的更多配置项，可以参考 [DM 任务完整配置文件介绍](/dm/task-configuration-file-full.md)

### 第 3 步：启动任务

在你启动数据迁移任务之前，建议使用 `check-task` 命令检查配置是否符合 DM 的配置要求，以降低后期报错的概率：

```shell
tiup dmctl --master-addr ${advertise-addr} check-task task1.yaml
```

使用 `tiup dmctl` 执行以下命令启动数据迁移任务。

```shell
tiup dmctl --master-addr ${advertise-addr} start-task task1.yaml
```

该命令中的参数描述如下：

|参数|描述|
|-|-|
|`--master-addr`|dmctl 要连接的集群的任意 DM-master 节点的 `{advertise-addr}`，例如：172.16.10.71:8261|
|`start-task`|命令用于创建数据迁移任务|

如果你要基于新快照重新开始迁移，请先停止旧任务，并确保目标端数据已按新快照重新完成全量导入。旧任务的 checkpoint 会保留，且优先于配置文件中的 `meta` 位点。请使用新的任务名，或在复用旧任务名时执行以下命令，清除该任务原有的 checkpoint 和元数据，使新配置的快照位点生效：

```shell
tiup dmctl --master-addr ${advertise-addr} start-task --remove-meta task1.yaml
```

详情参见[停止数据迁移任务](/dm/dm-stop-task.md)和[创建数据迁移任务](/dm/dm-create-task.md)。

如果任务启动失败，可根据返回结果的提示进行配置变更后，再次执行上述命令，重新启动任务。遇到问题请参考[故障及处理方法](/dm/dm-error-handling.md)以及[常见问题](/dm/dm-faq.md)。

### 第 4 步：查看任务状态

如需了解 DM 集群中是否存在正在运行的迁移任务及任务状态等信息，可使用 `tiup dmctl` 执行 `query-status` 命令进行查询：

```shell
tiup dmctl --master-addr ${advertise-addr} query-status ${task-name}
```

关于查询结果的详细解读，请参考[查询状态](/dm/dm-query-status.md)。

### 第 5 步：监控任务与查看日志

要查看迁移任务的历史状态以及更多的内部运行指标，可参考以下步骤。

如果使用 TiUP 部署 DM 集群时，正确部署了 Prometheus、Alertmanager 与 Grafana，则使用部署时填写的 IP 及端口进入 Grafana，选择 DM 的 dashboard 查看 DM 相关监控项。

DM 在运行过程中，DM-worker、DM-master 及 dmctl 都会通过日志输出相关信息。各组件的日志目录如下：

- DM-master 日志目录：通过 DM-master 进程参数 `--log-file` 设置。如果使用 TiUP 部署 DM，则日志目录默认位于 `/dm-deploy/dm-master-8261/log/`。
- DM-worker 日志目录：通过 DM-worker 进程参数 `--log-file` 设置。如果使用 TiUP 部署 DM，则日志目录默认位于 `/dm-deploy/dm-worker-8262/log/`。

## 探索更多

- [暂停数据迁移任务](/dm/dm-pause-task.md)
- [恢复数据迁移任务](/dm/dm-resume-task.md)
- [停止数据迁移任务](/dm/dm-stop-task.md)
- [导出和导入集群的数据源和任务配置](/dm/dm-export-import-config.md)
- [处理出错的 DDL 语句](/dm/handle-failed-ddl-statements.md)
