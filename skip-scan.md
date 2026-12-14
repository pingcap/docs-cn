---
title: Skip Scan
summary: 介绍 Skip Scan 的原理、适用条件，以及如何开启和验证该优化。
---

# Skip Scan

Skip Scan 是 TiDB 针对有序扫描的一项优化。对于符合条件的 `GROUP BY` 或简单的 `SELECT DISTINCT` 查询，TiKV 可以**按索引键的最左前缀跳过组内不需要读取的键**。分组前缀的不同值较少、每组包含较多行时，这项优化可以减少读取的数据量。

## 名词解释

- **索引键的最左前缀**由索引定义中从最左侧开始的若干连续列组成。例如，在索引 `(g, n)` 中，`(g)` 和 `(g, n)` 都是最左前缀。
- **覆盖索引**包含查询所需的全部数据，TiDB 可以直接从索引读取数据，无需回表。
- **流式聚合**（`StreamAgg`）利用输入数据的顺序完成聚合。使用 Skip Scan 时，扫描算子可以给 `StreamAgg` 提供分组所需的数据。有关该算子的执行计划，参见 [Stream Aggregation](/explain-aggregation.md#stream-aggregation)。

## Skip Scan 的原理

同一个最左前缀的键在索引中相邻。对于只需要分组键，或只需要按索引顺序确定每组最值的查询，扫描算子取得当前分组所需的数据后，可以定位到下一个分组前缀。当同一分组的数据分布在多个 Region 时，TiDB 会合并各 Region 返回的结果。

### 示例

假设表 `t_skip_scan` 上有索引 `idx_gn(g, n)`，并且示例中的 `n` 都是非 NULL 值。执行 `SELECT g, MIN(n) FROM t_skip_scan GROUP BY g` 时，索引按 `g` 分组，同一个 `g` 下的键按 `n` 排序。

普通索引扫描依次读取扫描范围内的每个键，再按 `g` 聚合。左侧按索引顺序列出键，`...` 表示图中省略、实际仍会逐个读取的组内键。

```text
Index entries (g, n)         Full index scan for MIN(n)

+-----+-----+                Start
|  g  |  n  |                |
+-----+-----+                v
|  0  |   0 | <------------- o  Read #1   (0, 0)
|  0  |   3 | <------------- o  Read #2   (0, 3)
|  0  | ... |                |  Read #3 through #39
|  0  | 117 | <------------- o  Read #40  (0, 117)
+-----+-----+                v
|  1  |   1 | <------------- o  Read #41  (1, 1)
|  1  |   4 | <------------- o  Read #42  (1, 4)
|  1  | ... |                |  Read #43 through #79
|  1  | 118 | <------------- o  Read #80  (1, 118)
+-----+-----+                v
|  2  |   2 | <------------- o  Read #81  (2, 2)
|  2  |   5 | <------------- o  Read #82  (2, 5)
|  2  | ... |                |  Read #83 through #119
|  2  | 119 | <------------- o  Read #120 (2, 119)
+-----+-----+                v
                             End
```

Skip Scan 读取当前分组的第一个键，取得该组的最小 `n`，然后跳到下一组。右侧的左箭头指向被读取的键，向下的箭头标出扫描游标在各组之间的跳转。

```text
Index entries (g, n)         Skip Scan for MIN(n)

+-----+-----+                Start
|  g  |  n  |                |
+-----+-----+                v
|  0  |   0 | <------------- o  Read #1 (0, 0)
|  0  |   3 |                |
|  0  | ... |                |  Skip remaining keys with g = 0
|  0  | 117 |                |
+-----+-----+                v
|  1  |   1 | <------------- o  Read #2 (1, 1)
|  1  |   4 |                |
|  1  | ... |                |  Skip remaining keys with g = 1
|  1  | 118 |                |
+-----+-----+                v
|  2  |   2 | <------------- o  Read #3 (2, 2)
|  2  |   5 |                |
|  2  | ... |                |  Skip remaining keys with g = 2
|  2  | 119 |                |
+-----+-----+                v
                             End
```

对同一列求 `MAX(n)` 时，TiDB 可以采用反向扫描。

## 使用 Skip Scan

### 第 1 步 准备表和统计信息

在 `test` 数据库创建示例表，插入 120 行数据并收集统计信息。示例有 3 个不同的 `g` 值，每组 40 行。

{{< copyable "sql" >}}

```sql
USE test;
CREATE TABLE t_skip_scan (g INT, n INT, KEY idx_gn(g, n));

INSERT INTO t_skip_scan
WITH RECURSIVE seq(n) AS (
    SELECT 0
    UNION ALL
    SELECT n + 1 FROM seq WHERE n < 119
)
SELECT n % 3, n FROM seq;

ANALYZE TABLE t_skip_scan;
```

### 第 2 步 开启 Skip Scan

如果当前会话尚未启用 `ONLY_FULL_GROUP_BY`，以下语句会添加该模式并保留已启用的其他 SQL 模式。然后**将 `tidb_opt_enable_skip_scan` 设置为 `ON`**。`SHOW SESSION VARIABLES` 返回的值为 `ON` 时，优化器会为符合条件的查询考虑 Skip Scan。 [系统变量](/system-variables.md#tidb_opt_enable_skip_scan)

{{< copyable "sql" >}}

```sql
SET SESSION sql_mode = IF(
    FIND_IN_SET('ONLY_FULL_GROUP_BY', @@SESSION.sql_mode) = 0,
    CONCAT_WS(',', NULLIF(@@SESSION.sql_mode, ''), 'ONLY_FULL_GROUP_BY'),
    @@SESSION.sql_mode
);
SET SESSION tidb_opt_enable_skip_scan = ON;
SHOW SESSION VARIABLES LIKE 'tidb_opt_enable_skip_scan';
```

### 第 3 步 查看执行计划并执行查询

用 `EXPLAIN` 查看计划。示例使用 `SKIP_SCAN(s, idx_gn)` 指定表别名和索引，以便复现该扫描路径。 [Optimizer Hints](/optimizer-hints.md#skip_scant1_name-idx_name)

{{< copyable "sql" >}}

```sql
EXPLAIN FORMAT = 'brief'
SELECT /*+ SKIP_SCAN(s, idx_gn) */ g, MIN(n)
FROM t_skip_scan AS s
GROUP BY g;
```

```sql
+-----------------------+---------+-----------+-----------------------------+---------------------------------------------------------------------------------------------------------------------+
| id                    | estRows | task      | access object               | operator info                                                                                                       |
+-----------------------+---------+-----------+-----------------------------+---------------------------------------------------------------------------------------------------------------------+
| Projection            | 3.00    | root      |                             | test.t_skip_scan.g, Column#5                                                                                        |
| └─StreamAgg           | 3.00    | root      |                             | group by:test.t_skip_scan.g, funcs:min(Column#10)->Column#5, funcs:firstrow(test.t_skip_scan.g)->test.t_skip_scan.g |
|   └─IndexReader       | 3.00    | root      |                             | index:StreamAgg                                                                                                     |
|     └─StreamAgg       | 3.00    | cop[tikv] |                             | group by:test.t_skip_scan.g, funcs:min(test.t_skip_scan.n)->Column#10                                               |
|       └─IndexFullScan | 3.00    | cop[tikv] | table:s, index:idx_gn(g, n) | keep order:true, skip scan:true, prefix column count:1                                                              |
+-----------------------+---------+-----------+-----------------------------+---------------------------------------------------------------------------------------------------------------------+
```

`IndexFullScan` 的 `operator info` 中显示 **`skip scan:true`**，表示该算子使用了 Skip Scan。`prefix column count:1` 表示用一列（`g`）作为分组前缀。对于按聚簇主键扫描的计划，在 `TableFullScan` 的 `operator info` 中查看同样的标记。TiKV 上的 `StreamAgg` 负责部分聚合，TiDB 上的 `StreamAgg` 合并各 Region 的结果。 [聚合查询的执行计划](/explain-aggregation.md#skip-scan)

执行以下语句可以查看各组的最小值。

{{< copyable "sql" >}}

```sql
SELECT /*+ SKIP_SCAN(s, idx_gn) */ g, MIN(n) AS min_n
FROM t_skip_scan AS s
GROUP BY g
ORDER BY g;
```

```sql
+------+-------+
| g    | min_n |
+------+-------+
|    0 |     0 |
|    1 |     1 |
|    2 |     2 |
+------+-------+
```

### 第 4 步 对比扫描行数

用 `SET_VAR` 仅对当前语句关闭 Skip Scan，再比较同一查询的扫描算子。

{{< copyable "sql" >}}

```sql
EXPLAIN FORMAT = 'brief'
SELECT /*+ SET_VAR(tidb_opt_enable_skip_scan=OFF) SKIP_SCAN(s, idx_gn) */ g, MIN(n)
FROM t_skip_scan AS s
GROUP BY g;
```

| 当前语句的变量值 | `IndexFullScan` 的 `estRows` | `IndexFullScan` 的 `operator info` |
| --- | ---: | --- |
| `OFF` | 120.00 | `keep order:true` |
| `ON` | 3.00 | `keep order:true, skip scan:true, prefix column count:1` |

`estRows` 表示优化器估计的算子输出行数。要衡量实际性能，在目标集群上分别使用 `EXPLAIN ANALYZE` 执行这两条查询，比较扫描算子的实际输出行数（`actRows`）和查询耗时。 [EXPLAIN ANALYZE](/sql-statements/sql-statement-explain-analyze.md)

### 最佳实践

- 优先在分组前缀取值少、每组有大量记录的查询中评估 Skip Scan。分组前缀的不同值越接近总行数，可跳过的键就越少。
- 为常用查询设计覆盖索引，将分组列放在索引最左侧。对非分组列求最值时，将目标列紧接在分组前缀后。
- 数据分布发生较大变化后，更新统计信息，并用 `EXPLAIN` 核对新的执行计划。 [常规统计信息](/statistics.md)

## 配置 Skip Scan

### 系统变量

`tidb_opt_enable_skip_scan` 默认为 `OFF`。使用 `SET SESSION` 修改当前会话的值，使用 `SET GLOBAL` 设置新会话的初始值，或用 `SET_VAR(tidb_opt_enable_skip_scan=ON)` 仅为当前语句开启 Skip Scan。当生效值为 `ON` 时，优化器根据执行代价选择扫描方式。 [系统变量](/system-variables.md#tidb_opt_enable_skip_scan)

### Optimizer Hints

| Hint | 作用 |
| --- | --- |
| `SKIP_SCAN(t, idx)` | 优先在表 `t` 的索引 `idx` 上采用符合条件的 Skip Scan 路径。聚簇主键使用索引名 `PRIMARY`。 |
| `NO_SKIP_SCAN()` | 对整条语句禁用 Skip Scan，包括子查询。 |
| `NO_SKIP_SCAN(t)` | 对指定表禁用 Skip Scan。 |
| `NO_SKIP_SCAN(t, idx1, idx2)` | 只对指定表中列出的索引禁用 Skip Scan。 |

`SKIP_SCAN` 仅在当前语句的变量生效值为 `ON` 时生效。同时使用 `SKIP_SCAN` 和无参数的 `NO_SKIP_SCAN()` 时，以 `NO_SKIP_SCAN()` 为准。带参数的 `NO_SKIP_SCAN` 和 `SKIP_SCAN` 在同一查询块内发生冲突时，TiDB 会发出警告并忽略该查询块中的这两类 Hint。如果 Hint 产生警告，可以在执行 `EXPLAIN` 后用 `SHOW WARNINGS` 查看原因。 [Optimizer Hints](/optimizer-hints.md#skip_scant1_name-idx_name)

## 限制

- Skip Scan 适用于无访问条件和过滤条件的有序 TiKV 全扫描。扫描需要通过覆盖查询的本地 B-tree 二级索引或聚簇主键完成，索引必须使用完整的列值。例如，带有 `WHERE n > 0` 过滤条件的查询不满足当前的扫描条件。
- 分组列必须直接引用非虚拟列，并匹配键最左侧的连续完整列。例如，索引 `(g, n)` 可以为 `GROUP BY g` 或仅对 `g` 去重的 `SELECT DISTINCT g` 提供分组前缀。
- 对非分组列求最值时，`MIN()` 或 `MAX()` 的参数必须是紧跟在分组前缀后的同一列，且该列在同一查询中只使用一种最值函数。该列的数据类型不能是 `ENUM`、`SET` 或 `TIMESTAMP`。
- `COUNT()`、`SUM()` 等需要逐行计算的聚合无法使用这项优化。聚合函数内部带 `DISTINCT` 或 `ORDER BY` 的形式也无法使用 Skip Scan。
- 优化器需要可用的分组列统计信息，并要求启用 `ONLY_FULL_GROUP_BY` SQL 模式。
