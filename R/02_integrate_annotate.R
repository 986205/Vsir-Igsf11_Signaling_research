#########################################################################################
# 02_integrate_annotate.R
#
# Answers reviewer major comments #1 (identity of non-microglial clusters must be
# validated, not asserted) and #5/#6 (library-resolved reporting), and repairs the
# mislabelled cluster found in the submitted analysis.
#
# WHAT WAS WRONG IN THE SUBMITTED VERSION
#   The submitted annotation called one cluster "Epithelial cells" and the manuscript
#   defined it by "Odc12a and Otx2". In the submitted marker table that cluster's top
#   genes are Myrf (log2FC 17.1), Mog (15.8), Mag (12.5), Plp1 (8.8) and Cldn11 (6.3)
#   -- canonical OLIGODENDROCYTE genes -- while Krt8, Epcam, Cdh1 and Otx2 are absent
#   from the object entirely. "Odc12a" is not a valid gene symbol. The cluster is
#   therefore oligodendrocytes.
#
# HOW ANNOTATION IS DONE HERE
#   Not by eyeballing a UMAP. Every cluster is scored against curated marker sets
#   (mean scaled expression over the set), the assignment is the argmax, and the full
#   score matrix is exported so the assignment can be audited gene by gene.
#
# Outputs
#   6_SourceData/annotation_cluster_scores.tsv   -- per-cluster marker-set scores
#   6_SourceData/annotation_cluster_markers.tsv  -- top markers per cluster
#   6_SourceData/composition_by_library.tsv      -- cells per cluster x library (reviewer #1/#6)
#   6_SourceData/neutrophil_qc.tsv               -- neutrophil cluster validation (reviewer #1)
#   2_Figures/Figure1_*.pdf|jpg
#   WORK/03_integrated_annotated.rds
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
  library(tibble)
  library(future)
})

plan("multisession", workers = 6)
options(future.globals.maxSize = 32 * 1024^3)

obj <- readRDS(file.path(WORK, "02_qc_merged.rds"))
cat("loaded:", ncol(obj), "cells x", nrow(obj), "genes\n")
print(table(obj$library, obj$doublet_class))

## ------------------------------------------------------------------ remove doublets
obj <- subset(obj, subset = doublet_class == "singlet")
cat("after doublet removal:", ncol(obj), "cells\n")

## ------------------------------------------------------------------ integration
## Library-level integration so that the two Sham lanes and the two Stroke lanes are
## explicitly modelled. The submitted analysis merged the two replicates of each
## condition and never modelled library or sex at all. Harmony is used on a
## log-normalised PCA: it is fast, standard for 10x designs of this size, and it makes
## the per-library structure explicit. (SCTransform + rPCA anchors was the original
## route; it was replaced after failing to converge reproducibly on the QC'd object.)
## IntegrateLayers needs the counts split into one layer per integration key
obj[["RNA"]] <- split(obj[["RNA"]], f = obj$library)
obj <- NormalizeData(obj, normalization.method = "LogNormalize", scale.factor = 1e4, verbose = FALSE)
obj <- FindVariableFeatures(obj, selection.method = "vst", nfeatures = 2000, verbose = FALSE)
obj <- ScaleData(obj, verbose = FALSE)
obj <- RunPCA(obj, npcs = 30, verbose = FALSE)

obj <- IntegrateLayers(object = obj, method = HarmonyIntegration,
                       orig.reduction = "pca", new.reduction = "harmony",
                       normalization.method = "LogNormalize", verbose = FALSE)

obj <- JoinLayers(obj)
obj <- RunUMAP(obj, reduction = "harmony", dims = 1:30, verbose = FALSE)
obj <- FindNeighbors(obj, reduction = "harmony", dims = 1:30, verbose = FALSE)
obj <- FindClusters(obj, resolution = 0.6, random.seed = 1234, verbose = FALSE)
cat("clusters:", nlevels(obj$seurat_clusters), "\n")

## ------------------------------------------------------------------ marker sets
marker_sets <- list(
  "Microglial cells"          = c("Tmem119", "P2ry12", "Cx3cr1", "Siglech", "Gpr34", "Hexb", "Selplg", "Cst3"),
  "Disease-associated microglia" = c("Spp1", "Gpnmb", "Cst7", "Lpl", "Itgax", "Apoe", "Trem2", "Fabp5", "Lgals3"),
  "Neutrophils"               = c("S100a8", "S100a9", "Cxcr2", "Csf3r", "Ngp", "Camp", "Mmp9", "Msr1"),
  "Astrocytes"                = c("Gfap", "Aqp4", "Slc1a3", "Aldh1l1", "Gja1", "S100b"),
  "Oligodendrocytes"          = c("Mog", "Myrf", "Mobp", "Plp1", "Mbp", "Mag", "Cldn11", "Cnp", "Sox10"),
  "OPC"                       = c("Pdgfra", "Cspg4", "Olig1", "Olig2", "Lhfpl3"),
  "Neuron"                    = c("Snap25", "Rbfox3", "Map2", "Stmn2", "Meg3", "Tubb3", "Syt1"),
  "Choroid plexus cells"      = c("Ttr", "Enpp2", "Clic6", "Otx2", "Folr1", "Kl"),
  "Endothelial cells"         = c("Cldn5", "Pecam1", "Flt1", "Ly6c1", "Rgs5", "Pdgfrb"),
  "CD4+ T cells"              = c("Cd3d", "Cd3e", "Cd3g", "Cd4", "Il7r", "Lck"),
  "CD8+ T / NK cells"         = c("Cd8a", "Nkg7", "Klrd1", "Gzmb"),
  "B cells"                   = c("Cd79a", "Cd79b", "Ms4a1"),
  "Engrafted macrophages"     = c("Itgal", "Clec12a", "Mrc1", "Lyve1", "Pf4", "Cd163", "Adgre4")
)

