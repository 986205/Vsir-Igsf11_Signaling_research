# Reproducing the analysis

Two levels of reproduction are possible: **verifying the published numbers from the tables**
(seconds) and **re-running the pipeline** (about 30 minutes on 12 cores).

## Level 1 — verify a number

Every quantity in the manuscript maps to a file in `source_data/`:

| Manuscript statement | Table |
|---|---|
| 20 437 → 20 419 → 18 176 cells; 1 131 doublets | `QC_totals.tsv`, `QC_per_library.tsv` |
| Per-cell QC and doublet calls | `QC_cell_level.tsv` (one row per barcode) |
| Cluster → cell-type assignment and its margin | `annotation_cluster_scores.tsv`, `annotation_cluster_markers.tsv` |
| Composition per condition / per library | `composition_by_group.tsv`, `composition_by_library.tsv` |
| Neutrophil cluster validated by markers | `neutrophil_qc.tsv`, `neutrophil_by_library.tsv` |
| CellChat interactions per library | `cellchat_interactions_by_library.tsv` |
| Pathway-level information flow, VISTA in context | `cellchat_pathway_information_flow.tsv` |
| The neutrophil→microglia Vsir–Igsf11 edge | `cellchat_vista_neutrophil_to_microglia.tsv`, `cellchat_vista_pairs*.tsv` |
| Population-definition sensitivity | `cellchat_sensitivity.tsv` |
| DEG counts per population | `DEG_summary.tsv`, `DEG_<population>_Stroke_vs_Sham.tsv` |
| GO over-representation source data | `GO_*.tsv` |

## Level 2 — re-run

```bash
export VSIR_DATADIR=/path/to/GSE267240        # directories containing barcodes/features/matrix
export VSIR_REV=$PWD/out
export VSIR_RDSDIR=/path/to/submitted/objects # optional, for steps 03/04 by object
mkdir -p out
cd R
Rscript 01_qc_and_doublets.R
Rscript 02_integrate_annotate.R
Rscript 03_cellchat.R
Rscript 04_deg_and_enrichment.R
```

### Parameters, so they need not be reverse-engineered

* **QC** — `nFeature_RNA` 200–6 000, `percent.mt < 10`, `min.cells = 3`; mitochondrial content
  from `^mt-` (13 transcripts).
* **Doublets** — `scDblFinder` run **per 10x library**, because each library is a pool of one
  animal and doublet rates differ between libraries; flagged and then removed.
* **Integration** — `LogNormalize` (1e4) → 2 000 vst HVGs → `ScaleData` → PCA 30 → Harmony →
  UMAP / `FindNeighbors` on 30 Harmony dimensions → `FindClusters(resolution = 0.6, seed 1234)`.
* **Annotation** — 13 marker sets, `AddModuleScore`, z-scored across clusters, argmax per
  cluster; the score matrix is exported.
* **CellChat** — `CellChatDB.mouse` with `PPI.mouse` smoothing, `computeCommunProb(nboot = 100,
  seed 1234)`, `filterCommunication(min.cells = 3)`; four per-library runs, two per-group runs,
  four sensitivity runs, plus a database audit.

### Expected drift

`01` reproduces byte-identically on the same package versions. `02`–`04` shift cluster-boundary
counts by 0.3–2 % between R patch versions (4.6.2 vs 4.6.1) even though every qualitative
result and the headline values are stable. Use R 4.6.2 if exact agreement with `source_data/`
is required. Details and the side-by-side table are in the repository README.

### Runtime

About 13 min for `01` (four serial `scDblFinder` runs — deliberately serial, because the RNG
stream is sequential and parallelising it would change the doublet calls), 2 min for `02`,
12 min for `03` (ten CellChat runs), 3 min for `04`; peak RAM about 6 GB.
