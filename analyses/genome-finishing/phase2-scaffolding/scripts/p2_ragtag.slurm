#!/bin/bash
#SBATCH --job-name=bn_p2_ragtag
#SBATCH --partition=workers
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=16
#SBATCH --mem=64G
#SBATCH --time=12:00:00
#SBATCH --chdir=/moosefs/salehi/ref-refine/assemblies/analysis/genome_finishing_v1/phase2_scaffolding
#SBATCH --output=/moosefs/salehi/ref-refine/assemblies/analysis/genome_finishing_v1/logs/p2_ragtag_%j.out
#SBATCH --error=/moosefs/salehi/ref-refine/assemblies/analysis/genome_finishing_v1/logs/p2_ragtag_%j.err

set -euo pipefail
# RagTag SCAFFOLD mode only (reference-guided ordering/orientation against
# GRCr8). Correction mode is never invoked; query contigs are never broken.
# Usage: p2_ragtag.slurm <hifiasm_gt100kb|verkko_gt100kb>

ASMNAME=$1
P2=/moosefs/salehi/ref-refine/assemblies/analysis/genome_finishing_v1/phase2_scaffolding
REF=/moosefs/salehi/ref-refine/assemblies/analysis/genome_finishing_v1/phase2_scaffolding/shared_inputs/GRCr8.fasta
# (symlinked copy of the verified MFS GRCr8; .fai indexed in our dir - the
# merqury reference directory is never written)
FA=$(ls $P2/$ASMNAME/inputs/*.fasta | head -1)
OUT=$P2/$ASMNAME/ragtag
mkdir -p "$OUT"

export PATH=/home/salehi/miniconda3/envs/assembly_eval/bin:$PATH

test -s "$REF" -a -s "$REF.fai" -a -s "$FA"

ragtag.py scaffold -t 16 -o "$OUT/ragtag_output" "$REF" "$FA"

ls -la "$OUT/ragtag_output"
echo "RAGTAG $ASMNAME DONE"
