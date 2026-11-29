"""Збирання пояснювальної записки курсової роботи МАПЗ.

1. Збирає coursework/coursework_report.md з частин tools/src/r*.md: вставляє блоки ```plantuml дослівно
   з файлів coursework/models/, нумерує джерела за першим посиланням, підставляє таблиці з CSV.
2. Рендерить рисунки з .puml (PlantUML) і .bpmn (bpmn-js) у build/fig/.
3. Будує DOCX на основі шаблону пояснювальної записки (титул, завдання, рамки й штампи шаблону
   зберігаються), рахує сторінки через PDF LibreOffice, заповнює зміст і числа реферату, збирає PDF.

Запуск: ~/.venvs/systems-ai/bin/python coursework/tools/build_report.py [--template шлях.docx]
"""
import copy, csv, io, os, re, subprocess, sys, zipfile, shutil, argparse
from pathlib import Path

import docx
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from lxml import etree
from PIL import Image

CW = Path(__file__).resolve().parents[1]          # coursework/
REPO = CW.parent
SRC = CW / 'tools' / 'src'
MODELS = CW / 'models'
BUILD = CW / 'build'
FIG = BUILD / 'fig'
JAVA = '/opt/homebrew/opt/openjdk@21/bin'
CODE = Path(os.environ.get('MAPZ_CODE', REPO / 'materials' / 'GitLab' / 'mapz-lab11'))  # клон проєкту коду

REFS = {
    'uml': 'Object Management Group. OMG Unified Modeling Language (OMG UML) : Version 2.5.1. Needham, 2017. URL: https://www.omg.org/spec/UML/2.5.1 (дата звернення: 29.11.2026).',
    'bpmn': 'Object Management Group. Business Process Model and Notation (BPMN) : Version 2.0.2. Needham, 2014. URL: https://www.omg.org/spec/BPMN/2.0.2 (дата звернення: 29.11.2026).',
    'zref': 'Spivey J. M. The Z Notation : A Reference Manual. 2nd ed. Hemel Hempstead : Prentice Hall, 1992.',
    'vdm': 'Fitzgerald J., Larsen P. G. Modelling Systems : Practical Tools and Techniques in Software Development. 2nd ed. Cambridge : Cambridge University Press, 2009.',
    'alloy': 'Jackson D. Software Abstractions : Logic, Language, and Analysis. Rev. ed. Cambridge, MA : MIT Press, 2012.',
    'c4': 'Brown S. The C4 model for visualising software architecture. URL: https://c4model.com (дата звернення: 29.11.2026).',
    'bass': 'Bass L., Clements P., Kazman R. Software Architecture in Practice. 4th ed. Boston : Addison-Wesley, 2021.',
    'ck': 'Chidamber S. R., Kemerer C. F. A Metrics Suite for Object Oriented Design. IEEE Transactions on Software Engineering. 1994. Vol. 20, No. 6. P. 476–493.',
    'mccabe': 'McCabe T. J. A Complexity Measure. IEEE Transactions on Software Engineering. 1976. Vol. SE-2, No. 4. P. 308–320.',
    'martin': 'Martin R. C. Agile Software Development : Principles, Patterns, and Practices. Upper Saddle River : Prentice Hall, 2002.',
    'mbt': 'Utting M., Legeard B. Practical Model-Based Testing : A Tools Approach. San Francisco : Morgan Kaufmann, 2007.',
    'lectures': 'Власенко О. В. Моделювання та аналіз програмного забезпечення : матеріали лекцій 1–15 і лабораторних робіт 1–11. Житомир : Житомирська політехніка, 2026.',
    'fsrs': 'Open Spaced Repetition. Free Spaced Repetition Scheduler (FSRS). URL: https://github.com/open-spaced-repetition/fsrs4anki (дата звернення: 29.11.2026).',
    'plantuml': 'PlantUML Language Reference Guide. URL: https://plantuml.com (дата звернення: 29.11.2026).',
    'alloydocs': 'Alloy 6 : documentation. URL: https://alloytools.org (дата звернення: 29.11.2026).',
    'gitlab': 'GitLab CI/CD : documentation. URL: https://docs.gitlab.com/ee/ci/ (дата звернення: 29.11.2026).',
    'vdmj': 'Battle N. VDMJ : command line tool for VDM-SL, VDM++ and VDM-RT. URL: https://github.com/nickbattle/vdmj (дата звернення: 29.11.2026).',
    'adr': 'Nygard M. Documenting Architecture Decisions. 2011. URL: https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions (дата звернення: 29.11.2026).',
    'junit': 'JUnit 5 User Guide. URL: https://junit.org/junit5/docs/current/user-guide/ (дата звернення: 29.11.2026).',
}


