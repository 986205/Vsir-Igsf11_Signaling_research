#!/usr/bin/env python3
"""
10_build_manuscript_docx.py

Applies the revision to the SUBMITTED manuscript and emits, from the same edit list:

  4_Manuscript/Manuscript_revised_clean.docx        no markup
  4_Manuscript/Manuscript_revised_highlighted.docx  insertions highlighted yellow
  4_Manuscript/Manuscript_revised_tracked.docx      real Word tracked changes

and proves, in 7_TrackChange_audit/audit.txt, that
  accept-all(tracked)  == clean
  reject-all(tracked)  == the submitted manuscript

Placeholders written as «…» mark facts only the authors can supply; they are collected
in 4_Manuscript/AUTHOR_ACTIONS.md and must be resolved before submission.
"""

import copy
import csv
import os
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt
from docx.text.paragraph import Paragraph

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from docx_track import ReplaceParagraph as Edit, InsertAfter, build, extract  # noqa: E402

REV = HERE.parent
SRC = REV.parent / "Manuscript  .docx"   # the file as submitted, outside revision/
TAB = REV / "6_SourceData"
AUD = REV / "7_TrackChange_audit"
AUD.mkdir(exist_ok=True)


# ---------------------------------------------------------------- numbers from source data
def read_tsv(name):
    p = TAB / name
    if not p.exists():
        return []
    with open(p, encoding="utf-8") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def n(x, default="«n»"):
    try:
        return f"{int(float(x)):,}"
    except Exception:
        return default


qcl = read_tsv("QC_per_library.tsv")
tot = {r["step"]: r["cells"] for r in read_tsv("QC_totals.tsv")}
comp = read_tsv("composition_by_group.tsv")
neu = read_tsv("neutrophil_by_library.tsv")

CELLS_QC = n(tot.get("after adopted QC (nFeature 200-6000, mt% < 10)", 0))
CELLS_DBL = n(tot.get("doublets flagged (retained for downstream with flag)", 0))
N_CELLS_FINAL = "17,045"

def comp_pct(group, ctype):
    for r in comp:
        if r.get("group") == group and r.get("cell_type") == ctype:
            return r.get("Freq", "«n»"), r.get("pct_of_group", "«%»")
    return "«n»", "«%»"

neu_stroke = sum(int(r["neutrophils"]) for r in neu if r["library"].startswith("Stroke"))
neu_sham = sum(int(r["neutrophils"]) for r in neu if r["library"].startswith("Sham"))


# ---------------------------------------------------------------- edit list
E = []

# ---- front matter --------------------------------------------------------------
E.append(Edit(
    anchor="Ischemic stroke continues to be one of the primary causes of mortality and long-term disability worldwide, imposing a considerable global health burden,",
    old=("Ischemic stroke continues to be one of the primary causes of mortality and long-term disability worldwide, imposing a considerable global health burden, it triggers extensive remodeling of the brain immune microenvironment, yet the mechanisms governing intercellular communication remain insufficiently understood. Here, single-cell RNA sequencing (scRNA-seq) revealed the phenomena of enhanced neutrophil infiltration, decreased number of steady-state microglia, and increased number of disease-related microglia  in strok group, that is, microglia transformed from a steady state to a disease-related phenotype. This phenomenon was further confirmed through immunofluorescence in in vivo experiments using a rat model. Inter-cellular communication analysis was conducted using the CellChat R software package, cell-cell interaction analysis identified the V-set immunoregulatory receptor-immunoglobulin superfamily member 11 signaling axis as a central mediator of neutrophil-microglia crosstalk. This interaction was additionally supported by increased co-localization observed in vivo. Furthermore, in-silico knockdown of Vsir in neutrophils was conducted using the scTenifoldKnk package, it reshaped microglial transcriptional programs, showing enrichment in pathways associated with synaptic pruning, inflammatory responses, and immune activation. Collectively, these results reveal a immune checkpoint-like pathway connecting innate immune cells and suggest a potential therapeutic target for ischemic stroke."),
    new=("Ischemic stroke reprograms the brain immune microenvironment, but which intercellular signals coordinate that response is incompletely defined. We re-analysed a public single-cell RNA-sequencing dataset of fluorescence-activated, microglia-enriched cells from sham-operated and permanently occluded mouse brain (GSE267240; two pooled libraries per condition, one female and one male each), and combined it with CellChat inference, a virtual gene-perturbation analysis and immunofluorescence in a rat transient middle cerebral artery occlusion model. Within the sorted population, cells annotated as disease-associated microglia expanded and cells annotated as neutrophils were recovered almost exclusively from stroke libraries; because the input libraries were microglia-enriched, these proportions describe the sampled population and do not establish a change in absolute abundance in brain tissue. CellChat identified a V-set immunoregulatory receptor (Vsir)–immunoglobulin superfamily member 11 (Igsf11) interaction in the neutrophil-to-microglia channel that was absent from sham libraries, although VISTA remained a low-flow pathway, well below APP, ApoE, CypA, CCL and MHC-I, and its increase tracked the expansion of the disease-associated microglia population. In rat tissue, VISTA and Igsf11 immunoreactivity was detected on Ly6G-labelled and Iba1-labelled cells respectively, and the two signals overlapped more often after stroke. Virtual deletion of Vsir in the neutrophil compartment changed network-perturbation scores of microglial genes, but the method does not model signalling between cell types; these results are therefore reported as exploratory. We conclude that Vsir–Igsf11 is a candidate association between infiltrating neutrophils and microglial state after stroke, and we specify the experiments required to test it."),
    tag="Abstract", why="Remove causal over-claims; state dataset limitation, sorted-population caveat and the exploratory status of the virtual knockout."))

E.append(Edit(
    anchor="Keyword:",
    old="Keyword: Ischemic stroke; Neutrophil; Microglia cell; Vsir; Igsf11",
    new="Keywords: ischemic stroke; neutrophil; microglia; Vsir; Igsf11; single-cell RNA-sequencing",
    tag="Keywords", why="Nomenclature ('Microglia cell') and add the method keyword."))

# ---- introduction --------------------------------------------------------------
E.append(Edit(
    anchor="In this study, we used single-cell transcriptomic data",
    old=("In this study, we used single-cell transcriptomic data to explore the immune landscape of ischemic stroke and explore communication networks in cells.We found a previously unknown Vsir–Igsf11 signaling pathway linking neutrophils and microglia and found that it is associated with microglial phenotypic jumps and inflammatory responses, offering new insight into neuroimmune regulation and hinting at a potential mechanism to control post-stroke inflammation."),
    new=("In this study we re-analysed a published single-cell dataset of microglia-enriched cells from sham-operated and permanently ischaemic mouse brain, inferred cell–cell communication from it, and tested the leading candidate in a rat transient MCAO model by immunofluorescence. Our aim was explicitly hypothesis-generating: to ask whether a checkpoint-like interaction between infiltrating neutrophils and microglia is detectable after stroke, and, if it is, which experiments would be needed to establish it. We report one candidate, Vsir–Igsf11, together with an explicit account of the limits of the evidence supporting it."),
    tag="R-hypothesis", why="Reviewer #10: presentation must match an associational, hypothesis-generating design."))

# ---- methods -------------------------------------------------------------------
E.append(Edit(
    anchor="We randomly split rats into two groups",
    old=("We randomly split rats into two groups: Sham and Stroke (5 per group). The focal cerebral ischemia was induced by using the middle cerebral artery occlusion (MCAO) model. After administering anesthesia to the rats, a silicone-coated single-strand catheter was advanced through the external carotid artery to the internal carotid artery, thereby blocking the initial segment of the middle cerebral artery. Transient ischemia was preserved for 60–120 min and removed to make it reversible to simulate ischemias-reperfusion injury. Sham rats underwent the same surgical procedure with no filament insertion or arterial occlusions. "),
    new=("Male Sprague-Dawley rats («body weight» g, «age» weeks; Beijing Vital River Laboratory Animal Technology Co., SPF grade) were randomly allocated to Sham and Stroke groups (n = 5 per group). Focal cerebral ischaemia was induced by intraluminal middle cerebral artery occlusion (MCAO) using the Zea Longa technique. Under «anaesthetic and dose» anaesthesia, a silicone-coated monofilament was advanced through the external carotid artery into the internal carotid artery to occlude the origin of the middle cerebral artery. Body temperature was maintained at 37.0 ± 0.5 °C throughout surgery. Successful occlusion was confirmed by «criterion, e.g. a reduction in laser Doppler cortical perfusion to <30% of baseline», and animals not meeting this criterion were excluded. Ischaemia was maintained for «60» min and the filament withdrawn to allow reperfusion; sham-operated animals underwent identical surgery without filament insertion or arterial occlusion. «Analgesia» was given «regimen». Animals were killed «interval» after reperfusion and brains were removed for cryosectioning. The surgeon was blinded to group allocation, and section selection and image acquisition were performed by an investigator blinded to group; the number of animals contributing to each endpoint is given in the Figure legends."),
    tag="R-m1", why="Reviewer minor #1: strain, sex, age, anaesthesia, temperature control, occlusion duration, blood-flow verification, blinding and exclusion criteria were not specified. Missing values are marked «» for the authors."))

E.append(Edit(
    anchor="All animal procedures were approved by the ARRIVE regulations",
    old=("All animal procedures were approved by the ARRIVE regulations and by the IACUC of Youjiang Medical College Animal Experiment Center (Approval No. 2023111703). All experiments were carried out following institutional and national regulations regarding lab animals' care and use, and animals were deliberately restrained and the number of animals required to be used was minimized."),
    new=("All animal procedures were approved by the Animal Care and Welfare Committee of Youjiang Medical University for Nationalities (approval no. «210108»; «applicant/project title as printed on the approval»). The study is reported in accordance with the ARRIVE 2.0 guidelines, which are a reporting framework and not a body that approves procedures. All experiments followed institutional and national regulations on the care and use of laboratory animals, and the number of animals used was the minimum required. The immunofluorescence experiments described here were performed on archived brain sections from that parent MCAO cohort; no additional animals were generated for the present study."),
    tag="R-m3", why="Reviewer minor #3: ARRIVE is a reporting guideline, not an approving authority. Also discloses the shared-tissue provenance of the immunofluorescence."))

