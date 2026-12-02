#!/bin/bash
#SBATCH --job-name=bn_p2_prep
#SBATCH --partition=workers
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=04:00:00
#SBATCH --chdir=/moosefs/salehi/ref-refine/assemblies/analysis/genome_finishing_v1
#SBATCH --output=/moosefs/salehi/ref-refine/assemblies/analysis/genome_finishing_v1/logs/p2_prep_%j.out
#SBATCH --error=/moosefs/salehi/ref-refine/assemblies/analysis/genome_finishing_v1/logs/p2_prep_%j.err

set -euo pipefail
/home/salehi/miniconda3/bin/conda run --no-capture-output -n assembly_eval \
  python /moosefs/salehi/ref-refine/assemblies/analysis/genome_finishing_v1/scripts/p2_prep.py