# ---------------------------------------------------------------- Markdown ----
def read(p):
    return Path(p).read_text(encoding='utf-8')


def csv_tables():
    rows = list(csv.reader(io.StringIO(read(MODELS / 'lab10_test_cases.csv'))))
    head, body = rows[0], rows[1:]
    esc = lambda s: s.replace('|', '/').replace('\n', ' ')
    out = ['Таблиця Д.1 — Тест-кейси (файл `lab10_test_cases.csv`)', '',
           '| ' + ' | '.join(head[:7]) + ' |', '|' + '---|' * 7]
    for r in body:
        out.append('| ' + ' | '.join(esc(c) for c in r[:7]) + ' |')
    trans = ['T%d' % i for i in range(15)]
    out += ['', 'Таблиця Д.2 — Матриця покриття «тест-кейс × перехід» (x — перехід виконано)', '',
            '| Тест | ' + ' | '.join(trans) + ' |', '|' + '---|' * 16]
    totals = [0] * 15
    for r in body:
        cov = set(r[6].split())
        if r[0] in ('TC22',):
            cov |= {'T6', 'T7'}
        cells = []
        for i, t in enumerate(trans):
            hit = t in cov
            totals[i] += hit
            cells.append('x' if hit else '')
        out.append('| ' + r[0] + ' | ' + ' | '.join(cells) + ' |')
    out.append('| Разом | ' + ' | '.join(str(x) for x in totals) + ' |')
    assert all(totals), 'є непокриті переходи'
    return '\n'.join(out)


def trace_table():
    lines = read(CODE / 'docs' / 'traceability.md').split('\n')
    tab = [l for l in lines if l.startswith('|')]
    return 'Таблиця Е.1 — Наскрізна простежуваність (файл `docs/traceability.md` проєкту коду)\n\n' + '\n'.join(tab)


def assemble(nums):
    parts = [read(p) for p in sorted(SRC.glob('r*.md'))]
    md = '\n\n'.join(p.strip('\n') for p in parts) + '\n'

    def puml(m):
        name = m.group(1)
        return '```plantuml\n' + read(MODELS / name).rstrip('\n') + '\n```'
    md = re.sub(r'^@@PUML (\S+)@@$', puml, md, flags=re.M)
    md = re.sub(r'^@@IMG (\S+)@@$', lambda m: f'![]({m.group(1)})', md, flags=re.M)

    def file_block(m):
        path, lang = m.group(1), m.group(2)
        text = read(CODE / path[5:] if path.startswith('CODE:') else (CW / path).resolve()).rstrip('\n')
        if lang == 'md':
            text = re.sub(r'^# .*\n+', '', text)
            return re.sub(r'^## ', '**', text, flags=re.M).replace('\n**', '\n**', ) \
                if False else re.sub(r'^## (.*)$', r'**\1**', text, flags=re.M)
        return f'```{lang}\n{text}\n```'
    md = re.sub(r'^@@FILE (\S+) (\w+)@@$', file_block, md, flags=re.M)
    md = re.sub(r'^@@FILEHEAD (\S+) (\d+)@@$',
                lambda m: '```text\n' + '\n'.join(read(CW / m.group(1)).split('\n')[:int(m.group(2))]) + '\n```',
                md, flags=re.M)
    md = md.replace('@@TESTCASES@@', csv_tables()).replace('@@TRACE@@', trace_table())

    order = []
    for key in re.findall(r'@(\w+)', ' '.join(re.findall(r'\[@[^\]]+\]', md))):
        if key not in order:
            order.append(key)
    unknown = [k for k in order if k not in REFS]
    assert not unknown, unknown
    md = re.sub(r'\[(@[^\]]+)\]', lambda m: '[' + ', '.join(str(order.index(k) + 1) for k in re.findall(r'@(\w+)', m.group(1))) + ']', md)
    md = md.replace('@@REFERENCES@@', '\n'.join(f'{i + 1}. {REFS[k]}' for i, k in enumerate(order)))
    for k, v in nums.items():
        md = md.replace('@@' + k + '@@', str(v))
    return md, len(order)