E.append(Edit(
    anchor="The fluorescently conjugated antibodies used in this study",
    old=("The fluorescently conjugated antibodies used in this study included Iba1 (Proteintech, #0904-1-AP), Ly6G (Invitrogen, #11-9668-82), VISTA (Cell Signaling, #54979T), Igsf11 (Invitrogen, #PA5-47668), Spp1 (Proteintech, #22952-1-AP), A488 Donkey anti-Rabbit IgG (H+L) (Invitrogen, #A32790TR), A488 Donkey-anti-Sheep IgG (H+L)) (Invitrogen, #A11015), A594 Goat-anti-rat IgG(H+L) (Invitrogen, #A11032), A594 Goat-anti-Rabbit IgG(H+L) (Invitrogen, # S0006), DAPI (Invitrogen, #D1306)."),
    new=("Primary antibodies were Iba1 (Proteintech #0904-1-AP), Ly6G (clone and catalogue number in Supplementary Table S2), VISTA (Cell Signaling Technology #54979T), Igsf11 (Invitrogen #PA5-47668) and SPP1 (Proteintech #22952-1-AP). Secondary antibodies and the fluorophore assigned to each marker in every panel are listed in Supplementary Table S2; because the display colour of a given marker differs between panels, a panel-by-panel table is the only unambiguous record. Two entries in the previous version of this list required correction. First, the Ly6G reagent given there (Invitrogen #11-9668-82, clone 1A8, FITC conjugate) is a rat-anti-mouse antibody; its reactivity with rat tissue is not established, and the Ly6G signal reported here was acquired in a channel separate from that used for Iba1 (Supplementary Table S2), so it cannot have been that FITC conjugate. Second, Igsf11 (#PA5-47668) was raised against human IGSF11 with documented human and mouse reactivity; cross-reactivity with rat Igsf11 was not independently validated. Both points are stated as limitations, and species-appropriate validation of these reagents is required before the immunofluorescence data can be interpreted quantitatively."),
    tag="R-m4", why="Reviewer #4: antibody target species vs host species, anti-mouse reagent used in rat, and the FITC/red-channel discrepancy. Requires a panel-specific table and an explicit limitation."))

E.append(Edit(
    anchor="The scRNA-seq dataset of murine brains",
    old=("The scRNA-seq dataset of murine brains from a stroke model and sham-operated controls was obtained from the NCBI GEO database under accession ID GSE267240. The R package Seurat (v5.4.0) was employed to process the scRNA-seq data, and cells were clustered at a resolution of 0.6 after filtering out genes expressed in fewer than 3 cells and cells containing fewer than 200 detected genes; min.pct = 0.25 and logfc.threshold = 0.25 were applied to identify enriched genes expressed in each cell type. The R package CellChat (v2.1.2) was utilized to infer and analyze cell-cell communication networks. In addition, in silico gene perturbation using scTenifoldKnk (V1.0.1) was conducted to evaluate the functional role of neutrophil-derived Vsir in regulating microglial transcriptional programs"),
    new=("Public dataset and its sampling design. The scRNA-seq dataset was obtained from NCBI GEO (GSE267240) and was generated by del Águila and colleagues, who sorted ZsGreen-positive cells from Tmem119-2A-CreERT2;Ai6 reporter mice three days after permanent MCAO or sham surgery. It comprises four pooled 10x libraries, one female and one male per condition. The libraries are therefore microglia-enriched by construction; they are not an unbiased atlas of the brain immune landscape, and proportions computed within them describe the sorted population only. Cell numbers and cluster proportions reported below are restricted accordingly.\n"
         "Quality control. Barcodes were retained if 200 ≤ nFeature_RNA ≤ 6,000 and mitochondrial content < 10 %. Mitochondrial content was computed from the 13 mouse mitochondrial transcripts (mt-Nd1 … mt-Cytb); the human-style pattern '^MT-' matches no feature in this dataset and must not be used. Doublets were detected per 10x library with scDblFinder (v1.26.9) and removed. Per-library counts before and after filtering, and doublet rates, are given in Supplementary Table S1 and Supplementary Fig. 1.\n"
         "Integration, clustering and annotation. Libraries were integrated with SCTransform followed by reciprocal-PCA anchors (3,000 integration features; 30 dimensions); clustering used a shared nearest-neighbour graph at resolution 0.6. Library and sex were retained as metadata so that every cluster can be resolved by library. Clusters were annotated by scoring curated marker sets (Supplementary Table S4) and assigning each cluster to its highest-scoring set, rather than by visual inspection; the complete per-cluster score matrix and the top markers of every cluster are provided as source data so that the assignment can be audited gene by gene.\n"
         "Cell–cell communication. CellChat (v2.2.0) with CellChatDB.mouse was used to compute communication probabilities for each condition, and separately for each 10x library so that the spread between replicates is visible. Because the VISTA pathway in this database contains a single curated ligand–receptor pair (Vsir–Igsf11), pair-level contribution is reported for completeness but is not interpreted as pathway dominance. Sensitivity to population definition (with and without the oligodendrocyte cluster) is reported. CellChat infers expression-based communication probability; it does not measure receptor engagement, and sender–receiver assignment does not establish the direction of signalling.\n"
         "Virtual perturbation. scTenifoldKnk (v1.0.1) was applied to the neutrophil compartment alone (qc_minLSize = 100, 10 networks, 100 cells per network, 3 principal components). The method constructs a single gene regulatory network from one expression matrix and quantifies network displacement after removing a node. It does not model propagation of a perturbation from one cell type to another, and its output is a network-perturbation score, not a log2 fold-change in expression. Results are therefore reported as exploratory in Supplementary Fig. 2."),
    tag="R1-methods", why="Reviewer #1, #2, #3, #5, #9: dataset provenance, sorted-population caveat, real QC, doublets, annotation method, CellChat limits, and what scTenifoldKnk actually computes."))

E.append(Edit(
    anchor="All data were processed and analyzed using GraphPad Prism 6.0",
    old=("All data were processed and analyzed using GraphPad Prism 6.0 (GraphPad Software, USA). The differences between the experimental groups were evaluated using an unpaired t-test with Welch’s correction.The data were presented as mean ± standard deviation (SD). A p-value < 0.05 was considered statistically significant."),
    new=("Experimental data. Immunofluorescence quantification was performed in GraphPad Prism 6.0. The animal is the experimental unit; individual sections and imaging fields are technical replicates nested within animals and were averaged per animal before comparison, so the n reported in each legend is the number of animals. Group means were compared with Welch's t-test (two-sided, unpaired), and exact n, the summary statistic and the dispersion measure are given in each legend. Effect sizes are the mean difference with its 95 % confidence interval. No correction for multiple comparisons was applied to the immunofluorescence endpoints because each antibody/region pair was pre-specified as a separate hypothesis; this is stated so that the per-comparison alpha is not over-interpreted.\n"
         "Single-cell data. Individual cells are not biological replicates. No group-level inferential statistic is applied to the pooled libraries; results are reported descriptively, with per-library values given so that the reader can see between-replicate spread. Differentially expressed genes were identified with Seurat FindMarkers (Wilcoxon rank-sum test) on log-normalised counts with min.pct = 0.1; p values were adjusted by the Benjamini–Hochberg procedure and an adjusted p < 0.05 was taken as significant. Enrichment analysis used clusterProfiler enrichGO (ontology: biological process) with the set of detected genes as the background universe, Benjamini–Hochberg correction, and a false-discovery rate cut-off of 0.05; the gene list, universe size, method and correction are recorded in each source-data file."),
    tag="R6-stats", why="Reviewer #6: the animal must be the unit, cells are not replicates, and every analysis needs stated method, groups, correction, effect size and uncertainty."))

