#########################################################################################
# 00_setup.R  --  Shared setup for the revision re-analysis
#
# Paper  : scRNA-seq Analysis Reveals Vsir-Igsf11 Signaling between Neutrophils and
#          Microglia in Ischemic Stroke  (Immunity, Inflammation and Disease, Ms 4744596)
# Purpose: regenerate QC, annotation, DEG and CellChat outputs in response to the
#          reviewer report (major comments #1, #2, #3, #5, #6, #9).
#
# NOTE ON QC ROOT CAUSE
#   The submitted analysis computed mitochondrial content with
#       PercentageFeatureSet(object, pattern = "^MT-")
#   That is the HUMAN gene symbol convention. This dataset is mouse, where
#   mitochondrial genes are lower case: mt-Nd1, mt-Co1, ... mt-Cytb (13 present).
#   '^MT-' therefore matched 0 features and percent.mt was identically 0 for every
#   cell, which is why the submitted Supplementary Fig. 1 showed zero mitochondrial
#   percentages and no "QC scatterplot" (see below) rejected anything.
#
# NOTE ON UNUSED QC LINE
#   Both submitted per-sample scripts contain, commented out:
#       subset(object, nFeature_RNA > 200 & nFeature_RNA < 2500 & percent.mt < 5)
#   It was never executed. The retained cells have a median nFeature_RNA of 2478,
#   i.e. roughly half of them would have been discarded by that very line. The
#   threshold appears to be a leftover from an unrelated project (the same script
#   block writes to Doxorubicin-nephropathy / Nephritis paths), so it is NOT
#   adopted here. Thresholds are stated explicitly below and reported in full.
#########################################################################################

Sys.setenv(LANGUAGE = "en")
options(stringsAsFactors = FALSE)
options(future.globals.maxSize = 1024^3 * 60)
set.seed(1234)

## ---------------------------------------------------------------- paths
## Every path below can be overridden from the environment, so a clone of this repository can
## be run against any copy of the inputs:
##   VSIR_PROJ    project root            VSIR_DATADIR  10x matrices (GSE267240)
##   VSIR_RDSDIR  submitted Seurat objects VSIR_REV      output tree (figures, tables, docs)
PROJ    <- Sys.getenv("VSIR_PROJ",    unset = "/run/media/meng/Seqdata/申佳佳 _Stroke_2026-12-3")
RDSDIR  <- Sys.getenv("VSIR_RDSDIR",  unset = file.path(PROJ, "生信代码_数据/3. rds files"))
DATADIR <- Sys.getenv("VSIR_DATADIR", unset = file.path(PROJ, "生信代码_数据/1. Datasets"))
REV     <- Sys.getenv("VSIR_REV",     unset = file.path(PROJ, "Stroke _投稿/4. 再次投稿——《Immunity, Inflammation and Disease》major revison/revision"))
FIGDIR  <- file.path(REV, "2_Figures")
SUPDIR  <- file.path(REV, "3_Supplementary")
TABDIR  <- file.path(REV, "6_SourceData")
WORK    <- file.path(PROJ, "生信代码_数据/3.2 revision rds")   # durable: survives a reboot

for (d in c(FIGDIR, SUPDIR, TABDIR, WORK)) dir.create(d, showWarnings = FALSE, recursive = TRUE)

## ---------------------------------------------------------------- QC thresholds
## Explicit and reported in Supplementary Table S1 and in Methods.
QC_MIN_FEATURES <- 200      # empty / broken droplets
QC_MAX_FEATURES <- 6000     # doublet-like high-complexity cells
QC_MAX_PCT_MT   <- 10       # standard for mouse brain scRNA-seq
QC_MIN_CELLS_GENE <- 3      # a gene must be seen in >= 3 cells

## ---------------------------------------------------------------- plotting theme
## No grid lines (house style). Colours are taken from Prof. Meng's own library
## when it is available, otherwise from the manuscript's original cb_palette.
suppressPackageStartupMessages({
  library(ggplot2)
  library(patchwork)
})

theme_pub <- function(base_size = 11) {
  theme_classic(base_size = base_size) +
    theme(
      panel.grid        = element_blank(),
      axis.line         = element_line(colour = "black", linewidth = 0.4),
      axis.ticks        = element_line(colour = "black", linewidth = 0.4),
      axis.text         = element_text(colour = "black"),
      strip.background  = element_blank(),
      strip.text        = element_text(face = "bold"),
      legend.key        = element_blank()
    )
}

cb_palette <- c("#ed1299", "#09f9f5", "#246b93", "#cc8e12", "#d561dd", "#c93f00", "#ddd53e", "#4aef7b",
                "#e86502", "#9ed84e", "#39ba30", "#6ad157", "#8249aa", "#99db27", "#e07233", "#ff523f",
                "#ce2523", "#f7aa5d", "#cebb10", "#03827f", "#931635", "#373bbf", "#a1ce4c", "#ef3bb6",
                "#d66551", "#1a918f", "#ff66fc", "#2927c4", "#7149af", "#57e559", "#8e3af4", "#f9a270")

## ---------------------------------------------------------------- helpers
save_pdf_jpeg <- function(plot, stem, dir = FIGDIR, width = 6, height = 5, dpi = 300) {
  pdf_f  <- file.path(dir, paste0(stem, ".pdf"))
  jpeg_f <- file.path(dir, paste0(stem, ".jpg"))
  if (inherits(plot, "ggplot")) {
    ggsave(pdf_f,  plot, width = width, height = height, units = "in", device = cairo_pdf)
    ggsave(jpeg_f, plot, width = width, height = height, units = "in", dpi = dpi, bg = "white")
  } else {
    ## base-graphic function (e.g. ComplexHeatmap draw)
    grDevices::cairo_pdf(pdf_f, width = width, height = height); plot(); dev.off()
    grDevices::jpeg(jpeg_f, width = width, height = height, units = "in", res = dpi, bg = "white"); plot(); dev.off()
  }
  invisible(c(pdf = pdf_f, jpeg = jpeg_f))
}

write_tsv <- function(x, stem, dir = TABDIR) {
  f <- file.path(dir, paste0(stem, ".tsv"))
  utils::write.table(x, f, sep = "\t", quote = FALSE, row.names = FALSE)
  invisible(f)
}

cat("setup OK\n")
cat("  QC: nFeature", QC_MIN_FEATURES, "-", QC_MAX_FEATURES, "| percent.mt <", QC_MAX_PCT_MT, "\n")
cat("  output:", REV, "\n")
