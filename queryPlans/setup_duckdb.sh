#!/bin/bash
# Run once after extracting the DuckDB plans (see README.md). The DuckDB databases hold the same data as the
# PostgreSQL ones and the DuckDB plans keep PostgreSQL's plan ids, so the DuckDB plan directories reuse PostgreSQL's
# column statistics (col_min_max.csv, histogram_string.csv) and per-query table samples (long_df_samples.npy): this
# links them from <workload>/postgres/ into <workload>/duckdb/. TPC-DS ships its own long_df_samples.npy (its DuckDB
# queries have other predicates), which is kept.
cd "$(dirname "${BASH_SOURCE[0]}")" || exit 1
for wl in imdb stats tpch tpcds; do
  if [ ! -d "$wl/duckdb" ]; then
    echo "$wl/duckdb not found: extract queryPlans_duckdb.zip in the repository root first"
    exit 1
  fi
  for f in col_min_max.csv histogram_string.csv long_df_samples.npy; do
    if [ ! -e "$wl/duckdb/$f" ]; then   # missing, or a broken link
      if [ ! -e "$wl/postgres/$f" ]; then
        echo "$wl/postgres/$f not found: extract queryPlans.zip in the repository root first"
        exit 1
      fi
      ln -sfn "../postgres/$f" "$wl/duckdb/$f" || exit 1
    fi
  done
done
echo "DuckDB plan directories are ready"
