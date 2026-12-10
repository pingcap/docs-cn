---
title: TiDB 全文搜索函数
summary: 了解如何使用 `FTS_MATCH_WORD()` 函数搜索文本，包括多列查询、parser 选择以及查询所使用的全文索引选择。
---

# TiDB 全文搜索函数

本文档介绍 TiDB 中用于全文搜索的 `FTS_MATCH_WORD()` 函数，包括多列搜索、多词查询，以及如何选择查询运行所使用的 parser 和全文索引。

关于如何创建这些函数使用的全文索引，请参见[全文搜索索引](/ai/reference/full-text-search-index.md)。

> **Note:**
>
> 当前，全文搜索处于公测阶段，且**仅在 {{{ .starter }}} 上可用**。

## FTS_MATCH_WORD() {#fts-match-word}

`FTS_MATCH_WORD()` 对全文索引中的一个或多个 scored 列执行关键字搜索，并返回 BM25 相关性分数。

```
FTS_MATCH_WORD('query', col [WITH PARSER parser_name] [, col [WITH PARSER parser_name]...])
```

| 参数 | 描述 |
| :-- | :-- |
| `query` | 搜索文本。每个 scored 列都会使用为该列选择的 parser 对其进行分词。 |
| `col [WITH PARSER parser_name]` | 一个 scored 列，后面可选跟随 `WITH PARSER parser_name`，用于为该列选择分词器。该列可以是全文索引中的任意一个 scored 列。 |

