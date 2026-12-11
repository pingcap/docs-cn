---
title: 快照备份 Repo Layout
summary: 了解如何使用 BR 快照备份 Repo Layout 在单个存储路径下管理多个快照备份，包括创建、列举、查看元数据、恢复、配合 PITR 使用、断点续传和删除备份。
---

# 快照备份 Repo Layout

本文介绍如何使用 BR 快照备份 repo 布局 (Repo Layout) 在同一个存储路径中创建、恢复和管理多份快照备份。Repo 布局目前为实验特性。

在传统的快照备份布局（`legacy`）下，每次快照备份都需要指定一个全新的空存储目录。在大规模 Amazon S3 等对象存储环境中，向全新前缀集中写入大量 SST 文件容易触发冷前缀（cold prefix）限流或超时；同时，管理多份历史备份也需要手动规划目录和清理过期文件。

通过在备份时启用 repo 布局（`--storage-layout=repo`），你可以将单个存储路径作为 repo 根目录，持续存放多份快照备份：

- **降低对象存储限流风险**：数据文件按 TiKV store ID 写入 `_data/snapshot/<store-id>/` 下，后续备份复用这些前缀，减少向新前缀集中写入大量文件带来的限流风险。
- **集中管理快照备份**：使用 `br repo snapshot` 列出备份、查看元数据，或按 `backup-id` 删除指定备份。

在传统布局下，每次备份写入独立目录，数据前缀随备份变化：

```text
<backup-root-A>/
├─ <store-id-1>/*.sst
└─ <store-id-2>/*.sst

<backup-root-B>/
├─ <store-id-1>/*.sst
└─ <store-id-2>/*.sst
```

启用 repo 布局后，多个备份共享同一个 repo 根目录，并按元数据与数据分区组织：

```text
<repo-root>/
├─ backup.lock
├─ _meta/
│  ├─ repo.json
│  ├─ pending/<config-hash>/<backup-id-hex>.json
│  └─ snapshot/
│     ├─ <backup-id-A-hex>/backupmeta
│     └─ <backup-id-B-hex>/backupmeta
└─ _data/
   └─ snapshot/
      ├─ <store-id-1>/
      │  ├─ <backup-id-A-hex>/*.sst
      │  └─ <backup-id-B-hex>/*.sst
      └─ <store-id-2>/
         ├─ <backup-id-A-hex>/*.sst
         └─ <backup-id-B-hex>/*.sst
```

repo 路径中的 `<backup-id-hex>` 为 16 位大写十六进制编码（按字典序与数值顺序一致），而命令行中展示和传入的 `--backup-id` 为十进制 64 位无符号整数（例如 `471022643179683846`）。根目录下的 `backup.lock` 用于标识该路径由 BR repo 管理，防止传统布局的备份任务误写入。

## 使用场景

快照备份 repo 适用于以下场景：

- **大规模对象存储周期性快照备份**：集群数据量较大、定期向 Amazon S3 或 S3 兼容对象存储执行全量或库表快照备份，需要避免每次备份创建新顶层前缀导致的限流或超时。
- **集中管理多份历史快照**：希望在固定存储路径下保存多份快照备份，并通过命令行直接查看备份清单、检查表级或文件级元数据、按需清理单个过期或失败备份。

## 前提条件

在使用 repo 布局前，请确认满足以下条件：