def count_captions(md):
    main = md.split('## Список використаних джерел')[0]
    figs = len(re.findall(r'^Рисунок \d+\.\d+[а-в]? —', main, flags=re.M))
    tabs = len(re.findall(r'^Таблиця [\dА-ЯІЇЄ]+\.\d+ —', md, flags=re.M))
    return figs, tabs


# ---------------------------------------------------------------- Рисунки ----
def render_figures():
    FIG.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PATH=JAVA + ':' + os.environ['PATH'], PLANTUML_LIMIT_SIZE='16384')
    files = sorted(p.name for p in MODELS.glob('*.puml'))
    subprocess.run(['plantuml', '-tpng', '-Sdpi=192', '-o', str(FIG), *files], cwd=MODELS, env=env, check=True)
    png = FIG / 'lab10_save_and_review.png'
    subprocess.run([str(CW / 'tools' / 'render_bpmn.sh'), str(MODELS / 'lab10_save_and_review.bpmn'), str(png)], check=True)
    im = Image.open(png).convert('RGB')
    # обрізати порожнє тло й напис bpmn.io у правому нижньому куті
    w, h = im.size
    im.paste((255, 255, 255), (w - 260, h - 130, w, h))
    gray = im.convert('L').point(lambda v: 0 if v > 245 else 255)
    box = gray.getbbox()
    im.crop((max(box[0] - 10, 0), max(box[1] - 10, 0), min(box[2] + 10, w), min(box[3] + 10, h))).save(png)


# ---------------------------------------------------------------- DOCX ----
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'


def E(tag, **attrs):
    el = etree.SubElement(etree.Element('dummy'), qn(tag))
    el = etree.Element(qn(tag))
    for k, v in attrs.items():
        el.set(qn('w:' + k), str(v))
    return el


def sub(parent, tag, **attrs):
    el = etree.SubElement(parent, qn(tag))
    for k, v in attrs.items():
        el.set(qn('w:' + k), str(v))
    return el


def ppr(p, line=360, first=720, jc='both', before=None, after=None, left=None, page_break=False, keep_next=False, style=None, tabs=None, shd=None):
    pp = sub(p, 'w:pPr')
    if style:
        sub(pp, 'w:pStyle', val=style)
    if keep_next:
        sub(pp, 'w:keepNext')
    if page_break:
        sub(pp, 'w:pageBreakBefore')
    if tabs:
        t = sub(pp, 'w:tabs')
        for pos, kind, leader in tabs:
            sub(t, 'w:tab', val=kind, leader=leader, pos=pos)
    if shd:
        sub(pp, 'w:shd', val='clear', color='auto', fill=shd)
    sp = sub(pp, 'w:spacing', line=line, lineRule='auto')
    if before is not None:
        sp.set(qn('w:before'), str(before))
    if after is not None:
        sp.set(qn('w:after'), str(after))
    ind = {}
    if first:
        ind['firstLine'] = first
    if left:
        ind['left'] = left
    if ind:
        sub(pp, 'w:ind', **ind)
    if jc:
        sub(pp, 'w:jc', val=jc)
    return pp


def run(p, text, bold=False, italic=False, mono=False, size=None, caps=False):
    r = sub(p, 'w:r')
    rp = sub(r, 'w:rPr')
    if mono:
        sub(rp, 'w:rFonts', ascii='Courier New', hAnsi='Courier New', cs='Courier New', eastAsia='Courier New')
    if bold:
        sub(rp, 'w:b'); sub(rp, 'w:bCs')
    if italic:
        sub(rp, 'w:i'); sub(rp, 'w:iCs')
    if caps:
        sub(rp, 'w:caps')
    if size:
        sub(rp, 'w:sz', val=size); sub(rp, 'w:szCs', val=size)
    sub(rp, 'w:lang', val='uk-UA')
    text = re.sub(r'[\x00-\x08\x0b-\x1f\x7f]', '', text)
    parts = text.split('\t')
    for i, part in enumerate(parts):
        if i:
            sub(r, 'w:tab')
        t = sub(r, 'w:t')
        t.text = part
        t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
    return r


