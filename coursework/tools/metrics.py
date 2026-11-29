"""Метрики остаточної діаграми класів (WMC, DIT, NOC, CBO) за правилами ЛР9.
Запуск: python3 -I coursework/tools/metrics.py"""
import re, os
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models") + "/"
src = open(R + "lab02_classes.puml", encoding="utf-8").read().split("\n")
classes, kind, rels, cur = {}, {}, [], None
for ln in src:
    s = ln.strip()
    if s.startswith("'"):
        continue
    m = re.match(r'^\s+(abstract class|class|interface|enum)\s+(\S+)\s*\{', ln)
    if m:
        cur = m.group(2); kind[cur] = m.group(1)
        if kind[cur] != 'enum':
            classes[cur] = []
        continue
    if cur and s == "}":
        cur = None; continue
    if cur:
        if kind[cur] == 'enum' or s.startswith("..") or "{field}" in s:
            continue
        m = re.match(r'^[+\-#~]\s*(?:\{\w+\}\s*)?([^\s:(]+)\((.*)', s)
        if m:
            classes[cur].append((m.group(1), m.group(2)))
        continue
    m = re.match(r'^(\S+)\s+(?:"[^"]*"\s+)?(<\|--|<\|\.\.|\*--|o--|--|\.\.>|-->)\s+(?:"[^"]*"\s+)?(\S+)', ln)
    if m and m.group(1) in classes and m.group(3) in classes:
        rels.append((m.group(1), m.group(2), m.group(3)))
names = list(classes)
dit = {c: 0 for c in names}; noc = {c: 0 for c in names}; cbo = {c: set() for c in names}
for a, t, b in rels:
    if t == "<|--":
        dit[b] += 1; noc[a] += 1
    elif t == "<|..":
        noc[a] += 1
    else:
        cbo[a].add(b); cbo[b].add(a)
for c, ms in classes.items():
    for n, rest in ms:
        for o in names:
            if o != c and re.search(r'(?<!\w)' + re.escape(o) + r'(?!\w)', rest):
                cbo[c].add(o); cbo[o].add(c)
print("| Клас | WMC | DIT | NOC | CBO |\n|---|---|---|---|---|")
for c in names:
    tag = " (інтерфейс)" if kind[c] == "interface" else (" (абстрактний)" if kind[c].startswith("abs") else "")
    print(f"| `{c}`{tag} | {len(classes[c])} | {dit[c]} | {noc[c]} | {len(cbo[c])} |")
w = [len(classes[c]) for c in names]
print(f"\nкласів та інтерфейсів: {len(names)}; сума WMC {sum(w)}; середнє {sum(w)/len(w):.2f}; "
      f"max CBO {max(names, key=lambda c: len(cbo[c]))} = {max(len(cbo[c]) for c in names)}")
print("CBO", {c: sorted(cbo[c]) for c in ('User', 'SavedWord', 'Dictionary', 'ReviewCard')})