| 条件 | 说明 |
| :-- | :-- |
| 安装兼容版本的 BR | 使用支持 `--storage-layout=repo` 和 `br repo` 子命令的 BR 工具。安装方法参见[部署和使用 BR](/br/br-use-overview.md#部署和使用-br)。 |
| 准备支持的外部存储 | repo 布局目前支持 Amazon S3（及 S3 兼容存储）、Google Cloud Storage（GCS）和本地/共享文件系统（`local://` 或 `file://`）。详见[使用限制](#使用限制)和[外部存储服务的 URI 格式](/external-storage-uri.md)。 |
| 安装 `jq`（可选） | 如需在命令行中格式化或过滤 `br repo snapshot get` 输出的 JSON 数据，建议提前安装 `jq`。 |

## 使用方法

本节以 Amazon S3 为例，介绍 repo 布局的完整操作流程。

> **注意：**
>
> - 以下示例使用 Access Key 和 Secret Key 访问 Amazon S3。如果使用 IAM Role 授权，请设置 `--send-credentials-to-tikv=false`。
> - 如果使用其他存储后端或认证方式，请参考[备份存储](/br/backup-and-restore-storages.md)调整存储 URI 与认证参数。

### 创建快照备份

执行 `br backup full` 并指定 `--storage-layout=repo`，即可在目标 repo 中创建一份快照备份。首次写入该路径时，BR 会自动初始化 repo 元数据（`_meta/repo.json`）和保护文件（`backup.lock`）。

```shell
tiup br backup full \
    --pd "${PD_IP}:2379" \
    --storage-layout=repo \
    --storage "s3://backup-101/repo?access-key=${ACCESS_KEY}&secret-access-key=${SECRET_ACCESS_KEY}"
```

备份完成后，输出摘要中会包含本次备份的 `backup-id` 和 `BackupTS`：

```text
Full Backup <----------------------------------------------------------> 100.00%
Checksum <-------------------------------------------------------------> 100.00%
[2026/12/09 17:33:12.547 +08:00] [INFO] [collector.go:77] ["Full Backup success summary"] [total-ranges=22] [ranges-succeed=22] [ranges-failed=0] [backup-checksum=20.049699ms] [backup-total-ranges=149] [backup-total-regions=149] [write-CF-files=21] [default-CF-files=1] [total-take=3.581038196s] [BackupTS=471022643179683847] [total-kv=1515] [total-kv-size=479.9kB] [average-speed=134kB/s] [backup-id=471022643179683846] [backup-data-size(after-compressed)=119.6kB] [Size=119587]
```

创建新的快照备份时，可以复用同一个 `--storage` 路径。BR 通过 PD [TSO](/tso.md) 为每份新备份分配唯一的 `backup-id`，即使多份备份使用相同的 `--backupts`。续传未完成的备份时，BR 沿用原 `backup-id`。

除全量备份外，库级备份（`br backup db`）和表级备份（`br backup table`）同样支持 `--storage-layout=repo`。

### 列出 repo 中的快照备份

执行 `br repo snapshot list` 查看 repo 中的所有快照备份及其状态：

```shell
tiup br repo snapshot list \
    --storage "s3://backup-101/repo?access-key=${ACCESS_KEY}&secret-access-key=${SECRET_ACCESS_KEY}"
```

命令输出示例：

```text
Listing snapshot backups...  :: DONE
BACKUP ID           BACKUP TIME (EST.)             STATUS
471022643179683846  2026-12-09 17:33:08.985 +0800  DONE
471022655605571588  2026-12-09 17:33:56.386 +0800  DONE
471022714928496643  2026-12-09 17:37:42.685 +0800  PENDING
```

输出字段说明如下：

- `BACKUP ID`：备份的唯一标识符，可用于恢复、查看元数据或删除备份。
- `BACKUP TIME (EST.)`：根据 `backup-id` 对应 TSO 换算的本地物理时间。
- `STATUS`：备份的当前生命周期状态，具体含义见下表。

| 状态 | 说明 | 后续建议操作 |
| :-- | :-- | :-- |
| `DONE` | 备份已完成且最终 `backupmeta` 已持久化。 | 可用于恢复或作为 PITR 全量基线。 |
| `PENDING` | BR 已记录备份任务，但尚未写入最终 `backupmeta`。任务可能仍在运行，也可能已中断。 | 对于已中断且保留了可用断点的任务，可以使用相同配置重试。确认任务已停止且无需续传后，可以使用 `br repo snapshot delete` 清理。 |
| `PARTIAL_REMOVED` | 上一次删除该备份的过程中发生中断，仍有部分元数据或数据文件残留。 | 再次执行 `br repo snapshot delete` 完成彻底清理。 |

### 查看备份元数据

执行 `br repo snapshot get` 可查看 repo 中指定已完成备份的元数据。通过 `--view` 参数可以选择三种视图：`basic`（默认）、`tables` 和 `files`。

- **查看摘要信息（`--view basic`）**

    省略 `--view` 或指定 `--view basic` 时，命令输出单条 JSON 对象，包含集群 ID、集群版本、BR 版本、快照时间戳范围和备份大小等基本信息：

    ```shell
    tiup br repo snapshot get \
        --storage "s3://backup-101/repo?access-key=${ACCESS_KEY}&secret-access-key=${SECRET_ACCESS_KEY}" \
        --backup-id 471022643179683846 | jq .
    ```

    输出示例：

    ```json
    {
      "cluster-id": 7717234378784252394,
      "cluster-version": "9.0.0-beta.2",
      "br-version": "BR\nRelease Version: v9.0.0-beta.2.pre-2818-g4e240b70eb\n...",
      "version": 1,
      "start-version": 0,
      "end-version": 471022643179683847,
      "is-raw-kv": false,
      "is-txn-kv": false,
      "api-version": 0,
      "new-collations-enabled": "True",
      "backup-size": 471675,
      "mode": 0
    }
    ```

- **查看已备份的库表列表（`--view tables`）**

    指定 `--view tables` 时，命令以 NDJSON（每行一个 JSON 对象）格式流式输出每个已备份表的信息（包含 `db-name`、`table-name`、`kv-count`、`kv-size` 和 `tiflash-replica`）。配合 `jq` 可快速列出所有库表名：

    ```shell
    tiup br repo snapshot get \
        --storage "s3://backup-101/repo?access-key=${ACCESS_KEY}&secret-access-key=${SECRET_ACCESS_KEY}" \
        --backup-id 471022643179683846 \
        --view tables | jq '"\(."db-name").\(."table-name")"'
    ```

    输出示例（全量备份结果中会包含 `__TiDB_BR_Temporary_mysql.*` 等系统表）：

    ```text
    "__TiDB_BR_Temporary_mysql.advisory_locks"
    "repo_demo.orders"
    "repo_demo.users"
    ```

- **查看已备份的 SST 文件列表（`--view files`）**

    指定 `--view files` 时，命令以 NDJSON 格式流式输出 `backupmeta` 中记录的 SST 文件信息，每行对应一个文件。输出字段包括文件的相对路径、键范围、列族、大小和 SHA-256 校验值。

    ```shell
    tiup br repo snapshot get \
        --storage "s3://backup-101/repo?access-key=${ACCESS_KEY}&secret-access-key=${SECRET_ACCESS_KEY}" \
        --backup-id 471022643179683846 \
        --view files | head -n 1 | jq .
    ```

    输出示例：

    ```json
    {
      "name": "_data/snapshot/5/068968992FE40006/5/22_10_9f6b09ce..._write.sst",
      "start-key": "7480000000000000045f69800000000000000100",
      "end-key": "7480000000000000045f698000000000000001fb",
      "cf": "write",
      "size": 1813,
      "total-kvs": 1,
      "total-bytes": 47,
      "sha256": "18472ce90981b1f8256adf5c473f099496f093417dfc9363fa8f076a90aeaf5e"
    }
    ```

### 恢复快照备份

从 repo 恢复快照备份时，需要同时指定 `--storage-layout=repo` 和目标备份的 `--backup-id`。

- **全量恢复**

    ```shell
    tiup br restore full \
        --pd "${PD_IP}:2379" \
        --storage-layout=repo \
        --backup-id 471022643179683846 \
        --storage "s3://backup-101/repo?access-key=${ACCESS_KEY}&secret-access-key=${SECRET_ACCESS_KEY}"
    ```

- **单库或单表恢复**

    `br restore db` 和 `br restore table` 同样支持 `--storage-layout=repo` 与 `--backup-id`。例如仅恢复 `repo_demo` 数据库：

    ```shell
    tiup br restore db \
        --pd "${PD_IP}:2379" \
        --db "repo_demo" \
        --storage-layout=repo \
        --backup-id 471022655605571588 \
        --storage "s3://backup-101/repo?access-key=${ACCESS_KEY}&secret-access-key=${SECRET_ACCESS_KEY}"
    ```

如果恢复任务中途需要中止并清理注册信息，可使用 `br abort restore full|db|table|point` 并传入相同的 `--storage-layout=repo` 和 `--backup-id`。

### 结合日志备份进行 PITR 恢复

如果集群同时开启了日志备份，你可以将 repo 中的某份已完成全量快照作为按时间点恢复（Point-in-time Recovery，PITR）的全量基线。执行 `br restore point` 时，将 `--full-backup-storage` 指向 repo 根目录，同时指定 `--storage-layout=repo` 和对应的 `--backup-id`，并将 `--storage` 指向日志备份路径：

```shell
tiup br restore point \
    --pd "${PD_IP}:2379" \
    --full-backup-storage "s3://backup-101/repo?access-key=${ACCESS_KEY}&secret-access-key=${SECRET_ACCESS_KEY}" \
    --storage-layout=repo \
    --backup-id 471022676498186243 \
    --storage "s3://backup-101/logbackup?access-key=${ACCESS_KEY}&secret-access-key=${SECRET_ACCESS_KEY}" \
    --restored-ts "2026-12-09 17:35:32+0800"
```

关于日志备份启动、状态查看与 PITR 的完整流程，详见 [TiDB 日志备份与 PITR 使用指南](/br/br-pitr-guide.md)。

### 断点备份与续传

repo 布局默认启用[断点备份](/br/br-checkpoint-backup.md)（`--use-checkpoint=true`），断点数据保存在对应备份的元数据目录（`_meta/snapshot/<backup-id-hex>/checkpoints/backup/`）下，并通过 `_meta/pending/<config-hash>/` 索引未完成任务。

当一次 repo 备份因网络故障或手动中断（例如按 `Ctrl+C`）未能完成时，该备份在 `br repo snapshot list` 中会显示为 `PENDING`。再次使用相同配置执行备份命令时，BR 会根据运行环境与参数决定处理方式：

- **交互式终端（默认确认）**：BR 检测到唯一匹配的未完成备份后，会打印该备份的详细信息并询问是否续传：

    ```text
    Found an unfinished repo snapshot backup that matches this backup command.
         backup-id: 471022714928496643
       backup-time: 2026-12-09 17:37:42.685 +0800
       config-hash: EF73DDD95B52128BD71AF8636E85590D06C9B945DC235C409A5B3048834D6ACA
      metadata-uri: s3://backup-101/repo/_meta/snapshot/068968A9E4740003
    pending-marker: _meta/pending/EF73DDD95B52128BD71AF8636E85590D06C9B945DC235C409A5B3048834D6ACA/068968A9E4740003.json
    Choosing yes resumes from its checkpoint. Choosing no aborts this backup command and leaves the unfinished backup unchanged.
    Resume this backup? (Y/n)
    ```

    输入 `y`（或直接按回车）将复用原 `backup-id` 和原快照时间点继续备份，完成后状态变为 `DONE`；输入 `n` 将中止本次命令且保留该未完成备份不变。

- **非交互式环境或跳过确认（`-y` / `--yes`）**：在无交互终端（如自动化脚本或 Kubernetes 控制器）中运行，或显式传入 `--yes`（简写 `-y`）时，BR 会跳过交互提示，自动续传唯一匹配的未完成备份。
- **跳过断点并发起全新备份（`--use-checkpoint=false`）**：如果不希望续传，而是想分配新的 `backup-id` 立即开始一次全新的备份，请传入 `--use-checkpoint=false`。原未完成备份会保留在 repo 中，后续可通过 `br repo snapshot delete` 清理。

> **注意：**
>
> - 发起新的备份任务后，此前未完成备份对应的 GC safepoint 保护可能会被移除，导致原未完成备份很快因集群数据被 GC 而无法继续续传。
> - 如果同一备份配置下存在多个未完成备份（例如手动干预或部分清理导致），启用 `--use-checkpoint=true` 时 BR 会报错并拒绝自动续传以避免歧义。此时请先使用 `br repo snapshot delete` 删除多余的 `PENDING` 备份，或传入 `--use-checkpoint=false` 发起新备份。
> - 如果上一次备份进程异常终止导致 `checkpoint.lock` 尚未过期，续传时会提示锁剩余过期时间及锁文件路径，可等待锁过期或在确认无其他 BR 进程运行后手动删除该锁文件再重试。

### 删除快照备份

执行 `br repo snapshot delete` 并指定 `--backup-id`，可从 repo 中永久删除指定的已完成备份（`DONE`）、未完成备份（`PENDING`）或上次删除中断的残留备份（`PARTIAL_REMOVED`）：

```shell
tiup br repo snapshot delete \
    --storage "s3://backup-101/repo?access-key=${ACCESS_KEY}&secret-access-key=${SECRET_ACCESS_KEY}" \
    --backup-id 471022707391856644
```

在交互式终端中，BR 会先展示待删除备份的摘要信息并要求确认：

```text
About to delete snapshot backup 471022707391856644 (2026-12-09 17:37:13.935 +0800).
This permanently removes snapshot metadata, data files, and pending markers for this backup.
backup-size: 53653 (53.65kB)
Continue? (y/N) y
deleted snapshot 471022707391856644: metadata=3 data=2 pending=0
```

在非交互式环境中，BR 会直接删除备份，无需传入 `--yes`。如果你希望在交互式终端中跳过确认提示，可以显式传入 `-y` 或 `--yes`。

```shell
tiup br repo snapshot delete \
    --storage "s3://backup-101/repo?access-key=${ACCESS_KEY}&secret-access-key=${SECRET_ACCESS_KEY}" \
    --backup-id 471022714928496643 \
    --yes
```

> **警告：**
>
> `br repo snapshot delete` 会永久删除该备份的元数据文件、所有 store 下的 SST 数据文件以及对应的待处理标记，操作不可撤销。删除前请确认目标 `backup-id` 不再被后续恢复或 PITR 依赖。

即使某个备份的 `backupmeta` 元数据文件已经丢失，`br repo snapshot delete` 仍会按 `_data/snapshot/<store-id>/<backup-id-hex>/` 前缀扫描并清理对应的数据文件。

## 参数说明

下表汇总了与 repo 布局相关的核心命令行参数：

| 参数 | 适用命令 | 默认值 | 是否必填 | 说明 |
| :-- | :-- | :-- | :-- | :-- |
| `--storage-layout` | `backup full/db/table`、`restore full/db/table/point`、`abort restore full/db/table/point`、`operator checksum-as` | `legacy` | 否 | 指定快照备份存储布局，可选值为 `legacy` 或 `repo`。使用 repo 布局时必须设为 `repo`。 |
| `--backup-id` | `restore full/db/table/point`、`abort restore full/db/table/point`、`operator checksum-as`、`repo snapshot get/delete` | 无 | 使用 repo 读取或管理时必填 | 指定 repo 中目标快照备份的十进制 `backup-id`。在恢复和校验命令中，仅当 `--storage-layout=repo` 时允许且必须指定。 |
| `-y`、`--yes` | `backup full/db/table`、`repo snapshot delete` | `false` | 否 | 在 repo 备份中跳过断点续传的交互确认直接续传；在 `repo snapshot delete` 中跳过删除确认直接执行删除。 |
| `--use-checkpoint` | `backup full/db/table` | `true` | 否 | 控制 repo 备份遇到匹配未完成任务时的行为：`true` 表示从断点续传，`false` 表示分配新的 `backup-id` 发起全新备份（且本次新备份不生成断点）。 |
| `--view` | `repo snapshot get` | `basic` | 否 | 指定输出的元数据视图类型，可选值为 `basic`、`tables` 或 `files`。 |

## 使用限制

使用 repo 布局时需注意以下限制：

- **存储后端限制**：repo 快照的备份、恢复和删除依赖外部存储的 WalkDir `StartAfter` 能力。当前仅支持 `s3://`（Amazon S3 及 S3 兼容存储，包括 MinIO、阿里云 OSS、火山引擎 TOS）、`gcs://`（Google Cloud Storage）和 `local://`（`file://`，需所有 TiKV 节点与 BR 共享挂载）。暂不支持金山云 KS3、Azure Blob Storage、HDFS 和 `noop://`。
- **备份类型限制**：`--storage-layout=repo` 仅支持逻辑快照备份（`backup full`、`backup db`、`backup table`）及其恢复与 PITR 场景；不支持 RawKV 备份（`backup raw`）、TxnKV 备份（`backup txn`），且日志备份（`br log start`）的日志存储目录仍需独立规划。
- **禁止与传统布局混用路径**：不要向 repo 根目录发起传统布局（`--storage-layout=legacy` 或省略该参数）的快照备份，也不要将已存放传统备份文件的目录直接作为 repo 根目录使用。
- **不提供跨备份去重或合并**：同一 repo 中的不同快照备份各自独立存储完整的 SST 数据，不会跨备份复用或去重数据块。
- **加密备份的管理参数**：如果 repo 中的快照备份启用了客户端加密（`--crypter.method`、`--crypter.key` 或 `--crypter.key-file`），执行 `br repo snapshot get` 或带交互预览的 `br repo snapshot delete` 时，需同时传入相同的加密参数以解密 `backupmeta`。

## 兼容信息

- **TiKV 与 PD 兼容性**：repo 布局通过 BR 按 store 重写每个备份请求的存储前缀实现数据分片，不要求 TiKV 额外适配新的路径协议；备份 ID 依赖 PD TSO 分配。
- **BR 版本兼容性**：`--storage-layout` 默认值保持为 `legacy`，现有备份与恢复脚本无需修改即可继续使用。对于已创建的 repo，请统一使用支持 repo 布局的 BR 版本执行备份、恢复、校验和管理操作，避免使用旧版 BR 写入或操作 repo 路径。
- **其他 BR 特性兼容性**：repo 布局兼容 `--use-backupmeta-v2`、外部统计信息备份、断点备份以及 `br operator checksum-as --storage-layout=repo --backup-id "${BACKUP_ID}"` 校验命令。

## 探索更多

- [TiDB 快照备份与恢复使用指南](/br/br-snapshot-guide.md)
- [TiDB 日志备份与 PITR 使用指南](/br/br-pitr-guide.md)
- [断点备份](/br/br-checkpoint-backup.md)
- [备份存储](/br/backup-and-restore-storages.md)