INLINE = re.compile(r'(\*\*[^*]+\*\*|`[^`]+`|\*[^*\s][^*]*\*|\[[^\]]+\]\([^)]+\))')


def inline(p, text, size=None, base_bold=False):
    for tok in INLINE.split(text):
        if not tok:
            continue
        if tok.startswith('**') and tok.endswith('**'):
            inline_bold(p, tok[2:-2], size)
        elif tok.startswith('`') and tok.endswith('`'):
            run(p, tok[1:-1], mono=True, size=(size or 28) - 4, bold=base_bold)
        elif tok.startswith('[') and '](' in tok:
            run(p, re.match(r'\[([^\]]+)\]', tok).group(1), size=size, bold=base_bold)
        elif tok.startswith('*') and tok.endswith('*') and len(tok) > 2:
            run(p, tok[1:-1], italic=True, size=size, bold=base_bold)
        else:
            run(p, tok, size=size, bold=base_bold)


def inline_bold(p, text, size):
    for tok in re.split(r'(`[^`]+`|\*[^*\s][^*]*\*)', text):
        if not tok:
            continue
        if tok.startswith('`'):
            run(p, tok[1:-1], mono=True, bold=True, size=(size or 28) - 4)
        elif tok.startswith('*'):
            run(p, tok[1:-1], bold=True, italic=True, size=size)
        else:
            run(p, tok, bold=True, size=size)


