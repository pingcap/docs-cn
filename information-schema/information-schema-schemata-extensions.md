---
title: SCHEMATA_EXTENSIONS
summary: 了解如何通过 `SCHEMATA_EXTENSIONS` 表查看当前用户可见的各个数据库是否启用了只读模式。
---

# SCHEMATA_EXTENSIONS

你可以通过 `SCHEMATA_EXTENSIONS` 表查看哪些数据库启用了[数据库级只读模式](/database-read-only.md)。该表仅列出当前用户可见的数据库。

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

`OPTIONS` 列仅反映数据库级只读设置。你无法通过该列判断集群是否启用了只读限制。

## 另请参阅

- [`SCHEMATA`](/information-schema/information-schema-schemata.md)
- [`ALTER DATABASE`](/sql-statements/sql-statement-alter-database.md)
- [数据库级只读模式](/database-read-only.md)