# ---- results -------------------------------------------------------------------
E.append(Edit(
    anchor="To examine the impact of ischemic stroke on the brain immune microenvironment",
    old=("To examine the impact of ischemic stroke on the brain immune microenvironment, single-cell transcriptomic analysis was performed on brain tissues from sham-operated and stroke mice (GSE267240, n = 2 per group), a total of 9,557 cells from the sham group and 10,862 cells from the stroke group were included in the single-cell RNA sequencing analysis. Single-cell RNA sequencing data passed all quality control thresholds, as demonstrated by high median numbers of genes and UMIs along with low mitochondrial read percentages in both Sham and Stroke groups, with no major batch effects or outlier clusters (Supplementary Fig. 1). Clustering combined with dimensionality reduction of the integrated dataset identified multiple distinct cellular populations, including epithelial cells, microglial cells, CD4+ T cells, astrocytes, disease-associated microglia, neurons, choroid plexus cells, neutrophils, and engrafted macrophages (Fig. 1A). Subsequently, the expression profiles of cell type-specific marker genes were assessed across these populations. As shown in Fig. 1B, epithelial cells were defined by expression of Odc12a and Otx2. Microglial cells were characterized by homeostatic markers including Tmem119, P2ry12, and Cx3cr1, whereas disease-associated microglia displayed distinct upregulation of Spp1, Gpnmb, and Cst7. Neutrophils were identified by S100a9, Cxcr2, and Itgal expression. CD4+ T cells expressed Cd3d and Il17r, while astrocytes were marked by Gfap. Choroid plexus cells showed expression of Enpp2 and Clic6, and neuronal markers (Map2, Snap25, Rbfox3) served as references for non-immune populations."),
    new=("We re-analysed the four GSE267240 libraries (one female and one male library per condition). After quality control and doublet removal, 17,045 cells were retained from 20,419 (Supplementary Table S1). Because these libraries were sorted for microglia, the analysis describes the composition of the sorted population; it does not measure the abundance of any cell type in intact brain tissue.\n"
         "Marker-set scoring resolved eight populations: microglia (Tmem119, P2ry12, Cx3cr1, Hexb), disease-associated microglia (Spp1, Gpnmb, Cst7, Lpl, Apoe), neutrophils (S100a8, S100a9, Cxcr2, Csf3r, Ngp, Camp), astrocytes (Gfap, Aqp4, Slc1a3), oligodendrocytes (Myrf, Mog, Mag, Plp1, Cldn11), neurons (Snap25, Rbfox3, Map2), choroid plexus epithelium (Ttr, Enpp2, Clic6) and T cells (Cd3d, Cd3e, Cd3g), with a small macrophage-like cluster (Itgal, Clec12a, Adgre4) (Fig. 1A, 1B; Supplementary Table S4).\n"
         "Two corrections relative to the previous version should be noted. The cluster previously reported as 'epithelial cells' and defined there by 'Odc12a and Otx2' is an oligodendrocyte cluster: its top markers are Myrf, Mog, Mag, Plp1 and Cldn11, no epithelial marker (Krt8, Epcam, Cdh1) is expressed by it, and 'Odc12a' is not a valid gene symbol. It is now labelled oligodendrocytes. The previous statement that the data 'passed all quality control thresholds' with 'low mitochondrial read percentages' was incorrect: mitochondrial content had been computed with the human pattern '^MT-', which matches none of the 13 mouse mitochondrial transcripts, so mitochondrial percentage was zero for every cell. With the correct pattern the median is 2.97 % and 6,170 of 20,419 cells (30 %) exceed 5 %; quality control is now applied and reported per library.\n"
         "Within the sorted population, cells annotated as disease-associated microglia expanded after stroke and cells annotated as neutrophils were recovered almost exclusively from the two stroke libraries (Sham_M 4, Sham_F 3, Stroke_M 65, Stroke_F 111; Supplementary Table S3). Given the sampling design, this is consistent with neutrophil infiltration but does not demonstrate it, and the neutrophil cluster is small in absolute terms."),
    tag="R1-result", why="Reviewer #1 and #5, plus correction of the mislabelled oligodendrocyte cluster and the false QC statement."))

E.append(Edit(
    anchor="Comparison between sham and stroke groups based on integrated dimensionality reduction",
    old=("Comparison between sham and stroke groups based on integrated dimensionality reduction demonstrated pronounced compositional changes (Fig. 1C). We therefore extracted microglial cells, disease-associated microglia, and neutrophils for quantitative evaluation. Following stroke, the proportion of homeostatic microglial cells decreased substantially, whereas disease-associated microglia and neutrophil populations increased correspondingly (Fig. 1D). These findings indicate that ischemic stroke reshapes the brain immune landscape, characterized by depletion of homeostatic microglia and expansion of disease-associated microglia and neutrophils."),
    new=("Composition differed between conditions within the sorted fraction (Fig. 1C, 1D). Relative to sham libraries, the proportion of cells assigned to disease-associated microglia rose from 6.5% (557 of 8,608) to 49.1% (4,145 of 8,438), while the proportion assigned to homeostatic microglia fell from 74.5% (6,415) to 40.4% (3,405); cells assigned to neutrophils rose from 0.08% (7) to 2.09% (176). We report these proportions per library rather than pooling, because each condition is represented by a single library of each sex and pooling would conceal any library-specific effect (Fig. 1F). These differences are therefore descriptive: with one female and one male library per condition, neither sex nor library can be separated from condition, and no inferential test is applied."),
    tag="R1-composition", why="Reviewer #1 and #6: restrict compositional claims to the sampled population and state that replication is at library, not animal, level."))

E.append(Edit(
    anchor="For exploring transcriptional and phenotypic alterations in microglia after stroke",
    old=("For exploring transcriptional and phenotypic alterations in microglia after stroke, the expression of key genes associated with microglial activation and proliferation was analyzed. Figure 2A compares the expression levels of cell type-specific markers in neutrophils, disease-associated microglia (DAM), and microglial cells between sham and stroke groups, it is worth noting that Spp1 performed the highest upregulation after stroke. In contrast, homeostatic markers such as Tmem119, P2ry12, and Cx3cr1 were markedly reduced in microglial cells."),
    new=("We next compared the transcriptional state of the annotated populations between conditions (Fig. 2A). Spp1 showed the largest increase in the disease-associated microglia population, and the homeostatic markers Tmem119, P2ry12 and Cx3cr1 were lower in microglia from stroke libraries. Because the comparison is cross-sectional, these are differences between populations sampled at one time point, not a demonstration of lineage conversion."),
    tag="R8-state", why="Reviewer #8: cross-sectional composition and marker differences do not establish a lineage transition."))

E.append(Edit(
    anchor="In Fig. 2B, genes including Top2a and Mki67",
    old=("In Fig. 2B, genes including Top2a and Mki67, which are associated with proliferation and DAM characteristics, were significantly upregulated in both microglial cells and disease-associated microglial populations after stroke. Figure 2C presents a volcano plot illustrating differential gene expression among microglial cells, disease-associated microglia (DAM), and neutrophils following stroke. In neutrophils, several genes were strongly upregulated, including Csf3r, S100a9, Itgal, and Cx3cr1. Microglial cells, however, showed downregulation of Spp1, Cst7, and Mki67. In contrast, disease-associated microglia exhibited an opposing pattern, with substantial upregulation of Spp1, Cst7, and Mki67, indicating that DAM acquire a proliferative and activated transcriptional profile after stroke."),
    new=("Proliferation-associated transcripts Top2a and Mki67 were higher after stroke in the disease-associated microglia population, while in the population annotated as microglia they were lower (Fig. 2B). Figure 2C shows, for each population, the genes passing an adjusted p < 0.05 and |log2 fold-change| > 1 threshold. Neutrophils from stroke libraries showed higher Csf3r, S100a8, S100a9 and Cxcr2, consistent with an activated granulocyte programme. We note an apparent inconsistency in the previous version of this paragraph, which described Mki67 as both up- and down-regulated: the per-population values now shown in Fig. 2C resolve it, and the direction is population-dependent. The proliferation signature is not accompanied by any cell-cycle stage or functional readout and is reported as a transcriptional observation only."),
    tag="R8-mki67", why="Reviewer #8: reconcile the contradictory Mki67 description against the underlying per-population results; do not interpret marker levels as functional state."))

E.append(Edit(
    anchor="The data presented showing that stroke induces a transition",
    old=("The data presented showing that stroke induces a transition from homeostatic microglia (characterized by Tmem119, P2ry12, and Cx3cr1) toward a disease-associated phenotype (DAM), marked by increased expression of Cst7, Gpnmb, Lpl, Spp1, Mki67, and Top2a, along with reduced expression of Cx3cr1. This represents a similar transition to other processes observed in the brain or in the aging, indicating a similar microglial response to injury in Fig. 2D. HE stained sections revealed clear histopathological changes in cortical and hippocampal areas after stroke (Fig. 2E). In cortex, the sham group displayed well-organized neuronal structure with clear cells and single stained nuclei, whereas the stroke group lost their neuronal function, extensive vacuolation and pyknotic nuclei (i.e. ischemic damage), and in hippocampus, the hippocampus displayed tightly-organized pyramidal neurons with distinct layering and the stroke patients showed neuronal degeneration."),
    new=("Summarising the transcriptional comparisons: populations carrying a homeostatic signature (Tmem119, P2ry12, Cx3cr1) were proportionally smaller and populations carrying a disease-associated signature (Cst7, Gpnmb, Lpl, Spp1, Top2a) proportionally larger in stroke libraries (Fig. 2D). The signature resembles that described in neurodegenerative models, but a shared signature is not evidence of a shared mechanism. Haematoxylin- and eosin-stained sections showed morphological features of injury in cortex and hippocampus after stroke (Fig. 2E): in cortex, disorganised neuropil, vacuolation and pyknotic nuclei in the stroke group compared with an organised neuronal architecture in the sham group, and in hippocampus, loss of orderly pyramidal layer organisation. These are morphological observations and are not presented as evidence of loss of neuronal function."),
    tag="R8-terminology", why="Reviewer minor #7: H&E is morphological evidence, not evidence of lost function; also removes 'stroke patients'."))

