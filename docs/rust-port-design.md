# OSDU Search MCP Server — Rust Rebuild Design

Status: draft · Date: 2026-12-04

## 1. Summary

Rebuild the OSDU search MCP server (today the Python `osdu-wireline` package) as a new
Rust project. The new server is read-only and covers Search, plus Schema and Reservoir
DDMS discovery. It helps an AI agent find OSDU data and hand on the identifiers that
import tools need: record IDs, `sd://` paths and ETP URIs. It follows the structure of
`cv_mcpserver` but does not depend on it or on any DGI library, so it can be open
sourced and offered to the OSDU community.

The project starts with no fork link to the original upstream repo. It is licensed
Apache-2.0 and ships as a single binary per platform.

## 2. Goals and non-goals

**Goals**

- Search wells, wellbore work-product components (trajectories, logs, marker sets),
  seismic trace data and seismic datasets, with filters by name (country, basin, field)
  and by bounding box.
- A generic search tool that takes any kind and a raw query, for data types without a
  dedicated tool.
- Schema discovery, so an agent can find kinds and the field paths in them.
- Reservoir DDMS discovery: list dataspaces and the resources (ETP URIs) in them.
- OIDC authorization code + PKCE sign-in, developed and tested against Azure (ADME), with
  no Azure-specific code.
- No runtime to install: one executable that CoViz can bundle and anyone else can run.
- Return values that are the exact inputs `cv_mcpserver`'s `osdu` import tools accept.

**Non-goals (v1)**

- Writing data (Storage, Legal, Partition, Entitlements). The server is read-only.
- Service principal, `az login` or other non-interactive credentials.
- AWS, GCP or IBM platform-specific endpoints or auth. They're expected to work
  through generic OIDC, but v1 doesn't test them.
- Transports other than stdio.
- MCP prompts and resources (see §10).
- A shared sign-in helper for all DGI apps. That's tracked in its own issue; this design
  keeps auth isolated so the helper can replace it later.

## 3. Background

### 3.1 Current state

`osdu-wireline` (Python, about 8k lines) began as a fork of an open-source OSDU MCP server.
It now registers `health_check` and eight search tools. The partition, legal, storage
and schema tool modules are still in the tree but are no longer registered. The work
that matters is in `tools/search/`:

| Python module | What it holds |
|---|---|
| `query_wells.py` | Well, trajectory, log and marker set tools; wellbore resolution |
| `query_seismic.py` | SeismicTraceData search; FileCollection dataset to `sd://` file resolution |
| `query_reservoir_ddms.py` | Dataspace and resource listing |
| `_reference.py` | Country, basin and field name → record ID resolution |
| `_query.py` | Lucene escaping, record ID normalization |
| `_models.py` | Typed projections that derive `returnedFields` from the fields they declare |

### 3.2 Relationship to cv_mcpserver

`cv_mcpserver` (Rust, `dgtauri/apps/cv_mcpserver`) has an `osdu` group that imports
OSDU data into CoViz by running `cv_osduwellimport`, `cv_openvdsimport` and
`cv_etpimport`. It doesn't search. The two servers run side by side in one agent
session:

```
agent ──search──▶ this server ──▶ record IDs / sd:// paths / ETP URIs
agent ──import──▶ cv_mcpserver osdu_* tools ──▶ CoViz files
```

The two servers share only this handoff and the environment variable names. Neither
depends on the other.

## 4. Interface contract with import tools

Downstream import tools need these values. Each must come back from a tool here without
further lookups.

| Import needs | Supplied by | Field |
|---|---|---|
| Trajectory record `id` | `search_well_trajectories` | `id` |
| Marker set / log `id`, paired with its trajectory | `search_well_marker_sets`, `search_well_logs` | `id` plus `wellbore_id`, which the agent matches against a trajectory's `wellbore_id` |
| Seismic store path `sd://...` | `search_seismic_datasets` | `file_source`, already combined with `FileCollectionPath` |
| ETP object URI `eml:///dataspace('X')/resqml20.obj_...` | `rddms_list_resources` | `uri` |

`id` values are returned exactly as OSDU indexes them, without a version suffix.

## 5. Tools

Every tool is always served. Each name starts with the OSDU service it calls
(`search_`, `schema_`, `rddms_`), so the agent can tell them apart.

### 5.1 Search

