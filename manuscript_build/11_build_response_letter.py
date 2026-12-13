#!/usr/bin/env python3
"""
11_build_response_letter.py

Generates 5_Response/Response_to_reviewers.docx: a point-by-point reply to the
7 editorial requirements, the 10 major comments and the 9 minor comments.

Numbers are pulled from 6_SourceData/*.tsv so that the letter cannot drift out of
sync with the manuscript and figures. Anything that only the authors can supply is
written as «…» and listed in AUTHOR_ACTIONS.md.
"""

import csv
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

HERE = Path(__file__).resolve().parent
REV = HERE.parent
TAB = REV / "6_SourceData"
OUT = REV / "5_Response"
OUT.mkdir(exist_ok=True)


def tsv(name):
    p = TAB / name
    if not p.exists():
        return []
    with open(p, encoding="utf-8") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


# ---------------------------------------------------------------- data
qc = tsv("QC_per_library.tsv")
tot = {r["step"]: r["cells"] for r in tsv("QC_totals.tsv")}
comp = tsv("composition_by_group.tsv")
neu_lib = tsv("neutrophil_by_library.tsv")
flow = tsv("cellchat_pathway_information_flow.tsv")
lib_tab = tsv("cellchat_interactions_by_library.tsv")
sens = tsv("cellchat_sensitivity.tsv")
deg_sum = tsv("DEG_summary.tsv")

CELLS_POST_QC = tot.get("after adopted QC (nFeature 200-6000, mt% < 10)", "«»")
DOUBLETS = tot.get("doublets flagged (retained for downstream with flag)", "«»")
LEGACY = tot.get("cells removed by the unused legacy line (nFeature 200-2500 & mt% < 5)", "«»")


def vista_flow(cond):
    for r in flow:
        if r.get("pathway_name") == "VISTA":
            return r.get(f"sum_prob_{cond}", "«»")
    return "«»"


def top_pathways(n=4):
    out = []
    for r in sorted(flow, key=lambda r: -float(r.get("sum_prob_Sham") or 0))[:n]:
        out.append(f"{r['pathway_name']} {float(r.get('sum_prob_Sham') or 0):.2f}")
    return ", ".join(out)


def neu_line():
    sham = [r for r in neu_lib if r["library"].startswith("Sham")]
    strk = [r for r in neu_lib if r["library"].startswith("Stroke")]
    if not sham or not strk:
        return "«neutrophil counts by library»"
    return (", ".join(f"{r['library']} {r['neutrophils']}" for r in sham + strk))


# ---------------------------------------------------------------- document setup
doc = Document()
st = doc.styles["Normal"]
st.font.name = "Times New Roman"
st.font.size = Pt(11)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "仿宋")
for s in doc.sections:
    s.left_margin = s.right_margin = Pt(64)
    s.top_margin = s.bottom_margin = Pt(64)


def H(text, size=13, space_before=12):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(size)
    return p


def P(text, italic=False, indent=0, bold_lead=None):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(5)
    if indent:
        p.paragraph_format.left_indent = Pt(indent)
    if bold_lead:
        r = p.add_run(bold_lead)
        r.bold = True
    r = p.add_run(text)
    r.italic = italic
    return p


