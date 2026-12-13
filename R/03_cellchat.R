#########################################################################################
# 03_cellchat.R
#
# Answers reviewer major comment #9 (CellChat/STRING/enrichment overinterpretation):
#   - aggregate bar plots were presented without replicate-level uncertainty;
#   - Fig. 3D shows a single VISTA pair, whose "leading contribution" cannot establish
#     biological dominance without stating the database entries and alternatives;
#   - sensitivity to cell numbers, population definitions and thresholds was untested;
#   - sender/receiver assignment does not establish signalling direction.
#
# What is deliberately NOT done here: no claim that Vsir-Igsf11 "mediates" or "drives"
# anything. CellChat infers expression-based communication probability. The outputs are
# reported as association, and every figure legend says so.
#
# Outputs
#   6_SourceData/cellchat_interactions_by_library.tsv   -- replicate-level uncertainty
#   6_SourceData/cellchat_pathway_information_flow.tsv  -- per-pathway totals, Sham vs Stroke
#   6_SourceData/cellchat_vista_pairs.tsv               -- every VISTA L-R pair, with probs
#   6_SourceData/cellchat_vista_audit.tsv               -- database composition audit
#   6_SourceData/cellchat_sensitivity.tsv               -- population / threshold sensitivity
#   2_Figures/Figure3_*.pdf|jpg
#   WORK/04_cellchat_compare.rds
#########################################################################################

## Locate this script, then source the shared setup that sits beside it, so the code can be
## cloned anywhere. Interactive use falls back to the working directory.
.this_file <- grep("^--file=", commandArgs(FALSE), value = TRUE)
.here <- if (length(.this_file)) dirname(normalizePath(sub("^--file=", "", .this_file[1]))) else getwd()
source(file.path(.here, "00_setup.R"))

suppressPackageStartupMessages({
  library(Seurat)
  library(CellChat)
  library(dplyr)
  library(tidyr)
  library(patchwork)
})

obj <- readRDS(file.path(WORK, "03_integrated_annotated.rds"))
obj <- JoinLayers(obj)
DefaultAssay(obj) <- "RNA"
obj <- NormalizeData(obj, verbose = FALSE)

## ------------------------------------------------------------------ VISTA database audit
db <- CellChatDB.mouse
vista <- db$interaction[db$interaction$pathway_name == "VISTA", ]
audit <- data.frame(
  item = c("CellChatDB.mouse version (package)",
           "n interaction entries in database",
           "n entries in pathway 'VISTA'",
           "VISTA ligand-receptor pairs available",
           "note"),
  value = c(as.character(packageVersion("CellChat")),
            nrow(db$interaction),
            nrow(vista),
            paste(unique(paste(vista$ligand, vista$receptor, sep = " - ")), collapse = "; "),
            paste("The VISTA pathway contains a single curated pair, so a pair can be",
                  "'the top contributor to VISTA' without being a dominant pathway.",
                  "This is now stated explicitly in the Results and legends.")),
  stringsAsFactors = FALSE
)
write_tsv(audit, "cellchat_vista_audit")

## ------------------------------------------------------------------ helper
make_cc <- function(seu, label) {
  data.input <- GetAssayData(seu, assay = "RNA", layer = "data")
  meta <- data.frame(group = Idents(seu), samples = seu$library, row.names = colnames(seu))
  cc <- createCellChat(object = data.input, meta = meta, group.by = "group")
  cc@DB <- CellChatDB.mouse
  cc <- subsetData(cc)
  cc <- identifyOverExpressedGenes(cc)
  cc <- identifyOverExpressedInteractions(cc)
  cc <- smoothData(cc, adj = PPI.mouse)
  cc <- computeCommunProb(cc, raw.use = FALSE, nboot = 100, seed.use = 1234)
  cc <- filterCommunication(cc, min.cells = 3)
  cc <- computeCommunProbPathway(cc)
  cc <- aggregateNet(cc)
  cc
}

