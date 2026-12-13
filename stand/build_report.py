# -*- coding: utf-8 -*-
"""Збирач звіту РГР у .docx за ДСТУ 3008:2015.

Підтримує: титульний аркуш РГР, заголовки, абзаци, марковані та нумеровані
списки, таблиці Markdown (у справжні таблиці Word), блоки коду (моноширинний),
вбудовані рисунки [[IMG:файл|підпис]], підписи таблиць, розриви сторінок.
"""
import os
import re
import sys

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import Pt, Cm, RGBColor

FONT = "Times New Roman"
MONO = "Courier New"


def set_font(run, name=FONT, size=14, bold=False, italic=False):
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    r = run._element.rPr.rFonts
    r.set(qn('w:eastAsia'), name)


def fmt_para(p, indent=True, align=WD_ALIGN_PARAGRAPH.JUSTIFY, spacing=1.5):
    pf = p.paragraph_format
    pf.alignment = align
    pf.line_spacing = spacing
    pf.space_after = Pt(0)
    pf.space_before = Pt(0)
    pf.first_line_indent = Cm(1.25) if indent else Pt(0)


def add_runs(p, text, bold=False):
    text = text.replace('`', '')
    for part in re.split(r'(\*\*.*?\*\*)', text):
        if part.startswith('**') and part.endswith('**'):
            set_font(p.add_run(part[2:-2]), bold=True)
        elif part:
            set_font(p.add_run(part), bold=bold)


def page_number_field(p):
    for t, txt in (('begin', None), (None, 'PAGE'), ('end', None)):
        r = OxmlElement('w:r')
        if t:
            f = OxmlElement('w:fldChar'); f.set(qn('w:fldCharType'), t); r.append(f)
        else:
            i = OxmlElement('w:instrText'); i.set(qn('xml:space'), 'preserve'); i.text = ' %s ' % txt; r.append(i)
        p._p.append(r)
    set_font(p.runs[-1] if p.runs else p.add_run())


def setup_sections(doc):
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.left_margin = Cm(2.5)
    sec.right_margin = Cm(1.0)
    sec.top_margin = Cm(2.0)
    sec.bottom_margin = Cm(2.0)
    sec.different_first_page_header_footer = True  # титул не нумерується
    hdr = sec.header.paragraphs[0]
    hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    page_number_field(hdr)


def title_page(doc):
    def center(text, size=14, bold=False, before=0, after=0, italic=False):
        p = doc.add_paragraph()
        fmt_para(p, indent=False, align=WD_ALIGN_PARAGRAPH.CENTER)
        p.paragraph_format.space_before = Pt(before)
        p.paragraph_format.space_after = Pt(after)
        set_font(p.add_run(text), size=size, bold=bold, italic=italic)
        return p
    center("Міністерство освіти і науки України", 14)
    center("Національний технічний університет України", 14)
    center("«Київський політехнічний інститут імені Ігоря Сікорського»", 14)
    center("Факультет інформатики та обчислювальної техніки", 13, before=6)
    center("Кафедра інформатики та програмної інженерії", 13, after=0)

    def blank(n=1):
        for _ in range(n):
            b = doc.add_paragraph()
            b.paragraph_format.line_spacing = 1.0
            b.paragraph_format.space_after = Pt(0)
            b.paragraph_format.space_before = Pt(0)
            set_font(b.add_run(" "), size=12)
    blank(4)
    center("РОЗРАХУНКОВО-ГРАФІЧНА РОБОТА", 16, bold=True, before=6)
    center("Аудит захищеності програмного застосунку", 15, bold=True, after=0)
    doc.add_paragraph()
    center("з дисципліни «Безпека програмного забезпечення»", 14)
    center("Варіант 4 — Vulnerable Flask App, профіль «керування сесіями»", 13, italic=True, before=6)
    blank(5)
    # блок виконавця — вирівняно праворуч
    for line, bold in (("Виконав:", False),
                       ("здобувач групи ІП-32", False),
                       ("Галямов Кирило Олександрович", True),
                       ("", False),
                       ("Перевірив:", False),
                       ("Соколовський В. В.", False)):
        p = doc.add_paragraph()
        fmt_para(p, indent=False, align=WD_ALIGN_PARAGRAPH.RIGHT)
        if line:
            set_font(p.add_run(line), size=14, bold=bold)
    blank(2)
    p = doc.add_paragraph()
    fmt_para(p, indent=False, align=WD_ALIGN_PARAGRAPH.CENTER)
    set_font(p.add_run("Київ — 2026"), size=14)
    doc.add_page_break()