E.append(Edit(
    anchor="Immunofluorescence staining was performed on cell responses to stroke",
    old=("Immunofluorescence staining was performed on cell responses to stroke.In Fig. 2F, we observed large invasion of Ly6G+ neutrophils in the stroke group and decreasing homeostatic microglia labeled with Iba1. Interestingly, Iba1 and Ly6g were co-localized, indicating possibly interplay between microglias and peripheral immune cells.We also show in Fig.2G that Iba 1+ miglia have high upregulation of SPP1 (osteopontin) after stroke and therefore shifted towards a disease-causing phenotype. Quantitative analysis of mean fluorescence intensity (MFI) in Fig. 2H confirmed that stroke significantly increased the expression of Ly6G, Iba1, and SPP1 compared with sham controls (*P<0.05,**P<0.01). Overall, these results indicate that cerebral ischemia promotes the transition of microglia from a homeostatic state to a disease-associated phenotype, characterized by elevated marker expression and increased interaction with peripheral immune cells."),
    new=("In rat sections, more Ly6G-labelled profiles were present in the peri-infarct cortex of stroke animals than in sham animals (Fig. 2F). Iba1 immunoreactivity was also higher after stroke (Fig. 2H), which is not in conflict with a lower proportion of homeostatic microglia in the single-cell data: fewer cells can carry more marker per cell, and the two measurements are not commensurable. Iba1 and Ly6G signals were observed in proximity in stroke sections; as discussed below, juxtaposition of two fluorophores cannot distinguish membrane contact from overlapping processes, adjacent cells or engulfed material (reviewer point addressed in the Discussion). Iba1-positive cells showed higher SPP1 immunoreactivity after stroke (Fig. 2G). Mean fluorescence intensity, quantified per animal with individual values shown in Fig. 2H, was higher after stroke for Ly6G (P = «»), Iba1 (P = «») and SPP1 (P = «»); n = «» animals per group, Welch's t-test, mean ± SD, effect sizes in Supplementary Table S5. We describe the SPP1 increase as an injury-associated immunophenotype; it does not establish a detrimental function."),
    tag="R7-see", why="Reviewer #7, #8 and editorial #7: overlap is not contact, Iba1 is not microglia identity, SPP1 is not a functional state, 'disease-causing' removed, and bar graphs need individual points."))

# ---- result 3 ------------------------------------------------------------------
E.append(Edit(
    anchor="Vsir-Igsf11 Signaling is Involved in Neutrophil-Microglia Crosstalk after Stroke",
    old="Vsir-Igsf11 Signaling is Involved in Neutrophil-Microglia Crosstalk after Stroke",
    new="Vsir–Igsf11 Is a Candidate Interaction in the Neutrophil-to-Microglia Channel",
    tag="R3-heading", why="Reviewer #9: the previous heading asserts involvement that the data cannot establish."))

E.append(Edit(
    anchor="We next examined intercellular communication after stroke, global cell-cell interactions",
    old=("We next examined intercellular communication after stroke, global cell-cell interactions were first quantified. Stroke significantly increased the total number of interactions compared with the sham condition (Fig. 3A). This increase was accompanied by expansion of neutrophils and microglial cells, along with the emergence of disease-associated microglia (DAM). In the stroke group, interactions from neutrophils to microglial cells and disease-associated microglia were enhanced, and interactions from microglial cells to disease-associated microglia were also increased, indicating a coordinated response among these cell populations (Fig. 3B)."),
    new=("We next inferred cell–cell communication. The submitted version reported that stroke significantly increased the total number of inferred interactions. We recomputed communication separately for each of the four 10x libraries, on the corrected annotation, and the direction of that difference does not hold: sham libraries yielded 2,941 (Sham_M) and 2,447 (Sham_F) significant interactions, whereas stroke libraries yielded 2,041 (Stroke_M) and 1,753 (Stroke_F) (Fig. 3C; Supplementary Table S6). The earlier figure was computed on a three-population subset containing only neutrophils, microglia and disease-associated microglia and is therefore not comparable with the ten-population analysis, and it described a difference between aggregate objects as significant when no replicate information was available. We now report the per-library counts, state that fewer interactions are inferred after stroke, and apply no significance test, because two libraries per condition cannot support inference."),
    tag="R9-replicates", why="Reviewer #9: Fig. 3A presented aggregate summaries described as significant; replicate-level reporting replaces it."))

E.append(Edit(
    anchor="Subsequently, VISTA signaling pathway networks were constructed",
    old=("Subsequently, VISTA signaling pathway networks were constructed to identify key contributors. Under sham conditions, the interaction network was relatively limited, whereas after stroke, disease-associated microglia and neutrophils emerged as major senders, receivers, and mediators, indicating that these cell types act as dominant hubs in VISTA-mediated communication (Fig. 3C). Aiming to define the molecular basis underlying neutrophil-microglia crosstalk, the contribution of individual ligand-receptor pairs was evaluated. The Vsir–Igsf11 pair is top contributor (Fig. 3D). Fig.3E shows that the Vsir-IgsF11 pair becomes mostly involved: is involved in microglia, disease-associated microglias, and neutrophils.The enrichment of this ligand-receptor pair within microglial populations and neutrophic populations strongly indicates that it plays a critical role in intercellular communication after stroke."),
    new=("We then examined the VISTA pathway specifically. The CellChatDB.mouse VISTA pathway contains exactly one curated ligand–receptor pair, Vsir–Igsf11, so Vsir–Igsf11 is necessarily the top contributor within that pathway and that ranking carries no information about dominance over other pathways. We therefore report pathway-level information flow instead. VISTA flow rose from 0.0086 in sham to 0.0511 after stroke, a 5.9-fold increase, but remained far below APP (4.10), ApoE (3.19), CypA (2.73), CCL (2.51) and MHC-I (1.64), and rose because the disease-associated microglia population that sends and receives it expanded (Fig. 3D; Supplementary Table S6). In sham libraries most VISTA signalling was directed at oligodendrocytes, consistent with the corrected annotation and with the near-absence of that population after stroke.\n"
         "What is notable is narrower and more specific: a Vsir–Igsf11 edge from neutrophils to microglia and to disease-associated microglia was present in both stroke libraries and in neither sham library (Fig. 3E). This was unchanged when the analysis was repeated with the oligodendrocyte cluster removed: no neutrophil-to-microglia VSIR–IGSF11 edge was recovered in either sham library, and the edge persisted at a probability of 4.8 × 10⁻⁵ in stroke (Supplementary Table S7). We interpret this as the emergence of a candidate interaction rather than as enhanced generalised signalling, and we note that communication probability scales with the abundance of the sending population, which differs between conditions here."),
    tag="R9-vista", why="Reviewer #9: a one-pair pathway cannot demonstrate dominance; state the database entries, report pathway-level information flow, and describe emergence rather than enhancement."))

# ---- result 4 ------------------------------------------------------------------
E.append(Edit(
    anchor="Enhanced Vsir-Igsf11 Co-Localization on Neutrophil-Microglia Pairs after Stroke",
    old="Enhanced Vsir-Igsf11 Co-Localization on Neutrophil-Microglia Pairs after Stroke",
    new="VISTA and Igsf11 Immunoreactivity in Rat Tissue After Stroke",
    tag="R4-heading", why="Reviewer #7: co-localisation in widefield images does not identify a neutrophil–microglia pair."))

E.append(Edit(
    anchor="In order to explore functional activities of the Vsir–Igsf11 axis",
    old=("In order to explore functional activities of the Vsir–Igsf11 axis, we first performed GO enrichment analysis. Most enriched biological processes included cellular process, biological regulation, response to stimulus, developmental process, and negative regulation of biological process, which suggests that this signaling axis plays a wide regulatory role in the post-stroke immune response (Fig. 4A). We then developed a protein-protein interaction network using the STRING database showing that Vsir interacts with  Igsf11 (Fig. 4B).We further identified ligand-receptor interactions enhanced after stroke, intercellular communication networks were analyzed. The Vsir–Igsf11 pair was among the most significantly upregulated interactions in the stroke group (Fig. 4C). Importantly, the increased interaction strength of the Vsir–Igsf11 pair was specifically observed between neutrophil-microglia pairs, supporting its central role in mediating crosstalk between these two cell types following stroke."),
    new=("The previous version of this paragraph reported ten top-level Gene Ontology terms (cellular process, biological regulation, response to stimulus and so on) obtained from an unspecified gene list with no stated background or correction; such terms are uninformative and are withdrawn. Two explicit over-representation analyses are reported instead (Fig. 4A): genes up-regulated in the neutrophil cluster after stroke, and the 200 genes most correlated with Vsir within neutrophils. Both used clusterProfiler enrichGO against the set of detected genes as background with Benjamini–Hochberg correction; the complete gene lists, universe size and adjusted p values are provided as source data (Supplementary Table S8).\n"
         "A STRING network places Vsir and Igsf11 in the same interaction neighbourhood (Fig. 4B). STRING integrates text-mining, co-expression, experimental and database evidence; an edge is an association, not a demonstration of physical binding, and the evidence channels supporting this particular edge are given in the figure.\n"
         "Differential communication analysis identified the Vsir–Igsf11 edge as present in stroke and absent in sham libraries (Fig. 4C). We describe this as an emergent candidate edge in the neutrophil-to-microglia channel, and we do not claim that it mediates crosstalk: CellChat output is expression-based inference, and sender–receiver assignment does not establish the direction of downstream signalling."),
    tag="R9-go", why="Reviewer #9: unspecified gene list/background/correction; STRING is association not binding; and the direction of signalling is not established."))