如果要使用多个 parser 搜索同一列，请在索引定义中为该列声明多个 parser 属性，并在每次查询中通过 `WITH PARSER` 选择其中一个。参见[为 scored 列选择解析器](#select-a-parser-for-a-scored-column)。

对 filter 列的过滤条件应写在函数外部，作为独立的 `WHERE` 条件：

```sql
SELECT * FROM t
WHERE FTS_MATCH_WORD('database', content_text)
  AND path LIKE '/src/%'
  AND name = 'main.go'
ORDER BY FTS_MATCH_WORD('database', content_text) DESC
LIMIT 10;
```

如果 `col [, col...]` 中的某一列在表中不存在，TiDB 会报错 `ERROR 1054 (42S22): Unknown column 'xxx' in 'fts_match_word'`。

## 多列搜索 {#multi-column-search}

你可以在一次调用中搜索多个 scored 列。列之间采用 **OR** 语义：`FTS_MATCH_WORD('query', col1, col2)` 会匹配 `col1` 匹配查询或 `col2` 匹配查询的文档，并且 BM25 分数会在索引级别进行融合。

```sql
SELECT * FROM t
WHERE FTS_MATCH_WORD('database', content_text, description)
ORDER BY FTS_MATCH_WORD('database', content_text, description) DESC
LIMIT 10;
```

一次调用是同时搜索多个列的方式，因为在同一个 `WHERE` 子句中，多次调用只能通过 `OR` 组合。若要要求所有列都匹配（**AND** 语义），请对每列分别调用一次，并对结果行集取交集：

```sql
SELECT id FROM t WHERE FTS_MATCH_WORD('database', content_text)
INTERSECT
SELECT id FROM t WHERE FTS_MATCH_WORD('database', description);
```

在多列查询中，每一列都会使用为该列选择的 parser 进行分词，BM25 分数会在索引级别融合。查询也可以只使用某个索引的部分 scored 列。例如，如果某个索引覆盖了 `content_text` 和 `description`，那么 `FTS_MATCH_WORD('query', content_text)` 仍然会使用该索引。

## 多词查询语义 {#multi-word-query-semantics}

当查询字符串包含多个词时，会按照 parser 规则进行分词，每个 Token 都会独立匹配。`FTS_MATCH_WORD()` 在 Token 之间使用 **OR** 语义：只要文档包含任意一个 Token 就会匹配，而匹配到更多 Token 会提高相关性分数。

```sql
-- This query is tokenized into two tokens: "Alice" and "Smith".
-- It returns all rows where name contains "Alice" or "Smith" or both.
SELECT * FROM users WHERE FTS_MATCH_WORD('Alice Smith', name);
```

通过 `OR` 组合的多个调用会被合并为一次索引扫描：

```sql
SELECT * FROM t
WHERE FTS_MATCH_WORD('database', content_text)
   OR FTS_MATCH_WORD('vector', content_text);
```

不支持在 `WHERE` 的顶层使用 `AND` 组合多个调用。即使两个调用使用的是不同的词或不同的列，TiDB 也会报出以下错误：

```
ERROR 1221 (HY000): Currently 'FTS_MATCH_WORD()' must be used alone. It cannot be placed inside any other function or expression as a parameter, or used multiple times.
```

若要要求多个词都匹配（**AND** 语义），或者排除匹配某个词的文档（**NOT** 语义），请使用复合语句：

```sql
-- AND: both words match
SELECT id FROM t WHERE FTS_MATCH_WORD('database', content_text)
INTERSECT
SELECT id FROM t WHERE FTS_MATCH_WORD('vector', content_text);

-- NOT: matches the first word but not the second
SELECT id FROM t WHERE FTS_MATCH_WORD('database', content_text)
EXCEPT
SELECT id FROM t WHERE FTS_MATCH_WORD('obsolete', content_text);
```

如果希望在输出中保留表列，请将复合语句放入子查询中：

```sql
SELECT * FROM t
WHERE id IN (
    SELECT id FROM t WHERE FTS_MATCH_WORD('database', content_text)
    INTERSECT
    SELECT id FROM t WHERE FTS_MATCH_WORD('vector', content_text)
);
```

## 使用 NGRAM parser 时的查询语义 {#query-semantics-with-the-ngram-parser}

当匹配到的索引使用 `NGRAM` parser 时，`FTS_MATCH_WORD()` 会执行子字符串匹配。查询字符串会使用与索引相同的 `min_gram` 和 `max_gram` 设置切分为 n-gram，并且这些 n-gram 默认采用 **AND** 语义组合。

例如，当 `min_gram=max_gram=3` 时，搜索 `apple` 等价于搜索 `app` AND `ppl` AND `ple`：所有 n-gram 都必须在同一文档中匹配。

```sql
SELECT /*+ USE_INDEX(t, idx_fts_ngram) */ *
FROM t
WHERE FTS_MATCH_WORD('handle', content_text);
-- Matches HandleRequest, RequestHandler, and handle_error
```

若要在 n-gram 之间使用 OR 语义，请通过 `OR` 组合多个 `FTS_MATCH_WORD()` 调用：

```sql
SELECT * FROM t
WHERE FTS_MATCH_WORD('app', content_text)
  OR FTS_MATCH_WORD('ppl', content_text);
```

## 相关性评分 {#relevance-scoring}

`FTS_MATCH_WORD()` 返回一个 BM25 相关性分数。该分数是一个非负浮点数。值越高表示相关性越高。不同数据集之间的分数不能直接比较。

如果查询字符串包含重复项，那么该项的词频会在评分时被重复计算。例如，在 `FTS_MATCH_WORD('Alice alice bob', name)` 中，词项 `Alice` 的权重是 `bob` 的两倍。这是 BM25 的预期行为。

完整的评分公式和参数说明，请参见[相关性评分算法](/ai/guides/vector-search-full-text-search-sql.md#relevance-scoring-algorithm)。

## 为 scored 列选择解析器 {#select-a-parser-for-a-scored-column}

在索引定义中，一个 scored 列可以带有多个解析器属性。要指定查询使用其中哪一个，请在 `FTS_MATCH_WORD()` 中该列后面加上 `WITH PARSER parser_name` 子句：

```sql
ALTER TABLE t ADD FULLTEXT INDEX idx_fts (
    content_text WITH (multilingual, ngram(min_gram=3, max_gram=3))
);
```

```sql
-- 子字符串匹配：NGRAM 解析器可以匹配 'HandleRequest' 中的 'hand'
SELECT * FROM t
WHERE FTS_MATCH_WORD('hand', content_text WITH PARSER ngram);

-- 完整 Token 匹配：MULTILINGUAL 解析器只匹配完整 Token
SELECT * FROM t
WHERE FTS_MATCH_WORD('database', content_text WITH PARSER multilingual);

-- 如果没有该子句，此列会使用索引定义中的第一个解析器属性，
-- 这里即为 MULTILINGUAL
SELECT * FROM t
WHERE FTS_MATCH_WORD('database', content_text);
```

该子句只作用于它前面的那一列，并且只能接受解析器名称。像 `WITH PARSER ngram(min_gram=5)` 这样的参数写法不被接受，因为 gram 大小属于索引定义的一部分。如果该列没有指定名称的解析器属性，TiDB 会直接返回错误，而不是回退到其他解析器，这样可以避免在未明确指定的情况下从不希望使用的分词器获得结果。

在多列调用中，每一列都可以指定自己的解析器，并且所有 scored 列的解析器都必须能由同一个索引满足。如果没有任何索引覆盖这种组合，TiDB 会返回错误，而不是按列分别扫描索引并在索引外合并分数。

```sql
ALTER TABLE t ADD FULLTEXT INDEX idx_fts_multi (
    content_text WITH (multilingual, ngram(min_gram=3, max_gram=3)),
    description  WITH (multilingual, ngram(min_gram=3, max_gram=3)),
    path         WITH (exact, path_hierarchy)
);

-- 一次索引扫描：content_text 使用 NGRAM，description 使用 MULTILINGUAL
SELECT * FROM t
WHERE FTS_MATCH_WORD('hand', content_text WITH PARSER ngram, description WITH PARSER multilingual)
  AND path LIKE '/src/%';
```

未指定解析器的列会使用其最终命中的索引中的第一个兼容解析器属性。它不会继承同一次调用中其他列指定的解析器。

该子句仅对 scored 列有效。解析器属性和过滤属性不能同时出现在同一列上，因此在 `exact` 或 `path_hierarchy` 列上使用 `WITH PARSER` 会报错。

另一种方式是每个全文索引只保留一个解析器，然后使用 `USE_INDEX` hint 选择索引。当解析器需要不同参数或不同过滤列时，这种方式很有用：

```sql
ALTER TABLE t ADD FULLTEXT INDEX idx_fts_ml (content_text) WITH PARSER MULTILINGUAL;
ALTER TABLE t ADD FULLTEXT INDEX idx_fts_ngram (content_text)
    WITH PARSER NGRAM(min_gram=3, max_gram=3);
```

```sql
SELECT /*+ USE_INDEX(t, idx_fts_ngram) */ * FROM t
WHERE FTS_MATCH_WORD('hand', content_text);

SELECT /*+ USE_INDEX(t, idx_fts_ml) */ * FROM t
WHERE FTS_MATCH_WORD('database', content_text);
```

> **Note:**
>
> `WITH PARSER` 和 `USE_INDEX` 改变的不只是执行计划，也会改变结果集，因为由分词器决定哪些文档会被匹配。当一个 scored 列提供多个解析器时，应使用 `WITH PARSER` 指定解析器，或使用 `USE_INDEX` 指定索引，而不要依赖自动选择。参见[自动索引选择](#automatic-index-selection)。

## 在查询时选择全文索引 {#choose-a-full-text-index-at-query-time}

当一张表有多个全文索引时，你可以控制使用哪个索引：

### USE_INDEX：显式指定索引 {#use-index-specify-an-index-explicitly}

```sql
-- 使用 NGRAM 索引（子字符串匹配）
SELECT /*+ USE_INDEX(t, idx_fts_ngram) */ *
FROM t WHERE FTS_MATCH_WORD('handle', content_text);

-- 使用 MULTILINGUAL 索引（完整 Token 匹配）
SELECT /*+ USE_INDEX(t, idx_fts_ml) */ *
FROM t WHERE FTS_MATCH_WORD('database', content_text);
```

`USE_INDEX` 语义：

| 场景 | 行为 |
| :-- | :-- |
| 索引之间仅解析器不同 | 该 hint 会选择索引，而索引又决定解析器，因此结果集会发生变化。若要在不选择索引的情况下选择解析器，请使用 `WITH PARSER`。 |
| 索引使用相同的解析器 | 这只是执行路径的选择，结果集不会变化。 |
| 某个 scored 列指定了 hinted 索引不具备的解析器 | 该 hint 会被忽略，优化器会选择一个能满足所有 scored 列所指定解析器的索引。 |
| 某些 scored 列指定了解析器，而其他列没有指定 | 已指定名称的列使用指定的解析器。未指定名称的列使用所选索引中的第一个兼容解析器属性。 |
| 指定的索引不存在 | 该 hint 会被静默忽略，优化器会自动选择索引。 |
| 指定的索引未覆盖查询使用到的某一列 | TiDB 会在错误信息中报告该索引和列，例如：`ERROR 1221 (HY000): full-text search index idx_fts_ng does not cover column test.docs.ext`. |

### IGNORE_INDEX：排除索引 {#ignore-index-exclude-an-index}

```sql
SELECT /*+ IGNORE_INDEX(t, idx_fts_ngram) */ *
FROM t WHERE FTS_MATCH_WORD('handle', content_text);
```

如果 `IGNORE_INDEX` 排除了所有可用于该查询的全文索引，TiDB 会返回错误，而不是扫描整张表：

```
ERROR 1221 (HY000): full text search can only be used with a matching current TiFlash full-text index path
```

### 自动索引选择 {#automatic-index-selection}

在没有 hint 的情况下，优化器会按以下优先级选择全文索引：

| 优先级 | 规则 |
| :-- | :-- |
| 1 | 列覆盖度：优先选择其 scored 列与查询中列重叠最多的索引。 |
| 2 | 过滤列覆盖度：优先选择与 `WHERE` 子句中过滤条件匹配更多的索引。 |
| 3 | 索引大小：优先选择较小的索引，以降低扫描成本。 |

这些优先级不会比较解析器，因此仅在没有 scored 列指定解析器时才适用。当某一列提供多个解析器而查询没有指定其中任何一个时，最终选中的索引会决定匹配行为，并且不会给出任何警告。你应使用 `WITH PARSER` 指定解析器，或使用 `USE_INDEX` 指定索引。

使用 `FTS_MATCH_WORD()` 的查询始终运行在全文索引上。如果没有任何全文索引覆盖查询中的列，TiDB 会返回错误，而不是回退到表扫描或普通索引扫描。

## 支持的查询模式 {#supported-query-patterns}

- 带过滤条件、聚合、排序和分页的单表查询：

    ```sql
    SELECT category, COUNT(*) FROM t
    WHERE FTS_MATCH_WORD('query', content_text) GROUP BY category;

    SELECT * FROM t WHERE FTS_MATCH_WORD('query', content_text)
    ORDER BY FTS_MATCH_WORD('query', content_text) DESC LIMIT 10;
    ```

    按 `FTS_MATCH_WORD()` 排序时必须带有 `LIMIT` 子句。否则，TiDB 会报错：

    ```
    ERROR 1221 (HY000): 'FTS_MATCH_WORD()' in ORDER BY without a LIMIT clause is not supported, try specify a very large LIMIT as a workaround
    ```

    若要在单条语句中返回完整排序结果，可以指定一个较大的 `LIMIT` 值。按普通列排序则不需要 `LIMIT`。

- `INNER JOIN`，其中全文搜索在驱动表上执行，连接操作在结果集上执行：

    ```sql
    SELECT a.*, b.* FROM articles a
    INNER JOIN authors b ON a.author_id = b.id
    WHERE FTS_MATCH_WORD('database', a.content_text);
    ```

- `UNION`、`UNION ALL`、`EXCEPT` 和 `INTERSECT`。每个分支都会独立匹配其全文索引，然后通过集合运算符合并各分支结果。复合语句最外层的 `ORDER BY` 和 `LIMIT` 会在集合运算之后执行，不会下推到全文扫描中。

有关 `ORDER BY` 限制和 join 支持等限制，请参见[全文搜索限制](/ai/reference/full-text-search-limitations.md)。

## 另请参阅 {#see-also}

- [使用 SQL 进行全文搜索](/ai/guides/vector-search-full-text-search-sql.md)
- [全文搜索索引](/ai/reference/full-text-search-index.md)
- [全文搜索限制](/ai/reference/full-text-search-limitations.md)