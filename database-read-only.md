---
title: 数据库级只读模式
summary: 了解如何在迁移或校验时将单个 TiDB 数据库设为只读，以及只读模式下的写入限制和权限要求。
---

# 数据库级只读模式

从 v8.5.9 和 v9.0.0 开始，TiDB 支持数据库级只读模式。在迁移切换或数据校验时，你可以将单个数据库设为只读，限制对该数据库的写入。用户仍可在该数据库中执行普通查询，其他数据库也可以保持可写状态。

使用 `CREATE DATABASE` 创建的数据库默认可写。只读设置会同步到所有 TiDB 节点，节点重启后该设置仍然有效。如需限制整个集群的写入，请使用 [`tidb_super_read_only`](/system-variables.md#tidb_super_read_only-从-v531-版本开始引入) 或 [`tidb_restricted_read_only`](/system-variables.md#tidb_restricted_read_only-从-v520-版本开始引入)。

## 前提条件

- 在启用数据库级只读模式或恢复只读数据库的元信息前，所有 TiDB 节点都必须支持此功能。
- 要修改只读设置，你需要对目标数据库拥有 `ALTER` 权限。
- 系统数据库（包括 `mysql`、`sys`、`INFORMATION_SCHEMA`、`PERFORMANCE_SCHEMA` 和 `METRICS_SCHEMA`）不能设置为只读。

## 设置并检查只读模式

创建一个数据库并启用只读模式：

```sql
CREATE DATABASE app;
CREATE TABLE app.orders (id INT PRIMARY KEY);
INSERT INTO app.orders VALUES (1);
ALTER DATABASE app READ ONLY = 1;
```

启用只读模式后，你仍可查询表中的数据：

```sql
SELECT * FROM app.orders;
```

如果你没有绕过只读限制的权限，以下写入操作会失败：

```sql
INSERT INTO app.orders VALUES (2);
```

```text
ERROR 3989 (HY000): Schema 'app' is in read only mode.
```

你可以查询 [`INFORMATION_SCHEMA.SCHEMATA_EXTENSIONS`](/information-schema/information-schema-schemata-extensions.md) 来检查数据库是否为只读：

```sql
SELECT SCHEMA_NAME, OPTIONS
FROM INFORMATION_SCHEMA.SCHEMATA_EXTENSIONS
WHERE SCHEMA_NAME = 'app';
```

如果数据库为只读，`OPTIONS` 列的值为 `READ ONLY=1`，[`SHOW CREATE DATABASE app`](/sql-statements/sql-statement-show-create-database.md) 的输出中也会包含 `/* READ ONLY = 1 */`。如果数据库可写，`OPTIONS` 列的值为空字符串。

要将数据库恢复为可写状态，请执行以下语句：

```sql
ALTER DATABASE app READ ONLY = 0;
```

你也可以使用 `READ ONLY = DEFAULT` 关闭只读模式。完整语法请参阅 [`ALTER DATABASE`](/sql-statements/sql-statement-alter-database.md)。

## 事务行为

启用只读模式时，TiDB 会等待已访问过该数据库中表的现有事务结束，包括其他节点上的读事务。只读设置同步后，TiDB 会拒绝新事务对该数据库的写入请求，除非发起写入的用户或其当前激活的角色被显式授予 `RESTRICTED_REPLICA_WRITER_ADMIN` 权限。此限制在切换完成后仍然有效。在 TiDB 等待现有事务结束期间，这些事务仍可能对切换前已访问过的表执行普通写入操作。只有 `ALTER DATABASE ... READ ONLY = 1` 执行成功，才表示切换完成。

如果该语句因等待现有事务结束而无法完成，请等待这些事务结束，或使用 [`ADMIN CANCEL DDL JOBS`](/sql-statements/sql-statement-admin-cancel-ddl.md) 取消该 DDL 任务。如果 `ALTER DATABASE ... READ ONLY = 1` 语句失败或被取消，TiDB 会回滚只读设置。关闭只读模式时，TiDB 无需等待现有事务完成。

如果事务在只读设置变更前就已开始，但在变更后才首次访问该数据库，该事务可能会失败并返回错误 `8028`。此时，请重试该事务。

## SQL 行为和权限

如果你没有绕过只读限制的权限，TiDB 会对只读数据库中的操作施加以下限制：

| 操作 | 行为 |
| --- | --- |
| 普通 `SELECT`、`SHOW` 和 `USE` | 允许。 |
| `INSERT`、`REPLACE`、`UPDATE`、`DELETE`、`LOAD DATA` 和 `IMPORT INTO` | 如果目标数据库为只读，TiDB 会拒绝写入。 |
| 修改只读数据库或其对象（包括表、视图、索引和序列）的 DDL | TiDB 会拒绝此类 DDL，但以下两种操作除外：修改数据库的 `READ ONLY` 设置，以及使用 [`ALTER TABLE ... COMPACT`](/sql-statements/sql-statement-alter-table-compact.md) 对 TiFlash 副本进行数据整理。 |
| 索引维护 | 你不能对只读数据库中的索引执行 `ADMIN RECOVER INDEX` 或 `ADMIN CLEANUP INDEX`。 |
| 加锁读 | 如果实际需要加锁的对象位于只读数据库中，TiDB 会拒绝该操作。 |
| `NEXTVAL` 和 `SETVAL` | 你不能对只读数据库中的序列调用这两个函数。 |
| 临时表 | 创建和写入都会受到限制，包括对现有本地临时表的写入。 |
| TTL 删除 | 无法删除只读数据库中的行。 |

对于跨数据库操作，TiDB 会检查写入目标和外键级联操作。如果你将表从一个数据库移到另一个数据库，TiDB 会检查源数据库和目标数据库。你可以从只读数据库读取数据，同时向可写数据库写入数据。

要绕过只读限制，你或你当前激活的角色必须被显式授予 [`RESTRICTED_REPLICA_WRITER_ADMIN`](/privilege-management.md#动态权限) 权限。仅有 `SUPER` 权限无法绕过只读限制。你仍须具备执行相应操作所需的权限。执行预处理语句时，TiDB 会重新检查你当前的角色和绕过只读限制的权限。

## 兼容性和限制

- `ALTER DATABASE` 支持 `READ ONLY` 选项，`CREATE DATABASE` 不支持。请单独指定 `READ ONLY`，不要在同一条语句中指定字符集、排序规则或放置策略。
- 与 MySQL 8.0 相比，TiDB 还会限制本地临时表，并且可能在 `PREPARE` 期间拒绝写语句。对受限写入执行 `EXPLAIN` 也可能返回错误 `3989`。
- 即使你将某个数据库设为可写，集群级只读限制仍然生效。
- TiDB 在开始执行 `IMPORT INTO` 时检查目标数据库是否为只读。即使数据库随后切换到只读模式，已开始的物理导入仍可继续。如果你需要确保数据不再变化，请先等待这些导入任务完成或取消这些任务。
- 如果你启用了已废弃的批量 DML 功能（`tidb_enable_batch_dml = ON` 且 `tidb_dml_batch_size > 0`），在显式事务之外执行的批量 DML 语句可能在数据库切换到只读模式前提交部分批次，随后在执行某个批次时失败。这适用于设置了 `tidb_batch_insert = ON` 的 `INSERT` 和设置了 `tidb_batch_delete = ON` 的 `DELETE`。之前已提交的批次不会回滚。在启用只读模式之前，请等待批量 DML 语句执行完成；重试失败语句之前，请先检查是否已有变更被提交。

### 工具兼容性

| 工具 | 行为 |
| --- | --- |
| TiDB Lightning | 如果你使用 `local` 后端向现有表导入数据，即使数据库为只读，TiDB Lightning 仍可直接写入 TiKV。如果你需要确保数据不再变化，就必须先等待这些物理导入任务完成或取消这些任务。逻辑导入仍受 SQL 写入限制。 |
| BR 和 SQL `BACKUP` / `RESTORE` | 将数据恢复到现有数据库时，如果需要在恢复期间和恢复完成后阻止普通写入，你必须先启用只读模式，等 `ALTER DATABASE ... READ ONLY = 1` 执行成功后再开始恢复。BR 和 SQL `RESTORE` 仍可将表和序列恢复到该只读数据库。恢复快照时，新建的数据库会继承备份中的只读设置，已有的数据库则保留原有设置。将数据恢复到指定时间点 (PITR) 时，已有的目标数据库也会保留原有的只读设置，该设置可能与源数据库在指定时间点的只读设置不同。如果目标数据库可写，用户在只读设置生效前就能向已恢复的表写入数据。恢复完成后，请查询 `INFORMATION_SCHEMA.SCHEMATA_EXTENSIONS`，确认目标数据库的只读设置。 |
| Dumpling | 你可以使用 Dumpling 导出只读数据库。执行导出的 `CREATE DATABASE` 语句时，其中的 `/* READ ONLY = 1 */` 注释不会启用只读模式。如有需要，你必须单独启用只读模式。 |
| TiCDC | TiCDC 不会将更改数据库只读设置的 DDL 语句同步到下游 MySQL 数据库。如有需要，请单独管理下游数据库的只读设置。 |
| DM | 如果 DM 因无法解析上游 `ALTER DATABASE ... READ ONLY` 语句而暂停，你可以跳过该语句以恢复同步。如果下游数据库是只读的，除非 DM 的同步用户有权绕过只读限制，否则 TiDB 会拒绝来自 DM 的写入。 |

## 另请参阅

- [`ALTER DATABASE`](/sql-statements/sql-statement-alter-database.md)
- [`SCHEMATA_EXTENSIONS`](/information-schema/information-schema-schemata-extensions.md)
- [权限管理](/privilege-management.md)
