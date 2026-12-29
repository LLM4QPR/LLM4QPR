"""
Field categories for DuckDB query plans.

DuckDB plans are DuckDB 1.4.4's JSON query profiles (PRAGMA enable_profiling = 'json'):
  root:  query-level fields (latency, rows_returned, cpu_time, ..., query_name) + children
  nodes: operator_name, operator_type, extra_info{...}, children[...] + per-operator timing/cardinality fields
  extra_info: Estimated Cardinality, Join Type, Conditions, Filters, Table, Type, Projections, Expression,
              Order By, Groups, Aggregates, Top, Delim Index, CTE Name, CTE Index, Table Index

As for PostgreSQL, the model input keeps only the keys plain EXPLAIN prints: the operator tree with each operator's
name and extra_info (including the optimizer's Estimated Cardinality). Every other key is measured at execution,
so the 'runtime' set below is ALWAYS removed. It also contains 'query_name' (the SQL text), which plain EXPLAIN
does not print. Labels (latency -> cost, rows_returned -> cardinality) are read before cleaning. Two values of the
profile can differ from plain EXPLAIN's: a scan's Type is 'Index Scan' when DuckDB chose an index scan at run time
(plain EXPLAIN prints 'Sequential Scan'), and a root PROJECTION over ORDER_BY / STREAMING_LIMIT carries its input's
Estimated Cardinality (plain EXPLAIN prints 0). The 'cost' and 'metadata_and_config' categories are empty for DuckDB.
"""

FIELD_CATEGORIES = {
    'operator_structure_and_config': {
        'operator_name',
        'operator_type',
        'Join Type',
        'Table',
        'Type',
        'Projections',
        'Order By',
        'Aggregates',
        'Top',
        'Delim Index',
        'CTE Name',
        'CTE Index',
        'Table Index',
    },
    'cost': {
        # DuckDB plans expose no cost estimate.
    },
    'cardinality': {
        'Estimated Cardinality',
    },
    'conditions_and_filters': {
        'Conditions',
        'Filters',
        'Expression',   # a FILTER's predicate (PostgreSQL: Filter)
        'Groups',       # GROUP BY keys (PostgreSQL: Group Key)
    },
    'metadata_and_config': {
        # query_name (the SQL) is always removed: see 'runtime'.
    },
    'runtime': {
        # query-level fields measured at execution (root)
        'latency',
        'rows_returned',
        'result_set_size',
        'cpu_time',
        'blocked_thread_time',
        'system_peak_buffer_memory',
        'system_peak_temp_dir_size',
        'total_bytes_read',
        'total_bytes_written',
        'cumulative_cardinality',
        'cumulative_rows_scanned',
        # operator-level fields measured at execution (result_set_size, cpu_time and total_bytes_* also
        # appear on operators)
        'operator_timing',
        'operator_cardinality',
        'operator_rows_scanned',
        # the SQL text, not printed by plain EXPLAIN
        'query_name',
    },
}


def get_fields_to_remove(removed_categories):
    """Fields of the given ablation categories ('runtime' is always removed and need not be listed)."""
    if not removed_categories:
        return set()
    valid = {'operator_structure_and_config', 'cost', 'cardinality', 'conditions_and_filters', 'metadata_and_config'}
    out = set()
    for c in removed_categories:
        if c == 'runtime':
            continue
        if c in valid:
            out.update(FIELD_CATEGORIES[c])
        else:
            print(f"Warning: Unknown field category '{c}'. Valid categories: {sorted(valid)}")
    return out
