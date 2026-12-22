---
title: 脱敏策略
summary: 了解如何在 TiDB 中使用列脱敏策略来控制敏感查询结果、管理脱敏规则以及限制数据复制。
---

# 脱敏策略

脱敏策略用于控制敏感列值在查询结果中的显示方式。你可以将某个值替换为完全脱敏后的值、保留选定字符、返回 `NULL`，或对日期组件进行脱敏。策略还可以根据当前用户或活跃角色来决定是否返回原始值。

从 TiDB v8.5.9 和 v9.0.0 开始支持脱敏策略。

脱敏不会修改已存储的数据。TiDB 会在生成查询结果时应用策略，而普通的过滤、连接、分组和排序仍然使用原始值。对于多个应用共享同一个数据库的场景，可以使用脱敏策略来限制电话号码、标识符以及其他敏感字段的暴露。

> **Warning**
>
> 脱敏策略不能替代访问权限控制，也不会对数据进行加密。用户仍然可以基于原始值进行过滤和排序，并且某些写入语句仍可复制原始值。若要限制在 `INSERT ... SELECT`、`UPDATE` 和 `DELETE` 语句中读取受保护列，请配置 [`RESTRICT ON`](#restrict-operations-that-read-protected-columns)。仅授予每个用户完成其工作所需的最小权限。

## 前提条件和权限

策略适用于持久化基表中的列。临时表、系统表、视图、序列和生成列都不能作为策略目标。你可以查询基于带有脱敏策略的表创建的视图；底层列上的策略仍然会生效。

要管理策略，你需要拥有目标表的 `ALTER` 权限，以及相应的全局[动态权限](/privilege-management.md#dynamic-privileges)：

| 操作 | 动态权限 |
| --- | --- |
| 使用 `CREATE MASKING POLICY` 或 `ALTER TABLE ... ADD MASKING POLICY` 创建策略 | `CREATE MASKING POLICY` |
| 使用 `CREATE OR REPLACE MASKING POLICY` 替换策略 | 同时需要 `CREATE MASKING POLICY` 和 `ALTER MASKING POLICY` |
| 修改表达式或限制条件，或启用/禁用策略 | `ALTER MASKING POLICY` |
| 删除策略 | `DROP MASKING POLICY` |

例如，向现有管理员账户授予策略管理权限：

```sql
GRANT CREATE MASKING POLICY ON *.* TO 'security_admin'@'%';
GRANT ALTER MASKING POLICY ON *.* TO 'security_admin'@'%';
GRANT DROP MASKING POLICY ON *.* TO 'security_admin'@'%';
GRANT ALTER ON app.contacts TO 'security_admin'@'%';
```

`SUPER` 权限也可以满足这些动态权限检查。策略管理权限并不会让用户在查询数据时绕过脱敏。用户最终看到什么值，取决于策略表达式。普通查询权限（例如 `SELECT`）仍然是必需的。

## 创建并使用脱敏策略

以下示例允许审计员读取完整电话号码，而对其他用户隐藏中间数字。

1. 以管理员身份创建一个表和两个账户。执行以下语句前，请先替换密码占位符。

    ```sql
    CREATE DATABASE masking_demo;
    CREATE TABLE masking_demo.contacts (
        id INT PRIMARY KEY,
        name VARCHAR(50),
        phone VARCHAR(20)
    );
    INSERT INTO masking_demo.contacts VALUES
        (1, 'Alice', '13812345678'),
        (2, 'Bob', '13987654321');

    CREATE USER 'masking_reader'@'%' IDENTIFIED BY '<reader-password>';
    CREATE USER 'masking_auditor'@'%' IDENTIFIED BY '<auditor-password>';
    GRANT SELECT ON masking_demo.contacts TO 'masking_reader'@'%';
    GRANT SELECT ON masking_demo.contacts TO 'masking_auditor'@'%';
    ```

2. 使用 [CREATE MASKING POLICY](/sql-statements/sql-statement-create-masking-policy.md) 在 `phone` 列上创建策略。

    ```sql
    CREATE MASKING POLICY mask_phone
      ON masking_demo.contacts (phone)
      AS CASE
           WHEN CURRENT_USER() = 'masking_auditor@%' THEN phone
           ELSE MASK_PARTIAL(phone, 3, 4, '*')
         END
      RESTRICT ON (INSERT_INTO_SELECT, UPDATE_SELECT, DELETE_SELECT)
      ENABLE;
    ```

    `CURRENT_USER()` 用于标识已认证的账户，包括其主机部分。对于你希望豁免的账户，请使用 `SELECT CURRENT_USER()` 返回的值。除非在表达式中显式豁免管理员，否则该策略同样会对管理员的结果进行脱敏。

3. 以 `masking_reader` 身份连接并查询受保护列：

    ```sql
    SELECT id, phone
    FROM masking_demo.contacts
    ORDER BY id;
    ```

    ```text
    +----+-------------+
    | id | phone       |
    +----+-------------+
    |  1 | 138****5678 |
    |  2 | 139****4321 |
    +----+-------------+
    ```

    谓词仍然会匹配原始电话号码，而结果表达式使用的是脱敏后的值：

    ```sql
    SELECT phone, CONCAT(phone, '!') AS phone_with_suffix
    FROM masking_demo.contacts
    WHERE phone = '13812345678';
    ```

    ```text
    +-------------+-------------------+
    | phone       | phone_with_suffix |
    +-------------+-------------------+
    | 138****5678 | 138****5678!      |
    +-------------+-------------------+
    ```

4. 以 `masking_auditor` 身份连接并运行相同的查询。`phone` 列会返回其原始值，例如 `13812345678`。

对于基于角色的条件，可在表达式中使用 [`CURRENT_ROLE()`](/functions-and-operators/information-functions.md#current_role)，并通过 [`SET ROLE`](/sql-statements/sql-statement-set-role.md) 激活目标角色。该函数返回的是当前活跃角色，而不是所有已授权角色。角色切换成功后，会对后续查询生效，包括预处理语句。

## 管理脱敏策略

### 创建或替换脱敏策略

使用 [CREATE MASKING POLICY](/sql-statements/sql-statement-create-masking-policy.md) 或 [ALTER TABLE ... MASKING POLICY](/sql-statements/sql-statement-alter-table-masking-policy.md) 创建策略。若要替换现有策略的完整定义，请对相同的策略名称和列使用 `CREATE OR REPLACE MASKING POLICY`。

### 修改脱敏策略

使用 [ALTER TABLE ... MASKING POLICY](/sql-statements/sql-statement-alter-table-masking-policy.md) 修改表达式、修改限制条件，或启用/禁用策略。例如，若要对 `masking_auditor` 之外的用户完全隐藏电话号码，可按如下方式修改表达式。

```sql
ALTER TABLE masking_demo.contacts
  MODIFY MASKING POLICY mask_phone
  SET EXPRESSION = CASE
    WHEN CURRENT_USER() = 'masking_auditor@%' THEN phone
    ELSE MASK_FULL(phone)
  END;
```

若要移除操作限制，同时保留结果脱敏功能，请使用 `SET RESTRICT ON NONE`。

```sql
ALTER TABLE masking_demo.contacts
  MODIFY MASKING POLICY mask_phone SET RESTRICT ON NONE;
```

### 查看或删除脱敏策略

使用 [SHOW MASKING POLICIES](/sql-statements/sql-statement-show-masking-policies.md) 查看策略定义。[`SHOW CREATE TABLE`](/sql-statements/sql-statement-show-create-table.md#masking-policy-annotations) 也会以列注释的形式显示策略名称和状态。

```sql
SHOW MASKING POLICIES FOR masking_demo.contacts;
SHOW MASKING POLICIES FOR masking_demo.contacts WHERE column_name = 'phone';
SHOW CREATE TABLE masking_demo.contacts;
```

若要删除策略并停止对该列进行脱敏，请使用 `ALTER TABLE ... DROP MASKING POLICY`。

```sql
ALTER TABLE masking_demo.contacts DROP MASKING POLICY mask_phone;
```

删除受保护的列、表或数据库时，会同时删除关联的策略。重命名表或列时，会保留其策略绑定，并更新已存储的名称和列引用。`TRUNCATE TABLE` 会保留被截断表上的策略。

## 脱敏函数

使用 `MASK_FULL()` 替换整个值，使用 `MASK_PARTIAL()` 保留字符串的一部分，使用 `MASK_NULL()` 返回 `NULL`，或使用 `MASK_DATE()` 替换日期组件。有关语法和支持的输入类型，请参见[脱敏函数](/functions-and-operators/masking-functions.md)。

## 限制读取受保护列的操作

`RESTRICT ON` 可防止在当前会话未被豁免于脱敏时，选定操作使用受保护的源值。如果未启用 `UPDATE_SELECT`，诸如 `UPDATE t SET other_column = protected_column` 这样的直接赋值仍可能复制原始值。对于启用了策略且未被豁免的会话，普通的 `INSERT INTO dst SELECT protected_column FROM src` 会写入脱敏后的值；而 `INSERT_INTO_SELECT` 则会直接拒绝对受保护源列的读取。

| 操作 | 作用范围 |
| --- | --- |
| `INSERT_INTO_SELECT` | 在 `INSERT ... SELECT` 中读取受保护的源列 |
| `UPDATE_SELECT` | 在 `UPDATE` 中，引用受保护源列的子查询、派生表、视图或 CTE 的输出，以及复制或基于受保护源列计算值的赋值 |
| `DELETE_SELECT` | 在 `DELETE` 中，引用受保护源列的子查询、派生表、视图或 CTE 的输出 |
| `CTAS` | 为 `CREATE TABLE ... SELECT` 预留。TiDB 不支持该 SQL 语句。 |
| `NONE` | 不限制任何操作；默认值 |

你可以在括号中指定一个或多个操作名，或使用 `RESTRICT ON NONE` 清除这些限制。

要使用[创建并使用脱敏策略](#create-and-use-a-masking-policy)中的策略来尝试 `INSERT_INTO_SELECT`，请先创建一个目标表，并授予读取用户向该表写入的权限。请以管理员身份执行以下语句：

```sql
CREATE TABLE masking_demo.phone_copy (phone VARCHAR(20));
GRANT INSERT ON masking_demo.phone_copy TO 'masking_reader'@'%';
```

在启用 `mask_phone` 且限制 `INSERT_INTO_SELECT` 后，以 `masking_reader` 身份连接，并尝试复制受保护列：

```sql
INSERT INTO masking_demo.phone_copy (phone)
SELECT phone FROM masking_demo.contacts;
```

```text
ERROR 8278 (HY000): Access to masked column 'phone' is blocked by the masking policy RESTRICT ON setting. Contact the policy administrator to check the expression and current user or role.
```

对于受限制的操作，TiDB 会计算与会话常量相关的用户或角色条件，并且仅当最终得到的策略表达式为原始列时才允许访问。若表达式依赖于数据，或是 TiDB 无法确认其返回原始列的其他表达式，则不会被授予权限执行该操作。

`UPDATE_SELECT` 还涵盖以下情况：如 `UPDATE t SET other_column = phone` 这样的直接赋值、联表更新中的赋值，以及 `INSERT ... ON DUPLICATE KEY UPDATE` 中读取现有行受保护列的赋值。将列直接赋值给自身（例如 `SET phone = phone`）是允许的；基于该列计算新值（例如 `SET phone = UPPER(phone)`）则会受到限制。

对于直接读取基础表的场景，赋值检查不会阻止 `WHERE` 或 `JOIN ... ON` 中的比较。对于子查询、派生表、视图和 CTE 的输出，TiDB 会在 `UPDATE_SELECT` 或 `DELETE_SELECT` 下分别进行检查。

## 查询行为和限制

脱敏策略采用 **AT RESULT** 语义：

- 普通的 `WHERE`、`JOIN`、`GROUP BY`、`HAVING` 和 `ORDER BY` 处理使用原始值。分组和去重发生在结果脱敏之前，因此不同的原始值在不同结果行中可能显示为相同的脱敏值。
- 诸如 `CONCAT(phone, '!')` 这样的结果表达式，会在过滤和排序之后，基于脱敏后的列值进行计算。
- 在谓词中使用的标量子查询、`IN` 子查询或量化比较子查询，可能会将脱敏后的输出暴露给外层比较。这与直接对基础列使用谓词不同。谓词子查询中的 `MIN` 和 `MAX` 输出会保留其原始聚合值。不受支持的谓词输出形状也可能保留原始值；不要将谓词子查询作为访问控制边界。
- 快照读和 stale read 使用读时间戳对应时刻的策略状态。若读取的是策略创建之前的数据，则该读取不会受到该策略保护。

以下限制适用：

- 支持的策略目标类型包括字符和二进制字符串、`TEXT` 和 `BLOB` 系列、整数型、浮点型和 decimal 类型，以及 `DATE`、`TIME`、`DATETIME`、`TIMESTAMP` 和 `YEAR`。其他类型（如 `JSON`）不受支持。关于各个函数的输入类型，请参见[脱敏函数](/functions-and-operators/masking-functions.md)。
- 你不能修改已绑定策略的列的类型、长度或精度，即使该策略已被禁用也不行。在删除策略之前，应先阻止未豁免会话的访问。修改列后，再根据新类型使用合适的表达式重新创建策略。只有在使用未豁免账户验证脱敏和操作限制，并确认 GC safe point 已超过策略重建时间戳之后，才能恢复访问。否则，在没有策略的时间区间内进行历史读取时，仍可能返回原始值。
- 当 TiDB 无法保留策略时，会拒绝相应的结果形状，并返回以 `masking policy cannot be preserved through` 开头的错误。例如：结果列表中返回受保护列的标量子查询、基于受保护值的窗口函数、需要脱敏的递归 CTE 输出，以及受保护源不兼容的 `UNION` 输出。
- 对直接受保护列执行 `MIN` 和 `MAX` 可能返回脱敏后的结果。对于受保护值上的其他聚合（如 `GROUP_CONCAT`），如果其结果无法保留策略，则会被拒绝。`COUNT(*)` 仍然可以返回行数。
- 对受保护列的结果表达式，如果包含 `RAND()`、变量赋值或 advisory lock 函数等函数，则会被拒绝，因为 TiDB 无法安全地为结果脱敏重建这些表达式。在策略启用期间，这些查询形状限制同样适用于被豁免用户。
- 在结果字段之外，若表达式会将原始受保护值存入会话状态，例如 `WHERE LENGTH(@v := phone) > 0`，则除非该策略对当前会话解析为原始列，否则会被拒绝。即使设置了 `RESTRICT ON NONE`，此检查仍然适用。
- 非事务 DML（`BATCH`）不能使用对当前会话已脱敏的 shard 列，即使设置了 `RESTRICT ON NONE` 也不行。这同样适用于 `DRY RUN` 和 `DRY RUN QUERY`。
- 是否可以使用 plan cache 取决于策略表达式。脱敏内建函数和受支持的恒等条件可以使用缓存计划，但例如包含 `CONCAT` 的策略会绕过 plan cache，并给出警告 `masking policy contains a function that cannot be safely cached`。不要假设所有受保护查询都能使用缓存计划。

## 备份、恢复和复制

当表过滤器选中 `mysql.tidb_masking_policy` 时，BR 会像处理其他系统表一样对其进行备份。全量备份默认包含该表。但是，BR 不会恢复脱敏策略：

- 快照恢复会跳过该策略系统表，即使指定了 `--with-sys-table` 也是如此。它不会创建或修改策略，并会保留目标集群上已存在的策略。
- 增量恢复不会回放 `CREATE`、`ALTER` 或 `DROP` 脱敏策略 DDL。你必须在目标集群上手动应用基础备份之后发生的策略变更。
- Point-in-time recovery 不会在目标集群上重建源集群的脱敏策略。

脱敏策略记录引用了表和列的 ID，而这些 ID 在恢复过程中可能发生变化。直接复制 `mysql.tidb_masking_policy` 中的行无法保留这些绑定关系。

在每次备份之前，使用 `SHOW MASKING POLICIES FOR table_name` 将每个表的策略定义按时间戳保存一份副本，并存放在源集群之外的位置，其中应包括策略名称、目标列、表达式、限制和状态。每当策略发生变化时，都应保存新的副本，并保留更早的副本。

在整个恢复过程以及以下步骤完成之前，应始终阻止未豁免会话的访问：

1. 使用策略 DDL 和为目标恢复点保存的定义，在目标表上重新创建策略，并配置表达式中引用的账户和角色。
2. 使用被豁免和未被豁免的账户，验证查询结果和受限操作。
3. 仅在确认 GC safe point 已超过最后一个所需策略的重建时间戳后，才恢复访问。

日志备份文件可能包含策略元信息，因为日志备份会记录整个数据键范围内的变更。脱敏不会对已存储的备份数据进行脱敏处理。

对于 TiCDC 部署，需要在下游集群上分别配置并验证策略、账户和角色。不要假设源端策略会自动传输。基于 SQL 的导出和验证工具如果以未豁免账户运行，可能会接收到脱敏后的值。

## 另请参阅

- [权限管理](/privilege-management.md)
- [基于角色的访问控制](/role-based-access-control.md)
- [BR 概览](/br/backup-and-restore-overview.md)