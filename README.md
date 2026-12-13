# Vsir–Igsf11 signaling between neutrophils and microglia in ischemic stroke

Analysis code repository accompanying the manuscript

> **scRNA-seq Analysis Reveals Vsir–Igsf11 Signaling between Neutrophils and Microglia in
> Ischemic Stroke**
> Jiajia Shen, Huaqian Liang, Linghua Ma, Fusheng Lin, Guixiang Zeng, Mingyue Yang,
> Mingtian Huang, Wenxian Lin, Jian Song, Ningyu He, Lingzhang Meng
> *Immunity, Inflammation and Disease* (Ms 4744596), revision under review, 2026

This repository contains everything needed to **read**, **re-run** and **verify** the analysis:
the R pipeline, every source-data table behind each figure and statistic, the vector figures,
and the script that assembles the manuscript. Large binary inputs (10x matrices, Seurat
objects, raw microscopy) are deposited separately — see *Data* below.

---

## Layout

| Path | Contents |
|---|---|
| `R/` | The analysis pipeline, in order (`00_setup.R` → `04_deg_and_enrichment.R`) |
| `source_data/` | 24 TSV tables: QC, cluster scores, composition, CellChat, DEGs, GO. **Every number quoted in the manuscript comes from here** |
| `figures/` | Vector PDFs of the revised main and supplementary figures |
| `manuscript_build/` | Tracked-changes engine and the two builders that generate the manuscript and the response letter |
| `docs/` | Reproduction instructions, data availability, provenance notes |

## Data

| Resource | Where |
|---|---|
| Public scRNA-seq dataset (4 libraries, sham/stroke × female/male) | GEO **GSE267240** — del Águila et al., *Genome Medicine* 2024;16:95. [doi:10.1186/s13073-024-01368-7](https://doi.org/10.1186/s13073-024-01368-7) |
| Processed Seurat objects (QC'd, and integrated/annotated) | Zenodo — DOI to be inserted on deposit |
| Raw immunofluorescence (356 single-channel TIFFs, 5 antibody sets) | Zenodo — DOI to be inserted on deposit |

The deposited matrices are already GRCm38/mm10 gene symbols, so **no reference genome is
required**. `source_data/QC_cell_level.tsv` carries one row per barcode, including the
per-library doublet call, so the QC can be audited cell by cell.

## Running the pipeline

```bash
git clone <this repo> vsir && cd vsir

# Point the pipeline at your copy of the inputs (all four are optional; see 00_setup.R)
export VSIR_DATADIR=/path/to/10x-matrices       # GSE267240 GSM*/barcodes|features|matrix
export VSIR_REV=$PWD                            # where figures/tables are written
export VSIR_RDSDIR=/path/to/submitted-objects   # only needed for 03/04 by object

cd R
Rscript 01_qc_and_doublets.R       # QC, mitochondrial content, per-library doublets, Fig. S1  (~13 min)
Rscript 02_integrate_annotate.R    # Harmony, marker-set annotation, Fig. 1                        (~2 min)
Rscript 03_cellchat.R              # CellChat per library + sensitivity, Fig. 3                   (~12 min)
Rscript 04_deg_and_enrichment.R    # DEGs and GO, Figs. 2A–2C and 4A                               (~3 min)
```

`00_setup.R` is sourced by every step and holds all thresholds and the plotting theme; it
never needs editing, because each path can be overridden from the environment. Outputs go to
`$VSIR_REV/{2_Figures,3_Supplementary,6_SourceData}`.

To rebuild the manuscript and the response letter (optional, needs the submitted `.docx` beside
the repository):

```bash
python3 manuscript_build/10_build_manuscript_docx.py   # prints PASS twice if the edits verify
python3 manuscript_build/11_build_response_letter.py
```

## Environment

R 4.6.2 · Seurat 6.0.0 · SeuratObject 5.4.0 · CellChat 2.2.0.9001 · scDblFinder 1.26.9 ·
harmony 2.0.5 · clusterProfiler 4.20.3 · org.Mm.eg.db 3.23.0 · ComplexHeatmap 2.28.0 ·
ggplot2 4.0.4. Python 3.11 with `python-docx` for the manuscript builders. No lock file is
provided; the pipeline depends on Seurat 6 semantics.

### Reproducibility notes

* **R patch version matters at the decimal level.** The shipped `source_data/` was produced
  under R 4.6.2. Re-running `02`–`04` under R 4.6.1 reproduces every qualitative result and
  the headline values (VISTA information flow 0.0086 → 0.0511; the neutrophil→microglia
  VSIR_IGSF11 edge absent in sham and present in stroke) but moves cluster-boundary counts by
  0.3–2 %: sham microglia 6 415 → 6 436, CellChat interactions 2 941/2 447/2 041/1 753 →
  2 958/2 413/2 103/1 768, microglial DEGs 878/1 851 → 886/1 835. `01` reproduces exactly.
  Use R 4.6.2 to regenerate the published tables.
* **Mitochondrial content must use the mouse symbol convention.** `PercentageFeatureSet(pattern = "^MT-")`
  matches zero features in mouse data, where the symbols are `mt-Nd1` … `mt-Cytb`; the pattern
  used here is `^mt-`. The submitted analysis used the human pattern, which is why its QC panel
  showed 0 % for every cell.
* **Cluster labels come from marker-set scoring**, not visual inspection: 13 curated sets are
  scored with `AddModuleScore`, z-scored across clusters, and each cluster takes the argmax.
  The full score matrix is in `source_data/annotation_cluster_scores.tsv` so the assignment can
  be checked cluster by cluster.
* **The libraries are microglia-enriched** (Tmem119-reporter FACS). Proportions therefore
  describe the sorted fraction, not tissue abundance, and the design is 1 female + 1 male
  library per condition, so sex and library cannot be separated from condition.

## What the analysis shows

Re-analysis with corrected quality control and annotation, followed by CellChat inference, finds
that **fewer** interactions are inferred after stroke than in sham (no significance test is
applied), that VISTA information flow rises from 0.0086 to 0.0511 while remaining far below the
dominant pathways, and that a single **Vsir–Igsf11** edge from neutrophils to microglia /
disease-associated microglia is **absent in both sham libraries and present in both stroke
libraries**. The evidence is associational: the interaction is inferred from expression and
detected in tissue as spatial proximity of two markers. No perturbation of the axis was
performed.

## Licence

Code: MIT (see `LICENSE`). Tables, figures and derived data: CC BY 4.0.
