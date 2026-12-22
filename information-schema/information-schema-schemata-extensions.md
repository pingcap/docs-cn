---
title: SCHEMATA_EXTENSIONS
summary: 了解如何查询 `SCHEMATA_EXTENSIONS` 表，以检查当前 TiDB 用户可见数据库的数据库级只读设置。
---

# SCHEMATA_EXTENSIONS

`SCHEMATA_EXTENSIONS` 表提供当前用户可见数据库的[数据库级只读模式](/database-read-only.md)设置。

| 列 | 类型 | 描述 |
| --- | --- | --- |
| `CATALOG_NAME` | `varchar(64)` | 目录名称。该值始终为 `def`。 |
| `SCHEMA_NAME` | `varchar(64)` | 数据库名称。 |
| `OPTIONS` | `varchar(256)` | 如果数据库为只读，则为 `READ ONLY=1`；如果数据库可写，则为空字符串。 |

## 示例

```sql
CREATE DATABASE app;
ALTER DATABASE app READ ONLY = 1;
SELECT CATALOG_NAME, SCHEMA_NAME, OPTIONS
FROM INFORMATION_SCHEMA.SCHEMATA_EXTENSIONS
WHERE SCHEMA_NAME = 'app';
```

```text
+--------------+-------------+-------------+
| CATALOG_NAME | SCHEMA_NAME | OPTIONS     |
+--------------+-------------+-------------+
| def          | app         | READ ONLY=1 |
+--------------+-------------+-------------+
```

`OPTIONS` 描述的是数据库级设置。它不表示是否启用了集群范围的只读限制。

## 另请参阅

- [`SCHEMATA`](/information-schema/information-schema-schemata.md)
- [`ALTER DATABASE`](/sql-statements/sql-statement-alter-database.md)
- [数据库级只读模式](/database-read-only.md)
