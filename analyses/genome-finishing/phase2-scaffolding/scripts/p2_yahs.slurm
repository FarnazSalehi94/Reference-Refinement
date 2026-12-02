#!/bin/bash
#SBATCH --job-name=bn_p2_yahs
#SBATCH --partition=workers
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --time=01-00:00:00
#SBATCH --chdir=/moosefs/salehi/ref-refine/assemblies/analysis/genome_finishing_v1/phase2_scaffolding
#SBATCH --output=/moosefs/salehi/ref-refine/assemblies/analysis/genome_finishing_v1/logs/p2_yahs_%j.out
#SBATCH --error=/moosefs/salehi/ref-refine/assemblies/analysis/genome_finishing_v1/logs/p2_yahs_%j.err

set -euo pipefail
# YaHS scaffolding of one filtered-ONT assembly with validated Hi-C pairs
# (converted to PA5 by p2_prep). Contig error correction and scaffold error
# correction are BOTH disabled (--no-contig-ec --no-scaffold-ec):
# no contig is ever broken, split or reoriented by error correction - only
# evidence-based ordering/orientation of intact contigs.
# Usage: p2_yahs.slurm <hifiasm_gt100kb|verkko_gt100kb>

ASMNAME=$1
P2=/moosefs/salehi/ref-refine/assemblies/analysis/genome_finishing_v1/phase2_scaffolding
Y=/home/salehi/miniconda3/envs/yahs/bin/yahs

FA=$P2/$ASMNAME/inputs/$(basename $(readlink -f $P2/$ASMNAME/inputs/*.fasta | head -1))
# resolve: the inputs dir holds exactly one fasta symlink
FA=$(ls $P2/$ASMNAME/inputs/*.fasta | head -1)
PA5=$P2/$ASMNAME/inputs/$ASMNAME.yahs.pa5
OUTDIR=$P2/$ASMNAME/yahs
mkdir -p "$OUTDIR"

test -s "$FA" -a -s "$FA.fai" -a -s "$PA5"

$Y -o "$OUTDIR/$ASMNAME.yahs" \
   --no-contig-ec --no-scaffold-ec \
   --file-type PA5 \
   "$FA" "$PA5"

ls -la "$OUTDIR"
echo "YAHS $ASMNAME DONE"
