---
title: ALTER DATABASE
summary: TiDB 数据库中 ALTER DATABASE 的使用概况。
aliases: ['/docs-cn/dev/sql-statements/sql-statement-alter-database/','/docs-cn/dev/reference/sql/statements/alter-database/']
---

# ALTER DATABASE

`ALTER DATABASE` 用于指定或修改数据库的默认字符集和排序规则，或者更改其只读设置。`ALTER SCHEMA` 跟 `ALTER DATABASE` 操作效果一样。

## 语法图

```ebnf+diagram
AlterDatabaseStmt ::=
    'ALTER' ( 'DATABASE' | 'SCHEMA' ) DBName? AlterDatabaseOptionList

AlterDatabaseOptionList ::=
    DatabaseOptionList
|   'READ' 'ONLY' '='? ( '0' | '1' | 'DEFAULT' )

DatabaseOption ::=
    DefaultKwdOpt ( CharsetKw '='? CharsetName | 'COLLATE' '='? CollationName | 'ENCRYPTION' '='? EncryptionOpt )
```

## 只读设置

使用 `READ ONLY = 1` 启用数据库级别的只读模式。使用 `READ ONLY = 0` 或 `READ ONLY = DEFAULT` 恢复写访问。等号是可选的。如果省略数据库名称，该语句将应用于当前数据库。

更改该设置需要拥有数据库上的 `ALTER` 权限。系统数据库不能设置为只读。启用只读模式时，会等待所有 TiDB 节点上已访问该数据库的现有事务结束。

请将 `READ ONLY` 与其他数据库选项分开指定。`CREATE DATABASE` 不支持该选项。

关于写限制、权限和操作限制，请参阅[数据库级只读模式](/database-read-only.md)。

## 示例

修改数据库 `test` 的字符集为 `utf8mb4`：

{{< copyable "sql" >}}

```sql
ALTER DATABASE test DEFAULT CHARACTER SET = utf8mb4;
```

```sql
Query OK, 0 rows affected (0.00 sec)
```

目前 TiDB 只支持部分的字符集和排序规则，详情参阅[字符集支持](/character-set-and-collation.md)。

为 `test` 数据库启用只读模式：

```sql
ALTER DATABASE test READ ONLY = 1;
```

恢复写访问：

```sql
ALTER DATABASE test READ ONLY = DEFAULT;
```

## MySQL 兼容性

`READ ONLY` 选项与 MySQL 8.0 一样，接受 `0`、`1` 和 `DEFAULT`。但是，TiDB 还会限制只读数据库中的本地临时表，并且可能在 `PREPARE` 期间拒绝写语句。更多信息，请参阅[兼容性和限制](/database-read-only.md#compatibility-and-limitations)。

## 另请参阅

* [CREATE DATABASE](/sql-statements/sql-statement-create-database.md)
* [SHOW DATABASES](/sql-statements/sql-statement-show-databases.md)