| Tool | Parameters | Notes |
|---|---|---|
| `search_records` | `kind` (string or list), `query?`, `returned_fields?`, `bounding_box?` + `spatial_field?`, `limit`, `offset` | Generic. `query` is passed through as raw Lucene, since the agent writes it. See §5.4. |
| `search_wells` | `bounding_box?`, `country?`, `basin?`, `field?`, `source?`, `limit`, `offset` | Field filter resolves through wellbores (§6.4) |
| `search_well_trajectories` | `well_ids?`, `field?` | At least one required |
| `search_well_logs` | `well_ids?`, `field?` | Returns `curves[]` (mnemonic, top/base depth, unit, type) |
| `search_well_marker_sets` | `well_ids?`, `field?` | Returns `markers[]` (name, MD, type, interpreter) |
| `search_seismic_trace_data` | `bounding_box?`, `country?`, `basin?`, `field?`, `source?`, `name?`, `limit`, `offset` | `name` is a substring match |
| `search_seismic_datasets` | `dataset_ids` | OpenVDS and SEG-Y FileCollections; one row per file |

### 5.2 Schema

| Tool | Parameters | Notes |
|---|---|---|
| `schema_list` | `authority?`, `source?`, `entity?`, `status?`, `scope?`, `latest_version`, `limit`, `offset` | Thin wrapper over Schema `GET /schema` |
| `schema_get` | `kind` | Returns the schema, cut down to property paths and descriptions so it stays small. Lets the agent write `search_records` queries and `returned_fields`. |

The Python `schema_search` (client-side text search across schema content) isn't
ported. An agent can get the same result from `schema_list` with `entity` and then
`schema_get`.

### 5.3 Reservoir DDMS

| Tool | Parameters | Notes |
|---|---|---|
| `rddms_list_dataspaces` | `name_pattern?` | Substring match, case-insensitive |
| `rddms_list_resources` | `dataspace`, `item_pattern?` | Returns `{uri, name}`; an unknown dataspace returns the list of available ones |

Not every OSDU deployment runs Reservoir DDMS. On those instances the RDDMS tools return
a plain error saying the service isn't available, and `health_check` reports it. There's
no setting to turn the tools off.

### 5.4 Health

`health_check`: checks connectivity, sign-in, and each service's `/info` endpoint,
including whether Reservoir DDMS is present.

### 5.5 Generic search: decisions

- **Default `returned_fields`:** `["id", "kind", "data.Name"]`. Full records can be very
  large. An agent that wants more names the fields, after looking them up with
  `schema_get`.
