---
title: TiDB 悲观事务模式
summary: 了解 TiDB 的悲观事务模式。
aliases: ['/docs-cn/dev/pessimistic-transaction/','/docs-cn/dev/reference/transactions/transaction-pessimistic/']
---

# TiDB 悲观事务模式

为了使 TiDB 的使用方式更加贴近传统数据库，降低用户迁移的成本，TiDB 自 v3.0 版本开始在乐观事务模型的基础上支持了悲观事务模式。本文将介绍 TiDB 悲观事务的相关特性。

> **注意：**
>
> 自 v3.0.8 开始，新创建的 TiDB 集群默认使用悲观事务模式。但如果从 v3.0.7 版本及之前创建的集群升级到 >= v3.0.8 的版本，则不会改变默认的事务模式，即**只有新创建的集群才会默认使用悲观事务模式**。

## 事务模式的修改方法

你可以使用 [`tidb_txn_mode`](/system-variables.md#tidb_txn_mode) 系统变量设置事务模式。执行以下命令，即可使整个集群中所有新创建 session 执行的所有显示事务（即非 autocommit 的事务）进入悲观事务模式：

{{< copyable "sql" >}}

```sql
SET GLOBAL tidb_txn_mode = 'pessimistic';
```

除此之外，还可以执行以下 SQL 语句显式地开启悲观事务：

{{< copyable "sql" >}}

```sql
BEGIN PESSIMISTIC;
```

{{< copyable "sql" >}}

```
BEGIN /*T! PESSIMISTIC */;
```

`BEGIN PESSIMISTIC;` 和 `BEGIN OPTIMISTIC;` 等语句的优先级高于 `tidb_txn_mode` 系统变量。使用这两个语句开启的事务，会忽略系统变量，从而支持悲观、乐观事务混合使用。

## 悲观事务模式的行为

悲观事务的行为和 MySQL 基本一致（不一致之处详见[和 MySQL InnoDB 的差异](#和-mysql-innodb-的差异)）：

- 悲观事务中引入快照读和当前读的概念：

    - 快照读是一种不加锁读。普通 `SELECT` 在可重复读隔离级别下读取事务开始时已提交的数据，在读已提交隔离级别下读取语句开始时已提交的数据。
    - 当前读是一种加锁读，读取最新已提交的数据。`UPDATE`、`DELETE`、`INSERT`、`SELECT ... FOR UPDATE` 和启用[共享锁读](#共享锁读)后的 `SELECT ... FOR SHARE` 都使用当前读。

    以下示例是对快照读和当前读的详细说明：

    | session 1 | session 2 | session 3 |
    | :----| :---- | :---- |
    | CREATE TABLE t (a INT); |  |  |
    | INSERT INTO T VALUES(1); |  |  |
    | BEGIN PESSIMISTIC; |  |
    | UPDATE t SET a = a + 1; |  |  |
    |  | BEGIN PESSIMISTIC; |  |
    |  | SELECT * FROM t;  -- 使用快照读，读取本事务开始前已提交的版本，返回(a=1) |  |
    |  |  | BEGIN PESSIMISTIC;
    |  |  | SELECT * FROM t FOR UPDATE; -- 使用当前读，等锁 |
    | COMMIT; -- 释放锁，session 3 的 SELECT FOR UPDATE 操作获得锁，使用当前读，读到最新已提交的版本 (a=2) |  |  |
    |  | SELECT * FROM t; -- 使用快照读，读取本事务开始前已提交的版本，返回(a=1) |  |

- 悲观锁在事务提交或回滚时释放。其他事务可以通过快照读读取已加锁的行。如果其他事务请求的锁与已有的锁冲突，则需要等待持锁事务释放锁。

- 需要检查唯一性约束的悲观锁可以通过设置系统变量 [`tidb_constraint_check_in_place_pessimistic`](/system-variables.md#tidb_constraint_check_in_place_pessimistic-从-v630-版本开始引入) 控制是否跳过，详见[约束](/constraints.md#悲观事务)。

- 如果多个事务相互等待对方释放锁，TiDB 会检测到死锁。对于无法自动重试的死锁，TiDB 会回滚其中一个事务并返回错误 `1213`。详情见 [`DEADLOCKS` 表](/information-schema/information-schema-deadlocks.md)。

- 通过 `innodb_lock_wait_timeout` 变量，设置事务等锁的超时时间（默认值为 `50`，单位为秒）。等锁超时后返回兼容 MySQL 的错误码 `1205`。如果多个事务同时等待同一个锁释放，会大致按照事务 `start ts` 顺序获取锁。

- 乐观事务和悲观事务可以共存，事务可以任意指定使用乐观模式或悲观模式来执行。

- `FOR UPDATE NOWAIT` 和启用[共享锁读](#共享锁读)后的 `FOR SHARE NOWAIT` 在遇到锁冲突时立即返回错误 `3572`。

- 如果 `Point Get` 和 `Batch Point Get` 算子没有读到数据，TiDB 依然会对给定的主键或唯一键加锁。其他事务要写入同一个键或获取与该锁冲突的锁时，需要等待。

    > **注意：**
    >
    > 此行为仅适用于[可重复读 (Repeatable Read)](/transaction-isolation-levels.md#可重复读隔离级别-repeatable-read) 隔离级别。在[读已提交 (Read Committed)](/transaction-isolation-levels.md#读已提交隔离级别-read-committed) 隔离级别下，`Point Get` 和 `Batch Point Get` 算子不会对不存在的键加锁。

- 支持 `FOR UPDATE OF TABLES` 语法，对于存在多表 join 的语句，只对 `OF TABLES` 中包含的表关联的行进行悲观锁加锁操作。

## 共享锁读

在 TiDB Classic 的悲观事务中，你可以使用 `SELECT ... FOR SHARE` 或 `SELECT ... LOCK IN SHARE MODE` 对读取的行加共享锁。多个事务可以同时持有同一行的共享锁，其他事务要修改该行则需要等锁。启用前，请确认集群满足[升级要求](/system-variables.md#tidb_enable_select_for_share)。

### 启用共享锁读

共享锁读默认关闭。要为当前会话启用共享锁读，请在事务开始前执行以下语句：

{{< copyable "sql" >}}

```sql
SET SESSION tidb_enable_select_for_share = ON;
```

### 使用条件和限制

- 使用 `BEGIN PESSIMISTIC` 开启悲观事务，或将 `tidb_txn_mode` 设为 `'pessimistic'` 后开启事务。开启自动提交且未显式开启事务时，单独执行 `SELECT ... FOR SHARE` 不会对行加锁。
- 共享锁读支持 `REPEATABLE READ` 和 `READ COMMITTED` 隔离级别。在显式乐观事务中，或在跳过隔离级别检查后使用 `SERIALIZABLE` 的悲观事务中，执行共享锁读会返回错误 `1235`。
- 共享锁读只需要 `SELECT` 权限。使用 `FOR UPDATE` 或通过 [`tidb_enable_shared_lock_promotion`](/system-variables.md#tidb_enable_shared_lock_promotion-从-v830-版本开始引入) 将 `FOR SHARE` 视为 `FOR UPDATE` 时，还需对要加锁的表具有 `UPDATE`、`DELETE` 或 `LOCK TABLES` 权限之一。
- 如果目标数据库已通过 `ALTER DATABASE ... READ ONLY = 1` 设为只读，受只读限制的用户执行加锁读时会收到错误 `3989`。
- 事务获取共享锁后，TiDB 会对该事务禁用公平锁、一阶段提交 (1PC) 和异步提交 (Async Commit)。Pipelined DML 不支持共享锁。

### 共享锁的获取和升级

在访问路径和隔离级别相同的情况下，`FOR SHARE` 与 `FOR UPDATE` 锁定相同的行。`LOCK IN SHARE MODE` 等同于不带其他选项的 `FOR SHARE`。如果持有共享锁的事务随后更新该行或对该行执行 `SELECT ... FOR UPDATE`，TiDB 会尝试将共享锁升级为排他锁。

假设表 `t` 的主键为 `id`，且存在 `id = 1` 的行。在两个会话中分别启用共享锁读后，按下表从上到下的顺序执行语句：

| 会话 A | 会话 B | 执行结果 |
| --- | --- | --- |
| `BEGIN PESSIMISTIC;` | `BEGIN PESSIMISTIC;` | 两个事务均已开启。 |
| `SELECT * FROM t WHERE id = 1 FOR SHARE;` | | 事务 A 获取共享锁。 |
| | `SELECT * FROM t WHERE id = 1 LOCK IN SHARE MODE;` | 事务 B 也获取同一行的共享锁。 |
| `SELECT * FROM t WHERE id = 1 FOR UPDATE;` | | 事务 A 请求将共享锁升级为排他锁，等待事务 B 释放共享锁。 |
| | `COMMIT;` | 事务 B 释放共享锁，事务 A 获得排他锁，查询返回结果。 |
| `COMMIT;` | | 事务 A 释放排他锁。 |

如果事务 B 在事务 A 等待升级时也对同一行执行 `SELECT ... FOR UPDATE` 或修改该行，TiDB 会回滚事务 B 并返回[死锁错误 `1213`](/information-schema/information-schema-deadlocks.md#共享锁升级冲突)。如果 TiDB 在升级锁时发现共享锁已丢失，会回滚请求升级的事务并返回[错误 `9015`](/error-codes.md)。遇到这两种错误时，应用程序需要重试整个事务。

要查看正在等待升级的事务和阻塞它的事务，请参阅[排查共享锁升级冲突](/troubleshoot-lock-conflicts.md#共享锁升级冲突)。

## 和 MySQL InnoDB 的差异

1. 有些 `WHERE` 子句中使用了 range，TiDB 在执行这类 DML 语句和 `SELECT FOR UPDATE` 语句时，不会阻塞 range 内并发的 DML 语句的执行。

    举例：

    ```sql
    CREATE TABLE t1 (
     id INT NOT NULL PRIMARY KEY,
     pad1 VARCHAR(100)
    );
    INSERT INTO t1 (id) VALUES (1),(5),(10);
    ```

    ```sql
    BEGIN /*T! PESSIMISTIC */;
    SELECT * FROM t1 WHERE id BETWEEN 1 AND 10 FOR UPDATE;
    ```

    ```sql
    BEGIN /*T! PESSIMISTIC */;
    INSERT INTO t1 (id) VALUES (6); -- 仅 MySQL 中出现阻塞。
    UPDATE t1 SET pad1='new value' WHERE id = 5; -- MySQL 和 TiDB 处于等待阻塞状态。
    ```

    产生这一行为是因为 TiDB 当前不支持 _gap locking_（间隙锁）。

2. 默认情况下，使用 `FOR SHARE` 或 `LOCK IN SHARE MODE` 会报错。要使用[共享锁读](#共享锁读)，请启用 [`tidb_enable_select_for_share`](/system-variables.md#tidb_enable_select_for_share)。

3. DDL 可能会导致悲观事务提交失败。

    MySQL 在执行 DDL 语句时，会被正在执行的事务阻塞住，而在 TiDB 中 DDL 操作会成功，造成悲观事务提交失败：`ERROR 1105 (HY000): Information schema is changed. [try again later]`。TiDB 事务执行过程中并发执行 `TRUNCATE TABLE` 语句，可能会导致事务报错 `table doesn't exist`。

4. `START TRANSACTION WITH CONSISTENT SNAPSHOT` 之后，MySQL 仍然可以读取到之后在其他事务创建的表，而 TiDB 不能。

5. autocommit 事务优先采用乐观事务提交。
    
    使用悲观事务模式时，autocommit 事务首先尝试使用开销更小的乐观事务模式提交。如果发生了写冲突，重试时才会使用悲观事务提交。所以 `tidb_retry_limit = 0` 时，autocommit 事务遇到写冲突仍会报 `Write Conflict` 错误。

    开启自动提交且未显式开启事务时，单独执行 `SELECT ... FOR UPDATE` 或 `SELECT ... FOR SHARE` 不会等锁。

6. TiDB 不会自动锁定语句中嵌入的 `SELECT`（如 `INSERT ... SELECT`、`UPDATE`、`DELETE` 或加锁 `SELECT` 中的子查询）所读取的行。要锁定这些行，请在内层 `SELECT` 中指定加锁子句。

7. 垃圾回收 (GC) 不会影响到正在执行的事务，但悲观事务的执行时间仍有上限，默认为 1 小时，可通过 TiDB 配置文件 `[performance]` 类别下的 `max-txn-ttl` 修改。

## 隔离级别

TiDB 在悲观事务模式下支持了 2 种隔离级别：

1. 默认使用与 MySQL 行为相同的[可重复读隔离级别 (Repeatable Read)](/transaction-isolation-levels.md#可重复读隔离级别-repeatable-read)。

    > **注意：**
    >
    > 在这种隔离级别下，DML 操作会基于已提交的最新数据来执行，行为与 MySQL 相同，但与 TiDB 乐观事务不同，请参考[与 MySQL 可重复读隔离级别的区别](/transaction-isolation-levels.md#与-mysql-可重复读隔离级别的区别)。

2. 使用 [`SET TRANSACTION`](/sql-statements/sql-statement-set-transaction.md) 语句可将隔离级别设置为[读已提交隔离级别 (Read Committed)](/transaction-isolation-levels.md#读已提交隔离级别-read-committed)。

## 悲观事务提交流程

TiDB 悲观锁复用了乐观锁的两阶段提交逻辑，重点在 DML 执行时做了改造。

```mermaid
---
config:
  themeCSS: |
    /* workaround for https://github.com/mermaid-js/mermaid/issues/523 */
    /* mark the two "Lock" arrows as red, by restyling the dashed arrows */
    line.messageLine1 {
        stroke: #d32f2f;
        stroke-dasharray: none !important;
    }
    /* make sure the arrow heads inherit the stroke color (another bug in mermaid) */
    #arrowhead path {
        fill: context-stroke;
        stroke: context-stroke;
    }
---
sequenceDiagram
    participant Client
    participant TiDB
    participant TiKV

    Client->>TiDB: BEGIN
    rect rgba(255, 0, 0, 0.08)
        Client->>TiDB: DML
        TiDB-->>TiKV: Lock
        TiDB-->>TiKV: Lock
    end
    rect rgba(0, 0, 0, 0.04)
        Client->>TiDB: COMMIT
        TiDB->>TiKV: Prewrite
        TiDB->>TiKV: Commit
    end
```

在两阶段提交之前增加了 Acquire Pessimistic Lock 阶段，简要步骤如下。

1. （同乐观锁）TiDB 收到来自客户端的 begin 请求，获取当前时间戳作为本事务的 StartTS。
2. TiDB 收到来自客户端的更新数据的请求：TiDB 向 TiKV 发起加悲观锁请求，该锁持久化到 TiKV。
3. （同乐观锁）客户端发起 commit，TiDB 开始执行与乐观锁一样的两阶段提交。

```mermaid
---
title: Pessimistic Transaction in TiDB
---
sequenceDiagram
    participant client
    participant TiDB
    participant PD
    participant TiKV

    client->>TiDB: begin
    TiDB->>PD: get ts as start_ts
    loop execute SQL
        rect rgba(0, 0, 0, 0.04)
            alt do read
                TiDB->>TiKV: get data from TiKV with start_ts
                TiDB->>client: return read result
            else do write
                rect rgba(255, 0, 0, 0.08)
                    loop if has write conflict
                        TiDB->>PD: get ts as for_update_ts
                        TiDB->>TiDB: write in cache
                        TiDB->>TiKV: acquire pessimistic locks parallelly
                    end
                end
                TiDB->>client: return write result
            end
        end
    end
    client->>TiDB: commit
    opt start 2PC
        rect rgba(0, 0, 0, 0.04)
            par prewrite
                TiDB->>TiKV: prewrite each key in cache with start_ts parallelly
            end
        end
        rect rgba(0, 0, 0, 0.04)
            par commit
                TiDB->>PD: get ts as commit_ts
                TiDB->>TiKV: commit primary_key with commit_ts first
                TiDB->>client: success
                TiDB->>TiKV: commit each secondary_key with commit_ts parallelly
            end
        end
    end
```

相关细节本节不再赘述，详情可阅读 [TiDB 悲观锁实现原理](https://pingkai.cn/tidbcommunity/blog/7730ed79)。

## Pipelined 加锁流程

加悲观锁需要向 TiKV 写入数据，要经过 Raft 提交并 apply 后才能返回，相比于乐观事务，不可避免的会增加部分延迟。为了降低加锁的开销，TiKV 实现了 pipelined 加锁流程：当数据满足加锁要求时，TiKV 立刻通知 TiDB 执行后面的请求，并异步写入悲观锁，从而降低大部分延迟，显著提升悲观事务的性能。但当 TiKV 出现网络隔离或者节点宕机时，悲观锁异步写入有可能失败，从而产生以下影响：

* 无法阻塞修改相同数据的其他事务。如果业务逻辑依赖加锁或等锁机制，业务逻辑的正确性将受到影响。

* 有较低概率导致事务提交失败，但不会影响事务正确性。

如果业务逻辑依赖加锁或等锁机制，或者即使在集群异常情况下也要尽可能保证事务提交的成功率，应关闭 pipelined 加锁功能。

```mermaid
---
title: pipelined pessimistic lock
---
sequenceDiagram
    participant Client
    participant TiDB
    participant TiKV1
    participant TiKV2
    participant TiKV3

    loop
        Client->>TiDB: DML
        TiDB->>TiKV1: Acquire pessimistic locks
        TiKV1->>TiDB: OK
        TiKV1--)TiKV2: Log replication
        TiKV1--)TiKV3: Log replication
    end
```

该功能默认开启，可修改 TiKV 配置关闭：

```toml
[pessimistic-txn]
pipelined = false
```

若集群是 v4.0.9 及以上版本，也可通过[在线修改 TiKV 配置](/dynamic-config.md#在线修改-tikv-配置)功能动态关闭该功能：

{{< copyable "sql" >}}

```sql
set config tikv pessimistic-txn.pipelined='false';
```

## 内存悲观锁

TiKV 在 v6.0.0 中引入了内存悲观锁功能。开启内存悲观锁功能后，悲观锁通常只会被存储在 Region leader 的内存中，而不会将锁持久化到磁盘，也不会通过 Raft 协议将锁同步到其他副本，因此可以大大降低悲观事务加锁的开销，提升悲观事务的吞吐并降低延迟。

当内存悲观锁占用的内存达到 [Region](/tikv-configuration-file.md#in-memory-peer-size-limit-从-v840-版本开始引入) 或 [TiKV 节点](/tikv-configuration-file.md#in-memory-instance-size-limit-从-v840-版本开始引入)的阈值时，加悲观锁会回退为使用 [pipelined 加锁流程](#pipelined-加锁流程)。当 Region 发生合并或 leader 迁移时，为避免悲观锁丢失，TiKV 会将内存悲观锁写入磁盘并同步到其他副本。

内存悲观锁实现了和 [pipelined 加锁](#pipelined-加锁流程)类似的表现，即集群无异常时不影响加锁表现，但当 TiKV 出现网络隔离或者节点宕机时，事务加的悲观锁可能丢失。

如果业务逻辑依赖加锁或等锁机制，或者即使在集群异常情况下也要尽可能保证事务提交的成功率，应**关闭**内存悲观锁功能。

该功能默认开启。如要关闭，可修改 TiKV 配置：

```toml
[pessimistic-txn]
in-memory = false
```

也可通过[在线修改 TiKV 配置](/dynamic-config.md#在线修改-tikv-配置)功能动态关闭该功能：

{{< copyable "sql" >}}

```sql
set config tikv pessimistic-txn.in-memory='false';
```

从 v8.4.0 开始，你可以通过 [`pessimistic-txn.in-memory-peer-size-limit`](/tikv-configuration-file.md#in-memory-peer-size-limit-从-v840-版本开始引入) 或 [`pessimistic-txn.in-memory-instance-size-limit`](/tikv-configuration-file.md#in-memory-instance-size-limit-从-v840-版本开始引入) 配置项修改 Region 或 TiKV 节点内存悲观锁的内存使用上限：

```toml
[pessimistic-txn]
in-memory-peer-size-limit = "512KiB"
in-memory-instance-size-limit = "100MiB"
```

也可通过[在线修改 TiKV 配置](/dynamic-config.md#在线修改-tikv-配置)功能动态调整：

```sql
SET CONFIG tikv `pessimistic-txn.in-memory-peer-size-limit`="512KiB";
SET CONFIG tikv `pessimistic-txn.in-memory-instance-size-limit`="100MiB";
```
