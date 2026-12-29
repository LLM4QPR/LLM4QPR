# Query Plans Data

This folder contains the pre-generated query plans used in the LLM4QPR experiments.

## Download

Due to size constraints (1.69 GB), the query plans are hosted externally:

**Google Drive**: [Download queryPlans.zip](https://drive.google.com/file/d/11HoE8nb1dZKl5ioOyAXoKSb4FAC3kARr/view?usp=sharing)

## Usage

1. Download the `queryPlans.zip` file from the Google Drive link above
2. Extract it to this directory (`LLM4QPR/queryPlans/`)
3. The extracted folder should contain subdirectories for each dataset:
   - `tpch/`
   - `tpcds/`
   - `imdb/`
   - `stats/`

## DuckDB Plans

The DuckDB experiments use DuckDB 1.4.4's plans of the same workloads: its JSON query profiles, of which the models read the operators, estimates and conditions but no execution statistics.

**Google Drive**: [Download queryPlans_duckdb.zip](https://drive.google.com/file/d/1OzP8WfuE5-H0aC4Ney6MQzB7fetpg8Ht/view?usp=sharing) (63 MB, 0.93 GB extracted)

1. Extract `queryPlans_duckdb.zip` to this directory as well. It adds `imdb/duckdb/`, `stats/duckdb/`, `tpch/duckdb/` and `tpcds/duckdb/` next to the PostgreSQL plans.
2. Run `bash setup_duckdb.sh` once. The DuckDB databases hold the same data as the PostgreSQL ones and the DuckDB plans keep PostgreSQL's plan ids, so it links the column statistics (`col_min_max.csv`, `histogram_string.csv`) and the per-query table samples (`long_df_samples.npy`) from `<dataset>/postgres/` into `<dataset>/duckdb/`. TPC-DS comes with its own `long_df_samples.npy`, since its DuckDB queries have other predicates.

## Note

If you need to reproduce these query plans from scratch, see the "Reproducing Query Plans" section in the main README. 