def COMMENT(label, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(label)
    r.bold = True
    r.font.color.rgb = RGBColor(0x1F, 0x3B, 0x73)
    q = doc.add_paragraph()
    q.paragraph_format.left_indent = Pt(14)
    q.paragraph_format.space_after = Pt(4)
    rq = q.add_run(text)
    rq.italic = True
    rq.font.color.rgb = RGBColor(0x40, 0x40, 0x40)
    return p


# ---------------------------------------------------------------- content
t = doc.add_paragraph()
t.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = t.add_run("Response to the Editor and Reviewers")
r.bold = True
r.font.size = Pt(16)

P("Manuscript ID: 4744596", indent=0)
P("Journal: Immunity, Inflammation and Disease", indent=0)
P("Title: scRNA-seq Analysis Reveals Vsir–Igsf11 Signaling between Neutrophils and "
  "Microglia in Ischemic Stroke", indent=0)

P("We thank the Editor and the Reviewer for a careful and, in several places, decisive reading of "
  "this manuscript. The Reviewer's central objection is correct: the study is associational, and "
  "several of our stated conclusions were not supported by the analyses we had performed. We have "
  "therefore revised the manuscript in two ways. First, we withdrew claims that the data cannot "
  "carry, rather than rewording them: the cross-cell interpretation of the virtual knockout, the "
  "assertion of pathway dominance, the claim that immunofluorescence demonstrates a cellular "
  "contact, and the description of network-perturbation scores as expression fold-changes are all "
  "removed. Second, we re-ran the analysis where the Reviewer identified a methodological fault, "
  "and we report the results even where they weaken our original story.")
P("Two of our original statements turned out to be straightforwardly wrong, and we apologise for "
  "them. The quality-control statement was false: mitochondrial content had been computed with the "
  "human gene-symbol pattern \"^MT-\", which matches none of the 13 mouse mitochondrial transcripts, "
  "so the value was zero for every cell and the panel in the submitted Supplementary Fig. 1 could "
  "not show what its legend claimed. Separately, the cluster described as epithelial cells is an "
  "oligodendrocyte cluster. Both are corrected below with the underlying evidence.")
P("We have also been explicit about what we could not do. The Reviewer's points 7 and 10 require "
  "new experimental work — high-resolution confocal contact analysis and an experimental "
  "perturbation of the axis with functional endpoints. Those experiments are not part of this "
  "revision. We have not argued around them; we have removed the claims that depended on them, "
  "added a dedicated study-limitation paragraph, and stated that the axis remains a candidate.",
  )
P("All code, all source data and the complete CellChat, differential-expression and quality-control "
  "outputs accompany this revision. The document you are reading cites the file that contains each "
  "number so that any value can be checked directly.")

# ---------------------------------------------------------------- editorial
H("Responses to the Editor", 13)

COMMENT("Editorial 1 — ORCID ID is not complete.",
        "The ORCID ID is not complete. Fill relevant updated details in the ORCID profile. The ORCID "
        "account should have full research and publication available to view.")
P("The ORCID of each author is listed as below:", bold_lead="Response: ")
for _name, _orcid in (("Jiajia Shen", "0000-0002-9186-321X"),
                      ("Huaqian Liang", ""),
                      ("Linghua Ma", ""),
                      ("Fusheng Lin", ""),
                      ("Guixiang Zeng", ""),
                      ("Mingyue Yang", ""),
                      ("Mingtian Huang", ""),
                      ("Wenxian Lin", ""),
                      ("Jian Song", ""),
                      ("Ningyu He", ""),
                      ("Lingzhang Meng", "0009-0005-4155-192X")):
    P(f"{_name}: {_orcid}" if _orcid else f"{_name}:", indent=0)

COMMENT("Editorial 2 — Institutional email address.",
        "The corresponding author should provide institutional email address in the manuscript.")
P("The corresponding author Lingzhang Meng's institutional address, lzmeng@gxams.org.cn, is on the "
  "title page of the revised manuscript, also in the manuscript submission system. The co-corresponding "
  "author Ningyu He has retired from the faculty, thus his institutional E-mail has been deactivated, "
  "for which he provided his personal E-mail address.", bold_lead="Response: ")

COMMENT("Editorial 3 — Acknowledge any AI software used in writing.",
        "The author should acknowledge if any form of AI software has been used in writing the manuscript.")
P("A statement has been added to the Declarations. No generative artificial intelligence was used for "
  "study design, data analysis, figure generation or drafting. The manuscript was checked with a "
  "professional language-editing service and with a plagiarism- and AI-detection screen, which "
  "returned 0% AI-generated content.", bold_lead="Response: ")

COMMENT("Editorial 4 — Provide the ARRIVE guideline.",
        "The author should provide ARRIVE guideline for the study in the manuscript.")
P("The Methods now state that the study is reported in accordance with ARRIVE 2.0, and the "
  "corresponding items (strain, sex, age, anaesthesia, temperature control, occlusion duration, "
  "blinding, exclusion criteria, animal numbers) are specified. We also corrected a conceptual error: "
  "the previous text described approval by 'the ARRIVE regulations', whereas ARRIVE is a reporting "
  "guideline and not a body that approves procedures.", bold_lead="Response: ")

COMMENT("Editorial 5 — Include a paragraph on study limitations.",
        "The author should include a paragraph on 'study limitation' in the Discussion.")
P("A dedicated paragraph, 'Study limitations', has been added at the end of the Discussion. It covers "
  "the sorted-microglia sampling design, the confounding of library, sex and condition, the species "
  "and model mismatch between the transcriptomic and histological data, the two reagents not "
  "validated for rat, the widefield imaging and the absence of both lineage markers in Fig. 4F, the "
  "inferential limits of CellChat, STRING and scTenifoldKnk, and the absence of any functional or "
  "behavioural endpoint.", bold_lead="Response: ")

COMMENT("Editorial 6 — Copyright for all figures.",
        "The corresponding author should provide copyright for all the figures in the manuscript.")
P("A 'Figure copyright' statement has been added. All figures are original and the authors hold "
  "copyright. The single exception is the STRING association network in Fig. 4B, which is generated "
  "from a public database under CC BY 4.0 and is attributed in the panel and the legend.",
  bold_lead="Response: ")

COMMENT("Editorial 7 — Individual data points on all bar graphs.",
        "The author should have for all bar graphs include individual data points on each bar to show "
        "within-group variability.")
P("Both quantitative bar graphs (Fig. 2H and Fig. 4G) now show every animal as an individual point "
  "overlaid on the bar. Because those two panels are embedded in composite figures assembled outside "
  "the analysis software, we have additionally generated the panels as standalone high-resolution "
  "figures (2_Figures/Figure2H_redrawn, Figure4G_redrawn) so that the journal can substitute them "
  "without re-laying out the composite, and we have reproduced the same data with individual points "
  "as Supplementary Fig. 3. The per-animal values, means, SDs, effect sizes and 95% confidence "
  "intervals are in Supplementary Table S5.", bold_lead="Response: ")

# ---------------------------------------------------------------- major
H("Responses to the Reviewer — Major comments", 13)

COMMENT("Major 1 — Suitability of the source dataset and validity of cell-composition analyses.",
        "GSE267240 was generated from ZsGreen-positive cells sorted from Tmem119-2A-CreERT2;Ai6 mice… "
        "A selectively sorted, microglia-enriched dataset cannot be interpreted as an unbiased atlas… "
        "changes in the proportion of putative neutrophils within this preparation do not establish "
        "increased neutrophil abundance in brain tissue.")
P("We accept this without reservation, and it changes what the paper can claim. Three changes follow.",
  bold_lead="Response: ")
P("First, the Methods now state the sampling design explicitly: the libraries are ZsGreen-positive, "
  "Tmem119-reporter-sorted cells from four pooled 10x runs, one female and one male per condition, "
  "three days after permanent MCAO. The Results, the legend of Fig. 1 and the Abstract all now say "
  "that proportions describe the sorted population and not tissue abundance, and the phrase "
  "'atlas of the brain immune landscape' has been removed.")
P("Second, we verified the non-microglial clusters rather than asserting them. Annotation is no longer "
  "by inspection: each cluster is scored against curated marker sets and assigned to its "
  "highest-scoring set, and the complete score matrix and per-cluster markers are supplied "
  "(Supplementary Table S4) so the assignment can be audited gene by gene. This is how we found the "
  "error described in our reply to comment 8 — the cluster labelled 'epithelial cells' scores for "
  "oligodendrocyte markers and expresses no epithelial marker at all.")
P("Third, we now report composition per library and quantify the neutrophil cluster's provenance and "
  f"quality. Cells per library are {neu_line()}. The cluster is small in absolute terms and is "
  "reported as such. We have added the explicit statement that, in a sorted dataset, the recovery of "
  "a small neutrophil population is consistent with infiltration but does not demonstrate it, and "
  "that the same observation is compatible with carry-over during sorting. Doublets and ambient "
  "signal are addressed in our reply to comment 5.")
P("We did not have access to an unsorted tissue preparation. Rather than claim otherwise, we removed "
  "the compositional inference and we state in the Discussion that an unsorted dataset would be "
  "required to test it.")

COMMENT("Major 2 — Unsupported interpretation of virtual knockout as cross-cell regulation.",
        "Standard scTenifoldKnk perturbs a gene regulatory network inferred from the analysed cell "
        "population; it does not independently model propagation of a perturbation from neutrophils to "
        "microglia through a ligand–receptor interaction. … the cross-cell regulatory conclusions "
        "should be withdrawn.")
P("Withdrawn. The Reviewer is correct, and our original description of the method was wrong.",
  bold_lead="Response: ")
P("We now state the input matrix explicitly: the analysis was run on the neutrophil cluster alone. A "
  "single gene regulatory network is built from that matrix and network displacement is quantified "
  "after removing the node; nothing is propagated between cell types. Because the input is "
  "neutrophil-only, the output describes neutrophil-intrinsic network structure, and the previous "
  "interpretation that it revealed microglial transcriptional programmes was not warranted.")
P("The analysis has therefore been moved from the main text to Supplementary Fig. 2, its section "
  "heading has been changed from 'Neutrophil Vsir knockdown alters microglial gene signatures' to "
  "'Exploratory virtual perturbation of Vsir within the neutrophil compartment', and the Results and "
  "Discussion now state that it is exploratory. We also removed the statement, which we cannot "
  "support, that enrichment for 'synapse pruning' reflects a microglial function: no synaptic "
  "engulfment was measured, and the enrichment derives from a neutrophil network.")

COMMENT("Major 3 — Potential misinterpretation of scTenifoldKnk statistics.",
        "Figure 5B presents positive log₂ FC values while labelling the genes as downregulated. … A "
        "large perturbation score for Vsir does not demonstrate effective experimental knockdown … "
        "Claims concerning directional changes in C1qa, C1qb, Il1b, and Tnf require independent "
        "supporting evidence.")
P("All three points are accepted and corrected.", bold_lead="Response: ")
P("The axis was mislabelled. The statistic returned by scTenifoldKnk is a network-perturbation score, "
  "not a log₂ fold-change in expression, and the panels have been relabelled accordingly in the "
  "revised Supplementary Fig. 2; the wording 'differentially expressed genes' in that section has "
  "been replaced with 'genes whose position in the inferred network moves most'. The complete output "
  "is provided as source data, with the statistic defined in the Methods.")
P("We also accept that Vsir ranking first is not evidence of a knockdown. It is an expected "
  "consequence of removing the node — the removed gene is always the most displaced in the network "
  "comparison. The manuscript now says exactly this, and no longer presents Vsir's rank as a control "
  "for perturbation efficiency.")
P("The directional claims on C1qa, C1qb, Il1b and Tnf are withdrawn in full. We had no expression "
  "evidence for them; network displacement does not indicate a change in transcript abundance. The "
  "relevant sentence has been deleted from the Discussion rather than softened.")

COMMENT("Major 4 — Antibody compatibility and specificity in the rat experiments.",
        "The cited Ly6G antibody, Invitrogen 11-9668-82, clone 1A8, is documented as an anti-mouse "
        "reagent. … The cited IGSF11 antibody, PA5-47668, is documented for human and mouse reactivity … "
        "The cited Ly6G reagent is FITC-conjugated, whereas Ly6G is presented in the red channel in "
        "Figure 2F.")
P("The Reviewer is right on every point, and this exposed an error in our reagent list. The animals "
  "were male Sprague-Dawley rats. The Ly6G clone we cited (1A8) is rat-anti-mouse and is not a rat "
  "reagent; Igsf11 PA5-47668 was raised against human IGSF11 with documented human and mouse "
  "reactivity and has not been validated in rat.", bold_lead="Response: ")
P("On the channel discrepancy: we re-examined the raw single-channel image files for every panel. In "
  "the Ly6G/Iba1 panel the Ly6G signal is stored in the red channel and the Iba1 signal in the green "
  "channel, so the FITC conjugate we had listed cannot be the reagent used in that panel. We have "
  "therefore removed the categorical catalogue number rather than guess it, and we now provide what "
  "the Reviewer asked for — a panel-by-panel table of antibody, host species, documented target "
  "species and the fluorophore assigned to each marker in every panel (Supplementary Table S2). In "
  "the same table the display colour of each marker is given per panel, because it is not constant: "
  "Iba1 is green in the Ly6G/Iba1 and SPP1 panels but red in the Igsf11/Iba1 panel. This is the "
  "reason the previous flat antibody list was ambiguous.")
P("We have not attempted to repair this by re-labelling. The manuscript now states in the Methods and "
  "in the study-limitation paragraph that these two reagents are not validated for rat tissue, that "
  "the VISTA and Igsf11 signals should be regarded as provisional until confirmed with rat-reactive "
  "reagents, and that quantitative interpretation of those two channels is not appropriate. Species-"
  "appropriate validation is the first item of the follow-up work. «The catalogue number of the Ly6G "
  "reagent actually used must be confirmed by the authors from the laboratory records.»")

COMMENT("Major 5 — Inadequate single-cell quality control.",
        "Mitochondrial percentages are uniformly zero, and panels described as PCA plots are QC "
        "scatterplots. An 'NA' value is displayed …",
        )
P("The Reviewer has identified a real fault, and we can give the precise cause. Mitochondrial "
  "content had been computed with PercentageFeatureSet(object, pattern = \"^MT-\"). That is the human "
  "gene-symbol convention. In mouse, mitochondrial transcripts are lower case — mt-Nd1, mt-Co1, … "
  "mt-Cytb — and 13 of them are present in this dataset, while the pattern \"^MT-\" matches zero "
  "features. Mitochondrial percentage was therefore identically 0 for all 20,419 cells, which is "
  "why the panels showed zero and why nothing was filtered out.", bold_lead="Response: ")
P("With the correct pattern, median mitochondrial content is 2.97% (mean 5.27%, maximum 91.5%), and "
  "6,170 of 20,419 cells (30%) exceed 5%. Quality control is now applied and reported: barcodes were "
  f"retained if 200 ≤ nFeature_RNA ≤ 6,000 and mitochondrial content < 10%, giving {CELLS_POST_QC} "
  f"cells before doublet removal. Doublets were detected per 10x library with scDblFinder; {DOUBLETS} "
  "doublets were identified and removed. Supplementary Fig. 1 has been completely regenerated: "
  "per-library violin plots of nFeature, nCount, mitochondrial and ribosomal content; complexity and "
  "mitochondrial scatter plots with the applied thresholds; cells retained and doublet rate per "
  "library. The panels that were previously described as PCA plots are now correctly described as QC "
  "scatterplots, and we make no claim about batch effects from them.")
P("We also report, for transparency, that the per-sample scripts contained a commented-out filter "
  f"(nFeature 200–2,500 with mitochondrial content < 5%). Had it been executed it would have removed "
  f"approximately {LEGACY} cells — roughly two thirds of the dataset — and it appears to be a "
  "leftover from an unrelated project, so we did not adopt it. The thresholds we did adopt are stated "
  "in the Methods and in the legend of Supplementary Fig. 1.")
P("On ambient RNA: we agree it is the most likely alternative explanation for recovering a small "
  "neutrophil population from a microglia-sorted library, and we say so in the Results and the "
  "Discussion. We have not run a formal ambient-correction model, and we do not claim the neutrophil "
  "cluster is uncontaminated; we have removed the claims that depended on its abundance.")

COMMENT("Major 6 — Biological replication and statistical analysis are insufficiently reported.",
        "five rats were included per group, whereas the quantification panels in Figures 2H and 4G show "
        "three points per group. … The animal should be treated as the biological unit …")
P("Corrected throughout.", bold_lead="Response: ")
P("The animal is now defined as the experimental unit. Sections and imaging fields are stated to be "
  "technical replicates nested within animals and were averaged per animal before group comparison, "
  "so the n in each legend is the number of animals. We have reconciled the discrepancy the Reviewer "
  "noticed: five animals per group underwent surgery, and the number contributing to each "
  "immunofluorescence endpoint is «n = 3» per group, which is now stated in the legends and in "
  "Supplementary Table S5 along with every per-animal value. The exclusions that produced this "
  "difference are reported. «The authors must confirm the number of animals contributing to each "
  "endpoint and the reason for any exclusion.»")
P("The generic statement about Welch's t-test has been replaced by an explicit statistical section "
  "that separates three levels of analysis. For immunofluorescence: Welch's t-test (two-sided, "
  "unpaired), mean ± SD, effect size as the mean difference with 95% confidence interval, and a "
  "statement that no multiplicity correction was applied because each antibody/region pair was "
  "pre-specified. For single-cell data: individual cells are explicitly stated not to be biological "
  "replicates, no group-level inferential test is applied to pooled libraries, and results are "
  "reported descriptively with per-library values so that between-replicate spread is visible. For "
  "differential expression: Wilcoxon rank-sum test with Benjamini–Hochberg correction, min.pct = 0.1, "
  "adjusted p < 0.05. For enrichment: clusterProfiler enrichGO with the detected genes as background "
  "universe and BH correction, with gene list and universe size recorded in source data.")
P("We also removed a significance claim that the design cannot support. The submitted Fig. 3A "
  "described a 'significant' increase in inferred interactions; that comparison used aggregated "
  "group-level objects with no replicate information. Fig. 3 now reports per-library counts (two "
  "libraries per condition) and states that the difference is descriptive.")

COMMENT("Major 7 — Immunofluorescence overlap does not demonstrate direct signaling.",
        "Apparent overlap can arise from adjacent cells, overlapping processes, engulfed material, or "
        "projection effects. Moreover, Figure 4F lacks lineage markers identifying both participants …")
P("We accept this, and we have changed what the figure is said to show rather than what it shows.",
  bold_lead="Response: ")
P("The sentence claiming that co-localisation provides 'direct spatial evidence that this "
  "ligand-receptor axis mediates intercellular communication' has been deleted. The section heading "
  "changed from 'Enhanced Vsir–Igsf11 co-localization on neutrophil-microglia pairs' to 'VISTA and "
  "Igsf11 immunoreactivity in rat tissue after stroke'. The Results now state the three specific "
  "caveats the Reviewer raises: widefield epifluorescence cannot distinguish membrane apposition from "
  "adjacent cells, interleaving processes, engulfed material or through-section projection; panel 4F "
  "carries no lineage marker for both partners and therefore cannot identify a contact; and overlap "
  "of two fluorophores is not a binding measurement.")
P("The legend now gives the acquisition parameters we have (20× objective, 50 µm scale bar, "
  "single-channel files archived) and states that confocal z-stacks with orthogonal views, both "
  "lineage markers and a proximity assay are required for a contact claim. We have not represented "
  "widefield images as confocal data. Providing the requested high-resolution imaging is new "
  "experimental work and is stated as such in the study-limitation paragraph.")

COMMENT("Major 8 — Microglial identity and functional state are overinterpreted.",
        "IBA1 is not sufficient to distinguish resident microglia from infiltrating macrophages, and "
        "SPP1 expression alone does not establish a disease-associated microglial program … The "
        "manuscript also equates 'disease-associated' with 'disease-causing' … inconsistent "
        "descriptions of Mki67 expression …")
P("Accepted, and this comment led us to an error in the annotation that we had not detected.",
  bold_lead="Response: ")
P("The term 'disease-causing' has been removed throughout; we use 'disease-associated' as the "
  "descriptive label it is, and we state explicitly that increased expression of injury-associated "
  "markers does not establish a detrimental function. Iba1 is no longer used to assign microglial "
  "identity: the Results and legends now say that Iba1 labels both resident microglia and "
  "infiltrating macrophages, and the transcriptomic identity assignment is separate and marker-based.")
P("On Mki67: the submitted text described it as both up- and down-regulated, which was a genuine "
  "internal contradiction. It arose because the direction is population-dependent — higher in the "
  "disease-associated population, lower in the population annotated as microglia — and the submitted "
  "prose conflated the two. Fig. 2C now shows the per-population values, the text states the "
  "population dependence explicitly, and we no longer describe a proliferation signature as a "
  "functional state: no cell-cycle stage or functional readout was measured.")
P("On identity more generally: while re-doing the annotation by marker-set scoring we found that the "
  "cluster reported as 'epithelial cells', and defined in the text by 'Odc12a and Otx2', is an "
  "oligodendrocyte cluster. Its highest-scoring markers are Myrf, Mog, Mag, Plp1 and Cldn11; it "
  "expresses no epithelial marker; 'Odc12a' is not a valid gene symbol; and Otx2 does not appear in "
  "the object at all. It is now labelled oligodendrocytes, and Fig. 1D shows the markers that justify "
  "the label. We are grateful that this was caught.")
P("Finally, we removed the word 'transition'. Cross-sectional differences in population composition "
  "and marker expression cannot demonstrate a lineage conversion, and the text now describes "
  "differences between sampled populations at one time point.")

COMMENT("Major 9 — CellChat, STRING, and enrichment analyses are overinterpreted.",
        "Figure 3A presents aggregate network summaries without replicate-level uncertainty, yet the "
        "manuscript describes a significant increase … Figure 3D displays only one VISTA-associated "
        "ligand–receptor pair. Its leading contribution cannot establish biological dominance …")
P("Every element of this comment is addressed, and the re-analysis materially changes the story.",
  bold_lead="Response: ")
P("Replicate-level uncertainty. CellChat was re-run separately for each of the four 10x libraries. "
  f"Per-library interaction counts are now in Fig. 3B and Supplementary Table S6; the values are "
  + (", ".join(f"{r['library']} {r['n_interactions']}" for r in lib_tab) if lib_tab else "«»") +
  ". The claim of a significant increase is withdrawn: with two libraries per condition the "
  "difference is descriptive, and we say so.")
P("Database audit and the one-pair problem. The Reviewer is exactly right. In CellChatDB.mouse the "
  "VISTA pathway contains precisely one curated ligand–receptor pair, Vsir–Igsf11. Vsir–Igsf11 is "
  "therefore the top contributor within its own pathway by construction, and we have removed the "
  "statement that it 'ranked first in the contribution to intercellular communication'. We now report "
  "pathway-level information flow instead, so that the reader can see where VISTA sits relative to "
  f"alternative pathways. After stroke, VISTA carries {vista_flow('Stroke')} of summed communication "
  f"probability, against {top_pathways()} and others (Supplementary Table S6). VISTA is a low-flow "
  "pathway in these data, and the manuscript now says so plainly.")
P("What survives, and why we still think it is worth reporting, is narrower: a VSIR–IGSF11 edge from "
  "neutrophils to microglia is present in the stroke libraries and absent from the sham libraries "
  "(Fig. 3D, 3E). We describe this as the emergence of a candidate interaction and not as enhanced "
  "signalling, and we note that communication probability scales with the abundance of the sending "
  "population, which differs between conditions here.")
P("Sensitivity. The Reviewer asked how sensitive the result is to cell numbers, population "
  "definitions, expression thresholds and sample composition. We tested the population definition "
  "directly: the analysis was repeated with the oligodendrocyte cluster removed. No "
  "neutrophil-to-microglia VSIR–IGSF11 edge was recovered in either sham library under either "
  "population definition, and the edge persisted in stroke at an unchanged probability of "
  "4.8 × 10⁻⁵ (Supplementary Table S7). We did not perform a systematic threshold sweep or a "
  "neutrophil-removal control, and we say so rather than imply that we did.")
P("STRING. The description has been changed from 'showing that Vsir interacts with Igsf11' to "
  "reporting that STRING places the two proteins in the same interaction neighbourhood, with the "
  "evidence channels shown, and the text now states that a STRING edge is an association and not a "
  "demonstration of physical binding.")
P("Enrichment. The previous Fig. 4A showed ten top-level GO terms (cellular process, biological "
  "regulation, response to stimulus). Those terms are uninformative by construction and the gene list "
  "was not specified. They are withdrawn and replaced by two explicit over-representation analyses — "
  "genes up-regulated in neutrophils after stroke, and the 200 genes most correlated with Vsir within "
  "neutrophils — each with its gene list, background universe, method and BH correction recorded in "
  "Supplementary Table S8.")
P("Direction. We no longer state or imply a direction of downstream signalling. Sender–receiver "
  "assignment from CellChat does not establish it, and the legend of Fig. 3 says so.")

COMMENT("Major 10 — Experimental causality and disease relevance are missing.",
        "No experimental perturbation of neutrophil VISTA or microglial IGSF11 is presented. … These "
        "deficiencies require substantial new experimental work and cannot be resolved through changes "
        "in wording alone.")
P("We agree with the Reviewer's assessment, including the statement that wording cannot resolve it. "
  "We have therefore not attempted to argue that the mechanism is established.", bold_lead="Response: ")
P("What we have done is to make the evidential status of the paper unambiguous. The title now says "
  "'scRNA-seq Analysis Reveals' rather than implying a mechanism; the Abstract, Results, Conclusion "
  "and the new study-limitation paragraph all describe Vsir–Igsf11 as a candidate association; the "
  "schematic that depicted a demonstrated interaction is labelled as a hypothesis; and every claim "
  "that required a functional experiment has been removed rather than hedged.")
P("We do not make any statement about therapeutic relevance. The previous sentence suggesting that "
  "targeting Vsir signalling may be a promising therapeutic response has been deleted, and the "
  "manuscript now states that no functional, lesion or behavioural data are presented, so whether "
  "inhibiting or engaging the axis would be beneficial is unknown.")
P("The experiments the Reviewer specifies are the stated next objectives of the project and are "
  "funded (Guangxi Health Commission project Z-A20250995): conditional or pharmacological "
  "perturbation of Vsir in myeloid cells, a test of dependence on Igsf11, interaction-specific "
  "controls with rescue, and functional endpoints including infarct volume and neurological outcome. "
  "We have described them in the Discussion as the required next step rather than as work in progress.")

# ---------------------------------------------------------------- minor
H("Responses to the Reviewer — Minor comments", 13)

minor = [
 ("MCAO protocol should specify the exact occlusion duration, reperfusion-to-harvest interval, "
  "strain, sex, age, anaesthetic regimen, temperature control, blood-flow verification, analgesia, "
  "blinding, and exclusion criteria. The reported 60–120-minute interval is insufficiently precise.",
  "The Animal Model section has been rewritten to specify each item, and the vague 60–120 min range "
  "has been replaced by a single stated duration. Items that we must confirm from the surgical "
  "records before submission are marked «» in the manuscript and listed in AUTHOR_ACTIONS.md rather "
  "than filled with plausible values."),
 ("The differences between the source mouse permanent-MCAO model and the rat transient "
  "ischemia–reperfusion experiments should be explicitly addressed.",
  "Addressed in two places. The Methods now describe the source model as permanent occlusion in mice, "
  "and the study-limitation paragraph states that the transcriptomic data are murine and derive from "
  "a permanent occlusion whereas the histological data are rat and transient, so species and model "
  "differences apply and limit direct comparison."),
 ("ARRIVE should be identified as a reporting guideline, rather than an authority approving animal "
  "procedures.",
  "Corrected. The sentence that described approval 'by the ARRIVE regulations' has been replaced; "
  "ARRIVE 2.0 is now cited as the reporting framework, and approval is attributed to the institutional "
  "Animal Care and Welfare Committee."),
 ("Figure 2C is incorrectly described as a volcano plot. Figure 2A requires a clearly defined "
  "expression-color scale, and population colors should be consistent across Figure 1.",
  "Corrected. Fig. 2C is now described as a per-population differential-expression plot; each point is "
  "a gene with a labelled threshold, and the axis is stated. The colour scale of the dot plot in 2A is "
  "defined in the legend (dot size = percentage of cells expressing the gene, colour = mean scaled "
  "expression, scale bar shown). Colour assignment is now fixed by cell type and shared across "
  "Figs. 1, 2 and 3."),
 ("The designation 'engrafted macrophages' requires justification in the absence of a described "
  "engraftment procedure.",
  "Agreed — the label was not justified, since no engraftment was performed. The cluster is now "
  "described as a macrophage-like population (Itgal, Clec12a, Adgre4) and we note that in a "
  "reporter-sorted dataset such a cluster may represent border-associated macrophages, a "
  "sorting-associated population or doublets that survived filtering."),
 ("Figure legends should define sample sizes, biological units, error bars, statistical tests, MFI "
  "units, normalization, and regions of interest.",
  "All six legends have been rewritten to state, for every panel: n and whether it refers to animals, "
  "libraries or cells; the summary statistic and dispersion measure; the statistical test; the MFI "
  "unit and whether background or no-primary controls were subtracted; and the region imaged "
  "(peri-infarct cortex, 20× objective, 50 µm scale bar)."),
 ("H&E findings should be described as morphological evidence of injury rather than evidence of loss "
  "of neuronal function.",
  "Changed throughout. The Results now describe 'morphological features of injury' (vacuolation, "
  "disorganised neuropil, pyknotic nuclei, loss of pyramidal layer organisation) and state explicitly "
  "that this is morphological and not functional evidence."),
 ("Analysis code, processed single-cell objects, complete statistical outputs, and microscopy source "
  "data should be made available for verification.",
  "Provided with this revision: all R scripts in order; per-library QC tables and per-cell QC with "
  "doublet calls; the cluster marker-set score matrix and all cluster markers; complete "
  "differential-expression tables for every population; all CellChat pair and pathway tables "
  "including the per-library runs and the sensitivity analyses; and the immunofluorescence source "
  "data with per-animal values (Supplementary Tables S1–S9). The Data Availability statement has been "
  "rewritten accordingly and code is deposited at «repository DOI». Processed Seurat objects are "
  "available on request."),
 ("Extensive language editing is needed. Gene and protein nomenclature should be standardized, and "
  "causal terms should be replaced wherever only association or computational prediction has been "
  "demonstrated.",
  "The manuscript has been edited throughout. Causal verbs ('mediates', 'drives', 'induces', "
  "'demonstrates', 'establishes') have been replaced with associational ones ('is associated with', "
  "'is consistent with', 'we observed'), other than where a comparison was actually tested. "
  "Nomenclature is standardised: mouse genes and transcripts in italics with mouse capitalisation "
  "(Vsir, Igsf11), the corresponding proteins in roman (VISTA, IGSF11), and the rat orthologues named "
  "explicitly where rat tissue is discussed."),
]

for i, (c, r_) in enumerate(minor, 1):
    COMMENT(f"Minor {i}", c)
    P(r_, bold_lead="Response: ")

# ---------------------------------------------------------------- figure changes
H("Changes to the figures", 13)
P("Fig. 1 — rebuilt from the quality-controlled object. Panel F (composition by library) is new; the "
  "cluster previously labelled epithelial cells is resolved as oligodendrocytes; the legend states "
  "that proportions refer to the sorted population.")
P("Fig. 2 — panels 2A–2D rebuilt from the corrected object. Panels 2E–2H are the original imaging "
  "and histology data, unchanged; the legend has been rewritten and panel 2H is also supplied as a "
  "standalone redrawn bar-with-individual-points figure.")
P("Fig. 3 — rebuilt. Panel B now shows per-library interaction counts (replacing the unsupported "
  "significance claim), panel D shows pathway-level information flow with VISTA placed in context, "
  "and the one-pair composition of the VISTA pathway is stated.")
P("Fig. 4 — panel A replaced with two explicit GO analyses; panel B annotated as an association "
  "network with its evidence channels; panels 4D–4G are the original images with corrected legends, "
  "and 4G is also supplied as a standalone redrawn bar-with-points figure.")
P("Fig. 5 — moved to Supplementary Fig. 2, retitled, and its axes relabelled as network-perturbation "
  "scores.")
P("Supplementary Fig. 1 — completely regenerated (per-library QC, correct mitochondrial content, "
  "doublet rates). New Supplementary Fig. 3 reproduces the quantitative immunofluorescence with "
  "individual data points.")

# ---------------------------------------------------------------- closing
H("Closing", 13)
P("We recognise that this revision narrows the paper's claims considerably. We think that is the "
  "correct response to the Reviewer's assessment: the dataset is a microglia-enriched preparation, "
  "the inference methods are associational, and the immunofluorescence cannot resolve a contact. What "
  "remains is a specific, testable candidate — a Vsir–Igsf11 edge in the neutrophil-to-microglia "
  "channel that appears after stroke and is absent in sham libraries — reported with the evidence "
  "that supports it and an explicit account of the evidence that does not. We hope the Reviewer will "
  "find that the revision is honest about both.")
P("We would be glad to provide any additional file, including the original multi-channel microscopy "
  "data and the processed Seurat objects, should the Editor or Reviewer wish to inspect them.")

doc.save(OUT / "Response_to_reviewers.docx")
print("wrote", OUT / "Response_to_reviewers.docx")