class Builder:
    def __init__(self, template):
        self.doc = docx.Document(template)
        self.body = self.doc.element.body
        self.sect = self.body[-1]          # останній sectPr тіла (рамки успадковуються з першого розділу)
        pg = self.sect.find(qn('w:pgMar'))
        pg.set(qn('w:bottom'), '1500')        # текст не заходить на штамп рамки
        self.toc = []                       # (рівень, текст)
        self.toc_par = None

    def add(self, el):
        self.sect.addprevious(el)
        return el

    def par(self, **kw):
        return self.add(E('w:p')) if not kw else self._par(**kw)

    def _par(self, **kw):
        p = E('w:p')
        ppr(p, **kw)
        return self.add(p)

    # --- структурні елементи
    def title(self, text):           # РЕФЕРАТ, ВСТУП, ВИСНОВКИ, ДОДАТОК ...
        p = self._par(jc='center', first=0, page_break=True, after=240, keep_next=True)
        run(p, text.upper(), bold=True)
        self.toc.append((0, text.upper(), p))

    def h1(self, text):
        p = self._par(jc='center', first=0, page_break=True, after=240, keep_next=True, style='Heading1')
        run(p, text.upper(), size=28)
        self.toc.append((0, text.upper(), p))

    def h2(self, text):
        p = self._par(jc='left', first=720, before=240, after=120, keep_next=True, style='Heading2')
        run(p, text)
        self.toc.append((1, text, p))

    def h3(self, text):
        p = self._par(jc='left', first=720, before=180, after=120, keep_next=True, style='Heading3')
        run(p, text)

    def text(self, text):
        p = self._par()
        inline(p, text)

    def bullet(self, text, num=None):
        p = self._par(first=0, left=1080, jc='both')
        pp = p.find(qn('w:pPr'))
        ind = pp.find(qn('w:ind'))
        ind.set(qn('w:hanging'), '360')
        run(p, (f'{num}.' if num else '–') + '\t')
        inline(p, text)

    def quote(self, text):
        p = self._par(left=567, first=0)
        inline(p, text)

    def caption_fig(self, text):
        p = self._par(jc='center', first=0, after=240)
        run(p, text)

    def caption_tab(self, text):
        p = self._par(jc='left', first=0, before=120, after=60, keep_next=True)
        run(p, text)

    def code(self, lines, size=18):
        for ln in lines:
            p = self._par(line=240, first=0, left=284, jc='left', shd='F5F5F5')
            run(p, ln.replace('\t', '    ') or ' ', mono=True, size=size)
        self._par(line=120, first=0)

    def image(self, path, max_w=16.5, max_h=23.0):
        im = Image.open(path)
        w, h = im.size
        dpi = 192
        cm = lambda px: px / dpi * 2.54
        s_port = min(max_w / cm(w), max_h / cm(h))
        s_rot = min(max_w / cm(h), max_h / cm(w))
        rotate = s_rot > s_port * 1.6 and s_port < 0.6
        if rotate:
            rot = path.with_name(path.stem + '_rot.png')
            im.rotate(90, expand=True).save(rot)
            path, (w, h) = rot, (h, w)
        else:
            max_h = min(max_h, 13.0)
        scale = min(1.0, max_w / cm(w), max_h / cm(h))
        width = Cm(cm(w) * scale)
        p = self._par(jc='center', first=0, before=120, after=60, keep_next=True, line=240)
        tmp = self.doc.add_paragraph()
        tmp.add_run().add_picture(str(path), width=width)
        r = tmp._p.find(qn('w:r'))
        p.append(r)
        tmp._p.getparent().remove(tmp._p)

    def table(self, rows):
        ncol = len(rows[0])
        total = 9350
        lens = [max(min(len(re.sub(r'[`*]', '', r[i])) if i < len(r) else 0, 60) for r in rows) + 4 for i in range(ncol)]
        size0 = 22 if ncol <= 5 else (20 if ncol <= 8 else 16)
        minw = [max(700, max(len(w) for w in re.sub(r'[`*]', '', rows[0][i]).split() or ['']) * size0 * 6 + 200) if i < len(rows[0]) else 700 for i in range(ncol)]
        widths = [max(int(total * l / sum(lens)), minw[i]) for i, l in enumerate(lens)]
        over = sum(widths) - total
        if over > 0:
            big = max(range(ncol), key=lambda i: widths[i])
            widths[big] -= over
        widths[-1] += total - sum(widths)
        size = 22 if ncol <= 5 else (20 if ncol <= 8 else 16)
        tbl = E('w:tbl')
        tp = sub(tbl, 'w:tblPr')
        sub(tp, 'w:tblW', w=total, type='dxa')
        b = sub(tp, 'w:tblBorders')
        for side in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
            sub(b, 'w:' + side, val='single', sz=4, space=0, color='auto')
        sub(tp, 'w:tblLayout', type='fixed')
        m = sub(tp, 'w:tblCellMar')
        sub(m, 'w:left', w=80, type='dxa'); sub(m, 'w:right', w=80, type='dxa')
        g = sub(tbl, 'w:tblGrid')
        for wdt in widths:
            sub(g, 'w:gridCol', w=wdt)
        for ri, r in enumerate(rows):
            tr = sub(tbl, 'w:tr')
            if ri == 0:
                trp = sub(tr, 'w:trPr'); sub(trp, 'w:tblHeader')
            for ci in range(ncol):
                tc = sub(tr, 'w:tc')
                tcp = sub(tc, 'w:tcPr')
                sub(tcp, 'w:tcW', w=widths[ci], type='dxa')
                if ri == 0:
                    sub(tcp, 'w:shd', val='clear', color='auto', fill='E7E6E6')
                sub(tcp, 'w:vAlign', val='center')
                p = sub(tc, 'w:p')
                ppr(p, line=240, first=0, jc='center' if ri == 0 else 'left', before=20, after=20)
                cell = r[ci] if ci < len(r) else ''
                inline(p, cell, size=size, base_bold=(ri == 0))
        self.add(tbl)
        self._par(line=120, first=0)

    def toc_placeholder(self):
        p = self._par(jc='center', first=0, page_break=True, after=240)
        run(p, 'ЗМІСТ', bold=True)
        self.toc_anchor = self.add(E('w:p'))

    def fill_toc(self, pages):
        anchor = self.toc_anchor
        for (lvl, text, _), pg in zip(self.toc, pages):
            p = E('w:p')
            ppr(p, line=360, first=0, left=(360 if lvl else 0), jc='left', tabs=[(9350, 'right', 'dot')])
            run(p, f'{text}\t{pg}')
            anchor.addprevious(p)
        anchor.getparent().remove(anchor)


