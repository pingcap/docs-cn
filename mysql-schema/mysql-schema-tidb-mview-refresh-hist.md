---
title: mysql.tidb_mview_refresh_hist
summary: 了解 `mysql` 数据库中的物化视图刷新历史记录表。
---

# `mysql.tidb_mview_refresh_hist`

`mysql.tidb_mview_refresh_hist` 表存储物化视图的刷新历史记录。你可以查询此表，查看刷新任务、任务耗时和状态、刷新行数以及失败信息。

使用以下 SQL 语句查看表结构：

```sql
DESC mysql.tidb_mview_refresh_hist;
```

## 字段

| 字段 | 类型 | 说明 |
| :-- | :-- | :-- |
| `REFRESH_JOB_ID` | `BIGINT UNSIGNED` | 刷新任务的 ID。 |
| `MVIEW_ID` | `BIGINT` | 物化视图的 ID。 |
| `MVIEW_SCHEMA` | `VARCHAR(64)` | 物化视图所在的数据库名称。 |
| `MVIEW_NAME` | `VARCHAR(64)` | 物化视图的名称。 |
| `REFRESH_METHOD` | `VARCHAR(32)` | 刷新物化视图所用的方法。 |
| `REFRESH_START_TIME` | `DATETIME(6)` | 刷新任务的开始时间。 |
| `REFRESH_END_TIME` | `DATETIME(6)` | 刷新任务的结束时间。 |
| `REFRESH_DURATION_SEC` | `DECIMAL(18,6)` | 刷新耗时，单位为秒。 |
| `REFRESH_SCHEDULE_DURATION_SEC` | `DECIMAL(18,6)` | 刷新任务等待刷新调度器调度或由调度器处理的时间，单位为秒。 |
| `REFRESH_STATUS` | `VARCHAR(16)` | 刷新任务的状态。 |
| `REFRESH_ROWS` | `BIGINT` | 任务刷新的行数。 |
| `REFRESH_READ_TSO` | `BIGINT UNSIGNED` | 刷新任务使用的读取时间戳。 |
| `REFRESH_COMMIT_TSO` | `BIGINT UNSIGNED` | 刷新任务的提交时间戳。 |
| `REFRESH_FAILED_REASON` | `TEXT` | 刷新任务失败的原因。 |
| `CANCEL_REQUEST_TIME` | `DATETIME(6)` | 发起取消刷新任务请求的时间。 |
| `CANCEL_REQUESTED_BY` | `VARCHAR(512)` | 请求取消任务的用户或会话。 |
| `LAST_HEARTBEAT_TIME` | `DATETIME(6)` | 刷新任务最近一次心跳的时间。 |

## 历史记录保留策略

[`tidb_mview_refresh_hist_time`](/system-variables.md#tidb_mview_refresh_hist_time) 控制刷新历史记录的保留时间，默认值为 `168` 小时（7 天）。TiDB 会定期删除已停止运行任务的过期记录。

当该表超过 1,000,000 行时，清理过程还会删除最早的非运行中任务记录，因此记录可能在配置的保留时间到期前被删除。

## 示例

使用以下语句查询最近的物化视图刷新任务：

```sql
SELECT *
FROM mysql.tidb_mview_refresh_hist
ORDER BY REFRESH_START_TIME DESC;
```

## 另请参阅

- [物化视图](/materialized-views.md)
- [`REFRESH MATERIALIZED VIEW`](/sql-statements/sql-statement-refresh-materialized-view.md)
- [`CANCEL MATERIALIZED VIEW REFRESH JOB`](/sql-statements/sql-statement-cancel-materialized-view-refresh-job.md)
- [`mysql.tidb_mlog_purge_hist`](/mysql-schema/mysql-schema-tidb-mlog-purge-hist.md)