- **`limit`** is capped at 1000, the OSDU page limit. `totalCount` is always returned.
- **`aggregate_by?`** (OSDU's `aggregateBy`) is worth including. It answers "which
  sources or kinds exist here" in one call. It's included unless it adds significant
  work.

## 6. Architecture

### 6.1 Crate layout

One binary crate. The internal modules are listed below. `auth/` and `osdu/` don't
depend on `tools/` or on `rmcp`.

```
src/
  main.rs          CLI dispatch, tracing to stderr, stdio serve
  cli.rs           --mcp-config=<client>, -V
  server.rs        OsduMCP: merged ToolRouter, instructions, ServerHandler
  instructions.md  the one set of agent instructions (§10)
  mcp_config.rs    prints a client config block (Claude, VS Code)
  config.rs        env var reading; errors name the missing variable
  auth/            TokenSource trait + OIDC auth-code implementation (§7)
  osdu/            HTTP transport and service clients
    client.rs        base URL, partition header, bearer, error mapping
    search.rs        POST /api/search/v2/query (+ paging helper)
    schema.rs        /api/schema-service/v1
    rddms.rs         /api/reservoir-ddms/v2
  query.rs         Lucene quoting/escaping, record ID normalization
  projection.rs    typed projections → returnedFields (§6.3)
  reference.rs     country / basin / field resolution + cache (§6.5)
  tools/
    mod.rs         merges the routers below into one
    wells.rs       search_wells, search_well_*
    seismic.rs     search_seismic_*
    records.rs     search_records
    schema.rs      schema_*
    rddms.rs       rddms_*
    health.rs      health_check
```

Each tool file has its own `#[tool_router]`. `tools/mod.rs` adds them together, the
way `cv_mcpserver`'s `osdu/mod.rs` merges its three files. This splits the code by
file, but the server always serves every tool.

### 6.2 Patterns taken from cv_mcpserver

- **One server type:** routers from each file merged into one `ToolRouter`.
- **No `$ref` in tool input schemas:** nested parameter types carry
  `#[schemars(inline)]`, and the same unit test enforces it.
- **Tool errors:** returned as `CallToolResult` with `is_error`, worded for the agent.
- **`--mcp-config`:** prints a ready-to-paste client config.

**Not taken:**

- **Tool groups** (`groups!`, `registry.rs`, `--list`, `--all`). `cv_mcpserver` has
  them because its tools cover unrelated areas and setups differ in which ones they
  want. Here the tools are few (about 12) and form one workflow (schema, then search,
  then RDDMS), so a group left out would only remove a step the agent needs.
- **`dgrust` and `COVIZHOME` checks.**
- **The DGI wording** in the instructions preamble.

### 6.3 Typed projections

The Python models derive `returnedFields` from their field aliases, so a tool can't ask
for one set of fields and read another. In Rust:

- Each projection is a `#[derive(Deserialize, JsonSchema)]` struct, with a
  `#[serde(rename = "SpatialLocation.Wgs84Coordinates")]` dotted path on each field.
- `returned_fields::<T>()` reads property names from `schemars::schema_for!(T)`, so the
  list comes from the same renames serde uses. No macro is needed.
- OSDU returns a requested field either nested or as a dotted key, depending on the
  property. The record's `data` is flattened to dotted keys before it's deserialized,
  as `OsduData._normalise` does now.
- A projection can name its WGS84 geometry field. The bounding-box filter uses that
  name, so a `spatialFilter` can never point at another kind's geometry field.

### 6.4 Wellbore resolution

This logic is carried over from Python, and the reasoning should be kept in code
comments:

- `FieldID` is recorded only on `master-data--Wellbore`. It's not on the Well or on the
  work-product components. A field filter on wells or their children therefore runs
  through a wellbore search first.
   - Needs evaluation. This may only be a convention for certain clients.
- Wellbore paging: 1000 per page, 5000 total. A search over that limit returns an error
  telling the agent to narrow it, never a partial answer.
- ID filter clauses are capped at 1000 IDs.
- **Fix in the port:** the Python child search (`_query_wellbore_children`) reads one
  page of 250 and doesn't page further, so larger results are silently cut off. The
  Rust version pages until it reaches `totalCount` or the overall cap, and errors if it
  hits the cap.
- **To verify:** whether `SeismicTraceData` carries `FieldID` in `GeoContexts`. The
  Python code filters on it directly, but this hasn't been checked against real data.
  It needs checking against a real instance before porting.

### 6.5 Reference resolution

Port `_reference.py`'s behavior:

- **Lookups:** country, basin and field are each one lookup definition: kind, name
  field, `GeoContexts` field, whether aliases apply, and an optional type filter.
  Country is filtered to `GeoPoliticalEntityType:Country`.
- **Matching:** matchers run from strictest to loosest (exact, case-insensitive name,
  alias, normalized, substring of at least 3 characters). The first match wins, so an
  exact name can't lose to another record's alias.
- **Outcomes:** `resolved`; `ambiguous` with up to 25 candidates; `not_found` with a
  sample of names. When 5 or fewer candidates match and the list wasn't truncated, they
  are searched together and still reported.
- **Record IDs:** a value that's already a record ID skips resolution.
- **Cache:** reference records are cached per `(partition, lookup)` for the life of the
  process (`tokio::sync::OnceCell` per key). A lookup reads at most 5000 records.

### 6.6 Query safety

Every caller-supplied value in a dedicated tool passes through `quoted()` (exact match)
or `wildcard_contains()` (substring match, with every Lucene special character and all
whitespace escaped). `search_records` is the only exception. Its `query` is the agent's
own Lucene, sent as-is. Record IDs are normalized by dropping an empty or numeric
version segment.

## 7. Authentication

- **Interface:** `trait TokenSource { async fn access_token(&self) -> Result<String, AuthError>; }`.
  Tools and clients see only this. When the shared sign-in helper is built (tracked
  separately), it replaces the implementation.
- **v1 implementation:** OIDC discovery from `OSDU_AUTH_DISCOVERY_URL`, authorization
  code + PKCE, system browser, loopback redirect, silent refresh. This is a port of
  `cv_mcpserver/src/groups/osdu/auth_code.rs`, without the `azure_core` / `azure_identity`
  credential traits, built on `oauth2` + `reqwest`.
- **Lazy:** the server starts without signing in. The first tool call needing a token
  opens the browser. A failed or abandoned sign-in returns a tool error, and the browser
  isn't reopened for 60 s. This matches the Python behavior.
- **Refresh tokens:** never in the environment or tool output. They're stored only in
  the token cache.
- **Persistence:** see open question 3. Python persists an encrypted MSAL cache, so a
  restart signs in silently. The Rust `auth_code.rs` keeps tokens only in memory.

## 8. Configuration

| Variable | Required | Purpose |
|---|---|---|
| `OSDU_BASE_URL` | yes, checked at startup | Platform base URL |
| `OSDU_PARTITION_ID` | yes, checked at startup | Data partition |
| `OSDU_AUTH_CLIENT_ID` | for sign-in | App registration (client) ID |
| `OSDU_AUTH_DISCOVERY_URL` | for sign-in | Authority or OIDC discovery URL |
| `OSDU_AUTH_SCOPE` | for sign-in | OSDU API scope, e.g. `<app-id>/.default` |
| `RUST_LOG` | no | Log filter; logs go to stderr |

These are the names `cv_mcpserver` and the other DGI OSDU apps already use. The Python
variables `OSDU_GRANT_TYPE`, `OSDU_MCP_ENABLE_WRITE_MODE`, `OSDU_MCP_ENABLE_DELETE_MODE`
and `OSDU_MCP_LOG_LEVEL` are dropped. If `OSDU_BASE_URL` or `OSDU_PARTITION_ID` is
missing, the server exits at startup with the variable's name. Missing auth settings
are reported when a tool is called.

## 9. Dependencies

`rmcp` (server, schemars, transport-io), `tokio`, `reqwest` (rustls), `serde`,
`serde_json`, `schemars`, `clap`, `tracing`, `tracing-subscriber`, `oauth2`, `url`,
`open`, `thiserror`. Dev dependencies: `wiremock`, `insta` (snapshotting tool schemas
and outputs). No DGI crates.

## 10. Agent guidance

Python ships two long MCP prompts and some reference resources. Many clients never show
prompts to the agent, so v1 puts the essential guidance in the server's single
`instructions.md` instead:

- **Server rules:** the server is read-only; never ask the user for URLs or tokens;
  report configuration errors as they are.
- **Wells:** the Well → Wellbore → work-product component hierarchy; pairing logs and
  marker sets with trajectories on `wellbore_id`.
- **Generic search:** when to use `search_records`, and finding field paths with
  `schema_get` first.
- **Reservoir DDMS:** a dataspace holds RESQML objects addressed by ETP URI, and that URI
  is what an import needs.

## 11. Testing

- **Unit:** query escaping (cases plus property tests), record ID normalization,
  projection flattening, `returned_fields` derivation, the matcher order in reference
  resolution, candidate merging, paging and cap errors.
- **HTTP:** `wiremock` fixtures for Search, Schema and RDDMS, including nested versus
  dotted responses, short final pages, and 401/403/404 mapping.
- **Server:** no `$ref` in input schemas; tool names are unique and start with
  `search_`, `schema_` or `rddms_` (`health_check` excepted); snapshots of tool schemas,
  to catch unintended interface changes.
- **Live:** `#[ignore]` smoke tests against a real instance, run by hand with
  environment variables set.
- **End to end:** the well-and-horizon QC workflow (search, then import into CoViz, then
  view) run against the new server and `cv_mcpserver` together.
- **Parity:** use the Python test suite as a checklist of behaviors, not code to
  translate.

## 12. Distribution and project

- **Builds:** CI on GitHub Actions builds release binaries for Windows x64 and Linux
  x64. macOS is added if anyone asks.
- **CoViz:** the CoViz installer bundles a pinned release binary. The server is
  versioned separately from CoViz.
- **License:** Apache-2.0 with a NOTICE file. Prompt and reference text is written
  fresh rather than carried over from the upstream fork.
- **Python version:** frozen once the Rust server reaches parity (milestone M4), then
  archived.

## 13. Milestones

| | Scope | Done when |
|---|---|---|
| M0 | Skeleton: CLI, config, `health_check`, auth | Sign-in works against ADME; `--mcp-config` works |
| M1 | `osdu/` clients, query, projections, `search_records`, `schema_*` | Agent can find a kind, read its fields, and search it |
| M2 | Wells, wellbore resolution, reference resolution, children | Matches Python results on a test field |
| M3 | Seismic, `rddms_*` | `sd://` paths and ETP URIs import successfully with `cv_mcpserver` |
| M4 | Packaging, docs, end-to-end workflow | Bundled in a CoViz build; Python repo frozen |

## 14. Open questions

1. **Name and home.** The project needs a name; "OSDU" in it raises a trademark
   question if it's not hosted by OSDU. It also needs a home: GitHub first, or the OSDU
   GitLab. Raise both in the OSDU AI meetings before creating the repo.
2. **Rust and the community.** Is Rust acceptable to OSDU contributors? Ask in the same
   meetings.
3. **Token persistence.** Sign in every session (in memory only, as `cv_mcpserver` does
   today), or persist an encrypted cache? Options: DPAPI-encrypted file on Windows, or
   the OS keyring via the `keyring` crate. Windows Credential Manager limits blob size,
   which may be too small for Entra refresh tokens. This may become moot once the
   sign-in helper exists.
4. **Storage record fetch.** Is a `get_record(id)` tool needed in v1, or is
   `search_records` with `id:"..."` enough?
5. **Seismic field filter.** Does `SeismicTraceData` carry `FieldID`? (§6.4.)
6. **Horizons and surfaces stored outside RDDMS.** Are there horizon or surface kinds in
   the Search index worth a dedicated tool in v1, or does `search_records` cover them
   until there's demand?
