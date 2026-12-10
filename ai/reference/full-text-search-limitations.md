---
title: 全文搜索限制
summary: 了解 TiDB 中全文搜索的限制，包括索引定义、过滤条件下推、查询行为、DML、DDL 和可观测性。
---

# 全文搜索限制

本文档介绍 TiDB 中全文搜索的已知限制。

> **Note:**
>
> 当前，全文搜索处于公测阶段，并且**仅在 {{{ .starter }}} 上可用**。

## 索引限制 {#index-limitations}

- 在一个全文索引定义中，语法糖模式 `(col) WITH PARSER parser_name` 与列属性模式 `col WITH (...)` 互斥。在同一个索引定义中混用这两种模式会返回错误。
- 对于单个列，同一类型的 parser 只能出现一次。你不能在一个列上定义多个同类型但参数不同的 parser。
- 语法糖模式不支持过滤列。要定义过滤列，请使用列属性模式。
- 当一个列声明了多个 parser 属性时，查询会使用 `WITH PARSER` 指定的 parser；如果没有该子句，则使用索引定义中的第一个 parser 属性。如果查询期望使用另一个 parser 但未显式指定，则会返回实际命中的 parser 的结果，且不会有警告。参见[为 scored 列选择解析器](/ai/reference/full-text-search-functions-tidb.md#select-a-parser-for-a-scored-column)。
- TiFlash 副本及其上的全文索引是异步构建的。`CREATE TABLE` 或 `ALTER TABLE` 语句执行成功并不意味着索引已经可查询；如果在索引就绪前执行查询，返回的是空结果而不是错误。在依赖查询结果之前，请先确认副本可用，并执行一个你已知应当匹配的查询：

    ```sql
    SELECT TABLE_NAME, REPLICA_COUNT, AVAILABLE
    FROM INFORMATION_SCHEMA.TIFLASH_REPLICA
    WHERE TABLE_SCHEMA = 'your_database' AND TABLE_NAME = 'your_table';

    SELECT COUNT(*) FROM your_table WHERE FTS_MATCH_WORD('known_term', content_text);
    ```

    `AVAILABLE = 0` 表示副本仍在构建中。当查询返回空结果时，在认定数据缺失之前，请先排查[查询限制](#query-limitations)中列出的原因。

## 过滤条件下推限制 {#filter-pushdown-limitations}

- `exact` 属性支持在索引扫描中进行等值匹配（`=` 和 `IN`）。对 `exact` 列使用范围谓词（如 `<`、`>`、`BETWEEN` 等）时，不会下推到索引扫描中。这些条件会在回表后作为残余谓词进行计算，因此查询结果仍然正确，但过滤发生在索引之外。
- 对 `exact` 列的 `LIKE` 条件不会下推到索引扫描中，而是作为残余谓词进行计算。只有带有 `path_hierarchy` 属性的列，`LIKE` 前缀匹配才会被下推。
- 对于 `path_hierarchy` 列，被下推的前缀必须与分隔符边界对齐。例如，在默认分隔符 `/` 下，`path LIKE '/src/%'` 会被下推，但 `path LIKE '/src/par%'` 不会，因为该前缀在目录名内部结束。这类条件会在回表后作为残余谓词进行计算。
- 无法匹配所选索引中任何过滤列的过滤条件，会在回表后作为残余谓词进行计算。

## 查询限制 {#query-limitations}

- 在 `WHERE` 子句中，多个 `FTS_MATCH_WORD()` 调用只能通过 `OR` 组合。若在顶层使用 `AND` 组合，即使这些调用使用的是不同单词或不同列，也会返回 `ERROR 1221 (HY000): Currently 'FTS_MATCH_WORD()' must be used alone`。若要表达 AND 或 NOT 语义，请使用 `INTERSECT` 或 `EXCEPT`。参见[多词查询语义](/ai/reference/full-text-search-functions-tidb.md#multi-word-query-semantics)。

- 对 `FTS_MATCH_WORD()` 使用 `ORDER BY` 时必须带有 `LIMIT` 子句，并且仅在 `WHERE` 子句只包含一个 `FTS_MATCH_WORD()` 调用时才受支持：

    ```sql
    -- Not supported: ORDER BY a match function without a LIMIT clause
    SELECT * FROM t
    WHERE FTS_MATCH_WORD('database', content_text)
    ORDER BY FTS_MATCH_WORD('database', content_text) DESC;

    -- Not supported: multiple match functions in WHERE, ordered by one of them
    SELECT * FROM t
    WHERE FTS_MATCH_WORD('database', content_text)
       OR FTS_MATCH_WORD('vector', content_text)
    ORDER BY FTS_MATCH_WORD('database', content_text) DESC
    LIMIT 10;
    ```

    如果要在一条语句中对完整结果集排序，请指定一个较大的 `LIMIT` 值。按普通列排序则不需要 `LIMIT`。

- `FTS_MATCH_WORD()` 不能出现在 `GROUP BY` 或 `HAVING` 子句中。
- `FTS_MATCH_WORD()` 不能嵌套在其他函数或表达式中。在同一子句中比较其分数，例如 `WHERE FTS_MATCH_WORD('database', content_text) > 0.5`，会返回 `ERROR 1221 (HY000): Currently 'FTS_MATCH_WORD()' must be used alone`。如果要按分数过滤，请先在派生表中计算分数，再在外层查询中过滤：

    ```sql
    SELECT * FROM (
        SELECT id, FTS_MATCH_WORD('database', content_text) AS score
        FROM t
        WHERE FTS_MATCH_WORD('database', content_text)
        ORDER BY score DESC
        LIMIT 100
    ) s
    WHERE s.score > 0.5;
    ```

- 当 `FTS_MATCH_WORD()` 出现在 `SELECT` 列表中时，`WHERE` 子句必须包含相同的调用，包括任何 `WITH PARSER` 子句，并且 `ORDER BY` 必须重复该调用或引用其别名：

    ```sql
    SELECT id, FTS_MATCH_WORD('database', content_text) AS score
    FROM t
    WHERE FTS_MATCH_WORD('database', content_text)
    ORDER BY score DESC
    LIMIT 10;
    ```

    否则 TiDB 会返回 `ERROR 1221 (HY000): 'FTS_MATCH_WORD()' in SELECT requires a matching 'FTS_MATCH_WORD()' in WHERE.`

- 在 `WHERE` 子句中直接对 `FTS_MATCH_WORD()` 应用 `NOT` 会返回 `ERROR 1221 (HY000): scored pure-negative FTS match expression is not supported`。若要排除匹配行，请使用 `EXCEPT`，或者将 `NOT` 放在带有正向条件的 `OR` 分支中。
- 在仅用作过滤的列上调用 `FTS_MATCH_WORD()`（即没有 parser 属性的列）会返回 `ERROR 1221 (HY000): FTS_MATCH_WORD does not support fields using the EXACT parser; use = or IN predicates instead`。过滤列支持 `=` 和 `IN` 谓词。出于同样原因，在这类列上使用 `WITH PARSER` 子句也会被拒绝。
- `FTS_MATCH_WORD()` 中的 `WITH PARSER` 子句只能接受 parser 名称。像 `WITH PARSER ngram(min_gram=5)` 这样的参数形式不被接受，因为 gram 大小属于索引定义的一部分。如果指定了该列并不具备的 parser，TiDB 会返回错误，而不会回退到其他 parser。
- 在多列 `FTS_MATCH_WORD()` 调用中，为评分列指定的 parser 必须全部存在于同一个全文索引中。如果没有任何单个索引满足这一条件，TiDB 会返回错误，而不是按列分别扫描索引并在索引外合并分数。
- 如果查询词短于 NGRAM 索引的 `min_gram`，则不会匹配任何行，因为索引中不包含更短的 Token。像 `%` 这样的通配符在 `FTS_MATCH_WORD()` 内没有特殊含义；这类查询会返回空结果，而不是错误。
- 不支持 `EXCEPT ALL` 和 `INTERSECT ALL`。请使用会去重的 `EXCEPT` 和 `INTERSECT`：

    ```
    ERROR 1105 (HY000): TiDB do not support except all
    ```

- 默认的 `mysql` 客户端会去掉 `USE_INDEX` 等优化器 hint，这会悄悄改变查询使用的索引，从而改变所使用的 parser。测试带 hint 的全文搜索查询时，请使用 `-c` 或 `--comments` 启动客户端，并检查 `SHOW WARNINGS` 或 `EXPLAIN` 输出以确认 hint 已生效。`WITH PARSER` 子句属于函数参数列表的一部分，因此不会被去掉。

- 目前尚不支持精确短语匹配，即要求所有查询 Token 按指定顺序连续出现。
- 全文搜索目前仅支持 `INNER JOIN`。外连接（`LEFT`、`RIGHT` 和 `FULL`）以及逗号分隔的表列表（会形成隐式 `CROSS JOIN`）暂不支持。
- 在复合语句（`UNION`、`UNION ALL`、`EXCEPT` 和 `INTERSECT`）中，每个分支都会独立匹配其全文索引。各分支不会共享一次索引扫描，外层的 `ORDER BY` 和 `LIMIT` 也不会下推到全文扫描中。
- 使用 `FTS_MATCH_WORD()` 的查询必须匹配一个覆盖所查询列的全文索引。如果不存在这样的索引，或者 `IGNORE_INDEX` 排除了所有这类索引，TiDB 会返回错误，而不是回退为表扫描：

    ```
    ERROR 1221 (HY000): full text search can only be used with a matching current TiFlash full-text index path
    ```

    当 `USE_INDEX` hint 指定了一个未覆盖查询所用列的索引时，TiDB 会在错误信息中报告该索引和列，例如：`ERROR 1221 (HY000): full-text search index idx_fts_ng does not cover column test.docs.ext`。

## 可观测性限制 {#observability-limitations}

- 在此版本中，全文索引不会报告使用情况或大小统计信息。TiDB 不会在 `INFORMATION_SCHEMA.TIDB_INDEX_USAGE` 中记录全文索引访问，不提供全文统计信息表，也不暴露全文查询耗时指标。请结合 `EXPLAIN` 和慢查询日志来排查查询问题。

## DML 限制 {#dml-limitations}

- 全文搜索支持用于查询语句。若要修改全文搜索匹配到的行，请先取回这些行的 ID，然后使用该列表执行 DML 语句：

    ```sql
    -- Step 1. Retrieve the matching IDs
    SELECT id FROM t WHERE FTS_MATCH_WORD('obsolete', content_text);

    -- Step 2. Run the DML statement with the IDs from the previous result
    DELETE FROM t WHERE id IN (5, 8, 11);
    ```

## DDL 限制 {#ddl-limitations}

参见[全文搜索索引](/ai/reference/full-text-search-index.md)中的 [DDL 限制](/ai/reference/full-text-search-index.md#ddl-restrictions)。

## 反馈 {#feedback}

我们重视你的反馈，并始终乐于提供帮助：

- 在 [Discord](https://discord.gg/DQZ2dy3cuc?utm_source=doc) 或 [Slack](https://slack.tidb.io/invite?team=tidb-community&channel=everyone&ref=pingcap-docs) 向社区提问
- [提交 TiDB Cloud 支持工单](https://tidb.support.pingcap.com/servicedesk/customer/portals)