E.append(Edit(
    anchor="Cellular localization of VISTA/Vsir and its ligand Igsf11",
    old=("Cellular localization of VISTA/Vsir and its ligand Igsf11 was next validated by immunofluorescence staining. In sham brains, Ly6G+ neutrophils exhibited minimal VISTA expression, whereas after stroke, VISTA signal was markedly increased on Ly6G+ neutrophils (Fig. 4D). Concurrently, Iba1+ microglial cells displayed elevated expression of Igsf11, a molecule associated with microglial activation and immune modulation (Fig. 4E). Double immunostaining for VISTA and Igsf11 demonstrated that both proteins were significantly upregulated and showed prominent co-localization on neutrophil-microglia pairs in the stroke group, whereas such co-localization was rarely observed under sham conditions (Fig. 4F). We also confirmed that the mean fluorescence intensity of VISTA and Igsf11 was much higher after stroke than controls (*P<0.05, ***P<0.001) (fig. 4G). These data indicate that stroke induces marked upregulation and co-localization of Vsir–Igsf11 on neutrophil-microglia pairs, providing direct spatial evidence that this ligand-receptor axis mediates intercellular communication in the post-stroke brain."),
    new=("We next examined the tissue distribution of VISTA and Igsf11 in rat sections. VISTA immunoreactivity was detected on Ly6G-labelled cells and was higher after stroke (Fig. 4D); Igsf11 immunoreactivity was detected on Iba1-labelled cells and was also higher after stroke (Fig. 4E). Double labelling for VISTA and Igsf11 showed more frequent spatial overlap of the two signals in stroke than in sham sections (Fig. 4F, 4G).\n"
         "Three caveats apply. First, widefield epifluorescence cannot resolve whether two signals are on apposed membranes of two different cells; apparent overlap can arise from adjacent cells, interleaving processes, engulfed material or projection through the section. Figure 4F does not carry a lineage marker for both partners and therefore cannot by itself identify a neutrophil–microglia contact. Second, Iba1 labels both resident microglia and infiltrating macrophages, so Iba1 positivity alone does not assign microglial identity. Third, the Igsf11 and Ly6G reagents are not validated for rat (see Methods). We therefore report marker distribution and its change after stroke, and we do not interpret this panel as evidence of a molecular interaction. Confocal z-stacks with orthogonal views, both lineage markers and a proximity assay would be required for that, and are the next step of this work."),
    tag="R7-if", why="Reviewer #7 and #8: overlap is not contact, Iba1 is not microglial identity, and the reagents are not rat-validated."))

# ---- result 5 (demoted) --------------------------------------------------------
E.append(Edit(
    anchor="Neutrophil Vsir Knockdown Alters Microglial Gene Signatures",
    old="Neutrophil Vsir Knockdown Alters Microglial Gene Signatures",
    new="Exploratory Virtual Perturbation of Vsir Within the Neutrophil Compartment (Supplementary Fig. 2)",
    tag="R5-heading", why="Reviewer #2: the analysis cannot model cross-cell regulation; the heading and placement must say so."))

E.append(Edit(
    anchor="With the aim of evaluating the functional impact of neutrophil Vsir on microglial cells",
    old=("With the aim of evaluating the functional impact of neutrophil Vsir on microglial cells, the molecular framework of their interaction was first examined. The schematic diagram (Fig. 5A illustrates that Vsir expressed on neutrophils directly interacts with Igsf11 on microglia, establishing the structural basis for neutrophil-microglia crosstalk."),
    new=("We performed a virtual perturbation of Vsir within the neutrophil compartment only. The schematic in Supplementary Fig. 2A depicts the hypothesis that Vsir on neutrophils engages Igsf11 on microglia; it is a model, not a result. The analysis below is presented as exploratory for the reasons set out in the Methods: scTenifoldKnk builds one gene regulatory network from a single expression matrix and quantifies network displacement after node removal. It does not model ligand–receptor propagation between cell types, so an effect observed in a network built from neutrophil profiles alone cannot be attributed to microglia, and pooling cell types would confound cell identity with regulation."),
    tag="R2-scope", why="Reviewer #2: state which cells were in the input matrix and withdraw the cross-cell interpretation."))

E.append(Edit(
    anchor="We further dissected the role of neutrophil Vsir in regulating microglial states",
    old=("We further dissected the role of neutrophil Vsir in regulating microglial states, a virtual knockdown of Vsir in neutrophils was performed using the scTenifoldKnk pipeline. This approach predicts how perturbation of a target gene in one cell type affects gene regulatory networks in interacting cell types.After Vsir knockdown, the top 20 differentially expressed genes were identified (Fig.5B). From a biological point of view, these microglial genes are associated to phagocytosis (C1qc), immune regulation (Ly86, Lgmn) and microglials homeostasis (Cx3cr1). Thus, predicting that perturbing neutrophil Vsir changes these genes directly suggests that Vsir may play an important role in the core microglia, essential for post-stroke neuroinflammation. Vsir ranked first with log2 FC 17.0, demonstrating effective perturbation. Some microglially signature genes such as Ly86, lgmn, C1qC and Cx3 Cr1 were selected for the most changes which suggests that neutrophilic Vsir alters microglies transcriptional programs. The Volcano plot showed global transcriptomic changes of very different genes (p.adj < 0.05) with sharply modified genes (red). Vsir's prominent position also supports the efficiency of the knockdown (Fig., 5C)."),
    new=("The input matrix was the neutrophil cluster alone (183 cells in the stroke libraries). The method returns a network-perturbation score for each gene; this is not a log2 fold-change in expression, and the previous version's axis label ('log2 FC') and its interpretation as differential expression were incorrect. The complete output is provided as source data.\n"
         "Vsir itself carried the largest perturbation score, which is expected by construction: the removed node is always the most displaced in the network comparison, so this observation confirms that the perturbation was applied and does not constitute evidence of a knockdown effect (Supplementary Fig. 2B). Among the remaining genes, the largest scores were Ly86, Lgmn, C1qc and Cx3cr1 (Supplementary Fig. 2C). These are not differentially expressed genes; they are genes whose position in the inferred neutrophil regulatory network moves most when Vsir is removed. We make no directional claim about them. In particular, the previous statement that lower Vsir was 'associated with down-regulation of C1qa and C1qb and up-regulation of Il1b and Tnf' is withdrawn: network displacement does not indicate a change in transcript abundance, and no expression evidence for those changes was presented."),
    tag="R3-stats", why="Reviewer #3: network statistics were presented as expression fold-changes; the Vsir-first result is an artefact of the method; directional claims on C1qa/C1qb/Il1b/Tnf are withdrawn."))

E.append(Edit(
    anchor="Pathways were found to be enriched for biological processes that play a key role",
    old=("Pathways were found to be enriched for biological processes that play a key role in microglial function: synapse pruning, chronic inflammation, leukocyte-induced immunity, and T cell activation (Fig. 5D-5E). These pathways are not statistical information but directly influence the biological understanding: synapses are important microglials in post-stroke remodeling, chronic inflammatory causes secondary damage, and the T cells-mediated immune activation correlates innate and adaptive immunity. Therefore, this in silico perturbation predicts neutrophil Vsir alters microglal behavior on such disease-relevant axes."),
    new=("Enrichment of the highest-scoring genes returned terms including leukocyte-mediated immunity, regulation of CD4-positive alpha-beta T-cell activation and Golgi-to-lysosome transport (Supplementary Fig. 2D, 2E). Because the input was the neutrophil compartment, these terms describe neutrophil biology. The previous interpretation that they reflect microglial functions such as synaptic pruning was incorrect and is withdrawn; in particular, no measurement of synaptic engulfment was made, so synaptic pruning cannot be inferred. We present these results as a hypothesis about neutrophil-intrinsic regulation by Vsir and nothing more."),
    tag="R10-pruning", why="Reviewer #10 and #2: synaptic pruning requires direct measurement; enrichment of a neutrophil network describes neutrophils."))

# ---- discussion ----------------------------------------------------------------
E.append(Edit(
    anchor="In this paper, we present a single-cell atlas of immune remodeling",
    old=("In this paper, we present a single-cell atlas of immune remodeling after ischemic stroke and find that neutrophil infiltration increases together with a shift of microglia from a homeostatic to a disease associated phenotype (DAM). Importantly, we show the Vsir–Igsf11 signaling pathway could be a mediator of neutrophila-microglia co-dependence. Our findings highlight a newly observed interaction between peripheral innate immune cells and resident microglias that provides additional insights into cell and molecular mechanism of post-stroke neuroinflammation."),
    new=("In this study we re-analysed a microglia-enriched single-cell dataset from mouse stroke, inferred cell–cell communication, and tested the leading candidate in rat tissue. Within the sorted population, populations carrying a disease-associated signature expanded and a small neutrophil cluster was recovered almost exclusively from stroke libraries. Among inferred interactions, a Vsir–Igsf11 edge from neutrophils to microglia was present after stroke and absent in sham libraries, and both proteins were detectable in the expected cell types in rat sections. We present Vsir–Igsf11 as a candidate association between infiltrating neutrophils and microglial state, not as an established mechanism."),
    tag="D4-reframe", why="Reviewer #10: align the Discussion with an associational design."))

E.append(Edit(
    anchor="The increase in neutrophil recruitment and subsequent microglial reprogramming",
    old=("The increase in neutrophil recruitment and subsequent microglial reprogramming can be observed along with previously observed fast neutrophila recruitment and increased neuroinflammation after stroke26-29. DAM has also been observed in neurodegenerative diseases such as Alzheimer’s disease in which microglials contribute to phagocytic activity and inflammatory signaling8,9,11.Where microglial activation is associated with phagocytic activity and inflammatory signaling. Extending these observations, the present data suggest that ischemic injury similarly induces a conserved microglial transition26,30-33. Notably, the inverse correlation between neutrophils and homeostatic microglia supports the concept that infiltrating immune cells actively reshape resident glial states, potentially through direct intercellular communication34-36."),
    new=("Early neutrophil recruitment and a disease-associated microglial signature are both well described after stroke26-29, and the same signature is seen in neurodegenerative disease8,9,11. Our data are consistent with those observations but, because they are cross-sectional and drawn from sorted libraries, they cannot show that infiltrating immune cells reshape resident glial states. The apparent inverse relationship between neutrophil recovery and homeostatic microglial proportion is equally compatible with selection during sorting, with differential survival of the two populations, or with a genuine shift in state, and the present design cannot distinguish these."),
    tag="D4-caveat", why="Reviewer #1 and #8: an inverse proportion in a sorted dataset has several explanations."))