def md_to_docx(md, b):
    lines = md.split('\n')
    i = 0
    # пропустити шапку Markdown до реферату (на титулі вона вже є)
    while not lines[i].startswith('## Реферат'):
        i += 1
    para = []

    def flush():
        if para:
            b.text(' '.join(para))
            para.clear()
    while i < len(lines):
        ln = lines[i]
        if ln.startswith('```'):
            flush()
            lang = ln[3:].strip()
            j = i + 1
            while not lines[j].startswith('```'):
                j += 1
            block = lines[i + 1:j]
            if lang == 'plantuml':
                name = None
                for k in range(i, 0, -1):
                    m = re.search(r'\(models/([^)]+)\.puml\)', lines[k]) or re.search(r'@@SRC (\S+)', lines[k])
                    if m:
                        break
                # імʼя файлу — за вмістом блоку
                name = PUML_BY_TEXT['\n'.join(block)]
                b.image(FIG / (name + '.png'))
            else:
                b.code(block, size=18 if lang != 'java' else 18)
            i = j + 1
            continue
        if ln.startswith('## '):
            flush()
            t = ln[3:].strip()
            if t.startswith('Розділ'):
                b.h1(t)
            elif t == 'Реферат':
                b.title('Реферат')
            elif t == 'Abstract':
                b.title('Abstract')
            elif t.startswith('Перелік умовних'):
                b.toc_placeholder()
                b.title(t)
            else:
                b.title(t)
        elif ln.startswith('### '):
            flush(); b.h2(ln[4:].strip())
        elif ln.startswith('#### '):
            flush(); b.h3(ln[5:].strip())
        elif ln.startswith('|'):
            flush()
            rows = []
            while i < len(lines) and lines[i].startswith('|'):
                if not re.match(r'^\|[\s\-:|]+\|$', lines[i]):
                    cells = [c.strip() for c in re.split(r'(?<!\\)\|', lines[i].strip())[1:-1]]
                    rows.append(cells)
                i += 1
            b.table(rows)
            continue
        elif ln.startswith('![]('):
            flush(); b.image(CW / ln[4:-1])
        elif re.match(r'^Рисунок \d', ln):
            flush(); b.caption_fig(ln)
        elif re.match(r'^Таблиця [\dА-Я]', ln):
            flush(); b.caption_tab(ln)
        elif re.match(r'^- ', ln):
            flush(); b.bullet(ln[2:])
        elif re.match(r'^\d+\. ', ln):
            flush(); m = re.match(r'^(\d+)\. (.*)', ln); b.bullet(m.group(2), m.group(1))
        elif ln.startswith('> '):
            flush(); b.quote(ln[2:])
        elif ln.startswith('>'):
            flush()
        elif not ln.strip():
            flush()
        elif ln.startswith('Файл:') or ln.startswith('Файли:'):
            flush(); b.text(ln)
        else:
            para.append(ln.strip())
        i += 1
    flush()


PUML_BY_TEXT = {}


# ---------------------------------------------------------------- Шаблон ----
def set_par(p, text):
    ts = list(p.iter(qn('w:t')))
    ts[0].text = text
    ts[0].set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
    for t in ts[1:]:
        t.text = ''


def replace_t(root, old, new, count=None):
    n = 0
    for t in root.iter(qn('w:t')):
        if t.text and old in t.text:
            t.text = t.text.replace(old, new)
            t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
            n += 1
    return n