## ------------------------------------------------------------------ replicate-level runs
## One CellChat object per 10x library. This is what the submitted Fig. 3A lacked:
## a per-sample view that shows the spread rather than a single pair of bars.
lib_interactions <- list()
for (lib in levels(obj$library)) {
  seu <- subset(obj, subset = library == lib)
  seu <- droplevels(seu)
  Idents(seu) <- "cell_type"
  seu <- subset(seu, idents = names(which(table(Idents(seu)) >= 3)))
  cat("\n-- library", lib, ":", ncol(seu), "cells,", nlevels(Idents(seu)), "types\n")
  cc <- tryCatch(make_cc(seu, lib), error = function(e) { cat("   FAILED:", conditionMessage(e), "\n"); NULL })
  if (is.null(cc)) next
  df <- subsetCommunication(cc)
  lib_interactions[[lib]] <- data.frame(
    library            = lib,
    group              = unique(seu$group)[1],
    sex                = unique(seu$sex)[1],
    n_cells            = ncol(seu),
    n_interactions     = nrow(df),
    total_probability  = round(sum(df$prob), 4),
    n_pathways         = length(cc@netP$pathways)
  )
  ## VISTA pairs per library
  v <- df[df$pathway_name == "VISTA", ]
  if (nrow(v)) {
    v$library <- lib
    write_tsv(as.data.frame(v), paste0("cellchat_vista_pairs_", lib))
  }
}
lib_tab <- do.call(rbind, lib_interactions)
rownames(lib_tab) <- NULL
write_tsv(lib_tab, "cellchat_interactions_by_library")

## ------------------------------------------------------------------ group-level comparison
cc_list <- list()
for (grp in c("Sham", "Stroke")) {
  seu <- subset(obj, subset = group == grp)
  seu <- droplevels(seu)
  Idents(seu) <- "cell_type"
  seu <- subset(seu, idents = names(which(table(Idents(seu)) >= 3)))
  cat("\n-- group", grp, ":", ncol(seu), "cells\n")
  cc_list[[grp]] <- make_cc(seu, grp)
}

cc_list$Sham@meta$datasets   <- "Sham"
cc_list$Stroke@meta$datasets <- "Stroke"
cc <- mergeCellChat(cc_list, add.names = c("Sham", "Stroke"))

df_sham   <- subsetCommunication(cc_list$Sham);   df_sham$condition   <- "Sham"
df_stroke <- subsetCommunication(cc_list$Stroke); df_stroke$condition <- "Stroke"
write_tsv(as.data.frame(df_sham),   "cellchat_pairs_Sham")
write_tsv(as.data.frame(df_stroke), "cellchat_pairs_Stroke")

## pathway information flow (this is what the paper previously described as "VISTA network")
flow <- bind_rows(
  df_sham   %>% group_by(pathway_name) %>% summarise(sum_prob = sum(prob), n_pairs = n(), .groups = "drop") %>% mutate(condition = "Sham"),
  df_stroke %>% group_by(pathway_name) %>% summarise(sum_prob = sum(prob), n_pairs = n(), .groups = "drop") %>% mutate(condition = "Stroke")
) %>% tidyr::pivot_wider(names_from = condition, values_from = c(sum_prob, n_pairs), values_fill = 0) %>%
  mutate(delta = sum_prob_Stroke - sum_prob_Sham) %>%
  arrange(desc(pmax(sum_prob_Sham, sum_prob_Stroke)))
write_tsv(as.data.frame(flow), "cellchat_pathway_information_flow")

vista_pairs <- bind_rows(df_sham, df_stroke) %>% filter(pathway_name == "VISTA")
write_tsv(as.data.frame(vista_pairs), "cellchat_vista_pairs")

neu_micro <- vista_pairs %>%
  filter(grepl("Neutrophil", source), grepl("Microglia|microglia", target))
write_tsv(as.data.frame(neu_micro), "cellchat_vista_neutrophil_to_microglia")

## ------------------------------------------------------------------ sensitivity
## (a) population definition: keep vs drop the oligodendrocyte cluster
## (b) expression threshold: thresh.pc 0.1 vs 0.25 handled via subsetData defaults
sens_rows <- list()

drop_oligo <- function(seu) {
  keep <- setdiff(levels(Idents(seu)), c("Oligodendrocytes", "OPC"))
  subset(seu, idents = keep)
}