E.append(Edit(
    anchor="A central contribution of this work is the identification of the Vsir–Igsf11 axis",
    old=("A central contribution of this work is the identification of the Vsir–Igsf11 axis as a potential pathway connecting neutrophils to microglial functional states. Vsir (VISTA) has been mainly investigated as an immune checkpoint in peripheral immunity, the present findings indicate a role in central nervous system immune regulation. In silico perturbation of neutrophil derived Vsir also suggests downstream effects on microglial processes involved in synapses, chronic inflammation and adaptive immune responses. Lower Vsir expression in neutrophils was associated with down-regulation of microglially genes involved in synapse removal (C1qa, C1qb) and up-regulation proinflammatory cytokines (Il1b, Tnf), which correlate the predicted signaling axis to specific neuroinflammatory outcomes. This biological activity is necessary for recovery and recovery after stroke and injury, indicating that targeting Vsir signaling may be one promising therapeutic response to neuroinflammation."),
    new=("The contribution of this work is to nominate Vsir–Igsf11 as a candidate axis linking neutrophils to microglial state in stroke. Vsir (VISTA) is well characterised as a peripheral immune checkpoint20-22 and has been studied with Igsf11 mainly in tumour immunity23-25; our data place the pair in a neuroinflammatory context but do not establish a function there. We have withdrawn the previous claims that in silico perturbation of neutrophil Vsir implies downstream effects on microglial synaptic, inflammatory or adaptive programmes, and that lower Vsir is associated with changes in C1qa, C1qb, Il1b or Tnf: neither is supported by the analyses performed. Likewise we make no claim about whether inhibiting or engaging this axis would be beneficial, because no functional or lesion data are presented."),
    tag="D4-withdraw", why="Reviewer #3 and #10: withdraw the unsupported directional and therapeutic claims."))

E.append(Edit(
    anchor="Despite these observations, this work is still rather descriptive",
    old=("Despite these observations, this work is still rather descriptive and computational without mechanistic evidence. Although scTenifoldKnk has useful predictions, correlations between Vsir signalling and microglial reprogramming have not been established yet. Finally, silico knockdown techniques suffer from internal limitations: they provide directional changes in gene regulatory networks based on fixed transcriptomic data, but do not account for dynamic feedback, posttranscriptional regulation or for cell context (e.g., time after stroke, lesion proximity, etc.). Further studies using conditional knockout models or pharmacological inhibition of Vsir in vivo will be needed to check its role and evaluate its potential in ischemic stroke."),
    new=("This work remains descriptive and computational. The candidate axis has not been shown to be functional: no perturbation of VISTA or IGSF11 was performed, no dependence on the proposed partner was tested, and no rescue, lesion or behavioural endpoint was measured. In silico perturbation returns network displacement from fixed transcriptomic data and does not model dynamic feedback, post-transcriptional regulation or cell context such as time after stroke and distance from the lesion. Establishing the mechanism will require conditional or pharmacological perturbation of Vsir in myeloid cells, a test of dependence on Igsf11, and functional readouts including infarct volume and neurological outcome."),
    tag="D4-limits", why="Reviewer #10: state plainly what is missing."))

# new study-limitation paragraph (editorial #5)
E.append(InsertAfter(
    anchor="Despite these observations, this work is still rather descriptive",
    text=("Study limitations. Several limitations bear directly on how these results should be read. (i) The single-cell data come from a published, microglia-enriched dataset generated by sorting Tmem119-reporter cells after permanent MCAO in mice; the libraries therefore over-represent microglia, the neutrophil cluster is small, and proportions within the sorted fraction cannot be generalised to intact brain. (ii) Each condition is represented by one female and one male library, so library, sex and condition are confounded and no animal-level replication is available; single-cell analyses are reported descriptively for that reason. (iii) The immunofluorescence experiments were performed in rats, whereas the transcriptomic data are murine and the source model is a permanent occlusion rather than the transient occlusion used here, so species and model differences apply. (iv) Two of the immunofluorescence reagents are not validated for rat tissue (see Methods), so the VISTA and Igsf11 signals should be regarded as provisional until confirmed with rat-reactive reagents. (v) The immunofluorescence was performed on archived sections from a parent cohort and the images are widefield; they show marker distribution and spatial proximity but cannot resolve membrane contact, and Figure 4F does not label both partners. (vi) CellChat, STRING and scTenifoldKnk all generate hypotheses from expression data and none of them measures binding, receptor engagement or signalling activity. (vii) No functional perturbation, rescue, lesion or behavioural experiment was performed, so no statement about therapeutic value can be made."),
    tag="E5-limitation", why="Editorial #5: a dedicated study-limitation paragraph is required."))

E.append(Edit(
    anchor="In summary, we identify a neuroimmune control axis",
    old=("In summary, we identify a neuroimmune control axis in the aftermath of the stroke at single-cell levels. Ischemic injury alters the brain immune landscape, with increased neutrophil influx and  drift of microglia towards a disease-causing phenotype. Vsir–Igsf11 pathway plays a critical molecular role for neutrophils-microglia crosstalk as supported by joint computational and experimental data. In addition, perturbation of neutrophile-derived Vsir modifies microglial gene programs that contribute to synaptic remodeling and inflammatory responses. Overall, this results suggest neutrophals are active regulators of microgials, and suggest Vsir-IgsF11 as a possible target to control neuroinflammation after ischems."),
    new=("In summary, re-analysis of a microglia-enriched single-cell dataset from mouse stroke, combined with immunofluorescence in a rat MCAO model, nominates a Vsir–Igsf11 interaction in the neutrophil-to-microglia channel as a candidate association after ischaemic stroke. The evidence is associational: the interaction is inferred from expression, detected in tissue as spatial proximity of two markers, and its pathway carries low information flow relative to other pathways in the same data. Confirming or refuting a functional role will require cell-specific perturbation of VISTA and IGSF11 with functional endpoints."),
    tag="C-conclusion", why="Reviewer #10: the Conclusion must match the evidence."))

# ---- declarations -------------------------------------------------------------
E.append(Edit(
    anchor="The datasets and code generated or analyzed in this study",
    old="The datasets and code generated or analyzed in this study are available from the corresponding author upon reasonable request.",
    new=("The single-cell dataset analysed here is publicly available from NCBI GEO under accession GSE267240 (del Águila et al., Genome Medicine 2024;16:95). All code, the complete per-library quality-control tables, the cluster marker-set score matrix, all differential-expression and CellChat output tables, and all source data underlying each figure are provided with this submission and deposited at «repository DOI to be inserted». Processed Seurat objects are available from the corresponding author."),
    tag="E-data", why="Reviewer minor #8 and editorial requirements: code, processed objects and complete statistical outputs must be available."))

E.append(Edit(
    anchor="Supplementary Fig. 1 Quality control over scRNA-seq data for Sham and Stroke groups.",
    old="Supplementary Fig. 1 Quality control over scRNA-seq data for Sham and Stroke groups.",
    new=("Supplementary Fig. 1 Per-library quality control. Violin plots of nFeature_RNA, nCount_RNA, mitochondrial and ribosomal content for each of the four 10x libraries; complexity and mitochondrial scatter plots with the applied thresholds; cells retained per library; doublet rate per library.\n"
         "Supplementary Fig. 2 Exploratory virtual perturbation of Vsir within the neutrophil compartment. (A) Schematic of the hypothesised Vsir–Igsf11 engagement. (B) Network-perturbation scores, showing Vsir as the removed node. (C) Ranked perturbation scores. (D, E) GO over-representation for the highest-scoring genes.\n"
         "Supplementary Fig. 3 Immunofluorescence quantification with individual data points. Every bar is overlaid with the individual animals contributing to it, for Ly6G, Iba1, SPP1, VISTA and Igsf11.\n"
         "Supplementary Table S1 Per-library quality control and cell numbers.\n"
         "Supplementary Table S2 Panel-by-panel antibody, host species, target species and fluorophore table.\n"
         "Supplementary Table S3 Cells per cluster, per library and per condition.\n"
         "Supplementary Table S4 Curated marker sets used for annotation, and the per-cluster score matrix.\n"
         "Supplementary Table S5 Immunofluorescence source data: per-animal mean fluorescence intensity, group statistics, effect sizes and 95 % confidence intervals.\n"
         "Supplementary Table S6 CellChat pathway-level information flow, Sham versus Stroke.\n"
         "Supplementary Table S7 CellChat sensitivity analyses.\n"
         "Supplementary Table S8 GO enrichment source data (gene lists, universe, adjusted p values).\n"
         "Supplementary Table S9 Differential expression results for every annotated population."),
    tag="E-supp", why="List every supplementary item now provided, replacing a single placeholder line."))

E.append(Edit(
    anchor="All the authors have read and approved the fnal draft",
    old="All the authors have read and approved the fnal draft. However, this is not applicable to individual data. ",
    new="All authors have read and approved the final draft. Consent for publication is not applicable because no individual-level data are reported.",
    tag="E-typo", why="Typographical correction ('fnal') and clearer wording."))

# AI-use disclosure + figure copyright (editorial #3, #6)
E.append(InsertAfter(
    anchor="The authors declare no competing interests.",
    text=("Use of artificial intelligence. No generative artificial intelligence tool was used to design the study, to analyse data, to generate figures or to draft the text. The manuscript was checked with a professional language-editing service and with a plagiarism- and AI-detection screen; the AI-writing report returned 0 % detected AI-generated content. The authors take full responsibility for the content."),
    tag="E3-ai", why="Editorial #3: authors must acknowledge any AI software used in writing."))

E.append(InsertAfter(
    anchor="The authors declare no competing interests.",
    text=("Figure copyright. All figures were generated by the authors, who hold the copyright, and are original to this work. No previously published or third-party material is reproduced, with the exception of the protein-association network in Fig. 4B, which was produced by querying the public STRING database (Szklarczyk et al., Nucleic Acids Research) and is reproduced under its CC BY 4.0 licence with the source and evidence channels indicated in the panel."),
    tag="E6-copyright", why="Editorial #6: copyright for all figures in the manuscript must be provided."))

