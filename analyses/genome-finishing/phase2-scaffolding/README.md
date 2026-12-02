# Phase 2 — Scaffolding of the filtered-ONT assemblies (YaHS + RagTag)

Owner directive: scaffolding only, **no structural correction** — original
assembly contigs must remain intact; YaHS contig/scaffold error correction and
RagTag correction mode are prohibited; YaHS and RagTag results are kept
independent (never combined automatically).

Inputs (all read-only; originals never modified):
- hifiasm ONT >100 kb (fourth assembly):
  `hifiasm_gt100kb/run_20261116_gt100kb_v1/primary.fasta` (153 records,
  2,896,960,740 bp, SHA256 969d768d…a48; validated by 2876352)
- Verkko ONT >100 kb (third assembly):
  `verkko_gt100kb/run_20261114_gt100kb_v1/assembly/assembly.fasta` (214
  records, 2,898,126,803 bp, SHA256 014023b7…03d4; validated by 2875374)
- Hi-C: the validated 1-based deduplicated pairs from the approved mapping
  jobs — 2876891 (fourth, 207,353,551 pairs) and 2876890 (third, 208,098,662
  pairs). Prep job 2924957 verified pair-file headers match the EXACT input
  FASTAs (all chromsize entries equal to the .fai) before any scaffolding;
  no remapping was needed because the exact same FASTAs were used.
  PA5 conversion (5-column YaHS pair format) is a lossless column projection.
- Reference for RagTag: the NCBI-MD5-verified MFS GRCr8
  (`analysis/merqury/reference/GRCr8.fasta`), accessed via a symlinked copy
  in `shared_inputs/` (fai indexed there; the merqury directory was never
  written).

Tools: YaHS 1.2.2 (conda env `yahs`), RagTag 2.1.0 (env `assembly_eval`,
minimap2 2.31-r1302, `-x asm5` default).

## YaHS (jobs 2924972 hifiasm, 2924973 verkko; ~7.5 min each)

Run with BOTH documented correction options disabled:
`yahs --no-contig-ec --no-scaffold-ec --file-type PA5 <fasta> <pairs.pa5>`

**Result: zero joins for BOTH assemblies** (validated, see
`results/p2_yahs_validation.json` + `p2_yahs_summary.tsv`):
- hifiasm_gt100kb: 153 scaffolds = 153 contigs; every AGP component is a
  whole contig spanning its full length; final FASTA records byte-identical
  to the originals (153/153); 0 gap rows introduced.
- verkko_gt100kb: 214 scaffolds = 214 contigs; all AGP/FASTA checks pass
  (214/214 identical); 0 gap rows.

Interpretation: with error correction disabled, YaHS found no
contig-end-to-contig-end link passing its significance thresholds for either
assembly. A diagnostic run WITH default corrections (job 2925090,
`yahs_diagnostic_ec/`, NOT a deliverable — it breaks contigs, which the owner
prohibits) produced 234 scaffolds with 7 joins on hifiasm_gt100kb,
demonstrating that YaHS's joining operates on its own broken-contig graph;
the conservative no-correction configuration makes no unsupported joins, in
line with the no-structural-correction directive.

Outputs: `hifiasm_gt100kb/yahs/` and `verkko_gt100kb/yahs/`
(`*_scaffolds_final.agp` + `.fa` + round AGPs + `.bin` contact archive).

## RagTag scaffold mode (jobs 2925002 hifiasm, 2925003 verkko)

`ragtag.py scaffold -t 16 -o <out> GRCr8.fasta <assembly.fasta>`
(reference-guided ordering/orientation only; correction mode never invoked;
fixed 100 bp N gaps by default).

**Results** (validated by full AGP reconstruction — every scaffold rebuilt
byte-identically from the original contigs; 0 problems both assemblies):

| assembly | scaffolds | multi-contig scaffolds | joins (100 bp gaps) | scaffold N50 | placed seqs (bp) | unplaced seqs (bp) |
|---|---|---|---|---|---|---|
| hifiasm_gt100kb | 132 | 8 | 21 (2,100 bp) | 144,183,308 (contig N50 144,166,104) | 44 (2,886,838,472) | 109 (10,122,268) |
| verkko_gt100kb | 198 | 8 | 16 (1,600 bp) | 146,310,845 (= contig N50) | 50 (2,885,307,538) | 164 (~13.0 Mb) |

Multi-contig scaffolds are named after their GRCr8 reference chromosome
(e.g. `NC_086019.1_RagTag`, up to 8 components) — these are
reference-guided ordering/orientation proposals, not confirmed chromosome
reconstructions. Unplaced contigs remain as identical standalone records.
No contig was broken, trimmed or modified in either run.

Outputs: `<asm>/ragtag/ragtag_output/` (`ragtag.scaffold.agp`,
`ragtag.scaffold.fasta`, `ragtag.scaffold.confidence.txt`, `.stats`).

## Validation scripts and receipts

- `scripts/p2_prep.py` / `p2_prep.slurm` (job 2924957): FASTA/PAIRS
  compatibility verification + PA5 conversion; `prep_validation.json`.
- `scripts/p2_validate_yahs.py`, `scripts/p2_validate_ragtag.py` (login,
  read-only): AGP structural checks + whole-scaffold AGP reconstruction +
  byte-identity of every component sequence.
- `results/p2_yahs_summary.tsv`, `p2_yahs_validation.json`,
  `p2_ragtag_summary.tsv`, `p2_ragtag_validation.json`.

Note on the reverse-complement table: the RagTag validator's IUPAC RC table
was corrected (30-character equal-length mapping incl. R<->Y, K<->M, B<->V,
D<->H, S/W self-complementary, upper+lower case; unit-tested for identity
and involution) before the reported validation numbers were produced. The
earlier equal-length exception never passed validation and no numbers from
the buggy versions are used anywhere.

## Status of related work (not part of this completed stage)

- Phase 1 Verkko-Fillet gap filling: CNS regeneration job 2918880 still
  RUNNING (10/21 consensus packages at last check); Phase 1 results will be
  curated when complete.
- YaHS for the GAP-FILLED Verkko assembly is deferred until Phase 1
  completes (its contigs will differ; the existing pairs CANNOT be reused
  for a different FASTA and would need re-mapping).
