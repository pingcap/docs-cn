---
title: 脱敏策略
summary: 了解如何在 TiDB 中使用列脱敏策略来控制敏感数据在查询结果中的显示方式、管理脱敏规则以及限制数据复制。
aliases: ['/zh/tidb/dev/masking-policy/']
---

# 脱敏策略 <span class="version-mark">从 v8.5.9 和 v9.0.0 开始引入</span>

脱敏策略用于控制敏感列值在查询结果中的显示方式。配置了脱敏策略的列称为受保护列。你可以对指定的列值进行整体脱敏、只保留指定字符、返回 `NULL`，或对日期中的年、月、日进行脱敏。脱敏策略还可以根据当前用户或活跃角色来决定是否返回原始值。

脱敏不会修改已存储的数据。TiDB 会在生成查询结果时应用策略，而普通的过滤、连接、分组和排序仍然使用原始值。当多个应用共享同一个数据库时，你可以使用脱敏策略限制这些应用能看到的电话号码、标识符等敏感信息。

> **警告：**
>
> 脱敏策略不能替代访问权限控制，也不会对数据进行加密。用户仍然可以基于原始值进行过滤和排序，并且某些写入语句仍可复制原始值。若要限制在 `INSERT ... SELECT`、`UPDATE` 和 `DELETE` 语句中读取受保护列，请配置 [`RESTRICT ON`](#限制读取受保护列的操作)。仅授予每个用户完成其工作所需的最小权限。

## 前提条件和权限

你只能为普通表中的列创建脱敏策略，不能为临时表、系统表、视图、序列或生成列创建脱敏策略。如果你通过视图查询受保护的列，TiDB 仍会根据原表中该列的脱敏策略处理查询结果。

要管理脱敏策略，你需要拥有目标表的 `ALTER` 权限，以及相应的全局[动态权限](/privilege-management.md#动态权限)：

| 操作 | 动态权限 |
| --- | --- |
| 使用 `CREATE MASKING POLICY` 或 `ALTER TABLE ... ADD MASKING POLICY` 创建脱敏策略 | `CREATE MASKING POLICY` |
| 使用 `CREATE OR REPLACE MASKING POLICY` 替换脱敏策略 | 同时需要 `CREATE MASKING POLICY` 和 `ALTER MASKING POLICY` |
| 修改表达式或限制条件，或启用和禁用脱敏策略 | `ALTER MASKING POLICY` |
| 删除脱敏策略 | `DROP MASKING POLICY` |

例如，向现有管理员账户授予脱敏策略管理权限：

```sql
GRANT CREATE MASKING POLICY ON *.* TO 'security_admin'@'%';
GRANT ALTER MASKING POLICY ON *.* TO 'security_admin'@'%';
GRANT DROP MASKING POLICY ON *.* TO 'security_admin'@'%';
GRANT ALTER ON app.contacts TO 'security_admin'@'%';
```

`SUPER` 权限也可以满足上述动态权限要求。即使用户拥有脱敏策略管理权限，仍需具备相应的查询权限（例如 `SELECT`）才能查询数据。拥有脱敏策略管理权限并不意味着可以绕过脱敏。用户最终看到的值取决于脱敏策略表达式。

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

    `CURRENT_USER()` 返回当前通过身份验证的账户信息，包括用户名和主机部分。若要允许某个账户查看原始值，请先使用该账户连接 TiDB 并执行 `SELECT CURRENT_USER()`。例如，如果返回值为 `masking_auditor@%`，则在策略表达式中使用 `WHEN CURRENT_USER() = 'masking_auditor@%'`。除非在表达式中明确指定管理员可以看到原始值，否则该策略同样会对管理员的查询结果进行脱敏。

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

对于基于角色的条件，可在表达式中使用 [`CURRENT_ROLE()`](/functions-and-operators/information-functions.md#current_role)，并通过 [`SET ROLE`](/sql-statements/sql-statement-set-role.md) 激活目标角色。该函数返回的是当前活跃角色，而不是所有已授权角色。成功切换角色后，后续查询（包括预处理语句）会使用新的角色设置。

## 管理脱敏策略

### 创建或替换脱敏策略

使用 [CREATE MASKING POLICY](/sql-statements/sql-statement-create-masking-policy.md) 或 [ALTER TABLE ... ADD MASKING POLICY](/sql-statements/sql-statement-alter-table-masking-policy.md) 创建脱敏策略。若要替换现有策略的完整定义，请在 `CREATE MASKING POLICY` 语句中使用 `OR REPLACE` 子句，并指定与现有策略相同的策略名称和目标列。

### 修改脱敏策略

使用 [ALTER TABLE ... MASKING POLICY](/sql-statements/sql-statement-alter-table-masking-policy.md) 修改表达式或限制条件，也可以启用或禁用脱敏策略。例如，若要对 `masking_auditor` 之外的用户完全隐藏电话号码，可按如下方式修改表达式。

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

使用 [SHOW MASKING POLICIES](/sql-statements/sql-statement-show-masking-policies.md) 查看脱敏策略定义。[`SHOW CREATE TABLE`](/sql-statements/sql-statement-show-create-table.md#脱敏策略注释) 也会以列注释的形式显示策略名称和状态。

```sql
SHOW MASKING POLICIES FOR masking_demo.contacts;
SHOW MASKING POLICIES FOR masking_demo.contacts WHERE column_name = 'phone';
SHOW CREATE TABLE masking_demo.contacts;
```

若要删除策略并停止对该列进行脱敏，请使用 `ALTER TABLE ... DROP MASKING POLICY`。

```sql
ALTER TABLE masking_demo.contacts DROP MASKING POLICY mask_phone;
```

删除受保护的列、表或数据库时，会同时删除关联的脱敏策略。重命名表或列时，会保留其脱敏策略绑定，并更新已存储的名称和列引用。`TRUNCATE TABLE` 会保留被截断表上的脱敏策略。

## 脱敏函数

使用 `MASK_FULL()` 替换整个值，使用 `MASK_PARTIAL()` 保留字符串的一部分，使用 `MASK_NULL()` 返回 `NULL`，或使用 `MASK_DATE()` 替换日期中的年、月、日。有关语法和支持的输入类型，请参见[脱敏函数](/functions-and-operators/masking-functions.md)。

## 限制读取受保护列的操作

对于受脱敏影响的会话，你可以使用 `RESTRICT ON` 限制特定操作读取已配置脱敏策略的列。例如，如果未配置 `UPDATE_SELECT`，执行 `UPDATE t SET other_column = protected_column` 时，仍可能将 `protected_column` 的原始值复制到 `other_column`。当脱敏策略已启用且当前会话需要对查询结果进行脱敏时，执行 `INSERT INTO dst SELECT protected_column FROM src` 的结果取决于是否配置了 `INSERT_INTO_SELECT`。如果未配置，TiDB 会将脱敏后的值写入目标表；如果已配置，TiDB 会直接拒绝读取 `protected_column` 列。

| 操作 | 作用范围 |
| --- | --- |
| `INSERT_INTO_SELECT` | 在 `INSERT ... SELECT` 中读取受保护的源列 |
| `UPDATE_SELECT` | 在 `UPDATE` 中，引用受保护源列的子查询、派生表、视图或 CTE 的输出，以及从受保护源列复制值或使用其值进行计算的赋值操作 |
| `DELETE_SELECT` | 在 `DELETE` 中，引用受保护源列的子查询、派生表、视图或 CTE 的输出 |
| `CTAS` | 为 `CREATE TABLE ... SELECT` 预留。TiDB 不支持该 SQL 语句。 |
| `NONE` | 不限制任何操作；默认值 |

你可以在 `RESTRICT ON` 后的括号中指定一个或多个操作名，多个操作名之间用逗号分隔。例如，`RESTRICT ON (INSERT_INTO_SELECT, UPDATE_SELECT)` 表示同时限制这两种操作。若要清除所有操作限制，请使用 `RESTRICT ON NONE`。

以下示例使用[创建并使用脱敏策略](#创建并使用脱敏策略)一节中的策略演示 `INSERT_INTO_SELECT` 的用法。请先以管理员身份执行以下语句，创建目标表并授予 `masking_reader` 向该表写入数据的权限：

```sql
CREATE TABLE masking_demo.phone_copy (phone VARCHAR(20));
GRANT INSERT ON masking_demo.phone_copy TO 'masking_reader'@'%';
```

启用 `mask_phone` 并配置 `INSERT_INTO_SELECT` 限制后，以 `masking_reader` 身份连接，并尝试复制受保护列：

```sql
INSERT INTO masking_demo.phone_copy (phone)
SELECT phone FROM masking_demo.contacts;
```

```text
ERROR 8278 (HY000): Access to masked column 'phone' is blocked by the masking policy RESTRICT ON setting. Contact the policy administrator to check the expression and current user or role.
```

对于受限操作，TiDB 会先根据当前用户或活跃角色判断脱敏策略中的条件是否成立。只有当 TiDB 能够确定策略表达式会直接返回受保护列的原始值时，才允许执行该操作。如果需要根据具体行的数据才能做出判断，或者 TiDB 无法确定策略表达式会直接返回原始值，则会拒绝该操作。

`UPDATE_SELECT` 还涵盖以下情况：如 `UPDATE t SET other_column = phone` 这样的直接赋值、联表更新中的赋值，以及 `INSERT ... ON DUPLICATE KEY UPDATE` 中读取现有行受保护列的赋值。将列直接赋值给自身（例如 `SET phone = phone`）是允许的；基于该列计算新值（例如 `SET phone = UPPER(phone)`）则会受到限制。

直接从表中读取数据时，赋值检查不会阻止你在 `WHERE` 或 `JOIN ... ON` 中使用受保护列进行比较。对于子查询、派生表、视图和 CTE 的输出，TiDB 会根据 `UPDATE_SELECT` 或 `DELETE_SELECT` 的设置另行检查。

## 查询行为和限制

TiDB 在生成查询结果时对数据进行脱敏，具体行为如下：

- TiDB 在处理普通的 `WHERE`、`JOIN`、`GROUP BY`、`HAVING` 和 `ORDER BY` 子句时使用原始值。分组和去重发生在结果脱敏之前，因此不同的原始值在不同结果行中可能显示为相同的脱敏值。
- 过滤和排序完成后，TiDB 使用脱敏后的列值计算结果表达式（例如 `CONCAT(phone, '!')`）。
- 如果谓词中包含标量子查询、`IN` 子查询或量化比较子查询，外层比较可能会使用子查询返回的脱敏值。如果直接在谓词中比较原表中的列值，TiDB 使用的是原始值。谓词子查询中的 `MIN` 和 `MAX` 输出会保留其原始聚合值。如果 TiDB 无法在谓词子查询的结果中保留脱敏效果，子查询也可能返回原始值。请勿依赖谓词子查询来控制访问权限。
- 快照读和 Stale Read 使用读取时间戳所对应时刻的策略状态。如果读取时间戳早于策略创建时间，该策略就不会对本次读取生效。

使用脱敏策略时，请注意以下限制：

- 支持的策略目标类型包括字符和二进制字符串、`TEXT` 和 `BLOB` 系列、整数类型、浮点类型和 `DECIMAL` 类型，以及 `DATE`、`TIME`、`DATETIME`、`TIMESTAMP` 和 `YEAR`。其他类型（如 `JSON`）不受支持。关于各个函数的输入类型，请参见[脱敏函数](/functions-and-operators/masking-functions.md)。
- 你不能修改已绑定策略的列的类型、长度或精度，即使该策略已被禁用也不行。在删除策略之前，应先阻止受脱敏影响的会话访问数据。修改列后，再根据新类型使用合适的表达式重新创建策略。只有在使用受脱敏影响的账户验证脱敏和操作限制，并确认 GC safe point 已超过策略重建时间戳之后，才能恢复访问。否则，如果历史读取的时间戳介于删除策略和重新创建策略之间，查询仍可能返回原始值。
- 如果 TiDB 无法在某种查询结果形式中保留脱敏策略，就会拒绝该查询，并返回以 `masking policy cannot be preserved through` 开头的错误。例如：结果列表中返回受保护列的标量子查询、基于受保护值的窗口函数、需要脱敏的递归 CTE 输出，以及各分支的受保护源不兼容的 `UNION` 输出。
- 对直接绑定了脱敏策略的列执行 `MIN` 和 `MAX` 可能返回脱敏后的结果。对受保护值执行其他聚合（如 `GROUP_CONCAT`）时，如果无法在聚合结果中保留脱敏策略，TiDB 会拒绝该查询。`COUNT(*)` 仍然可以返回行数。
- 如果基于受保护列的结果表达式包含 `RAND()`、变量赋值或 advisory lock 函数等，TiDB 会拒绝该查询，因为无法安全地重建这些表达式以对结果进行脱敏。在策略启用期间，这些对查询形式的限制同样适用于不受脱敏影响的用户。
- 在结果字段之外，若表达式会将受保护列的原始值存入会话状态，例如 `WHERE LENGTH(@v := phone) > 0`，TiDB 会拒绝该表达式，除非 TiDB 能够确定，对于当前会话，脱敏策略表达式会直接返回受保护列的原始值。即使设置了 `RESTRICT ON NONE`，此检查仍然适用。
- 非事务 DML（`BATCH`）不能使用对当前会话已脱敏的分片列，即使设置了 `RESTRICT ON NONE` 也不行。这同样适用于 `DRY RUN` 和 `DRY RUN QUERY`。
- 查询能否使用缓存的执行计划取决于策略表达式。如果策略表达式使用了内建脱敏函数，或使用了 TiDB 支持的、基于当前用户或活跃角色的条件表达式，查询可以使用缓存的执行计划。但如果策略表达式包含 `CONCAT` 等无法安全缓存的函数，TiDB 会跳过执行计划缓存，并可能返回包含 `masking policy contains a function that cannot be safely cached` 的警告。因此，并非所有涉及受保护列的查询都能使用缓存的执行计划。

## 备份、恢复和同步

当表过滤器选中 `mysql.tidb_masking_policy` 时，BR 会像处理其他系统表一样对其进行备份。全量备份默认包含该表。但是，BR 不会恢复脱敏策略：

- 即使指定了 `--with-sys-table`，BR 在恢复快照时也会跳过 `mysql.tidb_masking_policy` 表。BR 不会创建或修改策略，并会保留目标集群上已有的策略。
- 增量恢复不会回放 `CREATE`、`ALTER` 或 `DROP` 脱敏策略 DDL。你必须在目标集群上手动应用基础备份之后发生的策略变更。
- 恢复到指定时间点时，BR 不会在目标集群上重建源集群的脱敏策略。

脱敏策略记录引用了表和列的 ID，而这些 ID 在恢复过程中可能发生变化。直接复制 `mysql.tidb_masking_policy` 中的行无法保留这些绑定关系。

每次备份前，请使用 `SHOW MASKING POLICIES FOR table_name` 查看每个表的策略定义，并在源集群外保存一份带时间戳的副本。副本应包含策略名称、目标列、表达式、限制和状态。每次策略变更后，请保存新副本，并保留之前的副本。

从开始恢复到完成以下所有步骤，请始终阻止受脱敏影响的会话访问数据：

1. 使用策略 DDL 和为目标恢复点保存的定义，在目标表上重新创建策略，并配置表达式中引用的账户和角色。
2. 分别使用受脱敏影响和不受脱敏影响的账户，验证查询结果和受限操作。
3. 重建完所有必需的策略后，请确认 GC safe point 已超过最后一个策略的重建时间戳。确认后才能恢复访问。

日志备份文件可能包含策略元信息，因为日志备份会记录整个数据键范围内的变更。已存储的备份数据不会被脱敏。

对于 TiCDC 部署，需要在下游集群上分别配置并验证策略、账户和角色。请勿假定 TiCDC 会自动将上游的脱敏策略同步到下游。基于 SQL 的导出和验证工具如果以受脱敏影响的账户运行，可能会接收到脱敏后的值。

## 另请参阅

- [权限管理](/privilege-management.md)
- [基于角色的访问控制](/role-based-access-control.md)
- [BR 概览](/br/backup-and-restore-overview.md)