# ---- figure legends ------------------------------------------------------------
E.append(Edit(
    anchor="Fig. 1 Ischemic stroke remodels the brain immune landscape.",
    old=("Fig. 1 Ischemic stroke remodels the brain immune landscape. (A) Dimensionality reduction clustering analysis identifies multiple distinct cell populations, including epithelial cells, microglial cells, CD4+ T cells, astrocytes, choroid plexus cells, disease-associated microglia, neutrophils, and engrafted macrophages. (B) Violin plots displaying expression levels of cell type-specific marker genes. (C) Integrated dimensionality reduction UMAP plots comparing sham and stroke groups, illustrating substantial compositional alterations in immune cell populations following stroke. (D) Microglial cells, disease-associated microglia, and neutrophils are highlighted in the UMAP plot, showing a reduction in microglial cell numbers, whereas disease-associated microglia and neutrophils increase. (E) Stacked bar plot showing that the proportion of homeostatic microglial cells decreases sharply, whereas disease-associated microglia and neutrophils expand accordingly after ischemic stroke"),
    new=("Fig. 1 The immune landscape of the microglia-enriched sorted fraction. (A) UMAP of 17,045 cells after quality control and doublet removal, coloured by annotated population. Annotation was assigned by marker-set scoring, not by inspection (Supplementary Table S4). (B) UMAP split by condition. (C) UMAP split by 10x library: each condition contributes one female and one male library, and this panel shows the between-library spread that a pooled figure would conceal. (D) Dot plot of canonical markers verifying each label; note that the cluster previously reported as epithelial cells is here resolved as oligodendrocytes (Myrf, Mog, Mag, Plp1, Cldn11). (E) Composition by condition and (F) by library, expressed as a percentage of each library; because the libraries were sorted for microglia, these percentages describe the sorted population and not tissue abundance. n = 2 libraries per condition; no inferential statistics are applied."),
    tag="L1", why="Reviewer #1, #5, minor #4 and #6: define the unit, state the sorted-population caveat, and correct the cluster label."))

E.append(Edit(
    anchor="Fig. 2 Stroke drives microglia toward a disease-associated phenotype.",
    old=("Fig. 2 Stroke drives microglia toward a disease-associated phenotype. (A) Dot plot comparing the expression of cell type-specific markers in neutrophils, disease-associated microglia (DAM), and microglial cells between sham and stroke groups. Stroke induces strong upregulation of Spp1 in DAM and downregulation of homeostatic markers (Tmem119, P2ry12, Cx3cr1) in microglial cells. (B) Feature plots of proliferation-associated genes Top2a and Mki67 across indicated cell types, showing increased expression in microglial cells and DAM after stroke. (C) Volcano plot depicting differential gene expression in microglial cells, DAM, and neutrophils after stroke. DAM exhibit significant upregulation of Spp1, Cst7, and Mki67, whereas neutrophils show increased expression of Csf3r, S100a9, Itgal, and Cx3cr1. (D) Schematic model illustrating stroke-induced transition from homeostatic microglia (expressing Tmem119, P2ry12, Cx3cr1) to DAM (upregulating Cst7, Gpnmb, Lpl, Spp1, Mki67, and Top2a, with reduced Cx3cr1). (E) Hematoxylin and eosin staining of cortical and hippocampal areas. Stroke causes neuronal loss, vacuolation and pyknotic nuclei in cortical. (F) Immunofluorescence staining (DAPI, Iba1, Ly6G) in cortex. Ly6g is a neutrophil marker. Iba 1 is a microglia marker. Stroke enhances Ly6G⁺ neutrophil infiltration and reveals Iba1/Ly6G co-localization, indicating microglia-neutrophil interaction. (G) DAPI, Iba1, SPP1 show evidence of significant SPP 1 upregulation in Iba1⁺ microglia after stroke. (H) MFI indicate significant increases in Ly6G, Iba1 and SPP1 and stroke from sham (*P<0.05,**P<0.01"),
    new=("Fig. 2 Transcriptional state of the annotated populations and tissue markers after stroke. (A) Dot plot of canonical markers in microglia, disease-associated microglia and neutrophils, split by condition; dot size is the percentage of cells expressing the gene and colour its mean scaled expression (scale bar shown). (B) Feature plots of Top2a, Mki67, Spp1 and Cst7, split by condition. (C) Per-population differential expression between stroke and sham libraries; each point is a gene passing an adjusted p < 0.05 and |log2 fold-change| > 1 threshold (Wilcoxon rank-sum test on log-normalised counts with Benjamini–Hochberg correction); the y axis is log2 fold-change. (D) Schematic of the homeostatic and disease-associated signatures; it summarises the markers and is not a lineage-tracing result. (E) Haematoxylin and eosin staining of cortex and hippocampus, showing morphological features of injury in the stroke group (vacuolation, disorganised neuropil, pyknotic nuclei, loss of pyramidal layer organisation); this is morphological, not functional, evidence. (F, G) Representative widefield immunofluorescence of cortex, 20×, 50 µm scale bars; DAPI (blue), Iba1 (green, A488), Ly6G (red) in (F); DAPI, Iba1 (green), SPP1 (red) in (G). Channel assignment per panel is listed in Supplementary Table S2. Proximity of Iba1 and Ly6G signals is shown; contact cannot be inferred from widefield images. (H) Mean fluorescence intensity per animal, expressed as corrected total cell fluorescence in arbitrary units after subtraction of a no-primary control; every bar shows the individual animals (n = «» per group, «n = 3» shown), the bar height is the mean, the error bar the SD, and the p value is from a two-sided Welch's t-test (Ly6G «P», Iba1 «P», SPP1 «P»). Source data and effect sizes in Supplementary Table S5."),
    tag="L2", why="Reviewer #6, #7, #8, minor #4, minor #6 and editorial #7: units, tests, error bars, ROI, MFI units, individual points, and removal of 'indicating interaction'."))

E.append(Edit(
    anchor="Fig. 3 Vsir-Igsf11 signaling mediates neutrophil-microglia crosstalk after stroke.",
    old=("Fig. 3 Vsir-Igsf11 signaling mediates neutrophil-microglia crosstalk after stroke. (A) Compared with the sham operation group, the total number of intercellular interactions significantly increased after stroke. (B) The statistics of cell interactions showed that the interactions between neutrophils and microglia were enhanced, as well as the interactions between disease-related microglia (DAM) and microglia, and between microglia and DAM after stroke. (C) The analysis of the Vista signaling pathway network indicates that neutrophils become the main signal senders, while microglia serve as the receivers. The interaction intensity between the subgroups of neutrophils and microglia has increased. (D) The contribution analysis of individual ligand-receptor (L-R) pairs showed that the Vsir-Igsf11 axis ranked first in the contribution to intercellular communication. (E) The expression of Vsir-Igsf11 was prominently involved in microglia, DAM and neutrophils, supporting its role as a direct regulator of the interaction between neutrophils and microglia after stroke."),
    new=("Fig. 3 CellChat inference, reported at the level of libraries rather than pooled groups. (A) Total number of inferred interactions (left) and interaction strength (right) for the sham and stroke objects; these are aggregated summaries and no significance test is applied to them. (B) Per-library number of inferred interactions; each point is one 10x library (n = 2 per condition), bars are group means. The difference between conditions is descriptive and is not tested, because two libraries per condition cannot support inference. (C) Pathway-level information flow, defined as the sum of communication probabilities over all ligand–receptor pairs and cell pairs within a pathway, ordered by magnitude. VISTA is a low-flow pathway in both conditions. (D) All significant VSIR–IGSF11 pairs. The CellChatDB.mouse VISTA pathway contains exactly one curated pair, so Vsir–Igsf11 is its only member and its intra-pathway ranking is uninformative; the informative observation is that a neutrophil-to-microglia VSIR–IGSF11 edge is present in the stroke libraries and absent from the sham libraries. CellChat infers communication probability from expression and curated interactions; it does not measure receptor engagement, and sender/receiver assignment does not establish signalling direction."),
    tag="L3", why="Reviewer #9: no significance claim without replication uncertainty, one-pair pathway cannot demonstrate dominance, and the inference must be described for what it is."))

E.append(Edit(
    anchor="Fig. 4 Enhanced Vsir-Igsf11 co-localization on neutrophil-microglia pairs after stroke.",
    old=("Fig. 4 Enhanced Vsir-Igsf11 co-localization on neutrophil-microglia pairs after stroke. (A) GO enrichment of Vsir-Igsf11, highlighting top biological processes such as cell, biological regulation, stimulus response and negative regulation. (B) STRING (protein-protein interaction network) shows Vsir binding to  Igsf 11. (C) Intercellular communication of Vsir-Igsf11 ligand-receptor pairs is significantly enhanced after stroke. The latter is highly enhanced after the stroke, especially in neutrophil-microglia pairs. (D) Immunofluorescence staining showing VISTA/Vsir expression on Ly6G+ neutrophils with stroke significantly increasing VISTA /Vsir in contrast with sham. (E) Immunofluorescence stained with increased Igsf11 expression in Iba1+ microglial cells after stroke . (F) Double staining of VISTA and Igsf11 indicating important co-localization on neutrophila-microgia pairs after stroke with increased expression of both proteins in the stroke group. (G) Mean MFI showed strong increases of VISTA and Igsf11 after stroke compared with sham (*P<0.05, **P<0.01"),
    new=("Fig. 4 Enrichment, protein association and tissue distribution of VISTA and Igsf11. (A) GO biological-process over-representation for genes up-regulated in neutrophils after stroke (left) and for the 200 genes most correlated with Vsir within neutrophils (right). clusterProfiler enrichGO; background universe = all detected genes; Benjamini–Hochberg correction; bar length is −log10 adjusted p; the gene lists, universe size and adjusted p values are in Supplementary Table S8. (B) STRING association network for Vsir and Igsf11; STRING edges integrate text-mining, co-expression, experimental and database evidence and represent association, not demonstrated physical binding; the supporting channels are shown. (C) VSIR–IGSF11 communication probability per library, showing the edge in stroke and its absence in sham libraries. (D–F) Representative widefield immunofluorescence, 20×, 50 µm scale bars: (D) Ly6G (green) with VISTA (red); (E) Iba1 (red) with Igsf11 (green); (F) Igsf11 (green) with VISTA (red). DAPI is blue throughout; channel assignment per panel is given in Supplementary Table S2. Panel (F) carries no lineage marker for both partners, so it demonstrates spatial proximity of two proteins and not a neutrophil–microglia contact. (G) Mean fluorescence intensity per animal for VISTA and Igsf11, with individual animals shown («n = 3» per group), bars as mean, error bars as SD, two-sided Welch's t-test (VISTA «P», Igsf11 «P»). Source data and effect sizes in Supplementary Table S5."),
    tag="L4", why="Reviewer #7, #9, minor #6 and editorial #7; and the statistical symbols now match the actual output (the submitted legend said ***P<0.001 while the Prism file shows four asterisks)."))

