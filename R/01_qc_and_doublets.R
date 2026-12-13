#########################################################################################
# 01_qc_and_doublets.R
#
# Answers reviewer major comments #1 (dataset suitability / identity of non-microglial
# clusters), #5 (inadequate single-cell QC) and, in part, #6 (biological replication).
#
# Re-derives the four libraries from the deposited matrices so that:
#   (i)  mitochondrial content is computed with the correct mouse pattern (^mt-);
#   (ii) library identity is retained (it was lost in the submitted object, where
#        orig.ident collapsed to "Sham"/"Stroke");
#   (iii) doublets are detected and reported per library rather than assumed absent.
#
# Outputs
#   6_SourceData/QC_per_library.tsv                  -- cells before/after every step
#   6_SourceData/QC_cell_level.tsv                   -- per-cell QC + doublet call
#   3_Supplementary/FigureS1_QC.*                    -- clean vector PDF + JPEG
#   WORK/02_qc_merged.rds                            -- QC'd, library-aware object
#########################################################################################

## Locate this script, then source the shared setup that sits beside it, so the code can be
## cloned anywhere. Interactive use falls back to the working directory.
.this_file <- grep("^--file=", commandArgs(FALSE), value = TRUE)
.here <- if (length(.this_file)) dirname(normalizePath(sub("^--file=", "", .this_file[1]))) else getwd()
source(file.path(.here, "00_setup.R"))

suppressPackageStartupMessages({
  library(Seurat)
  library(dplyr)
  library(tidyr)
  library(scDblFinder)
  library(SingleCellExperiment)
})

## ------------------------------------------------------------------ libraries
## GSE267240: 4 pooled libraries = sex x condition
samples <- data.frame(
  gsm       = c("GSM8262819", "GSM8262820", "GSM8262821", "GSM8262822"),
  library   = c("Sham_F",     "Stroke_F",   "Sham_M",     "Stroke_M"),
  group     = c("Sham",       "Stroke",     "Sham",       "Stroke"),
  sex       = c("Female",     "Female",     "Male",       "Male"),
  dir       = c(file.path(DATADIR, "Sham/GSM8262819"),  file.path(DATADIR, "Stroke/GSM8262820"),
                file.path(DATADIR, "Sham/GSM8262821"),  file.path(DATADIR, "Stroke/GSM8262822")),
  stringsAsFactors = FALSE
)

## ------------------------------------------------------------------ per-library object
## The per-library loop (Read10X + scDblFinder x4) is the expensive part, so the
## merged QC'd object is cached and reused when this script is re-run.
CACHE <- file.path(WORK, "02_qc_merged.rds")
if (file.exists(CACHE)) {
  cat("cached QC object found -- skipping per-library recomputation\n")
  obj <- readRDS(CACHE)
} else {
obj_list <- list()
qc_rows  <- list()

for (i in seq_len(nrow(samples))) {
  s  <- samples[i, ]
  ## 1. raw
  mat <- Read10X(data.dir = s$dir)
  o   <- CreateSeuratObject(counts = mat, project = s$library,
                            min.cells = 0, min.features = 0, assay = "RNA")
  n_raw <- ncol(o)

  ## 2. the submitted pipeline's own creation thresholds
  o <- CreateSeuratObject(counts = mat, project = s$library,
                          min.cells = QC_MIN_CELLS_GENE, min.features = QC_MIN_FEATURES,
                          assay = "RNA")
  n_created <- ncol(o)

  ## 3. correct mitochondrial content (mouse)
  o[["percent.mt"]]   <- PercentageFeatureSet(o, pattern = "^mt-")
  o[["percent.ribo"]] <- PercentageFeatureSet(o, pattern = "^Rp[sl]")

  ## 4. what the submitted pipeline *would* have removed had the unused line run
  n_unused_line <- sum(!(o$nFeature_RNA > 200 & o$nFeature_RNA < 2500 & o$percent.mt < 5))

  ## 5. adopted thresholds
  o <- subset(o, subset = nFeature_RNA >= QC_MIN_FEATURES &
                        nFeature_RNA <= QC_MAX_FEATURES &
                        percent.mt   <  QC_MAX_PCT_MT)
  n_postqc <- ncol(o)

  ## 6. doublets (per library, as required: doublets form within a 10x lane).
  ##    Each object here holds exactly one library, so no `samples=` grouping arg is
  ##    needed (passing a bare string makes scDblFinder look for a colData column).
  sce <- as.SingleCellExperiment(o)
  sce <- scDblFinder(sce, verbose = FALSE)
  o$doublet_class <- sce$scDblFinder.class
  o$doublet_score <- sce$scDblFinder.score
  n_doublet <- sum(o$doublet_class == "doublet")

  o$library <- s$library
  o$group   <- s$group
  o$sex     <- s$sex
  o$gsm     <- s$gsm

  qc_rows[[s$library]] <- data.frame(
    library            = s$library,
    GSM                = s$gsm,
    group              = s$group,
    sex                = s$sex,
    cells_raw_lane     = n_raw,
    cells_after_create = n_created,
    removed_by_unused_line = n_unused_line,
    cells_after_qc     = n_postqc,
    pct_retained       = round(100 * n_postqc / n_raw, 1),
    doublets_detected  = n_doublet,
    median_nFeature    = round(median(o$nFeature_RNA), 0),
    median_percent_mt  = round(median(o$percent.mt), 2),
    stringsAsFactors   = FALSE
  )

  obj_list[[s$library]] <- o
  cat(sprintf("%-9s raw %5d -> created %5d -> QC %5d | doublets %4d | median mt%% %.2f\n",
              s$library, n_raw, n_created, n_postqc, n_doublet, median(o$percent.mt)))
}

qc_tab <- do.call(rbind, qc_rows)
rownames(qc_tab) <- NULL
write_tsv(qc_tab, "QC_per_library")

## totals
tot <- data.frame(
  step = c("raw barcodes (4 lanes)", "after CreateSeuratObject (min.cells=3, min.features=200)",
           "after adopted QC (nFeature 200-6000, mt% < 10)", "doublets flagged (retained for downstream with flag)",
           "cells removed by the unused legacy line (nFeature 200-2500 & mt% < 5)"),
  cells = c(sum(qc_tab$cells_raw_lane), sum(qc_tab$cells_after_create),
            sum(qc_tab$cells_after_qc), sum(qc_tab$doublets_detected),
            sum(qc_tab$removed_by_unused_line))
)
write_tsv(tot, "QC_totals")

## ------------------------------------------------------------------ merge (raw counts)
obj <- merge(obj_list[[1]], y = obj_list[-1], add.cell.ids = names(obj_list), project = "Stroke")
obj <- JoinLayers(obj)
obj$library <- factor(obj$library, levels = c("Sham_M", "Sham_F", "Stroke_M", "Stroke_F"))
obj$group   <- factor(obj$group,   levels = c("Sham", "Stroke"))
obj$sample_group <- paste(obj$library, obj$group, sep = "_")

DefaultAssay(obj) <- "RNA"
obj <- NormalizeData(obj, normalization.method = "LogNormalize", scale.factor = 1e4, verbose = FALSE)

saveRDS(obj, file.path(WORK, "02_qc_merged.rds"))
}

