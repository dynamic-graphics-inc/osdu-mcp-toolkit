# Quick Start Workflows

Common OSDU MCP Toolkit workflows and operational tips. Tool signatures come from `tools/list`;
this document covers the order to call them in and why. The server is read-only.

## 1. Verify OSDU Connectivity

```
1. Use tool: health_check
   Arguments: include_services=true, include_auth=true
   Result: Authentication status and search service availability
```

## 2. Find Wells and Their Data

```
1. Find wells: query_wells
   Arguments: bounding_box, country, basin, field and/or source
   Result: Well IDs, names, locations and geo contexts

2. Fetch well data for those IDs (or for a field directly):
   - query_well_trajectories
   - query_well_logs          (includes the curves each log holds)
   - query_well_marker_sets   (includes the top picks themselves)
   Arguments: well_ids=[...], field="..." or both
```

## 3. Find Seismic

```
1. Find seismic: query_seismic_trace_data
   Arguments: bounding_box, country, basin, field, source and/or name
   Result: Trace data records and the dataset IDs they reference

2. Locate files: query_seismic_datasets
   Arguments: dataset_ids=[...]
   Result: File locations for each dataset
```

## 4. Explore Reservoir DDMS

```
1. List dataspaces: query_available_dataspaces
   Arguments: name_pattern (optional)

2. List files in one: query_dataspace_files
   Arguments: dataspace_name, item_pattern (optional)
```

Invoke the `guide_search_patterns` prompt for worked examples of every search tool.

## Pro Tips

- **Start with health**: verify connectivity with `health_check` before other operations
- **Names, not IDs**: `country`, `basin` and `field` accept names, aliases or partial names;
  ambiguous names come back as a list of candidates to choose from
- **Pagination**: use `limit`/`offset` for large result sets
- **Authentication issues**: `health_check` with `include_auth=true` reports the credential
  status and the steps to fix it