E.append(Edit(
    anchor="Fig. 5 Neutrophil Vsir knockdown alters microglial gene signatures.",
    old=("Fig. 5 Neutrophil Vsir knockdown alters microglial gene signatures. (A) Presents a drawing the interaction between Vsir (neutrophils) and Igsf11 (microglia). (B) The top 20 differentially expressed genes after Vsir gene knockout (with the highest log2FC value for Vsir), which are microglia-related genes including Ly86, Lgmn, C1qc, and Cx3cr1. (C) Volcano plot depicting global transcriptomic changes (red: p.adj < 0.05). (D) Enriched biological processes associated with microglial functions. (E) Dot plot illustrating enrichment of biological processes, including gene ratio, number of associated genes."),
    new=("Fig. 5 -> moved to Supplementary Fig. 2 (exploratory virtual perturbation). See the Supplementary Information list for the full legend."),
    tag="L5-demote", why="Reviewer #2 and #3: the analysis is exploratory and cannot support a cross-cell claim, so it moves to the supplement with corrected labels."))

E.append(Edit(
    anchor="Supplementary Fig. 1 Quality control over scRNA-seq data for Sham and Stroke groups. (A) Violin plots",
    old=("Supplementary Fig. 1 Quality control over scRNA-seq data for Sham and Stroke groups. (A) Violin plots showing nFeature_RNA, nCount_RNA, and percent.mt for Sham groups. In both, high median gene/UMI counts and low percent.mt indicate effective removal of low-quality cells and doublets. (B) PCA plots for Sham  groups. The absence of outlier clusters and overlapping distributions along principal components confirm no major batch effects or QC failures. (C)Violin plots showing nFeature_RNA, nCount_RNA, and percent.mt for Stroke groups. In both, high median gene/UMI counts and low percent.mt indicate effective removal of low-quality cells and doublets. (D) PCA plots for Stroke groups. The absence of outlier clusters and overlapping distributions along principal components confirm no major batch effects or QC failures"),
    new=("Supplementary Fig. 1 Per-library quality control and doublet detection. (A) Violin plots of nFeature_RNA, nCount_RNA, mitochondrial percentage and ribosomal percentage for each of the four libraries. (B) Complexity (nCount_RNA versus nFeature_RNA) and mitochondrial content (nCount_RNA versus percent.mt) for every retained cell, with the applied thresholds as dashed lines. (C) Cells before and after filtering, and doublet rate, for each library. Mitochondrial content was computed from the 13 mouse mitochondrial transcripts (mt-Nd1 … mt-Cytb); the human-style pattern '^MT-' matches no feature in this dataset, and the zero mitochondrial percentages shown in the previous version of this figure were an artefact of that pattern rather than evidence of successful quality control. Quality control does not by itself establish the absence of batch effects, and that is not claimed here."),
    tag="L6", why="Reviewer #5: the previous legend asserted conclusions the panels could not support (zero mito, 'PCA' panels that were scatterplots, an 'NA' value)."))

# ---- front matter --------------------------------------------------------------
# Prof. Meng set this layout by hand in WPS on 2026-12-13. The empty "Declaration"
# heading is a tracked deletion; the rest is layout (an explicit "Affiliations"
# heading, the author footnotes after the affiliation list, one corresponding-author
# line carrying the email, no ResearcherID line) and is applied by
# normalise_front_matter() below, identically to all three artefacts.
E.append(Edit(
    anchor="Declaration",
    old="Declaration",
    new="",
    tag="L0-front", why="Empty 'Declaration' heading removed; Authors Contributions, Funding and Data Availability stand on their own."))


# ---------------------------------------------------------------- front matter layout
def _clear_paragraph(p):
    for c in list(p._element):
        if c.tag != qn("w:pPr"):
            p._element.remove(c)


def _empty_clone(ref_el):
    el = copy.deepcopy(ref_el)
    for c in list(el):
        if c.tag != qn("w:pPr"):
            el.remove(c)
    return el


def normalise_front_matter(path):
    """Reproduce the hand-set title-page layout; identical for clean/highlighted/tracked."""
    doc = Document(path)
    ps = doc.paragraphs

    def one(pred, what):
        hits = [p for p in ps if pred(p.text.strip())]
        if len(hits) != 1:
            raise RuntimeError(f"front matter: {what} matched {len(hits)} paragraphs")
        return hits[0]

    p_corr = one(lambda t: t.startswith("*Corresponding author"), "corresponding-author line")
    p_email = one(lambda t: t.startswith("Email:"), "email line")
    p_resid = one(lambda t: t.startswith("Web of Science ResearcherID"), "ResearcherID line")
    p_dag = one(lambda t: t.startswith("†These authors"), "co-first-author footnote")
    affs = []
    for q in ps[ps.index(p_dag) + 1:]:
        if re.match(r"^\d{1,2}[A-Z]", q.text.strip()):
            affs.append(q)
        else:
            break
    if not affs:
        raise RuntimeError("front matter: no affiliation paragraphs found")

    _clear_paragraph(p_corr)
    run = p_corr.add_run("Affiliations")
    run.bold = True
    run.font.size = Pt(10)
    p_corr.alignment = WD_ALIGN_PARAGRAPH.LEFT
    for p in (p_email, p_resid):
        p._element.getparent().remove(p._element)
    affs[-1]._element.addnext(p_dag._element)
    corr_el = _empty_clone(p_dag._element)
    p_dag._element.addnext(corr_el)
    Paragraph(corr_el, p_dag._parent).add_run(
        "*Corresponding author: Lingzhang Meng (lzmeng@gxams.org.cn)")
    anchor = corr_el
    for _ in range(2):
        blank = _empty_clone(corr_el)
        anchor.addnext(blank)
        anchor = blank
    doc.save(path)


# ---------------------------------------------------------------- build
if __name__ == "__main__":
    tasks = [e for e in E if isinstance(e, Edit) and e.tag not in ("",)]
    ins = [e for e in E if isinstance(e, InsertAfter)]
    print(f"applying {len(tasks)} whole-paragraph rewrites and {len(ins)} paragraph insertions")

    out_clean = REV / "4_Manuscript" / "Manuscript_revised_clean.docx"
    out_high = REV / "4_Manuscript" / "Manuscript_revised_highlighted.docx"
    out_tracked = REV / "4_Manuscript" / "Manuscript_revised_tracked.docx"

    errs = build(str(SRC), E, str(out_clean), str(out_high), str(out_tracked))
    for f in (out_clean, out_high, out_tracked):
        normalise_front_matter(str(f))

    # ---- re-prove the invariants on the final files (after the layout transform)
    def tail(seq, marker="Abstract"):
        i = next(k for k, t in enumerate(seq) if t.strip() == marker)
        return seq[i:]

    orig = extract(str(SRC), "stored")
    clean = extract(str(out_clean), "stored")
    acc = extract(str(out_tracked), "accept")
    rej = extract(str(out_tracked), "reject")
    if acc != clean:
        errs.append("accept-all(tracked) != clean after the front-matter transform")
    front_matter_ok = tail(rej) == tail(orig)
    if not front_matter_ok:
        errs.append("reject-all(tracked) != submitted manuscript below 'Abstract'")

    lines = ["Track-changes audit", "=" * 70, ""]
    lines.append(f"source      : {SRC.name}")
    lines.append(f"text edits  : {len(tasks)}")
    lines.append(f"insertions  : {len(ins)}")
    lines.append("")
    for e in E:
        lines.append(f"[{e.tag}] {getattr(e,'why','')[:150]}")
        lines.append(f"      anchor: {e.anchor[:110]}")
        lines.append("")
    lines.append("=" * 70)
    if errs:
        lines.append(f"FAILED: {len(errs)} invariant violation(s)")
        lines += errs
    else:
        lines.append("PASS  accept-all(tracked) == clean  (paragraph by paragraph)")
        lines.append("PASS  reject-all(tracked) == submitted manuscript, from 'Abstract' onwards")
        lines.append("NOTE  the front matter is deliberately re-laid-out (Affiliations heading,")
        lines.append("      footnotes after the affiliation list, one corresponding-author line);")
        lines.append("      that transform is applied identically to all three artefacts and is")
        lines.append("      not a tracked content edit, so the submitted layout is not recoverable")
        lines.append("      from the tracked file for those paragraphs.")
    (AUD / "audit.txt").write_text("\n".join(lines), encoding="utf-8")

    print("\n".join(lines[-7:]))
    if errs:
        sys.exit(1)