## when the cache path was taken, the per-library tables were written by the original
## run of this same script; reload them so the plotting code below still works
if (!exists("qc_tab")) {
  qc_tab <- utils::read.delim(file.path(TABDIR, "QC_per_library.tsv"), check.names = FALSE)
  tot    <- utils::read.delim(file.path(TABDIR, "QC_totals.tsv"), check.names = FALSE)
  cat("reloaded QC_per_library.tsv and QC_totals.tsv from", TABDIR, "\n")
}

## cell-level QC table (no counts matrix, safe to share)
cell_qc <- obj@meta.data[, c("library", "group", "sex", "gsm",
                             "nCount_RNA", "nFeature_RNA", "percent.mt", "percent.ribo",
                             "doublet_class", "doublet_score")]
cell_qc <- cbind(cell = colnames(obj), cell_qc)
write_tsv(cell_qc, "QC_cell_level")

## ------------------------------------------------------------------ Figure S1
p_violin <- VlnPlot(obj, features = c("nFeature_RNA", "nCount_RNA", "percent.mt", "percent.ribo"),
                    group.by = "library", pt.size = 0, ncol = 4) &
  theme_pub() & theme(axis.title.x = element_blank())

p_scatter <- (FeatureScatter(obj, "nCount_RNA", "nFeature_RNA", group.by = "library", pt.size = 0.4) +
                geom_hline(yintercept = c(QC_MIN_FEATURES, QC_MAX_FEATURES), linetype = "dashed", linewidth = 0.3) +
                theme_pub() + ggtitle("Complexity")) +
             (FeatureScatter(obj, "nCount_RNA", "percent.mt", group.by = "library", pt.size = 0.4) +
                geom_hline(yintercept = QC_MAX_PCT_MT, linetype = "dashed", linewidth = 0.3) +
                theme_pub() + ggtitle("Mitochondrial content")) +
             plot_layout(ncol = 2)

p_bar <- ggplot(qc_tab %>% pivot_longer(c(cells_raw_lane, cells_after_qc),
                                        names_to = "step", values_to = "n"),
                aes(x = library, y = n, fill = step)) +
  geom_col(position = "dodge", width = 0.7, colour = "black", linewidth = 0.25) +
  scale_fill_manual(values = c(cells_raw_lane = "grey75", cells_after_qc = "#246b93"),
                    labels = c("raw lane", "after QC")) +
  labs(x = NULL, y = "Cells", fill = NULL) +
  theme_pub() + theme(legend.position = "top")

p_dbl <- ggplot(qc_tab, aes(x = library, y = 100 * doublets_detected / cells_after_qc)) +
  geom_col(width = 0.7, fill = "#c93f00", colour = "black", linewidth = 0.25) +
  labs(x = NULL, y = "Doublets detected (%)") +
  theme_pub()

figS1 <- (p_violin / p_scatter / (p_bar | p_dbl)) +
  plot_layout(heights = c(1, 1.1, 1)) +
  plot_annotation(tag_levels = "A")

save_pdf_jpeg(figS1, "FigureS1_QC", dir = SUPDIR, width = 14, height = 11)

cat("\n== QC complete ==\n")
print(qc_tab)
cat("\n== totals ==\n")
print(tot)
