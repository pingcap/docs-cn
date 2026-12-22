---
title: 数据库级只读模式
summary: 了解如何将单个 TiDB 数据库设置为只读以用于迁移和校验，以及相关的写入限制和权限。
---

# 数据库级只读模式

从 v8.5.9 和 v9.0.0 开始，TiDB 支持数据库级只读模式。该模式会限制对单个数据库的写入，同时保留普通查询能力。你可以在迁移切换或校验时使用该功能，而其他数据库仍可保持可写。

使用 `CREATE DATABASE` 创建的数据库默认是可写的。该设置会在 TiDB 节点之间同步，并在重启后继续保留。若要进行集群范围的控制，请使用 [`tidb_super_read_only`](/system-variables.md#tidb_super_read_only-从-v531-版本开始引入) 或 [`tidb_restricted_read_only`](/system-variables.md#tidb_restricted_read_only-从-v520-版本开始引入)。

## 前提条件

- 在启用此功能或恢复只读数据库元信息之前，所有 TiDB 节点都必须支持此功能。
- 修改该设置需要数据库上的 `ALTER` 权限。
- 系统数据库（包括 `mysql`、`sys`、`INFORMATION_SCHEMA`、`PERFORMANCE_SCHEMA` 和 `METRICS_SCHEMA`）不能设置为只读。

## 设置并检查只读模式

创建一个数据库并启用只读模式：

```sql
CREATE DATABASE app;
CREATE TABLE app.orders (id INT PRIMARY KEY);
INSERT INTO app.orders VALUES (1);
ALTER DATABASE app READ ONLY = 1;
```

查询仍然可用：

```sql
SELECT * FROM app.orders;
```

如果没有绕过权限，写入会失败：

```sql
INSERT INTO app.orders VALUES (2);
```

```text
ERROR 3989 (HY000): Schema 'app' is in read only mode.
```

检查 [`INFORMATION_SCHEMA.SCHEMATA_EXTENSIONS`](/information-schema/information-schema-schemata-extensions.md)：

```sql
SELECT SCHEMA_NAME, OPTIONS
FROM INFORMATION_SCHEMA.SCHEMATA_EXTENSIONS
WHERE SCHEMA_NAME = 'app';
```

对于只读数据库，`OPTIONS` 为 `READ ONLY=1`；对于可写数据库，`OPTIONS` 为空。对于只读数据库，[`SHOW CREATE DATABASE app`](/sql-statements/sql-statement-show-create-database.md) 也会显示 `/* READ ONLY = 1 */`。

如需恢复写访问：

```sql
ALTER DATABASE app READ ONLY = 0;
```

`READ ONLY = DEFAULT` 也会恢复写访问。完整语法请参阅 [`ALTER DATABASE`](/sql-statements/sql-statement-alter-database.md)。

## 事务行为

启用只读模式时，TiDB 会等待现有事务完成，这些事务包括已经访问过该数据库中表的事务，也包括其他节点上的读事务。只读设置传播完成后，除非用户被显式授予了 `RESTRICTED_REPLICA_WRITER_ADMIN`（直接授予或通过当前激活的角色授予），否则 TiDB 会拒绝新事务中的写入。该限制在切换完成后仍然有效。在 TiDB 等待期间，现有事务仍然可以对它们在切换前已访问过的表执行普通写入。在将切换视为完成之前，请等待 `ALTER DATABASE ... READ ONLY = 1` 执行完成。

如果现有事务阻止该语句完成，请等待这些事务结束，或使用 [`ADMIN CANCEL DDL JOBS`](/sql-statements/sql-statement-admin-cancel-ddl.md) 取消该 DDL。如果 `ALTER DATABASE ... READ ONLY = 1` 语句失败或被取消，TiDB 会回滚只读设置。关闭只读模式时，TiDB 无需等待现有事务完成。

如果某个事务在状态变更前已启动，但在状态变更后才首次访问该数据库，则可能会因错误 `8028` 而失败。请重试该事务。

## SQL 行为和权限

如果没有绕过权限，则会应用以下限制：

| 操作 | 行为 |
| --- | --- |
| 普通 `SELECT`、`SHOW` 和 `USE` | 允许。 |
| `INSERT`、`REPLACE`、`UPDATE`、`DELETE`、`LOAD DATA` 和 `IMPORT INTO` | 如果写入目标是只读数据库，则会被拒绝。 |
| 修改只读数据库或其对象（包括表、视图、索引和序列）的 DDL | 会被拒绝，但修改数据库的 `READ ONLY` 设置或压缩 TiFlash 副本除外。 |
| 索引维护 | 对只读数据库中的索引执行 `ADMIN RECOVER INDEX` 和 `ADMIN CLEANUP INDEX` 会被拒绝。 |
| 加锁读 | 如果实际加锁目标位于只读数据库中，则会被拒绝。 |
| `NEXTVAL` 和 `SETVAL` | 对只读数据库中的序列会被拒绝。 |
| 临时表 | 创建和写入都会受到限制，包括对现有本地临时表的写入。 |
| TTL 删除 | 无法删除只读数据库中的行。 |

跨数据库检查会覆盖写入目标、外键级联以及表移动涉及的两个数据库。允许从只读数据库读取，同时向可写数据库写入。

如果将 [`RESTRICTED_REPLICA_WRITER_ADMIN`](/privilege-management.md#dynamic-privileges) 显式授予某个用户或当前激活的角色，则可以绕过只读限制。但仍然需要对应操作本身所需的权限。仅有 `SUPER` 并不足够。预处理执行时会重新检查当前的绕过权限和角色。

## 兼容性和限制

- `READ ONLY` 受 `ALTER DATABASE` 支持，但不受 `CREATE DATABASE` 支持。需要将其与字符集、排序规则或放置策略选项分开指定。
- 与 MySQL 8.0 相比，TiDB 还会限制本地临时表，并且可能在 `PREPARE` 期间拒绝写语句。对受限写入执行 `EXPLAIN` 也可能返回错误 `3989`。
- 集群范围的只读限制仍然适用。将某个数据库设置为可写并不会覆盖这些限制。
- `IMPORT INTO` 会在语句进入时检查只读模式。已经开始的物理导入在数据库变为只读后仍可继续。在依赖数据保持不变之前，请先完成或取消此类导入。
- 启用已废弃的批量 DML 功能时（`tidb_enable_batch_dml = ON` 且 `tidb_dml_batch_size > 0`），显式事务之外的批量 DML 语句可能会在数据库变为只读之前提交部分批次，然后在后续批次失败。这适用于启用 `tidb_batch_insert = ON` 的 `INSERT` 和启用 `tidb_batch_delete = ON` 的 `DELETE`。之前已提交的批次不会回滚。在启用只读模式之前，请先让该语句执行完成；重试失败语句之前，请先检查是否已有变更被提交。

### 工具兼容性

| 工具 | 行为 |
| --- | --- |
| TiDB Lightning | 如果你使用 `local` backend 向现有表导入数据，即使数据库为只读，TiDB Lightning 仍可直接写入 TiKV。在依赖数据库保持不变之前，你必须先完成或取消这些物理导入。对于逻辑导入，TiDB 会强制执行 SQL 写入限制。 |
| BR 和 SQL `BACKUP` / `RESTORE` | 如果你需要在向现有数据库恢复期间及恢复后阻止普通写入，则必须先启用只读模式，并在开始恢复前等待 `ALTER DATABASE ... READ ONLY = 1` 执行完成。BR 和 SQL `RESTORE` 仍然可以向该只读数据库恢复表和序列。在快照恢复期间，新创建的数据库会继承备份中的只读设置，而现有数据库会保留其当前设置。PITR 也会保留现有目标数据库的当前设置，这可能与所选时间点的源设置不同。如果目标数据库是可写的，则用户可能会在只读保护生效前向已恢复的表写入。恢复后，你应检查 `INFORMATION_SCHEMA.SCHEMATA_EXTENSIONS`。 |
| Dumpling | 你可以使用 Dumpling 导出只读数据库。如果你回放导出的 `CREATE DATABASE` 语句，其中的 `/* READ ONLY = 1 */` 注释不会启用只读模式。如有需要，你必须单独启用只读模式。 |
| TiCDC | TiCDC 不会将数据库只读 DDL 复制到 MySQL 下游数据库。如有需要，你需要单独管理下游的只读设置。 |
| DM | 如果 DM 因无法解析上游 `ALTER DATABASE ... READ ONLY` 语句而暂停，你可以跳过该语句以恢复复制。如果下游数据库是只读的，除非 DM 的复制用户具有只读绕过权限，否则 TiDB 会拒绝来自 DM 的写入。 |

## 另请参阅

- [`ALTER DATABASE`](/sql-statements/sql-statement-alter-database.md)
- [`SCHEMATA_EXTENSIONS`](/information-schema/information-schema-schemata-extensions.md)
- [权限管理](/privilege-management.md)