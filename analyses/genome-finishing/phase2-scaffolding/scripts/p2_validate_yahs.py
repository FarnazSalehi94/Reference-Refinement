#!/usr/bin/env python3
"""Phase 2 validation: YaHS (error-correction-disabled) outputs.

For each assembly (hifiasm_gt100kb, verkko_gt100kb):
 1. Parse *_scaffolds_final.agp:
    - every component must be a W row (object/whole-contig) - no contig ever
      broken into pieces (no 'W'-fragment rows or gaps introduced inside a
      contig)
    - each original contig appears exactly once, spanning its FULL length
      (component_start=1, component_end=contig_length), orientation +/- only
    - count N/U gap rows = proposed inter-contig joins
 2. Verify the final FASTA against the ORIGINAL assembly (read-only):
    - record count and per-record full-sequence MD5 identical => no original
      contig sequence modified
 3. Compute scaffold stats: scaffold count, scaffold N50, total bp, gap bp
    introduced (AGP N rows x 200bp default? YaHS uses 200bp joins)
 4. Emit results/p2_yahs_validation.json + results/p2_yahs_summary.tsv
"""
import os, json, hashlib, re
import pandas as pd

P2 = "/moosefs/salehi/ref-refine/assemblies/analysis/genome_finishing_v1/phase2_scaffolding"
OUT = "/moosefs/salehi/ref-refine/assemblies/analysis/genome_finishing_v1/phase2_scaffolding/results"
os.makedirs(OUT, exist_ok=True)

ASMS = {
    "hifiasm_gt100kb": {
        "orig_fasta": "/moosefs/salehi/ref-refine/assemblies/hifiasm_gt100kb/run_20261116_gt100kb_v1/primary.fasta",
        "agp": f"{P2}/hifiasm_gt100kb/yahs/hifiasm_gt100kb.yahs_scaffolds_final.agp",
        "fa": f"{P2}/hifiasm_gt100kb/yahs/hifiasm_gt100kb.yahs_scaffolds_final.fa",
        "slurm": "2924972",
    },
    "verkko_gt100kb": {
        "orig_fasta": "/moosefs/salehi/ref-refine/assemblies/verkko_gt100kb/run_20261114_gt100kb_v1/assembly/assembly.fasta",
        "agp": f"{P2}/verkko_gt100kb/yahs/verkko_gt100kb.yahs_scaffolds_final.agp",
        "fa": f"{P2}/verkko_gt100kb/yahs/verkko_gt100kb.yahs_scaffolds_final.fa",
        "slurm": "2924973",
    },
}

def read_fasta(path):
    recs, name, seq = {}, None, []
    with open(path) as fh:
        for line in fh:
            if line.startswith(">"):
                if name is not None:
                    recs[name] = "".join(seq)
                name, seq = line[1:].strip().split()[0], []
            else:
                seq.append(line.strip())
    if name is not None:
        recs[name] = "".join(seq)
    return recs

def n50(lengths):
    lengths = sorted(lengths, reverse=True)
    tot = sum(lengths)
    c = 0
    for l in lengths:
        c += l
        if c >= tot / 2:
            return l
    return 0

summary_rows, report = [], {}
for name, spec in ASMS.items():
    orig = read_fasta(spec["orig_fasta"])
    new = read_fasta(spec["fa"])

    agp = pd.read_csv(spec["agp"], sep="\t", header=None, comment=None,
                      names=["object","object_beg","object_end","part_number",
                             "component_type","component_id","component_beg",
                             "component_end","orientation"])
    w = agp[agp.component_type == "W"]
    gaps = agp[agp.component_type.isin(["N", "U"])]

    problems = []
    # 1. whole-contig components, full length, exactly once
    seen = {}
    for _, r in w.iterrows():
        cid = r.component_id
        clen = len(orig.get(cid, ""))
        if clen == 0:
            problems.append(f"unknown contig {cid}")
            continue
        span = r.component_end - r.component_beg + 1
        if r.component_beg != 1 or r.component_end != clen:
            problems.append(f"{cid}: partial placement {r.component_beg}-{r.component_end} (len {clen})")
        if span != clen:
            problems.append(f"{cid}: span {span} != contig len {clen}")
        if r.orientation not in ("+", "-"):
            problems.append(f"{cid}: bad orientation {r.orientation}")
        seen[cid] = seen.get(cid, 0) + 1
    for cid, n in seen.items():
        if n != 1:
            problems.append(f"{cid}: appears {n} times")
    missing = set(orig) - set(seen)
    if missing:
        problems.append(f"contigs missing from AGP: {sorted(missing)[:5]}")

    # 2. fasta identity vs original
    if len(new) != len(orig):
        problems.append(f"record count {len(new)} != original {len(orig)}")
    renamed = 0
    for cid, oseq in orig.items():
        # YaHS may rename records (scaffold_1 etc.) - match by sequence
        hits = [k for k, s in new.items() if s == oseq]
        if len(hits) != 1:
            problems.append(f"contig {cid}: {len(hits)} identical-sequence records in output FASTA")
        else:
            renamed += 1

    # 3. stats
    scaff = {}
    for _, r in w.iterrows():
        scaff.setdefault(r.object, []).append(r)
    scaf_lens = []
    for obj, parts in scaff.items():
        parts = sorted(parts, key=lambda x: x.part_number)
        # object_end of last part gives scaffold length
        scaf_lens.append(int(parts[-1].object_end))

    joins = len(gaps)
    gap_bp = int(gaps.component_end.sub(gaps.component_beg).add(1).sum()) if len(gaps) else 0

    row = {
        "assembly": name,
        "job": spec["slurm"],
        "original_contigs": len(orig),
        "original_total_bp": sum(len(s) for s in orig.values()),
        "original_N50_contigs": n50([len(s) for s in orig.values()]),
        "yahs_scaffolds": len(scaff),
        "scaffold_N50": n50(scaf_lens),
        "total_bp": sum(scaf_lens),
        "proposed_joins": joins,
        "gap_bp_introduced": gap_bp,
        "contigs_broken_or_modified": len(problems) > 0,
        "identical_sequence_records": renamed,
    }
    summary_rows.append(row)
    report[name] = {"problems": problems, "row": row,
                    "agp": spec["agp"], "fasta": spec["fa"]}

pd.DataFrame(summary_rows).to_csv(os.path.join(OUT, "p2_yahs_summary.tsv"), sep="\t", index=False)
with open(os.path.join(OUT, "p2_yahs_validation.json"), "w") as fh:
    json.dump(report, fh, indent=2)
for r in summary_rows:
    print(r["assembly"], "joins:", r["proposed_joins"], "broken/modified:", r["contigs_broken_or_modified"],
          "identical:", r["identical_sequence_records"], "/", r["original_contigs"])
print("done")