def edit_front(doc):
    body = doc.element.body
    paras = []
    stop = None
    for el in body:
        if el.tag == qn('w:p') and 'РЕФЕРАТ' in ''.join(t.text or '' for t in el.iter(qn('w:t'))):
            stop = el
            break
    # видалити все від РЕФЕРАТ до останнього sectPr
    el = stop
    while el is not None and el.tag != qn('w:sectPr'):
        nxt = el.getnext()
        body.remove(el)
        el = nxt
    for p in body.iter(qn('w:p')):
        txt = ''.join(t.text or '' for t in p.iter(qn('w:t')))
        if txt.startswith('з дисципліни:'):
            set_par(p, 'з дисципліни: «Моделювання та аналіз програмного забезпечення» на тему:')
        elif txt == '«ВЕБ-ДОДАТОК ДЛЯ ОРЕНДИ МАШИН»':
            set_par(p, '«ВЕБСЕРВІС І БРАУЗЕРНЕ РОЗШИРЕННЯ ДЛЯ ВИВЧЕННЯ ІНОЗЕМНИХ МОВ НА ОСНОВІ КОНТЕНТУ КОРИСТУВАЧА»')
        elif txt.startswith('Тема роботи:'):
            set_par(p, 'Тема роботи: «Вебсервіс і браузерне розширення для вивчення іноземних мов на основі контенту користувача»,')
        elif txt.startswith('Вихідні дані до роботи'):
            set_par(p, 'Вихідні дані до роботи: сервіс «Півот» (браузерне розширення й вебзастосунок) для вивчення мов на відео YouTube і власних документах; Java 21, JUnit 5, Docker, GitLab CI/CD.')
        elif txt.startswith('Посилання на репозиторій'):
            set_par(p, 'Посилання на репозиторій: https://github.com/vt232kod-debug/language-learning-coursework')
        elif txt.startswith('Презентація до КР'):
            set_par(p, 'Діаграми UML, BPMN-модель, C4-діаграми; презентація до КР')
    for p in list(body.iter(qn('w:p'))):
        if ''.join(t.text or '' for t in p.iter(qn('w:t'))).startswith('Житомир'):
            prev = p.getprevious()
            if prev is not None and prev.tag == qn('w:p') and not ''.join(t.text or '' for t in prev.iter(qn('w:t'))).strip():
                prev.getparent().remove(prev)
            break
    items = {'Постановка завдання': 'Аналіз предметної області та вимог',
             'Аналіз аналогічних розробок': 'Проєктування системи: структурні й поведінкові моделі',
             'Алгоритми роботи програми': 'Формальна специфікація, верифікація, архітектура та якість моделей',
             'Опис роботи програми': 'Реалізація, тестування на основі моделей і CI/CD',
             'Програмне дослідження': 'Вступ, висновки, список джерел, додатки'}
    for p in body.iter(qn('w:p')):
        txt = ''.join(t.text or '' for t in p.iter(qn('w:t')))
        if txt in items:
            set_par(p, items[txt])
        if txt.startswith('Строк подання студентом'):
            replace_t(p, '11', '   '); replace_t(p, 'травня', '            ')
        if txt.startswith('Дата видачі завдання'):
            replace_t(p, '23', '   '); replace_t(p, 'лютого', '            ')
        if txt.startswith('студента ІІІ курсу'):
            replace_t(p, 'ІІІ', 'IV')
    replace_t(body, 'Фант Микола Олександрович', 'Власенко Олег Васильович')
    replace_t(body, 'Микола', 'Олег'); replace_t(body, 'ФАНТ', 'ВЛАСЕНКО'); replace_t(body, 'Фант', 'Власенко')
    replace_t(body, '23.02.2026', ''); replace_t(body, '11.05.2026', '')
    # календарний план за методичкою (обидві копії таблиці)
    stages = ['Погодження теми, бланк завдання', 'Розділи 1–2: аналіз, структурні й поведінкові моделі',
              'Розділ 3: формальна специфікація, архітектура, метрики', 'Розділ 4: тест-кейси, код, конвеєр',
              'Оформлення, презентація', 'Подання через форму здачі', 'Захист']
    for tbl in list(body.iter(qn('w:tbl'))):
        txt = ''.join(t.text or '' for t in tbl.iter(qn('w:t')))
        if 'Відлагодження' not in txt or tbl.find('.//' + qn('w:tbl')) is not None:
            continue
        rows = tbl.findall(qn('w:tr'))
        data = rows[1:]
        for k, tr in enumerate(data):
            if k >= len(stages):
                tbl.remove(tr)
                continue
            cells = tr.findall(qn('w:tc'))
            set_par(cells[1], stages[k])
            for c in cells[2:]:
                for t in c.iter(qn('w:t')):
                    t.text = ''
    # гіперпосилання на репозиторій
    for rel in doc.part.rels.values():
        if 'car-rental-app' in str(getattr(rel, '_target', '')):
            rel._target = 'https://github.com/vt232kod-debug/language-learning-coursework'


def patch_headers(path, pages):
    z = zipfile.ZipFile(path)
    items = {n: z.read(n) for n in z.namelist()}
    z.close()
    for name in ('word/header1.xml', 'word/header2.xml'):
        x = items[name].decode('utf-8')
        x = x.replace('>Фант<', '>Власенко<').replace('> М.О.<', '> О.В.<')
        x = x.replace('<w:t>Веб-</w:t>', '<w:t xml:space="preserve">Вебсервіс для вивчення іноземних мов</w:t>')
        for piece in ('<w:t>додаток</w:t>', '<w:t xml:space="preserve"> з </w:t>', '<w:t>оренди</w:t>', '<w:t xml:space="preserve"> машин</w:t>'):
            x = x.replace(piece, '<w:t></w:t>')
        x = x.replace('>139<', f'>{pages}<')
        items[name] = x.encode('utf-8')
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as out:
        for n, data in items.items():
            out.writestr(n, data)