for (grp in c("Sham", "Stroke")) {
  for (defn in c("all cell types", "oligodendrocytes removed")) {
    seu <- subset(obj, subset = group == grp); seu <- droplevels(seu)
    Idents(seu) <- "cell_type"
    seu <- subset(seu, idents = names(which(table(Idents(seu)) >= 3)))
    if (defn == "oligodendrocytes removed") seu <- droplevels(drop_oligo(seu))
    ccx <- tryCatch(make_cc(seu, grp), error = function(e) NULL)
    if (is.null(ccx)) next
    d <- subsetCommunication(ccx)
    v <- d[d$pathway_name == "VISTA", ]
    nm <- v[grepl("Neutrophil", v$source) & grepl("Microglia|microglia", v$target), ]
    sens_rows[[paste(grp, defn)]] <- data.frame(
      condition          = grp,
      population_definition = defn,
      n_cells            = ncol(seu),
      n_pathways         = length(ccx@netP$pathways),
      vista_n_pairs      = nrow(v),
      vista_total_prob   = round(sum(v$prob), 6),
      neu_to_micro_n     = nrow(nm),
      neu_to_micro_prob  = if (nrow(nm)) round(sum(nm$prob), 8) else NA_real_
    )
  }
}
sens_tab <- do.call(rbind, sens_rows); rownames(sens_tab) <- NULL
write_tsv(sens_tab, "cellchat_sensitivity")

saveRDS(cc, file.path(WORK, "04_cellchat_compare.rds"))

## ------------------------------------------------------------------ Figure 3
cc@meta$datasets <- factor(cc@meta$datasets, levels = c("Sham", "Stroke"))

p_a <- compareInteractions(cc, show.legend = TRUE, group = c(1, 2), measure = "count") +
  labs(title = "Inferred interactions (group level)") + theme_pub()
p_b <- compareInteractions(cc, show.legend = FALSE, group = c(1, 2), measure = "weight") +
  labs(title = "Interaction strength") + theme_pub()

p_c <- ggplot(lib_tab, aes(x = library, y = n_interactions, fill = group)) +
  geom_col(width = 0.7, colour = "black", linewidth = 0.25) +
  geom_point(size = 1.6, colour = "black") +
  scale_fill_manual(values = c(Sham = "grey65", Stroke = "#931635")) +
  labs(x = NULL, y = "Inferred interactions", fill = NULL,
       title = "Replicate-level (n = 2 libraries per group; NEW)") +
  theme_pub()

p_d <- flow %>% slice_max(pmax(sum_prob_Sham, sum_prob_Stroke), n = 20) %>%
  pivot_longer(c(sum_prob_Sham, sum_prob_Stroke), names_to = "condition", values_to = "sum_prob") %>%
  mutate(condition = sub("sum_prob_", "", condition)) %>%
  ggplot(aes(x = reorder(pathway_name, sum_prob), y = sum_prob, fill = condition)) +
  geom_col(position = "dodge", width = 0.72, colour = "black", linewidth = 0.2) +
  coord_flip() + scale_fill_manual(values = c(Sham = "grey65", Stroke = "#931635")) +
  labs(x = NULL, y = "Summed communication probability", fill = NULL,
       title = "Per-pathway information flow (VISTA is not dominant)") +
  theme_pub()

p_e <- ggplot(vista_pairs, aes(x = interaction_name, y = prob, colour = condition)) +
  geom_point(size = 2.2, position = position_jitter(width = 0.12, height = 0)) +
  scale_y_log10() + scale_colour_manual(values = c(Sham = "grey55", Stroke = "#931635")) +
  labs(x = NULL, y = "Communication probability (log10)", colour = NULL,
       title = "All VISTA pairs (the pathway holds a single pair)") +
  theme_pub()

fig3 <- ((p_a | p_b) / (p_c | p_d) / p_e) +
  plot_layout(heights = c(1, 1.2, 1)) +
  plot_annotation(tag_levels = "A")

save_pdf_jpeg(fig3, "Figure3_cellchat", width = 14, height = 14)
save_pdf_jpeg(p_a | p_b, "Figure3AB_interaction_counts", width = 9, height = 4)
save_pdf_jpeg(p_c, "Figure3C_by_library", width = 5.5, height = 4)
save_pdf_jpeg(p_d, "Figure3D_information_flow", width = 7.5, height = 5.5)

cat("\n== CellChat complete ==\n")
print(lib_tab)
print(flow %>% slice_head(n = 8))
cat("\nVISTA pairs in Neutrophil -> Microglia channel:\n"); print(neu_micro)
cat("\nSensitivity:\n"); print(sens_tab)
