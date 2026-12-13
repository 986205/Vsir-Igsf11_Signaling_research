#########################################################################################
# 04_deg_and_enrichment.R
#
# Answers reviewer major comments #8 (state/identity overinterpretation, "disease-
# associated" vs "disease-causing") and #9 (enrichment method, gene set, background
# universe and multiple-testing correction must be reported; STRING is an association,
# not demonstrated binding).
#
# The submitted Fig. 4A showed ten top-level GO terms (cellular process, biological
# regulation, ...) obtained from an unspecified gene list with no stated universe or
# correction. Those terms are uninformative by construction. They are replaced here by
# two explicit over-representation analyses, each with its gene list, universe,
# background and BH correction written into the source data file.
#
# Outputs
#   6_SourceData/DEG_<celltype>_Stroke_vs_Sham.tsv
#   6_SourceData/DEG_summary.tsv
#   6_SourceData/GO_<set>.tsv
#   2_Figures/Figure2_*.pdf|jpg  and  Figure4A_GO_*.pdf|jpg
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
  library(ggplot2)
  library(ggrepel)
  library(clusterProfiler)
  library(org.Mm.eg.db)
})

obj <- readRDS(file.path(WORK, "03_integrated_annotated.rds"))
obj <- JoinLayers(obj)
DefaultAssay(obj) <- "RNA"
Idents(obj) <- "cell_type"
obj$cell_condition <- paste(obj$cell_type, obj$group, sep = "_")

## ------------------------------------------------------------------ DEGs per cell type
types <- levels(obj$cell_type)
deg_list <- list()
summ <- list()

for (ct in types) {
  n_sham   <- sum(obj$cell_condition == paste0(ct, "_Sham"))
  n_stroke <- sum(obj$cell_condition == paste0(ct, "_Stroke"))
  if (min(n_sham, n_stroke) < 10) {
    summ[[ct]] <- data.frame(cell_type = ct, n_Sham = n_sham, n_Stroke = n_stroke,
                             analysed = "no (n < 10 per group)", n_up = NA, n_down = NA)
    next
  }
  Idents(obj) <- "cell_condition"
  d <- FindMarkers(obj, ident.1 = paste0(ct, "_Stroke"), ident.2 = paste0(ct, "_Sham"),
                   min.pct = 0.1, logfc.threshold = 0.1, verbose = FALSE)
  d$gene <- rownames(d); d$cell_type <- ct
  deg_list[[ct]] <- d
  write_tsv(as.data.frame(d), paste0("DEG_", gsub("[^A-Za-z0-9]+", "_", ct), "_Stroke_vs_Sham"))
  summ[[ct]] <- data.frame(
    cell_type = ct, n_Sham = n_sham, n_Stroke = n_stroke, analysed = "yes",
    n_up   = sum(d$avg_log2FC > 0 & d$p_val_adj < 0.05),
    n_down = sum(d$avg_log2FC < 0 & d$p_val_adj < 0.05)
  )
  Idents(obj) <- "cell_type"
  cat(sprintf("%-32s Sham %4d | Stroke %4d | up %4d | down %4d\n",
              ct, n_sham, n_stroke, summ[[ct]]$n_up, summ[[ct]]$n_down))
}
summ_tab <- do.call(rbind, summ); rownames(summ_tab) <- NULL
write_tsv(summ_tab, "DEG_summary")

## ------------------------------------------------------------------ Figure 2A dot plot
sel_types <- intersect(c("Microglial cells", "Disease-associated microglia", "Neutrophils"),
                       levels(obj$cell_type))
genes_a <- c("Tmem119", "P2ry12", "Cx3cr1", "Hexb", "Spp1", "Gpnmb", "Cst7", "Lpl",
             "S100a8", "S100a9", "Cxcr2", "Csf3r")
genes_a <- genes_a[genes_a %in% rownames(obj)]

Idents(obj) <- "cell_condition"
p2a <- DotPlot(obj, features = genes_a,
               idents = as.vector(t(outer(sel_types, c("Sham", "Stroke"), paste, sep = "_"))),
               cols = c("grey90", "#931635"), dot.scale = 5) +
  RotatedAxis() + theme_pub(base_size = 9) +
  labs(x = NULL, y = NULL, title = "Marker expression, Sham vs Stroke (per cell type)")
Idents(obj) <- "cell_type"
save_pdf_jpeg(p2a, "Figure2A_marker_dotplot", width = 10, height = 3.4)

## ------------------------------------------------------------------ Figure 2B feature plots
Idents(obj) <- "cell_type"
feat_b <- intersect(c("Top2a", "Mki67", "Spp1", "Cst7"), rownames(obj))
p2b <- FeaturePlot(obj, features = feat_b, split.by = "group", ncol = length(feat_b),
                   pt.size = 0.2, cols = c("grey88", "#931635"), order = TRUE) +
  theme_pub(base_size = 8) + NoAxes()
save_pdf_jpeg(p2b, "Figure2B_featureplots", width = 13, height = 6.5)

