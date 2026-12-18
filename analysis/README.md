# Analysis — *Caligus rogercresseyi* Kunitz inhibitor x *Salmo salar* complement factor B

Files produced while building a 3D model of the interaction between the sea-louse
inhibitor `Crog2_031639` and the salmon protease `LOC106602980`.

The workflow is documented step by step in
[`caligus_salmon_ppi_workflow.ipynb`](caligus_salmon_ppi_workflow.ipynb); everything
below is an input, intermediate or output of that notebook.

> All results are computational. No experiment has shown that this complex forms *in vivo*.

## Contents

### `data/`

| File | Content |
|---|---|
| `caligus_ppi_v2_datos.xlsx` | the eight campaign tables from [`Crisgallardo/101-caligus-ppi-v2`](https://github.com/Crisgallardo/101-caligus-ppi-v2), one per sheet |
| `kunitz_hits_genomic.csv` | BPTI vs the `GN` proteome: 50 alignments over 16 Kunitz-domain proteins, mapped to chromosome coordinates through the GFF3 |
| `candidatos_blast_genomico.csv` | the two candidates vs the `GN` proteome, with the genomic location of every hit |
| `tblastn_transcriptoma.csv` | the two candidates vs the de novo transcriptome (129 alignments, 36 contigs) |

### `sequences/`

| File | Content |
|---|---|
| `candidatos_Crog2.faa` | the two leads as found in the working proteome: `Crog2_031639` (77 aa) and `Crog2_022439` (122 aa), both 3'-truncated |
| `Crog2_031639_completa.faa` | the lead before and after extension — 83 aa from `contig60063`, with all six Kunitz cysteines restored |
| `cofolding/boltz_input.fasta` | full-length pair: mature inhibitor + factor B 1–772 |
| `cofolding/recortado_boltz.fasta` | trimmed pair used for the main model: inhibitor 27–83 + factor B 465–772 |
| `cofolding/*_alphafold.fasta` | the same two pairs with plain headers, for AlphaFold-multimer |

### `structures/`

| File | Content |
|---|---|
| `complejo_031639_factorB_annotated.cif` | the top-ranked Boltz-2 model (seed 3, model 0; interface pTM 0.919). Chains carry their protein names, and chain B is numbered 465–772 on the full-length factor B, so the catalytic residues read as His521, Asp570 and Ser697 |
| `2PTC.cif` | bovine trypsin with BPTI, 1.9 Å — the experimental reference for the Kunitz fold |

### `figures/`

| File | Content |
|---|---|
| `caligus_ppi_v2_figura.png` | campaign overview: per-arm pass rates, the seed-1 threshold scatter, and the candidate shortlist |
| `modelo_031639_factorB_figura.png` | the model: interface pTM across all 15 predictions, and the interface contact map |
| `comparacion_sp_vs_bb.png` | protease domain vs the full Bb fragment — confidence and the three key P1 distances |

### `scripts/`

`boltz_cofolding.py` runs the co-folding on Modal (A100 40 GB, three seeds, five
diffusion samples each). Weights are cached in a volume so a second run does not
re-download them.

### `media/`

| File | Content |
|---|---|
| `recorrido_glass_v2_031639_factorB.mp4` | 29 s tour of the model: full complex, protease alone, inhibitor alone, active site, catalytic triad, P1 loop |
| `pelicula_metodo_031639_factorB.mp4` | 1 min 54 s narrated walkthrough of the method, ending on the structure |

## Key result

The inhibitory loop of the Kunitz domain inserts into the active-site cleft of factor B.
The P1 residue is Arg16: 2.52 Å from the catalytic Ser697, and salt-bridged to Asp741 at
the bottom of the S1 specificity pocket. All 30 models across both constructs and three
seeds agree, with interface pTM between 0.897 and 0.920.

## Caveats carried through the whole analysis

- **ipSAE was not recomputed.** Confidence values here are Boltz-2's own interface pTM, not
  the ipSAE used for the campaign thresholds.
- **The signal-peptide cleavage site is predicted**, by the von Heijne -3/-1 rule, not by SignalP.
- **The Ba/Bb boundary at Arg234 is a choice** by homology with human factor B; UniProt does
  not annotate it for this entry.
- **The protease domain was modelled in isolation** and adopts the active conformation. Real
  factor B becomes active only after cleavage by factor D and assembly with C3b.
- **`Crog2_022439`, the second lead, was not recovered** from the de novo assembly (best
  identity 50%) and was not modelled.
