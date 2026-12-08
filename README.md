# OSDU MCP Toolkit

[![CI](https://github.com/dynamic-graphics-inc/osdu-mcp-toolkit/actions/workflows/ci.yml/badge.svg)](https://github.com/dynamic-graphics-inc/osdu-mcp-toolkit/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.12%20|%203.13%20|%203.14-blue)](https://www.python.org/downloads/)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![Checked with ty](https://img.shields.io/badge/type%20checked-ty-261230.svg)](https://github.com/astral-sh/ty)
[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](https://opensource.org/licenses/Apache-2.0)
[![MCP](https://img.shields.io/badge/MCP-Model%20Context%20Protocol-green)](https://modelcontextprotocol.io)

A Model Context Protocol (MCP) server that gives AI assistants read-only search over OSDU well, seismic and Reservoir DDMS data.

> *An independent project. Not affiliated with, endorsed by, or an official product of The Open Group or the OSDU Forum. OSDU is a trademark of The Open Group.*

## TOC

1. [Purpose](#purpose)
2. [Configuration](#configuration)
   - [Connecting to MCP Clients](#connecting-to-mcp-clients)
3. [Authentication](#authentication)
   - [Authorization code](#authorization-code)
   - [Client secret](#client-secret)
4. [Usage](#usage)
    - [Prompts](#prompts)
    - [Resources](#resources)
    - [Tools](#tools)
5. [Environment Variables](#environment-variables)

## Purpose

The server covers two OSDU services, read-only:

- **Search service**: typed tools that find wells, well trajectories, well logs, marker sets,
  seismic trace data and seismic datasets. Each tool targets one OSDU kind, takes plain
  arguments (bounding box, country, basin, field, source, name) and returns a declared set of
  fields, so the assistant never writes Elasticsearch queries.
- **Reservoir DDMS**: list the dataspaces in the partition and the files inside each one.

It does not create, update or delete data, and it does not expose the other OSDU services
(storage, legal, schema, entitlements, partition).

Originally derived from [OSDU MCP Server](https://github.com/danielscholl/osdu-mcp-server) (Apache-2.0).

## Configuration

All configuration is supplied through environment variables, set in your MCP client's `env` block.
See [Environment Variables](#environment-variables) for the complete reference.

`OSDU_BASE_URL` and `OSDU_PARTITION_ID` are validated at startup: if either is missing the server
writes the missing variable name to stderr and exits with status 1, rather than starting and
failing every tool call. Your MCP client will report the server as failed to start; the message is
in its server log.

Credentials are deliberately *not* checked at startup, so that signing in again fixes a running
server without restarting your MCP client. Use the `health_check` tool to see the current
authentication status and, when it fails, the reason.

### Connecting to MCP Clients
This server currently uses stdio for communication with MCP clients. Below are examples of how to configure the server for different MCP clients:
 - [Claude Code](https://github.com/dynamic-graphics-inc/osdu-mcp-toolkit/blob/main/docs/mcp-usage/claude_code.md)
 - [Claude Desktop](https://github.com/dynamic-graphics-inc/osdu-mcp-toolkit/blob/main/docs/mcp-usage/claude_desktop.md)
 - [VS Code](https://github.com/dynamic-graphics-inc/osdu-mcp-toolkit/blob/main/docs/mcp-usage/vs_code.md)

The examples run the package from [PyPI](https://pypi.org/project/osdu-mcp-toolkit/) with
`uvx osdu-mcp-toolkit`. uvx reuses the version it cached first; to move to the newest release,
use `osdu-mcp-toolkit@latest` instead, and to pin one, `osdu-mcp-toolkit==<version>`. Release
notes and wheels are on the [GitHub Releases](https://github.com/dynamic-graphics-inc/osdu-mcp-toolkit/releases) page.

## Authentication

The server never accepts a token or a server URL as a tool argument. Both come from its own
environment, so neither passes through the assistant's context, where prompt injection could read
a token or point it at another host.

The server supports two ways to authenticate against Azure. Pick the one that matches your OSDU
app registration:

| Option | Use when | Extra settings |
|--------|----------|----------------|
| [Authorization code](#authorization-code) | The app registration allows public client flows (*Mobile and desktop applications* platform) | None |
| [Client secret](#client-secret) | The app registration requires a secret (*Web* platform), or Entra rejects sign-in with `AADSTS7000218` | `OSDU_AUTH_CLIENT_SECRET`, optionally `OSDU_AUTH_REDIRECT_URL` |

Both options sign you in as yourself in the browser. The first time a tool needs a token, the
server opens your browser; MSAL then keeps the tokens in a cache encrypted by the OS, so later
calls and restarts sign in silently. No token is ever put in configuration. Every setup starts
with these settings:

```
OSDU_GRANT_TYPE=authorization_code
OSDU_BASE_URL=<base_url>
OSDU_PARTITION_ID=<partition>
OSDU_AUTH_CLIENT_ID=<azure_client_id>
OSDU_AUTH_DISCOVERY_URL=https://login.microsoftonline.com/<tenant_id>
OSDU_AUTH_SCOPE=<osdu_app_id>/.default
```

### Authorization code

Use the settings above as they are. The app registration needs the *Mobile and desktop
applications* platform with redirect URI `http://localhost`, and **Allow public client flows**
set to **Yes**. The server listens on a free port for each sign-in.

### Client secret

Add the client secret to the settings above. Setting it is what switches the server to this
option:

```
OSDU_AUTH_CLIENT_SECRET=<client_secret_value>
OSDU_AUTH_REDIRECT_URL=http://localhost:<port>
```

See the [Azure guide](https://github.com/dynamic-graphics-inc/osdu-mcp-toolkit/blob/main/docs/authentication/azure.md) for the app registration setup for either
option, and [Domain Configuration](https://github.com/dynamic-graphics-inc/osdu-mcp-toolkit/blob/main/docs/authentication/domain.md) for ACL data domains.

## Usage

### Prompts
- **guide_search_patterns**: Worked examples for each search tool

### Resources
- **reference://quick-start-workflows.md**: Common workflows and operational tips

### Tools

#### Foundation
- **health_check**: Check OSDU connectivity, authentication and search service health

#### Search Service
Typed, domain-specific tools. Each targets a single OSDU kind and returns a
declared set of fields. `country`, `basin` and `field` accept names, aliases or record IDs.
- **query_wells**: Find wells by bounding box, country, basin, field or source
- **query_well_trajectories**: Trajectories for a list of well IDs, a field, or both
- **query_well_logs**: Well logs for a list of well IDs, a field, or both, including the curves each log holds
- **query_well_marker_sets**: Marker sets for a list of well IDs, a field, or both, including the top picks themselves
- **query_seismic_trace_data**: Find seismic trace data by bounding box, country, basin, field, source or name
- **query_seismic_datasets**: Resolve dataset IDs to their file locations

#### Reservoir DDMS Service
- **query_available_dataspaces**: List the partition's Reservoir DDMS dataspaces, optionally filtered by a name pattern
- **query_dataspace_files**: List the files in a dataspace, optionally filtered by a name pattern

## Environment Variables

**Server** — `OSDU_BASE_URL` and `OSDU_PARTITION_ID` are required; the server exits at startup
without them.

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `OSDU_BASE_URL` | Yes | — | Base URL of the OSDU platform, e.g. `https://osdu.contoso.com` |
| `OSDU_PARTITION_ID` | Yes | — | Data partition ID, e.g. `opendes` |

**Authentication** — see [Authentication](#authentication).

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `OSDU_GRANT_TYPE` | Yes | — | Must be `authorization_code` |
| `OSDU_AUTH_CLIENT_ID` | Yes | — | App registration (client) ID |
| `OSDU_AUTH_DISCOVERY_URL` | Yes | — | Authority URL, e.g. `https://login.microsoftonline.com/<tenant-id>` |
| `OSDU_AUTH_SCOPE` | Yes | — | OSDU resource scope, e.g. `<osdu-app-id>/.default` |
| `OSDU_AUTH_CLIENT_SECRET` | No | — | Client secret value, for app registrations that require one. Selects the [client secret](#client-secret) option |
| `OSDU_AUTH_REDIRECT_URL` | No | `http://localhost:<free port>` | Registered `http://localhost` or `http://127.0.0.1` redirect URI. Used only with the client secret option |

Settings that configure *this server* rather than the connection (the log level) keep the
`OSDU_MCP_` prefix.

**Logging**

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `OSDU_MCP_LOG_LEVEL` | No | `INFO` | One of `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`. Applies to this server's own loggers; third-party libraries stay at `INFO`. Logs go to stderr. An unrecognized value falls back to `INFO` rather than failing to start. |

Log lines are plain text on stderr. Operations that carry structured fields print them on an
indented `key=value` continuation line beneath the message, so a line can be read on its own or
grepped by field:

```text
INFO     osdu_mcp_toolkit.shared.clients.search_client: Executing search query: data.Source:"Public"
    query='data.Source:"Public"' kind=osdu:wks:master-data--Well:* limit=50 operation=search_query
```

Values containing spaces, quotes, or `=` are quoted. For `ERROR` entries the traceback follows the
fields.

