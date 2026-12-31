---
title: TiDB MCP Server
summary: 使用自然语言指令，通过 TiDB MCP Server 管理你的 TiDB 数据库。
---

# TiDB MCP Server

TiDB MCP Server 是一个开源工具，可以让你通过自然语言指令与 TiDB 数据库进行交互。

## 理解 MCP 及 TiDB MCP Server

[Model Context Protocol (MCP)](https://modelcontextprotocol.io/introduction) 是一种标准化 LLM 与外部工具之间通信的协议。

MCP 采用 client-server 架构，允许主机应用连接到多个外部 server：

- **Hosts**：由 AI 驱动的应用，例如 Claude Desktop 或像 Cursor 这样的 IDE，会主动发起与 MCP server 的连接。

- **Clients**：嵌入在主机应用中的组件，用于与单个 MCP server 建立一对一连接。

- **Servers**：外部 service，例如 **TiDB MCP Server**，为 client 提供工具、上下文和 prompt，以便与外部系统交互。

**TiDB MCP Server** 是一个 MCP 兼容的 server，为 MCP client 提供与 TiDB 数据库交互所需的工具和上下文。

## 前置条件

在开始之前，请确保你具备以下条件：

- **一个 MCP 兼容的 client**：例如 [Cursor](/ai/integrations/tidb-mcp-cursor.md) 或 [Claude Desktop](/ai/integrations/tidb-mcp-claude-desktop.md)。
- **Python (>=3.10) 和 uv**：确保已安装 Python（3.10 或更高版本）和 `uv`。请按照 [安装指南](https://docs.astral.sh/uv/getting-started/installation/) 安装 `uv`。
- **一个 {{{ .starter }}} 实例**：你可以在 [TiDB Cloud](https://tidbcloud.com/free-trial) 上创建一个免费的 {{{ .starter }}} 实例。

## 支持的 MCP client

请参考以下指南，了解如何在特定 MCP client 中使用 TiDB MCP Server 的详细示例：

- [Cursor](/ai/integrations/tidb-mcp-cursor.md)
- [Claude Desktop](/ai/integrations/tidb-mcp-claude-desktop.md)

如果上述列表中没有你的 MCP client，请按照下方的设置步骤进行配置。

## 设置步骤

TiDB MCP Server 支持以下用于 MCP 客户端的传输方式：

- 标准输入/输出（STDIO）传输（默认）
- Server-Sent Events（SSE）传输
- Streamable HTTP 传输，在 `pytidb[mcp]` v0.0.15 及更高版本中受支持

TiDB MCP Server 默认使用 STDIO，因此你无需提前启动独立的 server。

对于网络传输，你可以使用以下 CLI 选项或环境变量配置监听接口和端口：

- `--transport [stdio|sse|streamable-http]` 或 `TIDB_MCP_TRANSPORT`
- `--host` 或 `TIDB_MCP_HOST` 用于设置监听主机。默认值为 `127.0.0.1`。
- `--port` 或 `TIDB_MCP_PORT` 用于设置监听端口。默认值为 `8000`。

如果你将网络传输暴露给远程客户端，当前的 `tidb-mcp-server` CLI 不提供内置身份验证选项。请尽可能使用默认的 loopback 绑定。对于远程访问，请将 server 置于带身份验证的反向代理或其他网络访问控制之后。

使用默认的 loopback 绑定时，server 会验证 `Host` 标头以及任何 `Origin` 标头。请将你的反向代理配置为在上游 `Host` 标头中发送 loopback 地址和端口（例如 `127.0.0.1:8000`）。如果 `Host` 省略端口或使用外部主机名，server 会返回 `421 Invalid Host header`。如果 `Origin` 不在 loopback 允许列表中，则会返回 `403 Invalid Origin header`。

对于 `0.0.0.0` 这样的非 loopback 绑定，CLI 会禁用这些检查。任何能够直接连接到监听端口的客户端，都可以使用已配置 TiDB 用户的权限运行工具。

请选择与你的 MCP 客户端匹配的传输方式。

### STDIO 模式

要在 MCP client 中以 STDIO 模式设置 TiDB MCP Server，请按照以下步骤操作：

1. 参考你的 MCP client 文档，了解如何配置 MCP server。

2. 在 TiDB Cloud 控制台中，进入 [**My TiDB**](https://tidbcloud.com/tidbs) 页面，然后点击目标 {{{ .starter }}} 实例的名称，进入其实例概览页。

3. 点击右上角的 **Connect**，获取连接参数。

4. 在 AI 应用的 `mcpServers` 配置文件 section 中，使用你的连接参数配置 TiDB MCP Server。

      MCP 配置文件示例：

      ```json
      {
        "mcpServers": {
          "TiDB": {
            "command": "uvx --from pytidb[mcp]==0.0.15 tidb-mcp-server",
            "env": {
              "TIDB_HOST": "localhost",
              "TIDB_PORT": "4000",
              "TIDB_USERNAME": "root",
              "TIDB_PASSWORD": "",
              "TIDB_DATABASE": "test"
            }
          }
        }
      }
      ```

### Server-Sent Events（SSE）模式

MCP 规范已弃用 HTTP+SSE，转而推荐使用 streamable HTTP。TiDB MCP Server 仍然支持 SSE，但对于新的远程部署，如果你的 MCP client 支持 streamable HTTP，建议使用它。

要在 MCP client 中以 SSE 模式设置 TiDB MCP Server，请按照以下步骤操作：

1. 参考你的 MCP client 文档，了解如何配置 MCP server。

2. 在 TiDB Cloud 控制台中，进入 [**My TiDB**](https://tidbcloud.com/tidbs) 页面，然后点击目标 {{{ .starter }}} 实例的名称，进入其实例概览页。

3. 点击右上角的 **Connect**，获取连接参数。

4. 在 Bash 或 zsh 中，清除现有的 `TIDB_DATABASE_URL`，以便 server 使用各个单独的连接参数。将 `{host}` 替换为 **Connect** 对话框中的完整主机名，将 `{prefix}` 替换为你的用户名前缀，并将 `test` 替换为你的数据库名。系统提示时输入你的 TiDB 密码。

    ```bash
    unset TIDB_DATABASE_URL
    export TIDB_HOST='{host}'
    export TIDB_PORT=4000
    export TIDB_USERNAME='{prefix}.root'
    export TIDB_DATABASE='test'
    printf 'TiDB password: '
    IFS= read -r -s TIDB_PASSWORD
    printf '\n'
    export TIDB_PASSWORD
    ```

5. 在同一个 shell 会话中，使用 `--transport sse` 选项启动 TiDB MCP Server：

    ```bash
    uvx --from "pytidb[mcp]==0.0.15" tidb-mcp-server --transport sse
    ```

6. 在 AI 应用的 `mcpServers` 配置文件 section 中添加 `TiDB` MCP server 配置。

    ```json
    {
      "mcpServers": {
        "TiDB": {
          "url": "http://localhost:8000/sse"
        }
      }
    }
    ```

### Streamable HTTP 模式

要在 MCP client 中以 streamable HTTP 模式设置 TiDB MCP Server，请按照以下步骤操作：

1. 确保你使用的是 `pytidb[mcp]` v0.0.15 或更高版本。

2. 在 TiDB Cloud 控制台中，进入 [**My TiDB**](https://tidbcloud.com/tidbs) 页面，然后点击目标 {{{ .starter }}} 实例的名称，进入其实例概览页。

3. 点击右上角的 **Connect**，获取连接参数。

4. 在 Bash 或 zsh 中，清除现有的 `TIDB_DATABASE_URL`，以便 server 使用各个单独的连接参数。将 `{host}` 替换为 **Connect** 对话框中的完整主机名，将 `{prefix}` 替换为你的用户名前缀，并将 `test` 替换为你的数据库名。系统提示时输入你的 TiDB 密码。

    ```bash
    unset TIDB_DATABASE_URL
    export TIDB_HOST='{host}'
    export TIDB_PORT=4000
    export TIDB_USERNAME='{prefix}.root'
    export TIDB_DATABASE='test'
    printf 'TiDB password: '
    IFS= read -r -s TIDB_PASSWORD
    printf '\n'
    export TIDB_PASSWORD
    ```

5. 在同一个 shell 会话中，使用 `--transport streamable-http` 选项启动 TiDB MCP Server：

    ```bash
    uvx --from "pytidb[mcp]==0.0.15" tidb-mcp-server --transport streamable-http --host 127.0.0.1 --port 8000
    ```

    默认的 streamable HTTP 端点为 `http://127.0.0.1:8000/mcp`。

6. 在 AI 应用配置文件的 `mcpServers` 部分中添加 `TiDB` MCP server 配置。

    ```json
    {
      "mcpServers": {
        "TiDB": {
          "url": "http://127.0.0.1:8000/mcp"
        }
      }
    }
    ```

## 支持的操作（工具）

TiDB MCP Server 向 MCP client 提供以下操作（工具）。你可以通过自然语言指令，使用它们与 TiDB 项目和数据库进行交互。

**数据库管理**

- `show_databases` - 显示 {{{ .starter }}} 实例中的所有数据库

    * `username`：数据库用户名（string，可选）
    * `password`：数据库密码（string，可选）

- `switch_database` - 切换到指定数据库

    * `db_name`：要切换的数据库名（string，必填）
    * `username`：数据库用户名（string，可选）
    * `password`：数据库密码（string，可选）

    CLI 以无状态的模式运行 streamable HTTP。每个请求都会使用单独的数据库连接，因此调用 `switch_database` 只会影响该请求。要访问另一个数据库中的表，请在 SQL 语句中将表名写为 `<db_name>.<table_name>`。要更改后续请求的默认数据库，请在启动 server 之前按 streamable HTTP 设置中的说明设置 `TIDB_DATABASE`。

- `show_tables` - 显示当前数据库中的所有表

**SQL 查询与执行**

- `db_query` - 执行只读 SQL 查询

    * `sql_stmt`：SQL 查询语句（string，必填）

- `db_execute` - 执行 SQL 语句（DML 或 DDL）

    * `sql_stmts`：单条 SQL 语句或 SQL 语句数组（string 或 array，必填）

**用户管理**

- `db_create_user` - 创建新数据库用户

    * `username`：新用户名称（string，必填）
    * `password`：新用户密码（string，必填）

- `db_remove_user` - 移除已有数据库用户

    * `username`：要移除的用户名（string，必填）
