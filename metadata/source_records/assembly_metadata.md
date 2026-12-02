# Brown Norway assembly run metadata

These new hifiasm hybrid_v1 and Verkko runs combine the four validated PacBio HiFi
runs, the validated ONT ultra-long FASTQ, and the validated ERR5309023 Hi-C pair.

The data are associated with the Brown Norway BN/NHsdMcwi inbred strain. The HiFi
runs and ERR5309023 have different public BioSample accessions, and the ONT source
has no independently confirmed public sample accession in the local provenance
record. The assembly therefore permits data from different animals of the same
inbred strain. It does not claim that the reads came from one individual.

Previous assembly outputs are preserved. Each submitted job writes to a new
job-specific directory: `hifiasm/run_<jobid>` or `verkko/run_<jobid>`.

## Strategy status correction — 2026-11-13

Only two project assembly strategies are complete: hifiasm hybrid_v1 job 2871178
and Verkko job 2871179. Both use all four HiFi runs, the supplied ONT dataset and
Hi-C. No third assembly using ONT source reads strictly longer than 100,000 bp
has been generated or submitted. GRCr8 is an external reference; hifiasm
haplotype FASTAs are additional representations, not independent strategies.

The canonical prospective workflow is
`analysis/COMPREHENSIVE_EVALUATION_AND_SCAFFOLDING_PLAN.md`.
Read-length QC is separate from assembly. Any filtering/new assembly requires
reviewed provenance/resources and workflow approval; existing assemblies remain
unchanged. The original restart observations below are historical.

Dataset preparation was subsequently approved and completed (2026-11-13):
filtering/validation 2873308, followed by source-provenance check 2873410.
The separate gzip-compatible BGZF FASTQ is
`analysis/ont_gt100kb_strategy/runs/filter_2873308/results/reads.ont.source_gt100000.fastq.gz`.
It contains 673,628 actual source reads / 103,191,716,839 bases, strictly >100,000
bp, read N50 152,962 bp, maximum 1,919,111 bp, nominal coverage 36.2076x at 2.85 Gb.
The original input checksum matched its prior canonical export; selected records
and qualities were preserved, without +100 length adjustments or synthetic bases.
Sampled long reads match complete source-BAM basecalls; upstream basecaller trim
is not excluded. See `analysis/ont_gt100kb_strategy/FILTER_EXECUTION.md`.
This is a prepared input dataset, **not a generated third assembly**. Verkko
assembly was still unapproved at that dataset-preparation checkpoint.

Later owner approval (2026-11-14) authorized this specific third Verkko assembly.
Checksum/environment preflight 2873537 passed; assembly **2873575** was submitted
at 00:47:39 UTC, 1 node/64 CPUs/700G/7 days, and is **PENDING Resources** at 00:49 UTC.
New output: `verkko_gt100kb/run_20261114_gt100kb_v1/assembly/assembly.fasta`.
See `verkko_gt100kb/README.md` and its `provenance/` directory for the approved
exact command, seven input fingerprints, environment and submission records.
Only two project strategies remain completed; the third is submitted, not complete.
Original assemblies remain unchanged; no old cache reuse, extra downstream
analysis, Git commit or push is authorized by this launch.

For the 2026-11-05 restart, hifiasm job 2871178 runs from
`hifiasm/run_2871178` on tux05; Verkko job 2871179 runs from
`verkko/run_2871179` on tux06. Both use 64 CPUs, 700G memory, and a seven-day
limit. The four moved HiFi files and ONT file matched their recorded SHA256
checksums on tux05. Local hybrid_v1 executable `tools/hifiasm` has SHA256
`eef06a643cade721fe1adca6ea93d1d0fc0cb0395d3fefbc02d290d056f66680` and
reports version 0.25.1-r942. Sequencing inputs and this executable resolve
under the assemblies directory; neither submitted runtime command depends on
`/moosefs/raid5/`.
