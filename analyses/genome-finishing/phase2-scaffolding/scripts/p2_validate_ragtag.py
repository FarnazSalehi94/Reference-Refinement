#!/usr/bin/env python3
"""Phase 2 validation: RagTag scaffold-mode outputs (both assemblies).

RagTag scaffold mode was run against the verified MFS GRCr8 reference with
defaults (no correction mode ever invoked). Validation:
 1. AGP: every W component is a WHOLE contig (component spans full contig
    length); contigs appear at most once; gaps are fixed 100 bp (default,
    no -r); no contig is broken into pieces.
 2. FASTA: placed contig sequences byte-identical to originals.
 3. Stats: scaffolds, joins, placed/unplaced sequences and bp, N50.
Outputs: results/p2_ragtag_summary.tsv + p2_ragtag_validation.json
"""
import os, json
import pandas as pd

P2 = "/moosefs/salehi/ref-refine/assemblies/analysis/genome_finishing_v1/phase2_scaffolding"
OUT = os.path.join(P2, "results")

ASMS = {
    "hifiasm_gt100kb": {
        "orig_fasta": "/moosefs/salehi/ref-refine/assemblies/hifiasm_gt100kb/run_20261116_gt100kb_v1/primary.fasta",
        "outdir": f"{P2}/hifiasm_gt100kb/ragtag/ragtag_output",
        "slurm": "2925002",
    },
    "verkko_gt100kb": {
        "orig_fasta": "/moosefs/salehi/ref-refine/assemblies/verkko_gt100kb/run_20261114_gt100kb_v1/assembly/assembly.fasta",
        "outdir": f"{P2}/verkko_gt100kb/ragtag/ragtag_output",
        "slurm": "2925003",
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
    agp = pd.read_csv(os.path.join(spec["outdir"], "ragtag.scaffold.agp"), sep="\t",
                      header=None, comment="#",
                      names=["object","object_beg","object_end","part_number",
                             "component_type","component_id","component_beg",
                             "component_end","orientation"])
    # AGP 2.1 U rows carry string fields (gap_type etc.) -> cast per W row
    for c in ["object_beg", "object_end", "part_number", "component_beg", "component_end"]:
        agp[c] = pd.to_numeric(agp[c], errors="coerce")
    fasta = read_fasta(os.path.join(spec["outdir"], "ragtag.scaffold.fasta"))

    problems = []
    w = agp[agp.component_type == "W"]
    gaps = agp[agp.component_type.isin(["N", "U"])]
    seen = {}
    for _, r in w.iterrows():
        cid = r.component_id
        clen = len(orig.get(cid, ""))
        if clen == 0:
            problems.append(f"unknown contig {cid}")
            continue
        span = r.component_end - r.component_beg + 1
        if r.component_beg != 1 or r.component_end != clen:
            problems.append(f"{cid}: partial placement {r.component_beg}-{r.component_end} vs len {clen}")
        if r.orientation not in ("+", "-", "?", "0", "na"):
            problems.append(f"{cid}: orientation {r.orientation}")
        seen[cid] = seen.get(cid, 0) + 1
    for cid, n in seen.items():
        if n != 1:
            problems.append(f"{cid}: placed {n} times")
    for _, r in gaps.iterrows():
        g = r.object_end - r.object_beg + 1
        if g != 100:
            problems.append(f"gap of {g}bp (expected fixed 100bp default)")

    # sequence identity by FULL AGP reconstruction: rebuild every scaffold
    # from the ORIGINAL contigs (orient per AGP, 100xN for gap rows) and
    # compare byte-for-byte with the scaffold FASTA. This proves at once:
    # contig sequences unmodified, AGP consistent with FASTA, gaps exactly
    # 100 Ns, and each contig used exactly once.
    _rc_tr = str.maketrans("ACGTNacgtnRYKMSWBDHVrykmswbdhv",
                           "TGCANtgcanYRMKSWVHDByrmkswvhdb")
    def rc(s):
        return s.translate(_rc_tr)[::-1]

    scaff_rows = {}
    for _, r in agp.iterrows():
        scaff_rows.setdefault(r.object, []).append(r)
    reconstructed_ok, reconstructed_bad = 0, 0
    used_count = {}
    for obj, parts in scaff_rows.items():
        parts = sorted(parts, key=lambda x: x.part_number)
        seq = []
        for r in parts:
            if r.component_type == "W":
                cseq = orig.get(r.component_id)
                if cseq is None:
                    problems.append(f"{obj}: unknown component {r.component_id}")
                    seq = None
                    break
                used_count[r.component_id] = used_count.get(r.component_id, 0) + 1
                seq.append(cseq if r.orientation != "-" else rc(cseq))
            else:  # N/U gap row (AGP 2.1): object_end-beg+1 Ns
                seq.append("N" * int(r.object_end - r.object_beg + 1))
        if seq is None:
            continue
        built = "".join(seq)
        if fasta.get(obj) == built:
            reconstructed_ok += 1
        else:
            reconstructed_bad += 1
            problems.append(f"{obj}: scaffold FASTA does not match AGP reconstruction")
    for cid, n in used_count.items():
        if n != 1:
            problems.append(f"{cid}: used {n} times in scaffolds")

    # unplaced contigs must appear as identical standalone records
    unplaced_ids = set(orig) - set(used_count)
    identical = 0
    for cid in unplaced_ids:
        hits = [k for k, s in fasta.items() if s == orig[cid]]
        if len(hits) != 1:
            problems.append(f"unplaced contig {cid}: {len(hits)} identical standalone records")
        else:
            identical += 1

    scaff = {}
    for _, r in w.iterrows():
        scaff.setdefault(r.object, []).append(r)
    scaf_lens = []
    for obj, parts in scaff.items():
        parts = sorted(parts, key=lambda x: x.part_number)
        scaf_lens.append(int(parts[-1].object_end))
    multi = sum(1 for obj, parts in scaff.items() if len(parts) > 1)

    # ragtag stats file
    stats = {}
    with open(os.path.join(spec["outdir"], "ragtag.scaffold.stats")) as fh:
        hdr = fh.readline().rstrip("\n").split("\t")
        vals = fh.readline().rstrip("\n").split("\t")
        stats = dict(zip(hdr, vals))

    row = {
        "assembly": name, "job": spec["slurm"],
        "original_contigs": len(orig),
        "original_total_bp": sum(len(s) for s in orig.values()),
        "original_N50_contigs": n50([len(s) for s in orig.values()]),
        "ragtag_scaffolds": len(scaff),
        "scaffolds_with_multiple_contigs": multi,
        "proposed_joins_gap_rows": len(gaps),
        "scaffold_N50": n50(scaf_lens),
        "placed_sequences": stats.get("placed_sequences"),
        "placed_bp": stats.get("placed_bp"),
        "unplaced_sequences": stats.get("unplaced_sequences"),
        "unplaced_bp": stats.get("unplaced_bp"),
        "gap_bp_total": stats.get("gap_bp"),
        "scaffolds_reconstructed_identical": reconstructed_ok,
        "scaffolds_reconstruction_mismatch": reconstructed_bad,
        "unplaced_identical_standalone": identical,
        "problems": len(problems),
    }
    summary_rows.append(row)
    report[name] = {"problems": problems, "row": row}

pd.DataFrame(summary_rows).to_csv(os.path.join(OUT, "p2_ragtag_summary.tsv"), sep="\t", index=False)
with open(os.path.join(OUT, "p2_ragtag_validation.json"), "w") as fh:
    json.dump(report, fh, indent=2)
for r in summary_rows:
    print(r["assembly"], "scaffolds:", r["ragtag_scaffolds"], "multi:", r["scaffolds_with_multiple_contigs"],
          "reconstructed_identical:", r["scaffolds_reconstructed_identical"],
          "mismatch:", r["scaffolds_reconstruction_mismatch"],
          "unplaced_identical:", r["unplaced_identical_standalone"],
          "problems:", r["problems"])
print("done")
