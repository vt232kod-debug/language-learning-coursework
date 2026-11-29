"""Переклад ідентифікаторів формальних моделей (Alloy, Z, VDM-SL) на латиницю за glossary.md."""
import re, sys
M = {
 # Alloy, спільне
 'Фаза':'Phase','Вчиться':'Learning','Повторення':'Review','Перевчається':'Relearning','Оцінка':'Grade',
 'ВідомеСлово':'KnownWord','ЗбереженеСлово':'SavedWord','СтанПовторення':'ReviewCard','Користувач':'User',
 'фаза':'phase','повторень':'repetitions','позначене':'marked','розписання':'schedule','відомі':'known',
 'Збережені':'Saved','Відомі':'Known','максСлів':'maxWords','Початок':'Init','Інв':'Inv',
 'додатиСлово':'addWord','новаДоВчиться':'newToLearning','новаДоПовторення':'newToReview','крок':'step',
 'дозволені':'allowed','вчитьсяВчиться':'learningLearning','вчитьсяДоПовторення':'learningToReview',
 'повторенняПовторення':'reviewReview','повторенняДоПеревчається':'reviewToRelearning',
 'перевчаєтьсяПеревчається':'relearningRelearning','перевчаєтьсяДоПовторення':'relearningToReview',
 'позначитиВідомим':'markKnown','видалити':'remove','нічогоНеСталося':'skip','відповідь':'answer',
 'крокСистеми':'systemStep','Траса':'Trace','ІнваріантЗберігається':'InvariantPreserved',
 'ПеревчаєтьсяЛишеПіслеПовторення':'RelearningOnlyAfterReview','ЛічильникНеМеншає':'CounterNeverDecreases',
 'можнаНова':'canNew','можнаВчиться':'canLearning','можнаПовторення':'canReview','можнаПеревчається':'canRelearning',
 'можнаВидалено':'canRemoved','повнийСценарій':'fullScenario','ціль':'goal','ВчитьсяЗавершується':'LearningTerminates',
 'Ф1':'F1','Ф2':'F2','ВчитьсяЗІФ1':'LearningTerminatesF1','ВчитьсяЗФ1Ф2':'LearningTerminatesF1F2',
 'новаДоВчитьсяМутант':'newToLearningMutant','крокМутанта':'mutantStep','МутантЗберігаєІнв':'MutantPreservesInv',
 'РозписанняНалежитьОдномуСлову':'ScheduleBelongsToOneWord','ВідомеСловоМаєНеБільшеОдногоВласника':'KnownWordAtMostOneOwner',
 'ПозначенеУнікальне':'MarkedInjective','ПовтореньНеМеншеОдного':'RepetitionsAtLeastOne','показатиСлово':'showWord',
 'словоБезРозписання':'wordWithoutSchedule','РозписанняНеДілиться':'ScheduleNotShared','ПовторенняДодатні':'RepetitionsPositive',
 'КожнеСловоМаєРозписання':'EveryWordHasSchedule','ПозначенеМаєВласника':'MarkedHasOwner',
 'с':'w','о':'g','в':'k','з':'src','до':'dst','р':'c','а':'a','б':'b','к':'u',
 # VDM-SL
 'МАКС_СЛІВ':'MAX_WORDS','IdСлова':'WordId','IdВідомого':'KnownId','Лічильник':'Counter','н':'n',
 'Словник':'Dictionary','збережені':'saved','зб':'sv','ф':'ph','пов':'rep','від':'kn','поз':'mk',
 'початковаФаза':'initialPhase','наступнаФаза':'nextPhase','залишилосьМісць':'remainingSlots','м':'m',
 'ДодатиСлово':'AddWord','ЗастосуватиВідповідь':'ApplyAnswer','ПозначитиВідомим':'MarkKnown',
}
def latinize(text, extra=None):
    m = dict(M, **(extra or {}))
    keys = sorted(m, key=len, reverse=True)
    pat = re.compile(r'(?<![\wʼ])(' + '|'.join(map(re.escape, keys)) + r')(?![\wʼ])')
    return pat.sub(lambda x: m[x.group(1)], text)
if __name__ == '__main__':
    src, dst = sys.argv[1:3]
    body = open(src, encoding='utf8').read()
    # коментарі (рядки, що починаються з //, --) не перекладаємо
    out = []
    for line in body.split('\n'):
        s = line.lstrip()
        if s.startswith('//') or s.startswith('--'):
            out.append(line)
        else:
            code, sep, com = line.partition(' //')
            if not sep: code, sep, com = line.partition(' --')
            out.append(latinize(code) + sep + com)
    open(dst, 'w', encoding='utf8').write('\n'.join(out))
