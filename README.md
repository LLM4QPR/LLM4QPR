## 📑 Project Overview

This repository contains the code and experiments for **"An Empirical Evaluation of Pretrained LLMs for Query Plan Representation."**
All results in the paper were produced on Ubuntu 22.04 with CUDA-enabled NVIDIA GPUs.

---

## 📊 Dataset Structure

All experiments (baseline comparison, model size comparison, training ratio analysis) use four datasets: **TPC-H**, **TPC-DS**, **IMDB**, and **STATS**. They run on **PostgreSQL**'s query plans and, optionally, on **DuckDB**'s.

### Required Data Files
- **`queryPlans/<dataset>/postgres/`** (~1.69 GB) - PostgreSQL query plans of TPC-H, TPC-DS, IMDB, and STATS
- **`queryPlans/<dataset>/duckdb/`** (~0.93 GB) - DuckDB query plans of the same datasets (needed only for the DuckDB experiments)

**Download**: See [queryPlans/README.md](queryPlans/README.md) for download instructions.

---

## 🔄 Reproducing Query Plans

If you want to reproduce the query plans in **`queryPlans/`** from scratch, you'll need the following additional data:

### Required for Reproduction
- **`queries/`** - SQL queries used to generate the query plans
- **Database data** - Raw data for each dataset
  - **TPC-H & TPC-DS**: Generated using official TPC toolkits (https://www.tpc.org/)
  - **IMDB**: Downloaded from [Learning-based-cost-estimator](https://github.com/greatji/Learning-based-cost-estimator?tab=readme-ov-file)
  - **STATS**: Downloaded from [End-to-End-CardEst-Benchmark](https://github.com/wuziniu/End-to-End-CardEst-Benchmark/tree/master/datasets/stats_simplified)

The DuckDB plans are DuckDB 1.4.4's JSON query profiles (`PRAGMA enable_profiling = 'json'`) on DuckDB databases that hold the same data. Each profile carries its SQL query in `query_name`.

---

## 🔑 Model Access Requirements

This project uses several LLM families which require authentication:

1. **Apply for access** to the following models on Hugging Face:
   - **Llama models:**
     - [Meta Llama 3.2 Collection](https://huggingface.co/collections/meta-llama/llama-32-66f448ffc8c32f949b04c8cf)
     - [Meta Llama 3.1 Collection](https://huggingface.co/collections/meta-llama/llama-31-669fc079a0c406a149a5738f)
   - **BERT family:**
     - [sentence-transformers/all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2)
     - [google-bert/bert-base-uncased](https://huggingface.co/google-bert/bert-base-uncased)
     - [answerdotai/ModernBERT-base](https://huggingface.co/answerdotai/ModernBERT-base)
   - **Qwen family:**
     - [Qwen 3 Embedding Collection](https://huggingface.co/collections/Qwen/qwen3-embedding)
   - **Gemma family:**
     - [Google Gemma 3 Release Collection](https://huggingface.co/collections/google/gemma-3-release)

2. **Get your Hugging Face token** from  
   https://huggingface.co/settings/tokens

3. **Set up your token** using environment variables:

**macOS/Linux (bash/zsh)**
```bash
export HF_TOKEN="hf_xxx"
```

**Windows PowerShell**
```powershell
$env:HF_TOKEN="hf_xxx"
setx HF_TOKEN "hf_xxx"
```

---

## ⚙️ Environment Setup

| Option                       | When to use                                                                      |
| ---------------------------- | -------------------------------------------------------------------------------- |
| **A. Manual** | You prefer a local/conda environment or need to tweak CUDA, Python, etc.         |
| **B. Docker**    | You want a plug-and-play environment with GPU support                             |

---

## A. Manual installation

```bash
# Run the manual installation script
bash setup_manual.sh
```

**Note**: The script installs PyTorch 2.7.0 (cu126), Transformers 4.55.2, FlashAttention 2.8.3 (prebuilt), and other dependencies.

---

## B. Reproduce with Docker

```bash
# 1. Build the image (takes ~5 min)
docker build -t llm4qpr .

# 2. Run with GPU passthrough and mount your workspace
docker run --gpus all -it \
  --shm-size 16g \
  -v $(pwd):/workspace \
  --name my-container \
  llm4qpr \
  bash

# 3. Stop the container
docker stop my-container

# 4. Restart the container
docker start -ai my-container

# 5. Remove the container
docker rm my-container
```

The Dockerfile (see `Dockerfile`) is based on **`nvidia/cuda:12.1.1-devel-ubuntu22.04`** and installs:

* Python 3.11 (in `/venv`)
* PyTorch 2.7.0 (cu126)
* `transformers==4.55.2`, `peft==0.15.2`, `bitsandbytes==0.46.0`
* FlashAttention 2.8.3 prebuilt (CUDA 12 + Torch 2.7)

---

## 🏃 Quick Start

### Prerequisites
1. **NVIDIA GPU**  
2. **Hugging Face token** with Llama, Qwen, Gemma, Bert access  

### Step-by-Step Setup

```bash
# 1. Clone the repo
git clone https://github.com/LLM4QPR/LLM4QPR.git
cd LLM4QPR

# 2. Download query plans (see subdirectory README files)

# 3. Set your Hugging Face token
export HF_TOKEN="your_hf_token_here"

# 4. Build & run Docker OR run manual setup script

# 5. Run experiments (the scripts run from experiments/)
cd experiments

# For pretrained LLM experiments:
bash experiment_scripts/run_different_llms.sh

# For baselines:
bash experiment_scripts/run_baseline_comparison.sh

# For training set size experiments:
bash experiment_scripts/run_training_ratio_analysis.sh
```

### Output Files

After running experiments, you'll find:
- **`experiments/results/`** — error distribution CSVs  
- **`experiments/logs/`** — training & inference logs  
- **`experiments/embeddings/`** — saved query plan embeddings  

---

## 🗄️ DuckDB

The experiment scripts also run on the DuckDB plans. Download and set them up as described in [queryPlans/README.md](queryPlans/README.md) (including `bash queryPlans/setup_duckdb.sh`), then set `DB_ENGINE=duckdb`:

```bash
cd experiments
DB_ENGINE=duckdb bash experiment_scripts/run_different_llms.sh
DB_ENGINE=duckdb bash experiment_scripts/run_baseline_comparison.sh
```

`train.py` takes `--db duckdb`. Result and log names carry `duckdb` instead of `postgres`, and finetuned-model names carry `_duckdb` after the training workloads. Not available with DuckDB: the native-estimate baseline (`postgres`) for cost, since DuckDB's plans print no cost estimate; cardinality on `job_full`; `BUCKETIZE_INPUT`; and the cross-workload datasets (`deepdb_augmented/`), which have PostgreSQL plans only.

---

## 🧮 Pooling

An LLM returns one vector per token of a plan, and pooling combines them into one plan vector. By default (`auto`), BERT pools at `[CLS]`, the Qwen models (Qwen3-Embedding, Qwen3) at the last token, and the other models (SentenceBert, ModernBERT, Gemma, Llama, GPT-OSS) by the mean of their tokens. Set `POOLING` to `cls`, `mean` or `last` to use one pooling for every model:

```bash
cd experiments
POOLING=mean bash experiment_scripts/run_different_llms.sh
```

`train.py` takes the same choice as `--pooling`. The names of results, logs, embeddings and finetuned models of a pooling other than `auto` carry `_pool-<pooling>`. Earlier versions of this code pooled SentenceBert and ModernBERT at `[CLS]`: delete their embeddings (`experiments/embeddings/`) and finetuned models (`experiments/finetuned_models/`) from such runs before running them again.

---

## 📚 Citations

If you use this code in your research, please cite the related works:

### Related Work
This repository is based on:

```
@article{DBLP:journals/pvldb/ZhaoLC23,
  author       = {Yue Zhao and
                  Zhaodonghui Li and
                  Gao Cong},
  title        = {A Comparative Study and Component Analysis of Query Plan Representation
                  Techniques in {ML4DB} Studies},
  journal      = {Proc. {VLDB} Endow.},
  volume       = {17},
  number       = {4},
  pages        = {823--835},
  year         = {2023},
  url          = {https://www.vldb.org/pvldb/vol17/p823-zhao.pdf},
  doi          = {10.14778/3636218.3636235}
}
```

### Datasets

**IMDB Dataset**
```
@article{DBLP:journals/pvldb/SunL19,
  author       = {Ji Sun and Guoliang Li},
  title        = {An End-to-End Learning-based Cost Estimator},
  journal      = {Proc. {VLDB} Endow.},
  volume       = {13},
  number       = {3},
  pages        = {307--319},
  year         = {2019},
  url          = {http://www.vldb.org/pvldb/vol13/p307-sun.pdf},
  doi          = {10.14778/3368289.3368296}
}
```

**STATS Dataset**
```
@article{DBLP:journals/pvldb/HanWWZYTZCQPQZL21,
  author       = {Yuxing Han and
                  Ziniu Wu and
                  Peizhi Wu and
                  Rong Zhu and
                  Jingyi Yang and
                  Liang Wei Tan and
                  Kai Zeng and
                  Gao Cong and
                  Yanzhao Qin and
                  Andreas Pfadler and
                  Zhengping Qian and
                  Jingren Zhou and
                  Jiangneng Li and
                  Bin Cui},
  title        = {Cardinality Estimation in {DBMS:} {A} Comprehensive Benchmark Evaluation},
  journal      = {Proc. {VLDB} Endow.},
  volume       = {15},
  number       = {4},
  pages        = {752--765},
  year         = {2021},
  url          = {https://www.vldb.org/pvldb/vol15/p752-zhu.pdf},
  doi          = {10.14778/3503585.3503586}
}
```
