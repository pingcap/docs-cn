---
title: INSERT
summary: TiDB 数据库中 INSERT 的使用概况。
aliases: ['/docs-cn/dev/sql-statements/sql-statement-insert/','/docs-cn/dev/reference/sql/statements/insert/']
---

# INSERT

使用 `INSERT` 语句在表中插入新行。

## 语法图

```ebnf+diagram
InsertIntoStmt ::=
    'INSERT' TableOptimizerHints PriorityOpt IgnoreOptional IntoOpt TableName PartitionNameListOpt InsertValues OnDuplicateKeyUpdate

TableOptimizerHints ::=
    hintComment?

PriorityOpt ::=
    ( 'LOW_PRIORITY' | 'HIGH_PRIORITY' | 'DELAYED' )?

IgnoreOptional ::=
    'IGNORE'?

IntoOpt  ::= 'INTO'?

TableName ::=
    Identifier ( '.' Identifier )?

PartitionNameListOpt ::=
    ( 'PARTITION' '(' Identifier ( ',' Identifier )* ')' )?

InsertValues ::=
    '(' ( ColumnNameListOpt ')' ( ValueSym ValuesList | SelectStmt | '(' SelectStmt ')' | UnionStmt ) | SelectStmt ')' )
|   ValueSym ValuesList
|   SelectStmt
|   UnionStmt
|   'SET' ColumnSetValue? ( ',' ColumnSetValue )*

OnDuplicateKeyUpdate ::=
    ( 'ON' 'DUPLICATE' 'KEY' 'UPDATE' AssignmentList )?
```

> **注意：**
>
> TiDB 从 v6.6.0 版本开始支持[使用资源管控 (Resource Control) 实现资源组限制和流控](/tidb-resource-control-ru-groups.md)功能。该功能可以将不同优先级的语句放在不同的资源组中执行，并为这些资源组分配不同的配额和优先级，可以达到更好的资源管控效果。在开启资源管控功能后，语句的调度主要受资源组的控制，`PriorityOpt` 将不再生效。建议在支持资源管控的版本优先使用资源管控功能。

## 示例

{{< copyable "sql" >}}

```sql
CREATE TABLE t1 (a INT);
```

```
Query OK, 0 rows affected (0.11 sec)
```

{{< copyable "sql" >}}

```sql
CREATE TABLE t2 LIKE t1;
```

```
Query OK, 0 rows affected (0.11 sec)
```

{{< copyable "sql" >}}

```sql
INSERT INTO t1 VALUES (1);
```

```
Query OK, 1 row affected (0.02 sec)
```

{{< copyable "sql" >}}

```sql
INSERT INTO t1 (a) VALUES (1);
```

```
Query OK, 1 row affected (0.01 sec)
```

{{< copyable "sql" >}}

```sql
INSERT INTO t2 SELECT * FROM t1;
```

```
Query OK, 2 rows affected (0.01 sec)
Records: 2  Duplicates: 0  Warnings: 0
```

{{< copyable "sql" >}}

```sql
SELECT * FROM t1;
```

```
+------+
| a    |
+------+
|    1 |
|    1 |
+------+
2 rows in set (0.00 sec)
```

{{< copyable "sql" >}}

```sql
SELECT * FROM t2;
```

```
+------+
| a    |
+------+
|    1 |
|    1 |
+------+
2 rows in set (0.00 sec)
```

{{< copyable "sql" >}}

```sql
INSERT INTO t2 VALUES (2),(3),(4);
```

```
Query OK, 3 rows affected (0.02 sec)
Records: 3  Duplicates: 0  Warnings: 0
```

{{< copyable "sql" >}}

```sql
SELECT * FROM t2;
```

```
+------+
| a    |
+------+
|    1 |
|    1 |
|    2 |
|    3 |
|    4 |
+------+
5 rows in set (0.00 sec)
```

## 复用重复的子表达式

如果 `ON DUPLICATE KEY UPDATE` 子句中的多个列使用相同的复杂条件来判断是否更新，可以开启系统变量 [`tidb_enable_on_duplicate_expression_reuse`](/system-variables.md#tidb_enable_on_duplicate_expression_reuse)，减少生成执行计划的开销。该优化默认关闭。

例如，以下语句使用 `SET_VAR` Hint 仅对当前 `INSERT` 语句开启该优化。发生主键冲突时，只有传入的版本号大于或等于现有版本号且记录未锁定，才更新价格、库存和版本号。TiDB 在生成执行计划时可以复用三个 `IF()` 中相同的判断条件。

{{< copyable "sql" >}}

```sql
CREATE TABLE products (
    id INT PRIMARY KEY,
    ver INT NOT NULL,
    locked INT NOT NULL,
    price DECIMAL(10, 2),
    stock INT
);

INSERT INTO products VALUES (1, 2, 0, 10.00, 50);

INSERT /*+ SET_VAR(tidb_enable_on_duplicate_expression_reuse=ON) */
INTO products VALUES (1, 3, 0, 12.00, 40)
ON DUPLICATE KEY UPDATE
    price = IF(VALUES(ver) >= ver AND locked = 0, VALUES(price), price),
    stock = IF(VALUES(ver) >= ver AND locked = 0, VALUES(stock), stock),
    ver = IF(VALUES(ver) >= ver AND locked = 0, VALUES(ver), ver);
```

## MySQL 兼容性

`INSERT` 语句与 MySQL 完全兼容。如发现任何兼容性差异，请尝试 [TiDB 支持资源](/support.md)。

## 另请参阅

* [DELETE](/sql-statements/sql-statement-delete.md)
* [SELECT](/sql-statements/sql-statement-select.md)
* [UPDATE](/sql-statements/sql-statement-update.md)
* [REPLACE](/sql-statements/sql-statement-replace.md)
