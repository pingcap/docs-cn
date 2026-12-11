---
title: CREATE MATERIALIZED VIEW
summary: 了解如何使用 CREATE MATERIALIZED VIEW 在 TiDB 中定义物化视图。
---

# CREATE MATERIALIZED VIEW

`CREATE MATERIALIZED VIEW` 语句根据 `SELECT` 语句定义物化视图。你可以为物化视图指定表选项、刷新计划和属性。

## 语法图

```ebnf+diagram
CreateMaterializedViewStmt ::=
    'CREATE' 'MATERIALIZED' 'VIEW' IfNotExists MViewName '(' ColumnList ')' MViewTableOptionListOpt MViewRefreshClauseOpt MViewAttributesOpt 'AS' CreateViewSelectOpt

IfNotExists ::=
    ( 'IF' 'NOT' 'EXISTS' )?

MViewName ::= TableName

MViewTableOptionListOpt ::=
    MViewTableOptionList?

MViewTableOptionList ::=
    MViewTableOption+

MViewTableOption ::=
    'COMMENT' EqOpt stringLit
|   'SHARD_ROW_ID_BITS' EqOpt LengthNum
|   'PRE_SPLIT_REGIONS' EqOpt LengthNum

MViewRefreshClauseOpt ::=
    MViewRefreshClause?

MViewRefreshClause ::=
    'REFRESH' 'FAST' MViewStartWithOrNextOpt

MViewStartWithOrNextOpt ::=
    MViewStartWithOrNext?

MViewStartWithOrNext ::=
    'START' 'WITH' Expression 'NEXT' Expression
|   'NEXT' Expression

MViewAttributesOpt ::=
    ( 'ATTRIBUTES' EqOpt stringLit )?
```

`START WITH` 和 `NEXT` 表达式必须返回 `DATETIME` 或 `TIMESTAMP` 值。

> **重要：**
>
> TiDB 在 UTC 时区下计算 `START WITH` 和 `NEXT` 表达式，并在计算调度时间时将其返回值解释为 UTC 时间，不受当前会话 `time_zone` 设置的影响。

`CREATE MATERIALIZED VIEW` 中的各子句必须按以下顺序排列：

1. 物化视图名称和列列表。
2. 表选项（如有）。
3. `REFRESH` 子句（如有）。
4. `ATTRIBUTES` 子句（如有）。
5. `AS` 子句和 `SELECT` 语句。

### IF NOT EXISTS

将 `IF NOT EXISTS` 放在物化视图名称之前。如果已存在同名对象，TiDB 会跳过创建并返回 `Note 1050`，可通过 `SHOW WARNINGS` 查看。现有对象的定义、数据和维护设置保持不变，TiDB 不会重新构建或刷新该对象。不使用 `IF NOT EXISTS` 时，重复创建会返回错误 1050。

## 索引限制

TiDB 会自动在物化视图的分组列上创建索引，以支持刷新操作。你不能删除或重命名该索引，也不能将其设置为不可见。此限制同样适用于主键索引。

你可以为物化视图添加非唯一索引，并重命名、删除或修改这些用户创建索引的可见性。

## 示例

通过查询创建物化视图：

```sql
CREATE MATERIALIZED VIEW mv (a) AS SELECT 1;
```

仅在名称尚未被使用时创建物化视图。在本例中，`t` 上已存在包含列 `a` 的物化视图日志：

```sql
CREATE MATERIALIZED VIEW IF NOT EXISTS mv (a, cnt)
    AS SELECT a, COUNT(*) FROM t GROUP BY a;
SHOW WARNINGS;
```

如果 `mv` 已存在，`SHOW WARNINGS` 会显示代码为 `1050` 的提示。

创建物化视图，并指定表选项、刷新计划和属性：

```sql
CREATE MATERIALIZED VIEW mv (a)
    COMMENT = 'example'
    SHARD_ROW_ID_BITS = 2
    PRE_SPLIT_REGIONS = 3
    REFRESH FAST NEXT DATE_ADD(NOW(), INTERVAL 1 HOUR)
    ATTRIBUTES = 'example'
    AS SELECT 1;
```

## 另请参阅

- [物化视图](/materialized-views.md)
- [`ALTER MATERIALIZED VIEW`](/sql-statements/sql-statement-alter-materialized-view.md)
- [`DROP MATERIALIZED VIEW`](/sql-statements/sql-statement-drop-materialized-view.md)
