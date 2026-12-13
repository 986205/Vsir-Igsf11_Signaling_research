"""
docx_track.py -- minimal, verified tracked-changes engine for python-docx.

Given an ORIGINAL .docx and a list of text edits, produce three artefacts:

  clean.docx       the edited document, no markup
  highlighted.docx the edited document with every inserted span highlighted
  tracked.docx     real Word tracked changes (w:ins / w:del)

and prove the invariants:
  accept-all(tracked) == clean      (paragraph by paragraph)
  reject-all(tracked) == original

Design notes
------------
* Edits are located by an *anchor* (a unique substring identifying the paragraph)
  plus the exact `old` text inside that paragraph. `old` may span several runs.
* The affected span is removed as w:del (its runs converted to w:delText) and the
  replacement is inserted as w:ins at the same position. Everything before/after the
  span keeps its original runs and therefore its original formatting.
* Inserted runs inherit the run properties (rPr) of the first run they replace, so
  superscripts / italics at the edit site survive.
"""

from __future__ import annotations

import copy
import datetime
from dataclasses import dataclass

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

AUTHOR = "Revision"
_XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"


# --------------------------------------------------------------------------- spec
@dataclass
class Edit:
    anchor: str          # unique substring locating the paragraph
    old: str             # exact text to replace (must occur exactly once in that paragraph)
    new: str             # replacement text ("" = pure deletion)
    tag: str = ""        # reviewer comment reference, e.g. "R5" / "E3"
    why: str = ""        # one-line rationale, copied into the audit file


# --------------------------------------------------------------------------- helpers
def _mk(tag: str, **attrs) -> OxmlElement:
    el = OxmlElement(tag)
    for k, v in attrs.items():
        el.set(qn(k), v)
    return el


def _run_with_text(ref_run, text: str, deleted: bool = False, highlight: bool = False):
    """Clone `ref_run`'s formatting and give it `text`."""
    r = OxmlElement("w:r")
    rpr = ref_run.find(qn("w:rPr")) if ref_run is not None else None
    if rpr is not None:
        r.append(copy.deepcopy(rpr))
    if highlight:
        rpr2 = r.find(qn("w:rPr"))
        if rpr2 is None:
            rpr2 = OxmlElement("w:rPr")
            r.insert(0, rpr2)
        hl = OxmlElement("w:highlight")
        hl.set(qn("w:val"), "yellow")
        rpr2.append(hl)
    t = OxmlElement("w:delText" if deleted else "w:t")
    t.set(_XML_SPACE, "preserve")
    t.text = text
    r.append(t)
    return r


def _split_run(run_el, before_n: int, affected_n: int):
    """Split a w:r into (before_xml, affected_xml, after_xml) by character counts.

    Returns lists of run elements (clones) so the caller can re-order freely.
    A single run may need up to three clones; empty ones are dropped.
    """
    txt = "".join(n.text or "" for n in run_el.findall(qn("w:t")))
    before, affected, after = txt[:before_n], txt[before_n:before_n + affected_n], txt[before_n + affected_n:]
    out = []
    for piece in (before, affected, after):
        out.append(_run_with_text(run_el, piece) if piece else None)
    return out


def _locate(paragraph, anchor: str):
    return anchor in paragraph.text


def _pick_paragraph(doc, anchor: str, tag: str = ""):
    """Return the unique paragraph matching `anchor`; prefer an exact full-text match."""
    hits = [p for p in doc.paragraphs if anchor in p.text]
    if len(hits) > 1:
        exact = [p for p in hits if p.text.strip() == anchor.strip()]
        if len(exact) == 1:
            return exact[0]
    if len(hits) != 1:
        raise RuntimeError(f"[{tag}] anchor matched {len(hits)} paragraphs: {anchor!r}")
    return hits[0]