## ------------------------------------------------------------------ Figure 2C grouped volcano
vol <- bind_rows(lapply(names(deg_list), function(ct) {
  d <- deg_list[[ct]]
  d %>% mutate(cell_type = ct) %>%
    filter(abs(avg_log2FC) > 0.5, p_val_adj < 0.05)
}))
labs <- bind_rows(lapply(names(deg_list), function(ct) {
  d <- deg_list[[ct]] %>% filter(p_val_adj < 0.05, abs(avg_log2FC) > 1)
  bind_rows(head(d %>% arrange(desc(avg_log2FC)), 2), head(d %>% arrange(avg_log2FC), 2))
}))

p2c <- ggplot(vol, aes(x = cell_type, y = avg_log2FC)) +
  geom_hline(yintercept = 0, linewidth = 0.3, colour = "grey40") +
  geom_jitter(aes(colour = avg_log2FC > 0), width = 0.28, height = 0, size = 0.5, alpha = 0.6) +
  scale_colour_manual(values = c(`TRUE` = "#c93f00", `FALSE` = "#246b93"),
                      labels = c("down", "up"), name = NULL) +
  geom_text_repel(data = labs, aes(label = gene), size = 2.4, max.overlaps = 30,
                  min.segment.length = 0, segment.size = 0.2) +
  labs(x = NULL, y = expression(log[2]~"fold change (Stroke vs Sham)")) +
  theme_pub() + theme(axis.text.x = element_text(angle = 35, hjust = 1))
save_pdf_jpeg(p2c, "Figure2C_deg_by_celltype", width = 8, height = 5)

## ------------------------------------------------------------------ GO enrichment (replaces vague Fig. 4A)
universe <- rownames(obj)

run_go <- function(genes, tag, label) {
  genes <- intersect(genes, universe)
  if (length(genes) < 10) return(NULL)
  ego <- enrichGO(gene = genes, universe = universe, OrgDb = org.Mm.eg.db,
                  keyType = "SYMBOL", ont = "BP", pAdjustMethod = "BH",
                  pvalueCutoff = 0.05, qvalueCutoff = 0.2, readable = TRUE)
  if (is.null(ego) || nrow(as.data.frame(ego)) == 0) return(NULL)
  df <- as.data.frame(ego)
  df$set <- tag
  df$gene_list <- paste(genes, collapse = ",")
  df$universe_n <- length(universe)
  df$method <- "clusterProfiler::enrichGO, over-representation, BH correction, ont=BP"
  write_tsv(df, paste0("GO_", tag))
  df
}

go_rows <- list()

## (i) neutrophil genes up in stroke
if (!is.null(deg_list[["Neutrophils"]])) {
  up_neu <- deg_list[["Neutrophils"]] %>% filter(avg_log2FC > 0.5, p_val_adj < 0.05) %>% pull(gene)
  go_rows[["neutrophil_up"]] <- run_go(up_neu, "neutrophil_up",
                                       "Neutrophils: up-regulated in stroke")
}

## (ii) Vsir-correlated genes within neutrophils
if (!is.null(deg_list[["Neutrophils"]])) {
  neu <- subset(obj, idents = "Neutrophils")
  if ("Vsir" %in% rownames(neu)) {
    m <- as.matrix(GetAssayData(neu, assay = "RNA", layer = "data"))
    v <- m["Vsir", ]
    if (sd(v) > 0) {
      r <- apply(m, 1, function(x) suppressWarnings(cor(x, v, method = "spearman")))
      r <- r[is.finite(r)]
      corr_genes <- names(sort(r, decreasing = TRUE))[1:min(200, length(r))]
      go_rows[["vsir_correlated"]] <- run_go(corr_genes, "vsir_correlated",
                                             "Genes correlated with Vsir in neutrophils (top 200)")
    }
  }
}

if (length(go_rows)) {
  go_all <- bind_rows(go_rows) %>% arrange(set, p.adjust)
  write_tsv(go_all, "GO_all_sets")
  top <- go_all %>% group_by(set) %>% slice_min(p.adjust, n = 10) %>% ungroup() %>%
    mutate(Description = ifelse(nchar(Description) > 55, paste0(substr(Description, 1, 52), "..."), Description))
  p4a <- ggplot(top, aes(x = reorder(Description, -log10(p.adjust)), y = -log10(p.adjust), fill = set)) +
    geom_col(width = 0.72, colour = "black", linewidth = 0.2) +
    coord_flip() + facet_wrap(~set, scales = "free_y") +
    scale_fill_manual(values = c(neutrophil_up = "#246b93", vsir_correlated = "#931635")) +
    labs(x = NULL, y = expression(-log[10]~"(BH-adjusted p)"), fill = NULL,
         title = "GO over-representation (explicit gene list, universe and BH correction)") +
    theme_pub() + theme(legend.position = "none")
  save_pdf_jpeg(p4a, "Figure4A_GO_enrichment", width = 10, height = 5)
}

cat("\n== DEG + enrichment complete ==\n")
print(summ_tab)