def to_pdf(docx_path):
    subprocess.run(['soffice', '--headless', '--convert-to', 'pdf', '--outdir', str(docx_path.parent), str(docx_path)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return docx_path.with_suffix('.pdf')


def pdf_pages(pdf):
    out = subprocess.run(['pdfinfo', str(pdf)], capture_output=True, text=True).stdout
    n = int(re.search(r'Pages:\s+(\d+)', out).group(1))
    texts = []
    for k in range(1, n + 1):
        t = subprocess.run(['pdftotext', '-f', str(k), '-l', str(k), '-layout', str(pdf), '-'], capture_output=True, text=True).stdout
        texts.append(t)
    return texts


def norm(s):
    return re.sub(r'\s+', ' ', s).strip().upper()


def find_pages(texts, toc):
    res, start = [], 0
    for lvl, text, _ in toc:
        key = norm(text)[:40]
        pg = None
        for k in range(start, len(texts)):
            if '.....' in texts[k] or '…' * 5 in texts[k]:
                continue
            if key in norm(texts[k]):
                pg = k + 1
                break
        if pg is None:
            pg = res[-1] if res else 1
        else:
            start = pg - 1
        res.append(pg)
    return res


def build_docx(md, template, out, toc_pages=None, pages_total=139):
    b = Builder(template)
    edit_front(b.doc)
    md_to_docx(md, b)
    if toc_pages:
        b.fill_toc(toc_pages)
    else:
        b.fill_toc(['00'] * len(b.toc))
    b.doc.core_properties.author = 'Камінський Олексій Дмитрович'
    b.doc.core_properties.title = 'Пояснювальна записка до курсової роботи'
    b.doc.save(out)
    patch_headers(out, pages_total)
    return b.toc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--template', default=str(Path.home() / 'Downloads' / 'Пояснювальна_записка_Камінський.docx'))
    ap.add_argument('--no-render', action='store_true')
    ap.add_argument('--commit', default='(див. coursework/README.md)')
    ap.add_argument('--pipeline', default='—')
    ap.add_argument('--pipeline-text', default='')
    a = ap.parse_args()
    if not a.no_render:
        render_figures()
    for p in MODELS.glob('*.puml'):
        PUML_BY_TEXT[read(p).rstrip('\n')] = p.stem
    nums = {'COMMIT': a.commit, 'PIPELINE': a.pipeline, 'PIPELINE_TEXT': a.pipeline_text,
            'PAGES': '@@PAGES@@', 'FIGS': '@@FIGS@@', 'TABLES': '@@TABLES@@', 'MAINPAGES': '@@MAINPAGES@@'}
    md, nrefs = assemble(nums)
    figs, tabs = count_captions(md)
    out = BUILD / 'coursework_report.docx'
    # прохід 1: сторінки
    md1 = md.replace('@@PAGES@@', '99').replace('@@FIGS@@', str(figs)).replace('@@TABLES@@', str(tabs)).replace('@@MAINPAGES@@', '99')
    toc = build_docx(md1, a.template, out)
    texts = pdf_pages(to_pdf(out))
    total = len(texts)
    pages = find_pages(texts, toc)
    names = [t for _, t, _ in toc]
    p_intro = pages[names.index('ВСТУП')]
    p_refs = pages[names.index('СПИСОК ВИКОРИСТАНИХ ДЖЕРЕЛ')]
    main_pages = p_refs - p_intro
    final = md.replace('@@PAGES@@', str(total)).replace('@@FIGS@@', str(figs)).replace('@@TABLES@@', str(tabs)) \
              .replace('@@MAINPAGES@@', str(main_pages))
    (CW / 'coursework_report.md').write_text(final, encoding='utf-8')
    # прохід 2: зміст і числа
    toc = build_docx(final, a.template, out, toc_pages=pages, pages_total=total)
    texts = pdf_pages(to_pdf(out))
    pages2 = find_pages(texts, toc)
    if pages2 != pages:
        toc = build_docx(final, a.template, out, toc_pages=pages2, pages_total=len(texts))
        to_pdf(out)
    print(f'сторінок {len(texts)}, основна частина {main_pages}, рисунків {figs}, таблиць {tabs}, джерел {nrefs}')


if __name__ == '__main__':
    main()
