# Data availability

This repository holds the **code and the statistical outputs**. The large inputs and derived
binary objects are deposited separately, so that every number in the manuscript can be checked
without cloning hundreds of megabytes.

## 1. Public source dataset

**GSE267240** — del Águila et al., *Genome Medicine* 2024;16:95.
doi:10.1186/s13073-024-01368-7

Four 10x libraries, one female and one male per condition:

| GEO sample | Library | Condition | Sex |
|---|---|---|---|
| GSM8262819 | `Sham_F` | Sham | Female |
| GSM8262820 | `Stroke_F` | Stroke | Female |
| GSM8262821 | `Sham_M` | Sham | Male |
| GSM8262822 | `Stroke_M` | Stroke | Male |

pMCAO, Tmem119-reporter microglia sorted by FACS. The deposited matrices are GRCm38/mm10 gene
symbols; no reference genome is needed.

## 2. Processed single-cell objects (Zenodo)

| File | Size | Content |
|---|---|---|
| `02_qc_merged.rds` | 231 MB | 20 419 → 18 176 cells after QC, with `library`, `percent.mt`, `percent.ribo`, `scDblFinder.class` |
| `03_integrated_annotated.rds` | 280 MB | Harmony embedding, 21 clusters, 12 annotated populations, module scores |

Provenance: built with `R/01` and `R/02` under R 4.6.1 on 2026-12-13. The tables in
`source_data/` were produced under R 4.6.2 on 2026-12-07; see the reproducibility note in the
README before regenerating published numbers from these objects.

## 3. Microscopy source data (Zenodo)

356 single-channel TIFFs plus RGB composites and the raw ImageJ measurement exports, from five
antibody combinations, in both groups:

```
Iba1 SPP1      {Ctrl, Stroke}/   DAPI, Iba1, SPP1, composite
Igsf11 Iba1    {Ctrl, Stroke}/   DAPI, Igsf11, Iba1, composite
Igsf11 VISTA   {Ctrl, Stroke}/   DAPI, Igsf11, VISTA, composite
Ly6G Iba1      {Ctrl, Stroke}/   DAPI, Ly6G, Iba1, composite
Ly6G VISTA     {Ctrl, Stroke}/   DAPI, Ly6G, VISTA, composite
```

The `* Results.txt` files are the unmodified ImageJ outputs (area, mean grey value, integrated
density per channel). **Rows are labelled by imaging field only** (`pic3`, `pic6`, `pic10-1`,
…); the files carry no Sham/Stroke column. The `used/` and `good use/` subfolders identify the
fields selected as representative. The field → animal → group mapping is the one item still
being reconstructed from the laboratory records; it is supplied to the Editor as a separate
table, and any field that cannot be assigned from those records is marked as unassigned rather
than inferred.

## 4. What is *not* available

* The clinicopathological data — none exist; this is an animal study.
* The submitted (pre-revision) CellChat and clustering objects. They were regenerated from the
  matrices above, and their material defects are documented in the response letter; only the
  corrected objects are deposited.
