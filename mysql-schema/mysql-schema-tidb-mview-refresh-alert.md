---
title: mysql.tidb_mview_refresh_alert
summary: 了解 `mysql` 数据库中的物化视图刷新告警表。
---

# `mysql.tidb_mview_refresh_alert`

`mysql.tidb_mview_refresh_alert` 表存储每个物化视图当前的刷新告警信息。你可以查询此表，查看物化视图的告警级别和最近一次刷新状态。

使用以下 SQL 语句查看表结构：

```sql
DESC mysql.tidb_mview_refresh_alert;
```

## 字段

| 字段 | 类型 | 说明 |
| :-- | :-- | :-- |
| `MVIEW_ID` | `BIGINT` | 物化视图的 ID。 |
| `MVIEW_SCHEMA` | `VARCHAR(64)` | 物化视图所在的数据库名称。 |
| `MVIEW_NAME` | `VARCHAR(64)` | 物化视图的名称。 |
| `ALERT_LEVEL` | `VARCHAR(16)` | 物化视图当前的告警级别。 |
| `REFRESH_FAILED` | `VARCHAR(3)` | 表示物化视图刷新是否失败。 |
| `LAST_SUCCESS_SNAPSHOT_TIME` | `DATETIME(6)` | 最近一次成功快照的时间。 |
| `UPDATE_TIME` | `DATETIME(6)` | 告警信息的更新时间。 |

## 示例

使用以下语句查询物化视图的刷新告警信息：

```sql
SELECT *
FROM mysql.tidb_mview_refresh_alert;
```

## 另请参阅

- [物化视图](/materialized-views.md)
- [`mysql.tidb_mview_refresh_hist`](/mysql-schema/mysql-schema-tidb-mview-refresh-hist.md)
