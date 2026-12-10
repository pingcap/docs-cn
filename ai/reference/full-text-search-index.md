---
title: 全文搜索索引
summary: 了解如何在 TiDB 中创建和管理全文索引，包括语法模式、列属性、解析器以及 DDL 限制。
---

# 全文搜索索引

本文档介绍如何在 TiDB 中创建和管理全文索引，包括两种索引定义语法、列属性、解析器、单表上的多个索引，以及对已建立索引的列和表的 DDL 限制。

要对全文索引执行全文查询，请参见[全文搜索函数](/ai/reference/full-text-search-functions-tidb.md)。

> **Note:**
>
> 当前，全文搜索处于公测阶段，且**仅在 {{{ .starter }}} 上可用**。

## 创建全文索引 {#create-a-full-text-index}

你可以在新表上通过 `CREATE TABLE` 创建全文索引，也可以通过 `ALTER TABLE` 为现有表添加全文索引。TiDB 支持两种定义语法：

- [语法糖模式](#syntax-sugar-mode)：`(col) WITH PARSER parser_name`。适用于单一用途索引的简洁写法。
- [列属性模式](#column-property-mode)：`col WITH (attribute1, attribute2(param=value))`。可为每一列配置分词器和过滤属性。

这两种模式在同一个索引定义中互斥。在同一个 `FULLTEXT INDEX` 定义中混用会返回错误。

### 语法糖模式 {#syntax-sugar-mode}

```sql
ALTER TABLE t ADD FULLTEXT INDEX idx_fts (content_text) WITH PARSER MULTILINGUAL;
```

| 子句 | 说明 |
| :-- | :-- |
| `(content_text)` | 评分列。它参与 BM25 倒排索引和相关性评分。 |
| `WITH PARSER MULTILINGUAL` | 用于对文本进行分词以建立索引和执行查询的分词器（解析器）。 |

`WITH PARSER <parser_name>` 子句中接受的解析器如下：

- `STANDARD`：速度快，适用于英文内容，按空格和标点切分单词。所有文本在建立索引和搜索时都会转换为小写（大小写不敏感匹配）。
- `MULTILINGUAL`：支持多种语言，包括英语、中文、日语和韩语。建立索引和查询时都大小写不敏感。
- `NGRAM`：字符级 n-gram 分词器，支持子字符串匹配。参数说明请参见[The NGRAM parser](#the-ngram-parser)。

```sql
ALTER TABLE t ADD FULLTEXT INDEX idx_fts_ngram (content_text)
    WITH PARSER NGRAM(min_gram=3, max_gram=3);
```

语法糖模式等价于仅包含单个 parser 属性的列属性模式：`(col) WITH PARSER MULTILINGUAL` 等同于 `col WITH (multilingual)`。语法糖模式不支持过滤列。若要定义过滤列，请使用列属性模式。

> **Note:**
>
> - 无论是语法糖模式还是列属性模式，索引名都是可选的。如果省略，TiDB 会为索引自动生成名称。参见[索引命名](#index-naming)。
> - `ADD_COLUMNAR_REPLICA_ON_DEMAND` 子句是可选的。指定后，TiDB 会按需为该表创建 TiFlash 副本。如果省略，请确保在使用全文搜索之前，该表已经创建了 TiFlash 副本。

### 列属性模式 {#column-property-mode}

在列属性模式中，每一列都在 `WITH (...)` 子句中声明一个或多个属性：

```sql
ALTER TABLE t ADD FULLTEXT INDEX idx_fts (
    content_text WITH (multilingual),
    description  WITH (multilingual),
    path         WITH (exact, path_hierarchy),
    name         WITH (exact),
    ext          WITH (exact)
);
```

属性分为两类：

- **解析器属性**：`multilingual` 和 `ngram`。带有解析器属性的列是评分列，会参与 BM25 评分。
- **过滤属性**：`exact` 和 `path_hierarchy`。带有过滤属性的列是过滤列。对这些列的过滤条件会在全文索引扫描期间进行计算，而无需访问表行。

列属性规则如下：

- 一列可以有多个属性，在 `WITH (...)` 中用逗号分隔。例如，`path WITH (exact, path_hierarchy)` 使该列同时支持等值过滤和路径前缀过滤。
- 一个评分列可以声明多个解析器属性，例如 `content_text WITH (multilingual, ngram(...))`。查询时可在 `FTS_MATCH_WORD()` 中通过跟在列后面的 `WITH PARSER` 子句选择其中一个。如果没有该子句，则该列使用索引定义中的第一个解析器属性。参见[为 scored 列选择解析器](/ai/reference/full-text-search-functions-tidb.md#select-a-parser-for-a-scored-column)。
- 同一种类型的解析器在同一列上只能出现一次。你不能在一列上定义两个同类型但参数不同的解析器。
- 解析器属性和过滤属性可以在同一列上共存。例如，`content_text WITH (ngram(...), exact)` 会使该列同时成为评分列和过滤列，因此同一个索引可以同时基于该列进行评分和过滤。
- 属性参数都有默认值。你可以省略任意参数以使用其默认值。参见[列属性参考](#column-attribute-reference)。
- `exact` 属性直接使用字节级比较，因此是大小写敏感的。

#### 列属性参考 {#column-attribute-reference}

| 属性 | 参数 | 默认值 | 说明 |
| :-- | :-- | :-- | :-- |
| `multilingual` | 无 | - | 具备语言感知能力的分词器，匹配完整 Token。大小写不敏感。 |
| `ngram` | `min_gram`, `max_gram`, `granularity`, `lower_case` | `min_gram=3`, `max_gram=3`, `granularity='word'`, `lower_case=true` | 字符级 n-gram 分词器，支持前缀、中缀和后缀子字符串匹配。参见[The NGRAM parser](#the-ngram-parser)。 |
| `exact` | 无 | - | 使用倒排 posting list 进行精确值匹配。采用字节级比较，因此大小写敏感。支持 `=` 和 `IN`。适用于 tenant ID、status、tags 等低基数过滤条件。 |
| `path_hierarchy` | `delimiter` | `delimiter='/'` | 用于类路径值的层级前缀匹配。支持如 `col LIKE '/src/%'` 这样的前缀匹配。此前缀必须与分隔符边界对齐。 |

如需自定义 `path_hierarchy` 的分隔符：

```sql
ALTER TABLE t ADD FULLTEXT INDEX idx_fts (
    content_text WITH (multilingual),
    path         WITH (exact, path_hierarchy(delimiter='$'))
);
```

## The NGRAM parser {#the-ngram-parser}

`NGRAM` 解析器会构建字符级 n-gram，使查询能够匹配子字符串。例如，搜索 `handle` 可以匹配包含 `HandleRequest`、`RequestHandler` 或 `handle_error` 的文档，而 `MULTILINGUAL` 这类完整 Token 解析器无法做到这一点。

| 参数 | 类型 | 有效值 | 默认值 | 说明 |
| :-- | :-- | :-- | :-- | :-- |
| `min_gram` | INTEGER | [2, `max_gram`] | `3` | 最小 n-gram 长度。 |
| `max_gram` | INTEGER | [`min_gram`, 5] | `3` | 最大 n-gram 长度。 |
| `granularity` | STRING | `'word'` 或 `'char'` | `'word'` | 控制 n-gram 的生成方式。见下文。 |
| `lower_case` | BOOLEAN | `true` 或 `false` | `true` | 是否在建立索引和查询时将文本转换为小写。`true` 表示大小写不敏感匹配；`false` 保留原始大小写。 |

`granularity` 参数控制 n-gram 的生成方式：

| granularity | 行为 | `hello world` 的输出（`min_gram=max_gram=3`） |
| :-- | :-- | :-- |
| `word`（默认） | 先将文本分词为单词，再在每个单词内部应用字符滑动窗口。可避免跨越单词边界生成无意义的 n-gram。 | `hel`, `ell`, `llo`, `wor`, `orl`, `rld` |
| `char` | 在整个文本上应用字符滑动窗口，忽略单词或空格边界。适用于没有空格分隔单词的语言，或需要跨符号匹配的场景。 | `hel`, `ell`, `llo`, `lo_`, `o_w`, `_wo`, `wor`, `orl`, `rld` |

示例：

```sql
-- Defaults: 3-gram, word granularity, case-insensitive
WITH PARSER NGRAM(min_gram=3, max_gram=3)

-- Character-level sliding window (includes spaces and symbols)
WITH PARSER NGRAM(min_gram=3, max_gram=3, granularity='char')

-- Case-sensitive matching
WITH PARSER NGRAM(min_gram=3, max_gram=3, lower_case=false)

-- All parameters can be omitted to use defaults
WITH PARSER NGRAM
```

### MULTILINGUAL versus NGRAM {#multilingual-versus-ngram}

| 方面 | MULTILINGUAL | NGRAM |
| :-- | :-- | :-- |
| 分词 | 语言感知分词 | 字符级滑动窗口 |
| 匹配范围 | 完整 Token | 前缀 / 中缀 / 后缀子字符串 |
| 召回率 | 精确 | 宽松 |
| 索引大小 | 适中 | 更大 |
| 适用场景 | 完整关键字搜索 | 部分召回和代码片段搜索 |

你可以在同一列上同时构建 `MULTILINGUAL` 索引和 `NGRAM` 索引，并在查询时将请求路由到其中任意一个。参见[单表上的多个索引](#multiple-indexes-on-one-table)。

## 多列全文索引 {#multi-column-full-text-indexes}

一个全文索引可以包含多个评分列。BM25 分数会在索引级别通过一次扫描进行融合，从而替代应用中“每列扫描一个索引，再用 `UNION ALL` 合并结果”的模式。

```sql
-- Syntax sugar mode: all columns share the same parser
ALTER TABLE t ADD FULLTEXT INDEX idx_fts_multi
    (content_text, description) WITH PARSER MULTILINGUAL;

-- Column-property mode: scored columns and filter columns in one index
ALTER TABLE t ADD FULLTEXT INDEX idx_fts_multi (
    content_text WITH (multilingual),
    description  WITH (multilingual),
    path         WITH (exact, path_hierarchy),
    name         WITH (exact)
);
```

要在多个评分列上执行搜索，请在 `FTS_MATCH_WORD()` 调用中列出这些列。详情请参见[全文搜索函数](/ai/reference/full-text-search-functions-tidb.md)。

## 单表上的多个索引 {#multiple-indexes-on-one-table}

一张表可以有多个全文索引。同一列也可以参与多个全文索引，并且每个索引可以使用不同的解析器。单个索引还可以在同一列上声明多个解析器属性，从而避免重复定义该索引的过滤列。

```sql
ALTER TABLE t ADD FULLTEXT INDEX idx_fts_ml
    (content_text) WITH PARSER MULTILINGUAL;

ALTER TABLE t ADD FULLTEXT INDEX idx_fts_ng
    (content_text) WITH PARSER NGRAM(min_gram=3, max_gram=3);
```

在查询时，可以使用 `USE_INDEX` 或 `IGNORE_INDEX` 优化器 hint 选择索引，也可以在 `FTS_MATCH_WORD()` 中使用 `WITH PARSER` 子句选择解析器。当查询未显式指定可用解析器名称时，自动索引选择不会在它们之间进行比较，因此查询的匹配行为可能不是你期望的。参见[为 scored 列选择解析器](/ai/reference/full-text-search-functions-tidb.md#select-a-parser-for-a-scored-column)和[在查询时选择全文索引](/ai/reference/full-text-search-functions-tidb.md#choose-a-full-text-index-at-query-time)。

### 索引命名 {#index-naming}

如果你未指定索引名称，TiDB 会自动生成一个：

1. 默认情况下，TiDB 使用第一个被索引列的名称作为索引名。
2. 如果该名称已存在，TiDB 会尝试添加 `_2`、`_3` 以及后续后缀，直到名称唯一。
3. 如果第一个被索引列的名称是保留字 `PRIMARY`，TiDB 会从 `primary_2` 开始。

生成的名称可以在 `USE_INDEX` hint 中引用。

## 查看并删除全文索引 {#view-and-drop-full-text-indexes}

`SHOW CREATE TABLE` 会输出完整的索引定义，包括 parser 和每列属性：

```sql
SHOW CREATE TABLE t;
```

```
CREATE TABLE `t` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `content_text` text DEFAULT NULL,
  `description` text DEFAULT NULL,
  `path` varchar(512) DEFAULT NULL,
  `name` varchar(256) DEFAULT NULL,
  PRIMARY KEY (`id`),
  FULLTEXT KEY `idx_fts_multi` (`content_text` WITH (multilingual), `description` WITH (multilingual), `path` WITH (exact, path_hierarchy), `name` WITH (exact))
);
```

在列属性模式下，每一列的 parser 和过滤属性都会显示在列名后的 `WITH (...)` 子句中。

`SHOW INDEX` 会在 `Index_type` 列中报告 `FULLTEXT`，与 MySQL 兼容：

```sql
SHOW INDEX FROM t WHERE Key_name = 'idx_fts';
```

你也可以查询 `INFORMATION_SCHEMA`：

- `INFORMATION_SCHEMA.STATISTICS`：`INDEX_TYPE` 返回 `FULLTEXT`。
- `INFORMATION_SCHEMA.TIDB_INDEXES`：`index_type` 返回 `FULLTEXT`。

全文索引不会报告使用统计信息，因此不会出现在 `INFORMATION_SCHEMA.TIDB_INDEX_USAGE` 中。参见[可观测性限制](/ai/reference/full-text-search-limitations.md#observability-limitations)。

要删除全文索引，请执行：

```sql
ALTER TABLE t DROP INDEX idx_fts;
```

## DDL 限制 {#ddl-restrictions}

参与全文索引的列会受到 DDL 限制。对于包含全文索引的表，常见的表级操作不会被阻止，但创建和维护全文索引有其自身的限制。

### 对已建立索引列的限制 {#restrictions-on-indexed-columns}

全文索引会以相同方式校验评分列和过滤列，因为两者都属于已建立索引的列集合。这两类列的区别仅在于其 parser 或属性所接受的列类型不同。参见[parser 与列类型兼容性](#parser-and-column-type-compatibility)。

| DDL 操作 | 是否允许 | 说明 |
| :-- | :-- | :-- |
| `DROP COLUMN` | 否 | 当某个全文索引包含该列时，TiDB 会拒绝该语句，即使该索引只包含这一列也是如此。请先删除全文索引，再删除该列。你不能在一条 `ALTER TABLE` 语句中同时组合 `DROP INDEX` 和 `DROP COLUMN`，因为 TiDB 会基于原始表结构校验每个子句。 |
| `RENAME COLUMN` | 是 | TiDB 会自动更新索引中的列名，无需重建索引。使用 `CHANGE COLUMN` 在保持相同类型的情况下重命名列也是允许的。 |
| `MODIFY COLUMN` 或 `CHANGE COLUMN`（无需重写数据） | 有条件允许 | 仅当满足[类型变更的条件](#conditions-for-a-type-change)中的全部四个条件时才允许。典型示例包括 `VARCHAR(20)` 改为 `VARCHAR(40)`，以及 `INT` 改为 `BIGINT`。 |
| `MODIFY COLUMN` 或 `CHANGE COLUMN`（需要重写数据） | 否 | TiDB 会拒绝诸如缩短长度或缩小类型范围、`CHAR` 改为 `VARCHAR`、`FLOAT` 改为 `DOUBLE`，以及有符号与无符号类型之间的转换等变更。 |
| `MODIFY COLUMN` 或 `CHANGE COLUMN`（类型与 parser 不兼容） | 否 | 即使该变更不需要重写数据，TiDB 也会根据该列所使用的 parser 校验新类型。例如，将列改为 `VARBINARY`，或改为 `BINARY` 排序规则，都会被拒绝。 |
| `ALTER COLUMN SET DEFAULT` 和 `ALTER COLUMN DROP DEFAULT` | 是 | 不受全文索引限制。 |
| 修改列的排序规则 | 否 | 这是适用于任何已建立索引列的一般限制，并非全文索引特有。 |
| 在 `MODIFY COLUMN` 或 `CHANGE COLUMN` 中使用内联 `FULLTEXT` 列选项 | 否 | 你不能通过列定义添加全文索引。请改用 `ALTER TABLE ... ADD FULLTEXT INDEX`。 |

#### 类型变更的条件 {#conditions-for-a-type-change}

仅当满足以下所有条件时，不需要重写数据的 `MODIFY COLUMN` 或 `CHANGE COLUMN` 操作才被允许：

1. TiDB 支持该类型转换。
2. 该转换不需要重写列数据。这是关键判定标准，并取代了简单的“扩宽与缩窄”规则。
3. 新类型仍与绑定到该列的 parser 兼容。
4. 该转换不会触发其他通用 DDL 限制，例如排序规则变更、生成列依赖关系或分区列约束。

#### 常见类型变更 {#common-type-changes}

| 类型变更 | 是否支持 | 原因 |
| :-- | :-- | :-- |
| `VARCHAR(20)` 改为 `VARCHAR(40)` | 是 | 扩大长度且无需重写数据。该列仍为非二进制字符串类型。 |
| `CHAR(20)` 改为 `CHAR(40)` | 是 | 在相同的非二进制 `CHAR` 类型内扩大长度，且无需重写数据。 |
| `INT` 改为 `BIGINT` | 是 | 扩大整数型范围且无需重写数据。 |
| `INT UNSIGNED` 改为 `BIGINT UNSIGNED` | 是 | 扩大整数型范围且不改变 signedness。 |
| `INT` 改为 `BIGINT UNSIGNED` | 否 | 改变了 signedness，因此需要重写数据。 |
| `CHAR(20)` 改为 `VARCHAR(40)` | 否 | 需要重写数据。 |
| `FLOAT` 改为 `DOUBLE` | 否 | 需要重写数据。 |
| `VARCHAR(20)` 改为 `VARCHAR(40) BINARY` | 否 | 新类型与全文字符串 parser 不兼容。 |
| `VARCHAR(20)` 改为 `VARBINARY(40)` | 否 | 新类型与全文字符串 parser 不兼容。 |
| `VARCHAR(40)` 改为 `VARCHAR(20)` | 否 | 缩短长度，因此需要重写数据。 |
| `INT` 改为 `SMALLINT` | 否 | 缩小类型，因此需要重写数据。 |
| `TEXT` 改为 `INT` | 否 | 跨类别修改类型，因此需要重写数据。 |

此表并未穷尽所有情况。[类型变更的条件](#conditions-for-a-type-change)中的四个条件才是权威判定标准。当你修改多列全文索引中的任意一列时，TiDB 会重新校验该索引的整个列集合。

#### parser 与列类型兼容性 {#parser-and-column-type-compatibility}

| parser 或属性 | 允许的列类型 |
| :-- | :-- |
| `STANDARD`、`MULTILINGUAL`、`NGRAM` 和 `path_hierarchy` | 仅限非二进制字符串类型，也就是排序规则不是 `binary` 的字符串类型。 |
| `exact` | 非二进制字符串类型，或以下原生类型：`TINYINT`、`SMALLINT`、`MEDIUMINT`、`INT`、`BIGINT`、`BIT`、`YEAR`、`FLOAT`、`DOUBLE`、`DATE`、`DATETIME`、`TIMESTAMP`、`TIME` 和 `ENUM`。不支持 `DECIMAL`。 |

### 对包含全文索引的表的限制 {#restrictions-on-tables-with-full-text-indexes}

对于下表中的操作，TiDB 不会应用全文索引特有的校验，因此你无需在执行这些操作前删除全文索引。

| DDL 操作 | 是否允许 | 说明 |
| :-- | :-- | :-- |
| `TRUNCATE TABLE` | 是 | 不会应用全文索引校验。 |
| `DROP TABLE` | 是 | TiDB 会在删除表时一并删除全文索引。 |
| `RENAME TABLE` 和 `ALTER TABLE ... RENAME TO` | 是 | 全文索引会随表一起移动。 |
| `ADD COLUMN` | 是 | TiDB 不会自动将新列添加到现有全文索引中。 |
| 带内联 `FULLTEXT` 列选项的 `ADD COLUMN` | 是，但会有警告 | TiDB 会忽略该列选项，并返回一个警告，说明该表类型不支持全文索引。请改用 `ALTER TABLE ... ADD FULLTEXT INDEX`。 |
| `ALTER TABLE ... SET TIFLASH REPLICA 0` | 是 | TiDB 不会因为存在全文索引而拒绝该语句。 |
| 对全文索引执行 `DROP INDEX` | 是 | 你可以在一条 `ALTER TABLE` 语句中将该子句与其他 `DROP INDEX` 子句组合使用。TiDB 会在存储层异步回收索引数据。 |

这些操作并不是影响包含全文索引表的唯一表级语句。全文索引不支持分区表、临时表或缓存表，因此如果你计划将带有全文索引的表转换为这些类型之一，请先删除索引，并在变更完成后重新创建。

### 对索引创建和维护的限制 {#restrictions-on-index-creation-and-maintenance}

当你创建全文索引或执行维护语句时，适用以下限制。这些不是表级 DDL 阻塞。

| 操作 | 是否允许 | 说明 |
| :-- | :-- | :-- |
| 在分区表、临时表或缓存表上创建全文索引 | 否 | TiDB 会在 `CREATE TABLE` 和 `ALTER TABLE ... ADD FULLTEXT INDEX` 中都校验此限制。 |
| 将 `ADD FULLTEXT INDEX` 与其他 `ALTER TABLE` 子句组合 | 否 | 全文索引不支持合并的数据库结构变更。请将 `ADD FULLTEXT INDEX` 作为独立语句执行。 |
| `ALTER INDEX ... INVISIBLE` | 否 | 你不能将全文索引设置为 invisible。允许使用 `ALTER INDEX ... VISIBLE`。 |
| `ADMIN CLEANUP INDEX` | 否 | 全文索引不支持 cleanup。 |
| `ADMIN CHECK TABLE` 和 `ADMIN CHECK INDEX` | 跳过 | 全文索引不参与一致性检查。TiDB 会跳过它们，并且不会返回错误。 |

有关功能限制的完整列表，参见[全文搜索限制](/ai/reference/full-text-search-limitations.md)。

## 另请参阅 {#see-also}

- [使用 SQL 进行全文搜索](/ai/guides/vector-search-full-text-search-sql.md)
- [全文搜索函数](/ai/reference/full-text-search-functions-tidb.md)
- [全文搜索限制](/ai/reference/full-text-search-limitations.md)