def _tabstops(p, pos_cm):
    pPr = p._p.get_or_add_pPr()
    tabs = OxmlElement('w:tabs')
    tab = OxmlElement('w:tab')
    tab.set(qn('w:val'), 'right'); tab.set(qn('w:leader'), 'dot')
    tab.set(qn('w:pos'), str(int(pos_cm * 566.929)))
    tabs.append(tab); pPr.append(tabs)


def collect_headings(md):
    out = []
    in_code = False
    for line in md.split('\n'):
        s = line.strip()
        if s.startswith('```'):
            in_code = not in_code; continue
        if in_code:
            continue
        if s.startswith('## '):
            out.append((s[3:].strip(), 2))
        elif s.startswith('# '):
            out.append((s[2:].strip(), 1))
    return out


def add_toc(doc, entries, pages):
    p = doc.add_paragraph(style='Heading 1')
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.space_after = Pt(8)
    set_font(p.add_run("ЗМІСТ"), size=14, bold=True)
    p.runs[0].font.color.rgb = RGBColor(0, 0, 0)
    # ширина тексту = 21 - 2.5 - 1.0 = 17.5 см
    for title, level in entries:
        disp = title.upper() if level == 1 else title
        pg = pages.get(title, 0) if pages else 0
        q = doc.add_paragraph()
        q.paragraph_format.line_spacing = 1.15
        q.paragraph_format.space_after = Pt(2)
        q.paragraph_format.first_line_indent = Pt(0)
        q.paragraph_format.left_indent = Cm(0 if level == 1 else 0.75)
        # позиція табуляції відлічується від лівого поля сторінки, не від
        # відступу абзацу, тому для всіх рівнів вона однакова = права межа тексту
        _tabstops(q, 17.5)
        set_font(q.add_run(disp), size=13, bold=False)
        set_font(q.add_run("\t%s" % (pg if pg else "")), size=13, bold=False)
    doc.add_page_break()


def shade(cell, color="D9D9D9"):
    tcpr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement('w:shd'); sh.set(qn('w:val'), 'clear'); sh.set(qn('w:fill'), color)
    tcpr.append(sh)


def add_table(doc, rows):
    cols = len(rows[0])
    t = doc.add_table(rows=len(rows), cols=cols)
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            cell = t.cell(ri, ci)
            cell.paragraphs[0].clear()
            p = cell.paragraphs[0]
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_after = Pt(0)
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            add_runs(p, val, bold=(ri == 0))
            for r in p.runs:
                r.font.size = Pt(11)
            if ri == 0:
                shade(cell)
    return t


def add_code(doc, code):
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.left_indent = Cm(0.5)
    p.paragraph_format.space_after = Pt(0)
    set_font(p.add_run(code), name=MONO, size=10)


def add_image(doc, path, caption):
    from docx.shared import Inches
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Pt(0)
    try:
        p.add_run().add_picture(path, width=Inches(6.0))
    except Exception as e:
        set_font(p.add_run("[рисунок %s]" % os.path.basename(path)))
    c = doc.add_paragraph(); c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    c.paragraph_format.first_line_indent = Pt(0)
    c.paragraph_format.space_after = Pt(6)
    set_font(c.add_run(caption), italic=True)


_first_h1 = [True]


