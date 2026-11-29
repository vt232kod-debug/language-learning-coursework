# Курсова робота: пакет моделей, записка, збирання

**Тема:** Вебсервіс і браузерне розширення для вивчення іноземних мов на основі контенту користувача
**Студент:** Камінський Олексій Дмитрович, ВТ-23-2 · **Керівник:** ст. викладач кафедри ІПЗ Власенко О. В.

| Що | Де |
|---|---|
| Пояснювальна записка (джерело) | `coursework_report.md` |
| Остаточні моделі | `models/` (24 моделі й 5 часткових видів) |
| Словник моделі | `../glossary.md` |
| PDF записки, DOCX, презентація | `build/coursework_report.pdf`, `build/coursework_report.docx`, `build/presentation.pdf` |
| Журнали перевірок (VDMJ, Alloy, локальний прогін конвеєра) | `build/verification/` |
| Рисунки, відрендерені з `models/` | `build/fig/` |
| Лабораторні роботи 1–11 (у вигляді здачі) | https://github.com/vt232kod-debug/software-modeling |
| Код, тести, Docker, конвеєр | https://git.ztu.edu.ua/vt232_kod/mapz-lab11, гілка `main`, коміт `724176c`, конвеєр #9940 (build, test, deploy зелені) |

`models/` проєкту коду збігається з `coursework/models/` (скрипт `tools/sync_models.sh`).

## Як зібрати PDF

Потрібні PlantUML, Java 21, Google Chrome (рендер BPMN через bpmn-js), LibreOffice і Python із пакетами `python-docx`, `Pillow`, `lxml`.

```bash
python3 tools/class_views.py          # часткові види діаграми класів
MAPZ_CODE=<клон mapz-lab11> python tools/build_report.py --template <шаблон пояснювальної записки .docx>
```

Скрипт рендерить рисунки з `models/*.puml` і `models/*.bpmn` у `build/fig/`, збирає `coursework_report.md` із частин `tools/src/r*.md` (блоки `plantuml` вставляються дослівно з файлів моделей), будує DOCX на шаблоні кафедри (титул, завдання, рамки) і PDF через LibreOffice. Презентація: `tools/presentation.html` друкується в `build/presentation.pdf` через Chrome.

## Перевірки

```bash
java -jar vdmj-4.7.0.jar -vdmsl models/lab07_spec.vdmsl
java -jar org.alloytools.alloy.dist.jar exec -f -c '*' -t text models/lab08_static.als
java -jar org.alloytools.alloy.dist.jar exec -f -c '*' -t text models/lab08_dynamic.als
python3 tools/metrics.py
```

## Підпис

`build/coursework_report.pdf` підписується КЕП студента у форматі `.p7s` (окремий файл `build/coursework_report.pdf.p7s`). Після підпису PDF не змінюється.

## Відео захисту

Посилання буде додано після запису.
