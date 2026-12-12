---
title: ADD INDEX
summary: TiDB 数据库中 ADD INDEX 的使用概况。
aliases: ['/docs-cn/dev/sql-statements/sql-statement-add-index/','/docs-cn/dev/reference/sql/statements/add-index/']
---

# ADD INDEX

`ALTER TABLE.. ADD INDEX` 语句用于在已有表中添加一个索引。在 TiDB 中，`ADD INDEX` 为在线操作，不会阻塞表中的数据读写。

> **Tip:**
>
> 你可以使用 [TiDB 分布式执行框架](/tidb-distributed-execution-framework.md)加速该语句的执行。

> **警告：**
>
> - 在升级 TiDB 集群的过程中，**请勿执行** DDL 语句，否则可能会出现行为未定义的问题。
> - 集群中有 DDL 语句正在被执行时（通常为 `ADD INDEX` 和列类型变更等耗时较久的 DDL 语句），**请勿进行**升级操作。在升级前，建议使用 [`ADMIN SHOW DDL`](/sql-statements/sql-statement-admin-show-ddl.md) 命令查看集群中是否有正在进行的 DDL Job。如需升级，请等待 DDL 执行完成或使用 [`ADMIN CANCEL DDL`](/sql-statements/sql-statement-admin-cancel-ddl.md) 命令取消该 DDL Job 后再进行升级。
> 
> 从 TiDB v7.1 版本升级至更高的版本时，可以不遵循以上限制，建议参考[平滑升级 TiDB 的限制](/smooth-upgrade-tidb.md#使用限制)。

## 语法图

```ebnf+diagram
AlterTableStmt
         ::= 'ALTER' 'IGNORE'? 'TABLE' TableName AddIndexSpec ( ',' AddIndexSpec )*

AddIndexSpec
         ::= 'ADD' ( ( 'PRIMARY' 'KEY' | ( 'KEY' | 'INDEX' ) 'IF NOT EXISTS'? | 'UNIQUE' ( 'KEY' | 'INDEX' )? ) ( ( Identifier? 'USING' | Identifier 'TYPE' ) IndexType )? | 'FULLTEXT' ( 'KEY' | 'INDEX' )? IndexName ) '(' IndexPartSpecification ( ',' IndexPartSpecification )* ')' IndexOption*

IndexPartSpecification
         ::= ( ColumnName ( '(' LengthNum ')' )? | '(' Expression ')' ) ( 'ASC' | 'DESC' )

IndexOption
         ::= 'KEY_BLOCK_SIZE' '='? LengthNum
           | 'USING' IndexType
           | 'WITH' 'PARSER' Identifier
           | 'COMMENT' stringLit
           | 'VISIBLE'
           | 'INVISIBLE'
           | 'GLOBAL'
           | 'LOCAL'
           | 'PRE_SPLIT_REGIONS' '='? ( 'AUTO' | Int64Num | '(' SplitOption ')' )
           | 'WHERE' Expression

SplitOption
         ::= 'BETWEEN' RowValue 'AND' RowValue 'REGIONS' Int64Num
           | 'BY' RowValue ( ',' RowValue )*

RowValue
         ::= '(' ValuesOpt ')'

IndexType
         ::= 'BTREE'
           | 'HASH'
           | 'RTREE'
```

## 示例

{{< copyable "sql" >}}

```sql
CREATE TABLE t1 (id INT NOT NULL PRIMARY KEY AUTO_INCREMENT, c1 INT NOT NULL);
```

```
Query OK, 0 rows affected (0.11 sec)
```

{{< copyable "sql" >}}

```sql
INSERT INTO t1 (c1) VALUES (1),(2),(3),(4),(5);
```

```
Query OK, 5 rows affected (0.03 sec)
Records: 5  Duplicates: 0  Warnings: 0
```

{{< copyable "sql" >}}

```sql
EXPLAIN SELECT * FROM t1 WHERE c1 = 3;
```

```
+-------------------------+----------+-----------+---------------+--------------------------------+
| id                      | estRows  | task      | access object | operator info                  |
+-------------------------+----------+-----------+---------------+--------------------------------+
| TableReader_7           | 10.00    | root      |               | data:Selection_6               |
| └─Selection_6           | 10.00    | cop[tikv] |               | eq(test.t1.c1, 3)              |
|   └─TableFullScan_5     | 10000.00 | cop[tikv] | table:t1      | keep order:false, stats:pseudo |
+-------------------------+----------+-----------+---------------+--------------------------------+
3 rows in set (0.00 sec)
```

{{< copyable "sql" >}}

```sql
ALTER TABLE t1 ADD INDEX (c1);
```

```
Query OK, 0 rows affected (0.30 sec)
```

{{< copyable "sql" >}}

```sql
EXPLAIN SELECT * FROM t1 WHERE c1 = 3;
```

```
+------------------------+---------+-----------+------------------------+---------------------------------------------+
| id                     | estRows | task      | access object          | operator info                               |
+------------------------+---------+-----------+------------------------+---------------------------------------------+
| IndexReader_6          | 0.01    | root      |                        | index:IndexRangeScan_5                      |
| └─IndexRangeScan_5     | 0.01    | cop[tikv] | table:t1, index:c1(c1) | range:[3,3], keep order:false, stats:pseudo |
+------------------------+---------+-----------+------------------------+---------------------------------------------+
2 rows in set (0.00 sec)
```

## Region 预切分

Region 预切分会在索引回填开始前，将索引键范围切分为多个 Region。此功能有助于在向大表添加索引时，将索引写入分散到多个 Region，并减少写入热点，尤其是在索引创建期间存在并发 DML 写入时。

Region 预切分是可选的。它不能保证写入分布均衡或索引创建更快，并且切分和 scatter Region 会带来额外开销。TiDB 预切分哪些 Region 取决于索引回填模式：

- 当 [`tidb_ddl_enable_fast_reorg`](/system-variables.md#tidb_ddl_enable_fast_reorg-从-v630-版本开始引入) 为 `ON` 时，TiDB 使用 `ingest` 或 `txn-merge` 回填模式。这些模式会在索引创建期间使用临时索引记录并发 DML 变更，然后将这些变更合并到普通索引中。在这些模式下，TiDB 会预切分临时索引的 Region。它不会额外预切分用于根据现有表数据构建索引的普通索引 Region。
- 当 `tidb_ddl_enable_fast_reorg` 为 `OFF` 时，TiDB 使用 `txn` 回填模式。在该模式下，TiDB 会预切分用于根据现有表数据构建索引的普通索引 Region。

在 `ingest` 和 `txn-merge` 模式下，预切分临时索引 Region 有助于分散并发 DML 写入，并在将临时索引数据合并到普通索引时减少热点。如果在索引创建期间没有发生并发 DML 写入，则预切分这些 Region 预计不会提升索引回填性能。

你可以自行指定切分参数，也可以让 TiDB 根据列统计信息自动推导切分边界。

#### 要求与限制

如果满足以下任一条件，TiDB 会跳过某个索引的自动预切分：

- 该表是分区表，或者该索引是部分索引。
- 索引首列是带有索引前缀的字符串列，例如 `INDEX idx (a(10))`。
- 根据统计信息，该表少于 1,000,000 行，或者其[统计信息健康度分数](/statistics.md#health-state-of-tables)不可用或低于 80。你可以使用 [`SHOW STATS_HEALTHY`](/sql-statements/sql-statement-show-stats-healthy.md) 检查健康度分数。
- 索引首列没有可用的 [Version 2 statistics](/statistics.md#versions-of-statistics)。缺失、伪造或过时的统计信息无法提供可靠的切分边界。在添加索引前，请确保统计信息收集包含首列。如果 `ANALYZE TABLE` 复用了持久化的列选择，或者仅收集谓词列，则可能会省略该列。如有需要，请使用 `ANALYZE TABLE t ALL COLUMNS` 为所有列收集统计信息。当 [`tidb_persist_analyze_options`](/system-variables.md#tidb_persist_analyze_options-从-v540-版本开始引入) 为 `ON` 时，这还会为后续分析持久化 `ALL COLUMNS`。
- 首列的数据分布无法提供可用的切分边界。

自动预切分仅使用组合索引的首列。它不会使用后续列进一步切分具有相同首列值的行。列式索引、向量索引和全文索引不在此选项的作用范围内。`AUTO` 不能用作 `CREATE TABLE` 的表选项。

#### 切分行为

TiDB 会将首列统计信息中的空值计数、Top-N 值计数和直方图存储桶计数组合成有序分布。它会按固定的 2% 累积间隔选择切分边界，因此每个索引最多生成 49 个基于分布推导出的边界。重复值最多只会贡献一个边界，因此实际数量可能更少。这并不保证 Region 数量固定。

每个指定了 `AUTO` 的索引都会分别进行切分和 scatter，即使多个索引共享相同的首列也是如此。在快速重组下，垃圾回收移除临时索引数据后，空 Region 可能会一直保留到 PD 的 [`split-merge-interval`](/pd-configuration-file.md#split-merge-interval) 到期为止（默认一小时）。实际是否合并还取决于 PD 的常规 Region 合并条件。

默认情况下，一个 DDL 作业中的所有 `AUTO` 索引共享 330 秒的时间预算：即 DDL worker 内部会话中 [`tidb_wait_split_region_timeout`](/system-variables.md#tidb_wait_split_region_timeout) 的值（默认 300 秒），再加上固定 30 秒的统计信息加载时间。修改提交 `ADD INDEX` 或 `CREATE INDEX` 的会话中的该变量，不会影响此预算。统计信息加载、Region 切分和 scatter 都会消耗这份共享预算，并且该预算会在处理第一个索引之前开始计时。同一作业中自定义预切分所花费的时间也会消耗这份预算。

如果自动预切分失败或统计信息不符合条件，它不会影响索引创建。如果 TiDB 无法加载或解码完整的首列分布，它会跳过预切分，而不是使用部分统计信息。如果规划、Region 切分或 scatter 失败或超时，TiDB 会记录错误日志并继续创建索引。DDL 暂停和取消请求仍然生效。

要检查结果，请查看 DDL owner 所在 TiDB server 的日志，搜索 `skip auto presplit index region`、`auto presplit index region failed, continue add-index` 或 `split table index region finished`。这些日志条目包含表名和索引名，并根据结果包含跳过原因、错误信息或切分与 scatter 计数。这些决策和结果不会通过 `SHOW WARNINGS` 或 [`ADMIN SHOW DDL JOBS`](/sql-statements/sql-statement-admin-show-ddl.md) 报告。

## 部分索引 <span class="version-mark">从 v8.5.7 和 v9.0.0 开始引入</span>

部分索引是基于表中部分行构建的索引。在添加部分索引时，你可以使用条件表达式（称为谓词）来定义这些行的子集。该索引仅包含满足谓词条件的行对应的索引条目。

### 自定义 Region 预切分

<span class="version-mark">TiDB Cloud Premium 从 CLOUD.202510.1 版本起支持，TiDB Cloud Essential 从 CLOUD.202603.1 版本起支持</span>

使用 `ALTER TABLE ... ADD INDEX` 或 `CREATE INDEX` 添加索引时，你可以在索引回填开始前使用 `PRE_SPLIT_REGIONS` 选项指定切分参数。该选项支持以下形式，且等号（`=`）可选：

- `PRE_SPLIT_REGIONS [=] N`：通过计算均匀间隔的切分点，将索引键范围切分为 `N` 个 Region。`N` 指定 Region 的数量。
- `PRE_SPLIT_REGIONS [=] (BETWEEN (lower_value) AND (upper_value) REGIONS N)`：通过在索引下界值和上界值之间计算均匀间隔的切分点，将指定的索引键范围切分为 `N` 个 Region。
- `PRE_SPLIT_REGIONS [=] (BY (value_list) [, (value_list)] ...)`：使用指定的索引值作为切分边界。

例如，以下语句会为现有表 `t` 添加 `idx_a`，并将 `0` 到 `1000000` 之间的索引范围预切分为 4 个 Region：

```sql
ALTER TABLE t ADD INDEX idx_a (a)
    PRE_SPLIT_REGIONS = (BETWEEN (0) AND (1000000) REGIONS 4);
```

对于自定义预切分，TiDB 根据指定的 Region 数量、范围或边界值计算切分点，而不是根据列统计信息计算。有关按范围或特定值切分索引 Region 的更多信息，请参见 [Split Index Region](/sql-statements/sql-statement-split-region.md#split-index-region)。索引级别的 `PRE_SPLIT_REGIONS` 选项不同于 [`CREATE TABLE` 中表级别的 `PRE_SPLIT_REGIONS` 选项](/sql-statements/sql-statement-split-region.md#pre_split_regions)，后者会将表 Region 预切分为 `2^N` 个 Region。

### 适用场景

在以下场景中，使用部分索引有助于提升查询性能或降低索引维护开销：

- **选择性过滤**：当你经常基于特定条件查询一小部分行时，可以使用部分索引。对于满足部分索引谓词的查询，TiDB 可以使用部分索引来避免扫描无关的行，并减少索引占用的存储空间。
- **条件唯一性**：当你只需要对满足特定条件的行强制执行唯一性约束时，可以使用唯一部分索引，避免对整张表应用唯一性约束。
- **减少 DML 开销**：当许多 `INSERT`、`UPDATE` 或 `DELETE` 操作会影响不需要被索引的行时，可以使用部分索引。与维护完整索引相比，维护部分索引可以减少索引维护开销。

### 自动 Region 预切分

<span class="version-mark">TiDB Self-Managed 和 TiDB Cloud Dedicated 从 v8.5.9 和 v9.0.0 版本起支持，TiDB Cloud Essential 和 Premium 从 CLOUD.202609.1 版本起支持</span>

使用 `ALTER TABLE ... ADD INDEX`、`ALTER TABLE ... ADD PRIMARY KEY` 或 [`CREATE INDEX`](/sql-statements/sql-statement-create-index.md) 添加索引时，你可以指定 `PRE_SPLIT_REGIONS [=] AUTO` 选项，让 TiDB 根据现有列统计信息推导 Region 切分边界。等号（`=`）可选。

### 添加部分索引

你可以通过在索引定义中添加 `WHERE` 子句来添加部分索引。例如：

```sql
CREATE TABLE t1 (c1 INT, c2 INT, c3 TEXT);
ALTER TABLE t1 ADD INDEX idx1 (c1) WHERE c2 > 10;
```

你也可以添加唯一部分索引：

```sql
ALTER TABLE t1 ADD UNIQUE INDEX idx2 (c1, c2) WHERE c3 = 'abc';
```

### 前提条件

由于自动预切分依赖现有列统计信息来推导切分边界，因此在使用 `PRE_SPLIT_REGIONS AUTO` 之前，请确保表满足以下要求：

- 该表不是分区表，并且根据统计信息至少有 1,000,000 行。
- 该表的统计信息健康度分数至少为 80。你可以使用 [`SHOW STATS_HEALTHY`](/sql-statements/sql-statement-show-stats-healthy.md) 检查该分数。
- 索引的首列具有可用的 [Version 2 statistics](/statistics.md#versions-of-statistics)。

如果索引首列没有可用的统计信息，请在添加索引前使用带有 `ALL COLUMNS` 的 [`ANALYZE TABLE`](/sql-statements/sql-statement-analyze-table.md)。有关列选择和持久化影响的更多信息，请参见[要求与限制](#requirements-and-limitations)。

### 使用示例

以下示例演示如何有效地使用部分索引。

创建包含用户数据的表：

```sql
CREATE TABLE users (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100),
    status VARCHAR(20),
    created_at DATETIME,
    score INT
);
```

为常见查询模式添加部分索引：

```sql
ALTER TABLE users ADD INDEX idx_active_users (name) WHERE status = 'active';
ALTER TABLE users ADD INDEX idx_high_score_users (created_at) WHERE score > 1000;
ALTER TABLE users ADD INDEX idx_pending_status (status) WHERE status = 'pending';
```

然后以下查询可以使用部分索引：

```sql
mysql> EXPLAIN SELECT * FROM users WHERE status = 'active' AND name = 'John';
+-------------------------------+---------+-----------+-------------------------------------------+-------------------------------------------------------+
| id                            | estRows | task      | access object                             | operator info                                         |
+-------------------------------+---------+-----------+-------------------------------------------+-------------------------------------------------------+
| IndexLookUp_9                 | 1.00    | root      |                                           |                                                       |
| ├─IndexRangeScan_6(Build)     | 10.00   | cop[tikv] | table:users, index:idx_active_users(name) | range:["John","John"], keep order:false, stats:pseudo |
| └─Selection_8(Probe)          | 1.00    | cop[tikv] |                                           | eq(test.users.status, "active")                       |
|   └─TableRowIDScan_7          | 10.00   | cop[tikv] | table:users                               | keep order:false, stats:pseudo                        |
+-------------------------------+---------+-----------+-------------------------------------------+-------------------------------------------------------+
4 rows in set (0.00 sec)

mysql> EXPLAIN SELECT * FROM users WHERE status = 'active' ORDER BY name;
+-------------------------------+----------+-----------+-------------------------------------------+---------------------------------+
| id                            | estRows  | task      | access object                             | operator info                   |
+-------------------------------+----------+-----------+-------------------------------------------+---------------------------------+
| IndexLookUp_18                | 10.00    | root      |                                           |                                 |
| ├─IndexFullScan_15(Build)     | 10000.00 | cop[tikv] | table:users, index:idx_active_users(name) | keep order:true, stats:pseudo   |
| └─Selection_17(Probe)         | 10.00    | cop[tikv] |                                           | eq(test.users.status, "active") |
|   └─TableRowIDScan_16         | 10000.00 | cop[tikv] | table:users                               | keep order:false, stats:pseudo  |
+-------------------------------+----------+-----------+-------------------------------------------+---------------------------------+
4 rows in set (0.00 sec)

mysql> EXPLAIN SELECT * FROM users WHERE score > 10000 ORDER BY created_at;
+-------------------------------+----------+-----------+-----------------------------------------------------+--------------------------------+
| id                            | estRows  | task      | access object                                       | operator info                  |
+-------------------------------+----------+-----------+-----------------------------------------------------+--------------------------------+
| IndexLookUp_18                | 3333.33  | root      |                                                     |                                |
| ├─IndexFullScan_15(Build)     | 10000.00 | cop[tikv] | table:users, index:idx_high_score_users(created_at) | keep order:true, stats:pseudo  |
| └─Selection_17(Probe)         | 3333.33  | cop[tikv] |                                                     | gt(test.users.score, 10000)     |
|   └─TableRowIDScan_16         | 10000.00 | cop[tikv] | table:users                                         | keep order:false, stats:pseudo |
+-------------------------------+----------+-----------+-----------------------------------------------------+--------------------------------+
4 rows in set (0.00 sec)

mysql> EXPLAIN SELECT * FROM users WHERE status = 'pending';
+-------------------------------+---------+-----------+-----------------------------------------------+-------------------------------------------------------------+
| id                            | estRows | task      | access object                                 | operator info                                               |
+-------------------------------+---------+-----------+-----------------------------------------------+-------------------------------------------------------------+
| IndexLookUp_7                 | 10.00   | root      |                                               |                                                             |
| ├─IndexRangeScan_5(Build)     | 10.00   | cop[tikv] | table:users, index:idx_pending_status(status) | range:["pending","pending"], keep order:false, stats:pseudo |
| └─TableRowIDScan_6(Probe)     | 10.00   | cop[tikv] | table:users                                   | keep order:false, stats:pseudo                              |
+-------------------------------+---------+-----------+-----------------------------------------------+-------------------------------------------------------------+
3 rows in set (0.00 sec)
```

如果查询谓词不满足部分索引定义的条件，即使使用 hint，TiDB 也不会选择该部分索引。例如，以下语句无法使用部分索引 `idx_high_score_users`，因为查询谓词 `score > 100` 不满足部分索引定义 `score > 1000`：

```sql
mysql> EXPLAIN SELECT * FROM users USE INDEX(idx_high_score_users) WHERE score > 100 ORDER BY created_at;
+---------------------------+----------+-----------+---------------+--------------------------------+
| id                        | estRows  | task      | access object | operator info                  |
+---------------------------+----------+-----------+---------------+--------------------------------+
| Sort_5                    | 3333.33  | root      |               | test.users.created_at          |
| └─TableReader_10          | 3333.33  | root      |               | data:Selection_9               |
|   └─Selection_9           | 3333.33  | cop[tikv] |               | gt(test.users.score, 100)      |
|     └─TableFullScan_8     | 10000.00 | cop[tikv] | table:users   | keep order:false, stats:pseudo |
+---------------------------+----------+-----------+---------------+--------------------------------+
```

### 使用示例

要基于现有列统计信息，自动预切分表 `t` 上索引 `idx_a` 的 Region，请执行以下语句：

```sql
-- Check the statistics health score.
SHOW STATS_HEALTHY WHERE Table_name = 't';

-- Run ANALYZE TABLE only if the existing statistics do not meet the requirements.
ANALYZE TABLE t ALL COLUMNS;

-- Add the index with automatic Region pre-splitting.
ALTER TABLE t ADD INDEX idx_a (a) PRE_SPLIT_REGIONS AUTO;
```

`AUTO` 仅对指定它的索引操作生效。例如，在以下语句中，只有 `idx_a` 启用了自动预切分：

```sql
ALTER TABLE t
    ADD INDEX idx_a (a) PRE_SPLIT_REGIONS AUTO,
    ADD INDEX idx_b (b);
```

对于未指定 `PRE_SPLIT_REGIONS AUTO` 的索引，不会执行自动预切分。若要改用自定义切分参数，请指定[自定义 Region 预切分](#custom-region-pre-splitting)中描述的任一形式。如果同一个索引同时指定了自定义选项和 `AUTO`，则无论顺序如何，自定义选项都会优先。

### 限制

- 部分索引的 `WHERE` 子句支持基本比较运算符（`=`、`!=`、`<`、`<=`、`>`、`>=`）、`IS NULL`、`IS NOT NULL` 和包含常量值的 `IN` 谓词。
- 谓词中的列和常量值必须具有相同的数据类型。
- 谓词只能引用同一表中的列。
- 不能在表达式索引上创建部分索引。

## MySQL 兼容性

* 为了兼容 MySQL，TiDB 在语法上支持 `HASH`、`BTREE` 和 `RTREE` 等索引类型，但会忽略它们。
* 不支持 `SPATIAL` 索引。
* TiDB 支持解析 `FULLTEXT` 语法，但不支持使用 `FULLTEXT` 索引。
* 不支持降序索引（类似于 MySQL 5.7）。
* 无法向表中添加 `CLUSTERED` 类型的 `PRIMARY KEY`。要了解关于 `CLUSTERED` 主键的详细信息，请参考[聚簇索引](/clustered-indexes.md)。
* TiDB 对[分区表](/partitioned-table.md)进行了扩展。你可以指定 `GLOBAL` 索引选项将 `PRIMARY KEY` 或 `UNIQUE INDEX` 设置为[全局索引](/global-indexes.md)。该扩展与 MySQL 不兼容。
* 索引级别的 `PRE_SPLIT_REGIONS` 选项（包括 `AUTO`）是 TiDB 的扩展，与 MySQL 不兼容。

## 另请参阅

* [索引的选择](/choose-index.md)
* [错误索引的解决方案](/wrong-index-solution.md)
* [CREATE INDEX](/sql-statements/sql-statement-create-index.md)
* [DROP INDEX](/sql-statements/sql-statement-drop-index.md)
* [RENAME INDEX](/sql-statements/sql-statement-rename-index.md)
* [ALTER INDEX](/sql-statements/sql-statement-alter-index.md)
* [ADD COLUMN](/sql-statements/sql-statement-add-column.md)
* [CREATE TABLE](/sql-statements/sql-statement-create-table.md)
* [EXPLAIN](/sql-statements/sql-statement-explain.md)
* [TiDB 分布式执行框架](/tidb-distributed-execution-framework.md)