# --------------------------------------------------------------------------- core
def apply_edit(doc, edit: Edit, mode: str, wid: list[int]):
    """mode in {'clean','highlight','tracked'}"""
    p = _pick_paragraph(doc, edit.anchor, edit.tag)
    full = p.text
    if full.count(edit.old) != 1:
        raise RuntimeError(
            f"[{edit.tag}] `old` occurs {full.count(edit.old)}x in paragraph "
            f"(anchor {edit.anchor!r}); old={edit.old[:80]!r}")
    start = full.find(edit.old)
    end = start + len(edit.old)

    runs = [r for r in p.runs if r._element.find(qn("w:t")) is not None]
    if not runs:
        raise RuntimeError(f"[{edit.tag}] paragraph has no text runs")

    # ---- map runs onto [0, len(full))
    spans, cursor = [], 0
    for r in runs:
        n = len(r.text)
        spans.append((r, cursor, cursor + n))
        cursor += n
    if cursor != len(full):
        # hyperlink / field text inside p.text but outside p.runs -> refuse rather than corrupt
        raise RuntimeError(f"[{edit.tag}] run text ({cursor}) != paragraph text ({len(full)})")

    before_els, del_els, after_els = [], [], []
    ref_run = None
    for r, a, b in spans:
        if b <= start or a >= end:
            if b <= start:
                before_els.append(copy.deepcopy(r._element))
            else:
                after_els.append(copy.deepcopy(r._element))
            continue
        # overlapping run -> split
        lo = max(a, start)
        hi = min(b, end)
        before_n = lo - a
        affected_n = hi - lo
        pieces = _split_run(r._element, before_n, affected_n)
        if pieces[0] is not None:
            before_els.append(pieces[0])
        if pieces[1] is not None:
            if ref_run is None:
                ref_run = r._element
            del_els.append(pieces[1])
        if pieces[2] is not None:
            after_els.append(pieces[2])

    if ref_run is None:
        ref_run = runs[0]._element

    # ---- rebuild the paragraph content
    for child in list(p._element):
        if child.tag == qn("w:pPr"):
            continue
        p._element.remove(child)

    for el in before_els:
        p._element.append(el)

    if mode == "clean":
        if edit.new:
            p._element.append(_run_with_text(ref_run, edit.new))
    elif mode == "highlight":
        if edit.new:
            p._element.append(_run_with_text(ref_run, edit.new, highlight=True))
    else:  # tracked
        wid[0] += 1
        if del_els:
            d = _mk("w:del", **{"w:id": str(wid[0]), "w:author": AUTHOR,
                                "w:date": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")})
            for i, el in enumerate(del_els):
                for t in el.findall(qn("w:t")):
                    t.tag = qn("w:delText")
                    t.set(_XML_SPACE, "preserve")
                d.append(el)
            p._element.append(d)
        if edit.new:
            wid[0] += 1
            ins = _mk("w:ins", **{"w:id": str(wid[0]), "w:author": AUTHOR,
                                  "w:date": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")})
            ins.append(_run_with_text(ref_run, edit.new))
            p._element.append(ins)

    for el in after_els:
        p._element.append(el)
    return p


# --------------------------------------------------------------------------- extraction
def extract(path: str, mode: str = "accept") -> list[str]:
    """mode: 'accept' (ins kept, del dropped) | 'reject' (ins dropped, del kept) | 'stored'."""
    doc = Document(path)
    out = []
    for p in doc.paragraphs:
        parts = []
        for el in p._element.iter():
            if el.tag == qn("w:t"):
                if mode == "reject":
                    anc = el.getparent().getparent()
                    if anc is not None and anc.tag == qn("w:ins"):
                        continue
                parts.append(el.text or "")
            elif el.tag == qn("w:delText"):
                if mode in ("accept",):
                    continue
                parts.append(el.text or "")
        if mode == "reject":
            # a paragraph that exists only as an insertion is not present in the original
            has_ins = any(el.tag == qn("w:ins") for el in p._element.iter())
            if has_ins and not "".join(parts).strip():
                continue
        out.append("".join(parts))
    return out


# --------------------------------------------------------------------------- driver
def build(original: str, edits: list[Edit], out_clean: str, out_high: str, out_tracked: str):
    wid = [0]

    for mode, out in (("clean", out_clean), ("highlight", out_high), ("tracked", out_tracked)):
        doc = Document(original)
        ## pass 1: insertions (anchored on paragraphs that may later be rewritten)
        for e in edits:
            if isinstance(e, InsertAfter):
                insert_paragraph_after(doc, e, mode, wid)
        ## pass 2: rewrites and span edits
        for e in edits:
            if isinstance(e, ReplaceParagraph):
                replace_paragraph(doc, e, mode, wid)
            elif not isinstance(e, InsertAfter):
                apply_edit(doc, e, mode, wid)
        doc.save(out)

    # ---- verify
    orig = extract(original, "stored")
    clean = extract(out_clean, "stored")
    acc = extract(out_tracked, "accept")
    rej = extract(out_tracked, "reject")

    errs = []
    if acc != clean:
        for i, (x, y) in enumerate(zip(acc, clean)):
            if x != y:
                errs.append(f"accept!=clean @ para {i}\n   acc  :{x[:120]}\n   clean:{y[:120]}")
    if rej != orig:
        for i, (x, y) in enumerate(zip(rej, orig)):
            if x != y:
                errs.append(f"reject!=original @ para {i}\n   rej :{x[:120]}\n   orig:{y[:120]}")
    if len(acc) != len(clean) or len(rej) != len(orig):
        errs.append(f"paragraph count drift: acc={len(acc)} clean={len(clean)} "
                    f"rej={len(rej)} orig={len(orig)}")
    return errs


# --------------------------------------------------------------------------- insertion
@dataclass
class InsertAfter:
    """Create a brand-new paragraph immediately after the anchor paragraph."""
    anchor: str
    text: str
    tag: str = ""
    why: str = ""
    style: str | None = None      # style name to copy, e.g. "Normal"


def insert_paragraph_after(doc, ins: InsertAfter, mode: str, wid: list[int]):
    anchor_p = _pick_paragraph(doc, ins.anchor, ins.tag)
    new_p = copy.deepcopy(anchor_p._element)
    # strip everything except the paragraph properties, then rebuild
    for child in list(new_p):
        if child.tag != qn("w:pPr"):
            new_p.remove(child)
    run = OxmlElement("w:r")
    t = OxmlElement("w:t")
    t.set(_XML_SPACE, "preserve")
    t.text = ins.text
    run.append(t)
    if mode == "highlight":
        rpr = OxmlElement("w:rPr")
        hl = OxmlElement("w:highlight"); hl.set(qn("w:val"), "yellow")
        rpr.append(hl); run.insert(0, rpr)
    if mode == "tracked":
        wid[0] += 1
        wrapper = _mk("w:ins", **{"w:id": str(wid[0]), "w:author": AUTHOR,
                                  "w:date": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")})
        wrapper.append(run)
        new_p.append(wrapper)
    else:
        new_p.append(run)
    anchor_p._element.addnext(new_p)
    return new_p


# --------------------------------------------------------------------------- whole-paragraph replace
@dataclass
class ReplaceParagraph:
    """Replace the entire text content of one paragraph.

    `old` is optional and used only as a safety check: the located paragraph's text must
    be at least 95 % similar to it. Offsets are not used, so paragraphs whose p.text
    differs from the concatenated run text by a non-run character (tab, break, field)
    are handled correctly.
    """
    anchor: str
    new: str
    old: str = ""
    tag: str = ""
    why: str = ""


def replace_paragraph(doc, rp: ReplaceParagraph, mode: str, wid: list[int]):
    import difflib
    p = _pick_paragraph(doc, rp.anchor, rp.tag)
    if rp.old:
        ratio = difflib.SequenceMatcher(None, rp.old, p.text).ratio()
        if ratio < 0.95:
            raise RuntimeError(
                f"[{rp.tag}] paragraph does not match `old` (similarity {ratio:.3f}); "
                f"anchor={rp.anchor[:80]!r}")
    # collect existing content runs (keep pPr)
    old_runs = [c for c in list(p._element) if c.tag != qn("w:pPr")]
    ref = next((c for c in old_runs if c.tag == qn("w:r")), None)

    for c in old_runs:
        p._element.remove(c)

    if mode == "tracked":
        wid[0] += 1
        if old_runs:
            d = _mk("w:del", **{"w:id": str(wid[0]), "w:author": AUTHOR,
                                "w:date": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")})
            for el in old_runs:
                el = copy.deepcopy(el)
                for t in el.findall(qn("w:t")):
                    t.tag = qn("w:delText")
                    t.set(_XML_SPACE, "preserve")
                d.append(el)
            p._element.append(d)
        wid[0] += 1
        ins = _mk("w:ins", **{"w:id": str(wid[0]), "w:author": AUTHOR,
                              "w:date": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")})
        ins.append(_run_with_text(ref, rp.new, deleted=False, highlight=False))
        p._element.append(ins)
    else:
        p._element.append(_run_with_text(ref, rp.new, deleted=False,
                                         highlight=(mode == "highlight")))
    return p