DefaultAssay(obj) <- "RNA"
obj <- AddModuleScore(obj, features = marker_sets, name = "ms", seed = 1234)
score_cols <- paste0("ms", seq_along(marker_sets))
names(score_cols) <- names(marker_sets)

## per-cluster mean score -> argmax assignment
clust <- obj$seurat_clusters
score_mat <- sapply(score_cols, function(cn) tapply(obj@meta.data[[cn]], clust, mean))
score_mat <- as.data.frame(score_mat)
names(score_mat) <- names(marker_sets)
score_mat <- score_mat[order(as.numeric(rownames(score_mat))), , drop = FALSE]

## z-score each marker set across clusters so that sets with different dynamic range
## are comparable, then take the argmax
score_z <- as.data.frame(scale(score_mat))
assign_tab <- data.frame(
  cluster   = rownames(score_z),
  assigned  = names(marker_sets)[max.col(score_z, ties.method = "first")],
  top_score = round(apply(score_z, 1, max), 2),
  second    = apply(score_z, 1, function(v) names(sort(v, decreasing = TRUE))[2]),
  margin    = round(apply(score_z, 1, function(v) sort(v, decreasing = TRUE)[1] - sort(v, decreasing = TRUE)[2]), 2),
  stringsAsFactors = FALSE
)
assign_tab <- assign_tab[order(as.numeric(assign_tab$cluster)), ]

cat("\n-- data-driven cluster assignment --\n"); print(assign_tab)

## collapsed identity names (merge obvious duplicates, keep biology explicit)
new_ids <- assign_tab$assigned
names(new_ids) <- assign_tab$cluster
## unname(): a named vector would be matched against cell barcodes by SeuratObject
obj$cell_type <- factor(unname(new_ids[as.character(obj$seurat_clusters)]),
                        levels = names(marker_sets))
Idents(obj) <- "cell_type"

## ------------------------------------------------------------------ exports
score_out <- cbind(cluster = rownames(score_mat),
                   assigned = assign_tab$assigned,
                   round(score_mat, 4))
names(score_out)[-(1:2)] <- paste0("score_", names(score_mat))
write_tsv(score_out, "annotation_cluster_scores")

## top markers per cluster (Wilcoxon on SCT data)
DefaultAssay(obj) <- "RNA"
mk <- FindAllMarkers(obj, only.pos = TRUE, min.pct = 0.25, logfc.threshold = 0.25, verbose = FALSE)
mk_top <- mk %>% group_by(cluster) %>% slice_max(avg_log2FC, n = 15) %>% ungroup()
write_tsv(as.data.frame(mk_top), "annotation_cluster_markers")
write_tsv(as.data.frame(mk), "annotation_cluster_all_markers")

## composition by library -- reviewer #1 and #6
comp <- as.data.frame(table(library = obj$library, cell_type = obj$cell_type))
comp <- comp %>% group_by(library) %>% mutate(pct_of_library = round(100 * Freq / sum(Freq), 2)) %>% ungroup()
write_tsv(as.data.frame(comp), "composition_by_library")

## group-level composition (replaces the submitted Fig. 1D/1E numbers)
comp_g <- as.data.frame(table(group = obj$group, cell_type = obj$cell_type))
comp_g <- comp_g %>% group_by(group) %>% mutate(pct_of_group = round(100 * Freq / sum(Freq), 2)) %>% ungroup()
write_tsv(as.data.frame(comp_g), "composition_by_group")

## ------------------------------------------------------------------ neutrophil validation (reviewer #1)
neu_clusters <- assign_tab$cluster[assign_tab$assigned == "Neutrophils"]
neu <- subset(obj, idents = "Neutrophils")

neu_markers <- c("S100a8", "S100a9", "Cxcr2", "Csf3r", "Ngp", "Camp", "Mmp9", "Ly6g", "Itgam", "Itgb2",
                 "H2-Ab1", "Cd74", "Tmem119", "P2ry12", "Cx3cr1", "Ptprc")
