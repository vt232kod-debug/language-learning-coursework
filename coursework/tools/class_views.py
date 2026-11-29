"""Генерує часткові види остаточної діаграми класів за пакетами (для читабельності рисунків).
Види не є окремими моделями: класи, атрибути й відношення беруться з lab02_classes.puml без змін.
Запуск: python3 -I coursework/tools/class_views.py"""
import re
from pathlib import Path

M = Path(__file__).resolve().parents[1] / 'models'
src = (M / 'lab02_classes.puml').read_text(encoding='utf-8').split('\n')

VIEWS = {
    'account_learning': ('акаунт і модуль навчання', {'account', 'learning'}),
    'materials_reference_sources': ('матеріали, спільні довідники й джерела', {'materials', 'reference', 'sources'}),
    'enums': ('перелічувані типи', {'common'}),
}

style, packages, rels, notes = [], {}, [], []
i = 0
while not src[i].startswith('package'):
    if not src[i].startswith("'") and src[i] != '@startuml':
        style.append(src[i])
    i += 1
cur = None
owner = {}
while i < len(src):
    ln = src[i]
    m = re.match(r'^package "[^"]*" as (\w+) \{', ln)
    if m:
        cur = m.group(1); packages[cur] = [ln]; depth = 1
        i += 1
        while depth:
            packages[cur].append(src[i])
            depth += src[i].count('{') - src[i].count('}')
            cm = re.match(r'^\s+(?:abstract class|class|interface|enum)\s+(\w+)', src[i])
            if cm:
                owner[cm.group(1)] = cur
            i += 1
        continue
    if ln.startswith('note'):
        block = [ln]
        if 'end note' not in ln and ':' not in ln.split(' of ')[-1]:
            while not src[i].startswith('end note'):
                i += 1; block.append(src[i])
        notes.append(block)
    elif re.match(r'^\w+\s.*(--|\.\.)', ln):
        rels.append(ln)
    i += 1

for key, (title, pk) in VIEWS.items():
    classes = {c for c, p in owner.items() if p in pk}
    out = ['@startuml',
           f"' Частковий вид остаточної діаграми класів: {title}.",
           "' Згенеровано coursework/tools/class_views.py з lab02_classes.puml; елементи без змін.",
           "' Камінський Олексій Дмитрович, група ВТ-23-2", *style]
    for p in packages:
        if p in pk:
            out += packages[p]
    for r in rels:
        ends = re.findall(r'^(\w+)|(\w+)(?:\s*:.*)?$', r)
        a = r.split()[0]
        b = re.sub(r'\s*:.*$', '', r).split()[-1]
        if a in classes and b in classes:
            out.append(r)
    for n in notes:
        target = re.search(r' of (\w+)', n[0])
        if target and target.group(1) in classes | pk:
            out += n
    out.append('@enduml')
    (M / f'lab02_classes_view_{key}.puml').write_text('\n'.join(out) + '\n', encoding='utf-8')
    print(key, len(classes))
