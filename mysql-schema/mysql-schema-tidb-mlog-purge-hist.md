---
title: mysql.tidb_mlog_purge_hist
summary: 了解 `mysql` 数据库中的物化视图日志清理历史记录表。
---

# `mysql.tidb_mlog_purge_hist`

`mysql.tidb_mlog_purge_hist` 表存储物化视图日志的清理历史记录。你可以查询此表，查看清理任务、任务耗时和状态、清理行数以及失败信息。

使用 `PURGE_JOB_ID` 列的值，通过 [`CANCEL MATERIALIZED VIEW LOG PURGE JOB`](/sql-statements/sql-statement-cancel-materialized-view-log-purge-job.md) 取消清理任务。

使用以下 SQL 语句查看表结构：

```sql
DESC mysql.tidb_mlog_purge_hist;
```

## 字段

| 字段 | 类型 | 说明 |
| :-- | :-- | :-- |
| `PURGE_JOB_ID` | `BIGINT UNSIGNED` | 清理任务的 ID。 |
| `MLOG_ID` | `BIGINT` | 物化视图日志的 ID。 |
| `BASE_TABLE_SCHEMA` | `VARCHAR(64)` | 物化视图日志对应基表所在的数据库名称。 |
| `BASE_TABLE_NAME` | `VARCHAR(64)` | 物化视图日志对应基表的名称。 |
| `PURGE_METHOD` | `VARCHAR(32)` | 清理物化视图日志所用的方法。 |
| `PURGE_START_TIME` | `DATETIME(6)` | 清理任务的开始时间。 |
| `PURGE_END_TIME` | `DATETIME(6)` | 清理任务的结束时间。 |
| `PURGE_DURATION_SEC` | `DECIMAL(18,6)` | 清理耗时，单位为秒。 |
| `PURGE_ROWS` | `BIGINT` | 任务清理的行数。 |
| `PURGE_STATUS` | `VARCHAR(16)` | 清理任务的状态。 |
| `PURGE_CUTOFF_TSO` | `BIGINT UNSIGNED` | 清理任务使用的截止时间戳。 |
| `PURGE_FAILED_REASON` | `TEXT` | 清理任务失败的原因。 |
| `CANCEL_REQUEST_TIME` | `DATETIME(6)` | 发起取消清理任务请求的时间。 |
| `CANCEL_REQUESTED_BY` | `VARCHAR(512)` | 请求取消任务的用户或会话。 |
| `LAST_HEARTBEAT_TIME` | `DATETIME(6)` | 清理任务最近一次心跳的时间。 |

## 历史记录保留策略

[`tidb_mlog_purge_hist_time`](/system-variables.md#tidb_mlog_purge_hist_time) 控制清理历史记录的保留时间，默认值为 `168` 小时（7 天）。TiDB 会定期删除已停止运行任务的过期记录。

当该表超过 1,000,000 行时，清理过程还会删除最早的非运行中任务记录，因此记录可能在配置的保留时间到期前被删除。这些设置控制任务历史记录的保留时间。要清理物化视图日志数据，请使用 [`PURGE MATERIALIZED VIEW LOG`](/sql-statements/sql-statement-purge-materialized-view-log.md) 或配置清理计划。

## 示例

使用以下语句查询最近的物化视图日志清理任务：

```sql
SELECT *
FROM mysql.tidb_mlog_purge_hist
ORDER BY PURGE_START_TIME DESC;
```

## 另请参阅

- [物化视图](/materialized-views.md)
- [`PURGE MATERIALIZED VIEW LOG`](/sql-statements/sql-statement-purge-materialized-view-log.md)
- [`CANCEL MATERIALIZED VIEW LOG PURGE JOB`](/sql-statements/sql-statement-cancel-materialized-view-log-purge-job.md)
- [`mysql.tidb_mview_refresh_hist`](/mysql-schema/mysql-schema-tidb-mview-refresh-hist.md)