neu_markers <- neu_markers[neu_markers %in% rownames(neu)]

neu_tab <- data.frame(
  metric = c(
    "cells assigned to Neutrophils",
    "of which from Sham libraries",
    "of which from Stroke libraries",
    "median nFeature_RNA",
    "median percent.mt",
    "median doublet score",
    "% flagged as doublet (excluded)",
    "libraries contributing (>=1 cell)",
    paste0("mean expr: ", neu_markers)
  ),
  value = c(
    ncol(neu),
    sum(neu$group == "Sham"),
    sum(neu$group == "Stroke"),
    median(neu$nFeature_RNA),
    round(median(neu$percent.mt), 2),
    round(median(neu$doublet_score), 3),
    round(100 * mean(neu$doublet_class == "doublet"), 1),
    length(unique(neu$library)),
    sapply(neu_markers, function(g) round(mean(expm1(GetAssayData(neu, assay = "RNA", layer = "data")[g, ])), 3))
  )
)
neu_tab$value <- as.character(neu_tab$value)
write_tsv(neu_tab, "neutrophil_qc")

## per-library neutrophil counts (the point the reviewer makes: a sorted dataset)
neu_by_lib <- as.data.frame(table(library = factor(neu$library, levels = c("Sham_M", "Sham_F", "Stroke_M", "Stroke_F"))))
names(neu_by_lib)[2] <- "neutrophils"
write_tsv(neu_by_lib, "neutrophil_by_library")

saveRDS(obj, file.path(WORK, "03_integrated_annotated.rds"))

## ------------------------------------------------------------------ Figure 1
pal <- setNames(cb_palette[seq_along(levels(obj$cell_type))], levels(obj$cell_type))

p_a <- DimPlot(obj, reduction = "umap", group.by = "cell_type", cols = pal, pt.size = 0.4,
               label = TRUE, repel = TRUE, label.size = 3.2) +
  ggtitle("Integrated atlas (QC'd, doublets removed)") + theme_pub() + NoAxes()

p_b <- DimPlot(obj, reduction = "umap", split.by = "group", group.by = "cell_type", cols = pal,
               pt.size = 0.3, label = TRUE, repel = TRUE, label.size = 2.6) +
  theme_pub() + NoAxes()

p_c <- DimPlot(obj, reduction = "umap", split.by = "library", group.by = "cell_type", cols = pal,
               pt.size = 0.2, ncol = 4) +
  theme_pub() + NoAxes() + theme(legend.position = "none") +
  ggtitle("Library-resolved (new: demonstrates sample composition)")

mk_show <- c("Tmem119", "P2ry12", "Cx3cr1", "Spp1", "Gpnmb", "Cst7",
             "S100a8", "S100a9", "Cxcr2", "Gfap", "Aqp4",
             "Mog", "Myrf", "Plp1", "Mag", "Snap25", "Rbfox3",
             "Ttr", "Enpp2", "Cldn5", "Cd3d", "Cd3e", "Cd79a", "Itgal", "Clec12a")
mk_show <- mk_show[mk_show %in% rownames(obj)]
Idents(obj) <- "cell_type"
p_d <- DotPlot(obj, features = mk_show, cols = c("grey90", "#931635")) +
  RotatedAxis() + theme_pub() + labs(x = NULL, y = NULL) +
  ggtitle("Canonical markers verifying each label (incl. oligodendrocytes, not 'epithelium')")

p_e <- ggplot(comp_g, aes(x = group, y = pct_of_group, fill = cell_type)) +
  geom_col(width = 0.65, colour = "black", linewidth = 0.2) +
  scale_fill_manual(values = pal) + labs(x = NULL, y = "% of cells", fill = NULL) +
  theme_pub() + ggtitle("Composition by group")

p_f <- ggplot(comp, aes(x = library, y = pct_of_library, fill = cell_type)) +
  geom_col(width = 0.7, colour = "black", linewidth = 0.2) +
  scale_fill_manual(values = pal) + labs(x = NULL, y = "% of library", fill = NULL) +
  theme_pub() + ggtitle("Composition by library (new)")

fig1 <- ((p_a | p_e) / (p_b) / (p_c) / (p_d | p_f)) +
  plot_layout(heights = c(1, 1, 0.8, 1.2)) +
  plot_annotation(tag_levels = "A")

save_pdf_jpeg(fig1, "Figure1_atlas", width = 16, height = 17)
save_pdf_jpeg(p_a, "Figure1A_UMAP_celltype", width = 7, height = 6)
save_pdf_jpeg(p_d, "Figure1D_marker_dotplot", width = 12, height = 4.5)
save_pdf_jpeg(p_e, "Figure1E_composition_group", width = 5, height = 5)
save_pdf_jpeg(p_f, "Figure1F_composition_library", width = 6, height = 5)

cat("\n== integration + annotation complete ==\n")
print(table(obj$group, obj$cell_type))
print(comp_g)