def heading(doc, text, level):
    style = 'Heading 1' if level == 1 else 'Heading 2'
    p = doc.add_paragraph(style=style)
    p.paragraph_format.space_before = Pt(12 if level == 1 else 8)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.5
    if level == 1:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Pt(0)
        set_font(p.add_run(text.upper()), size=14, bold=True)
        if not _first_h1[0]:
            p.paragraph_format.page_break_before = True
        _first_h1[0] = False
    else:
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.first_line_indent = Cm(1.25)
        set_font(p.add_run(text), size=14, bold=True)
    for r in p.runs:
        r.font.color.rgb = RGBColor(0, 0, 0)


def parse_and_build(doc, md):
    lines = md.split('\n')
    i = 0
    while i < len(lines):
        line = lines[i]
        s = line.strip()
        if not s:
            i += 1; continue
        # код
        if s.startswith('```'):
            buf = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith('```'):
                buf.append(lines[i]); i += 1
            i += 1
            add_code(doc, '\n'.join(buf))
            continue
        # рисунок
        m = re.match(r'^\[\[IMG:([^|]+)\|(.+)\]\]$', s)
        if m:
            add_image(doc, os.path.join(IMG_DIR, m.group(1).strip()), m.group(2).strip())
            i += 1; continue
        # таблиця (блок рядків, що починаються з |)
        if s.startswith('|'):
            block = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                block.append(lines[i].strip()); i += 1
            rows = []
            for b in block:
                if re.match(r'^\|[\s:\-\|]+\|$', b):
                    continue  # роздільник заголовка
                cells = [c.strip() for c in b.strip('|').split('|')]
                rows.append(cells)
            if rows:
                add_table(doc, rows)
                sp = doc.add_paragraph(); sp.paragraph_format.space_after = Pt(4)
            continue
        # заголовки
        if s.startswith('# '):
            heading(doc, s[2:], 1); i += 1; continue
        if s.startswith('## '):
            heading(doc, s[3:], 2); i += 1; continue
        if s.startswith('### '):
            heading(doc, s[4:], 2); i += 1; continue
        # підпис таблиці
        if re.match(r'^Таблиця \d', s) or re.match(r'^Рисунок \d', s):
            p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.first_line_indent = Pt(0)
            p.paragraph_format.space_before = Pt(6)
            set_font(p.add_run(s), italic=True)
            i += 1; continue
        # списки
        mnum = re.match(r'^(\d+)\.\s+(.*)', s)
        mbul = re.match(r'^[–\-\*]\s+(.*)', s)
        if mnum:
            p = doc.add_paragraph(); fmt_para(p, indent=False)
            p.paragraph_format.left_indent = Cm(1.25)
            add_runs(p, "%s.\t%s" % (mnum.group(1), mnum.group(2)))
            i += 1; continue
        if mbul:
            p = doc.add_paragraph(); fmt_para(p, indent=False)
            p.paragraph_format.left_indent = Cm(1.25)
            add_runs(p, "–\t%s" % mbul.group(1))
            i += 1; continue
        # звичайний абзац
        p = doc.add_paragraph(); fmt_para(p)
        add_runs(p, s)
        i += 1


def main():
    global IMG_DIR
    import json
    md_path, out_path, IMG_DIR = sys.argv[1], sys.argv[2], sys.argv[3]
    pagemap = {}
    if len(sys.argv) > 4 and os.path.exists(sys.argv[4]):
        pagemap = json.load(open(sys.argv[4], encoding='utf-8'))
    md = open(md_path, encoding='utf-8').read()
    doc = Document()
    doc.styles['Normal'].font.name = FONT
    doc.styles['Normal'].font.size = Pt(14)
    for h in ('Heading 1', 'Heading 2'):
        st = doc.styles[h]
        st.font.name = FONT; st.font.size = Pt(14); st.font.color.rgb = RGBColor(0, 0, 0)
    setup_sections(doc)
    title_page(doc)
    add_toc(doc, collect_headings(md), pagemap)
    parse_and_build(doc, md)
    doc.save(out_path)
    print("saved", out_path)


if __name__ == '__main__':
    main()
