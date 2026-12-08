# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.1] - 2026-12-08

### Fixed

* **Links on the PyPI page.** The README's links to the MCP client and authentication guides
  now point at GitHub, so they work on PyPI too. The project page also links to the
  repository, changelog and issue tracker.


## [0.1.0] - 2026-12-08

First release of OSDU MCP Toolkit, an MCP server that gives AI assistants read-only search
over OSDU well, seismic and Reservoir DDMS data. Install it from PyPI with
`uvx osdu-mcp-toolkit`; see the README for MCP client setup.

### Added

* **Search tools**, each targeting one OSDU kind with plain arguments (bounding box, country,
  basin, field, source, name) and a declared set of returned fields, so the assistant never
  writes Elasticsearch queries: `query_wells`, `query_well_trajectories`, `query_well_logs`,
  `query_well_marker_sets`, `query_seismic_trace_data` and `query_seismic_datasets`.
* **Reservoir DDMS tools**: `query_available_dataspaces` and `query_dataspace_files`.
* **`health_check`**, reporting connectivity, authentication status and search service health.
* **The `guide_search_patterns` prompt** and the `reference://quick-start-workflows.md`
  resource.
* **Azure sign-in in the browser** (OAuth authorization code), as a public client or, with
  `OSDU_AUTH_CLIENT_SECRET`, as a confidential client. MSAL keeps the tokens in an
  OS-encrypted cache (DPAPI, Keychain or libsecret) at `~/.osdu-mcp-toolkit/`, so later calls
  and restarts sign in silently. No token is ever put in configuration or passed as a tool
  argument.
* **Configuration through environment variables**: `OSDU_BASE_URL`, `OSDU_PARTITION_ID` and the
  `OSDU_AUTH_*` settings. See the README for the full reference.

The server is read-only: it does not create, update or delete data.

Originally derived from [OSDU MCP Server](https://github.com/danielscholl/osdu-mcp-server)
(Apache-2.0).
