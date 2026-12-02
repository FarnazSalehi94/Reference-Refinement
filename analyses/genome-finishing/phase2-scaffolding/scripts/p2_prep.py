#!/usr/bin/env python3
"""Phase 2 prep: prepare scaffolding inputs for the two filtered-ONT
assemblies (hifiasm_gt100kb = fourth, verkko_gt100kb original = third).

- symlink each assembly FASTA into the phase-2 inputs dir (originals never
  written; .fai files are created next to the symlinks, in our dir)
- verify the existing VALIDATED dedup pairs (from hic mapping 2876891/2876890)
  are compatible with the EXACT input FASTA: all chromsize header entries must
  match the .fai (names and lengths); total records compared too
- convert pairs (4DN 8-column) -> YaHS PA5 (5 columns: readID chrom1 pos1
  chrom2 pos2), streaming, read-only on the source
- write validation JSON + checksums
"""
import os, sys, json, hashlib

P2 = "/moosefs/salehi/ref-refine/assemblies/analysis/genome_finishing_v1/phase2_scaffolding"
SAMTOOLS = "/home/salehi/miniconda3/envs/verkko/bin/samtools"

ASM = {
    "hifiasm_gt100kb": {
        "fasta": "/moosefs/salehi/ref-refine/assemblies/hifiasm_gt100kb/run_20261116_gt100kb_v1/primary.fasta",
        "pairs": "/moosefs/salehi/ref-refine/assemblies/analysis/comprehensive_evaluation/new_assembly_evaluations_20261117/runs/hic_map_hifiasm_gt100kb_2876891/results/valid_dedup.pairs",
    },
    "verkko_gt100kb": {
        "fasta": "/moosefs/salehi/ref-refine/assemblies/verkko_gt100kb/run_20261114_gt100kb_v1/assembly/assembly.fasta",
        "pairs": "/moosefs/salehi/ref-refine/assemblies/analysis/comprehensive_evaluation/new_assembly_evaluations_20261117/runs/hic_map_verkko_gt100kb_2876890/results/valid_dedup.pairs",
    },
}

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()

report = {}
for name, spec in ASM.items():
    d = os.path.join(P2, name, "inputs")
    os.makedirs(d, exist_ok=True)
    link = os.path.join(d, os.path.basename(spec["fasta"]))
    if not os.path.exists(link):
        os.symlink(os.path.abspath(spec["fasta"]), link)
    # index next to our symlink
    fai = link + ".fai"
    if not os.path.exists(fai):
        rc = os.system(f"{SAMTOOLS} faidx {link}")
        if rc != 0:
            sys.exit(f"faidx failed for {name}")

    # fai
    fai_map = {}
    with open(fai) as fh:
        for line in fh:
            f2 = line.split("\t")
            fai_map[f2[0]] = int(f2[1])

    # pairs header chromsizes
    hdr = []
    npairs = 0
    with open(spec["pairs"]) as fh:
        for line in fh:
            if line.startswith("#"):
                if line.startswith("#chromsize:"):
                    f3 = line.split()
                    hdr.append((f3[1], int(f3[2])))
            else:
                npairs += 1

    mismatches = []
    if len(hdr) != len(fai_map):
        mismatches.append(f"record count: pairs header {len(hdr)} vs fai {len(fai_map)}")
    pairs_seen = set()
    for cname, clen in hdr:
        pairs_seen.add(cname)
        if cname not in fai_map:
            mismatches.append(f"{cname} missing from fai")
        elif fai_map[cname] != clen:
            mismatches.append(f"{cname} length pairs {clen} vs fai {fai_map[cname]}")
    for cname in fai_map:
        if cname not in pairs_seen:
            mismatches.append(f"{cname} in fai but not in pairs header")

    pa5 = os.path.join(d, f"{name}.yahs.pa5")
    n_written = 0
    if not os.path.exists(pa5):
        with open(spec["pairs"]) as fin, open(pa5, "w") as fout:
            for line in fin:
                if line.startswith("#"):
                    continue
                f = line.split("\t", 6)
                fout.write(f"{f[0]}\t{f[1]}\t{f[2]}\t{f[3]}\t{f[4]}\n")
                n_written += 1
    else:
        n_written = -1  # already converted

    report[name] = {
        "fasta_symlink": link,
        "fai_records": len(fai_map),
        "pairs_records_in_header": len(hdr),
        "pairs_total_lines": npairs,
        "pa5_written_lines": n_written,
        "compatibility_mismatches": mismatches,
        "pa5_sha256": sha256_file(pa5),
        "pairs_source": spec["pairs"],
    }
    if mismatches:
        print(f"INCOMPATIBLE: {name}: {mismatches[:5]}")
        sys.exit(1)
    print(f"{name}: OK  records={len(fai_map)} pairs={npairs} pa5_lines={n_written}")

with open(os.path.join(P2, "prep_validation.json"), "w") as fh:
    json.dump(report, fh, indent=2)
print("P2 PREP OK")
