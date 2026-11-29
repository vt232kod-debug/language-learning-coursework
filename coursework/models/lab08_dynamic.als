// Остаточна динамічна модель Alloy 6 (курсова робота, МАПЗ). Походить з ЛР8, частина Б.
// Переходи й оцінки – діаграма станів ReviewCard (T0-T12); інваріант – схема Dictionary (Z).
// New – слово з Saved без запису в phase. Waiting/Due (час), Postponed і H не моделюються.
// Ліміт 100 слів є передумовою addWord, а не інваріантом.
// Камінський Олексій Дмитрович, група ВТ-23-2

abstract sig Phase {}
one sig Learning, Review, Relearning extends Phase {}
abstract sig Grade {}
one sig AGAIN, HARD, GOOD, EASY extends Grade {}

sig KnownWord {}
sig SavedWord {
  var phase: lone Phase,
  var repetitions: lone Int,
  var marked: lone KnownWord
}
var sig Saved in SavedWord {}
var sig Known in KnownWord {}

fun maxWords: Int { 100 }

pred Init {
  no Saved and no Known
  no phase and no repetitions and no marked
}

// Інваріант зі схеми Словник (Лаб. 7), шість умов.
pred Inv {
  phase.Phase in Saved
  repetitions.Int = phase.Phase
  all w: SavedWord | some w.repetitions implies gte[w.repetitions, 1]
  marked.KnownWord in Saved
  SavedWord.marked in Known
  all k: KnownWord | lone marked.k
}

// Операція 1: додати слово (початковий перехід [*] -> Нова).
pred addWord[w: SavedWord] {
  w not in Saved
  lt[#Saved, maxWords]
  Saved' = Saved + w
  Known' = Known
  phase' = phase and repetitions' = repetitions and marked' = marked
}

// Операції 2-3: Нова -> Вчиться, Нова -> Повторення.
pred newToLearning[w: SavedWord, g: Grade] {
  w in Saved and no w.phase
  g in AGAIN + HARD
  phase' = phase + w -> Learning
  repetitions' = repetitions + w -> 1
  Saved' = Saved and Known' = Known and marked' = marked
}
pred newToReview[w: SavedWord, g: Grade] {
  w in Saved and no w.phase
  g in GOOD + EASY
  phase' = phase + w -> Review
  repetitions' = repetitions + w -> 1
  Saved' = Saved and Known' = Known and marked' = marked
}

// Спільна постумова відповіді для слова з фазою: нова фаза, лічильник +1, решта без змін.
pred step[w: SavedWord, src: Phase, dst: Phase, allowed: set Grade, g: Grade] {
  w in Saved and w.phase = src
  g in allowed
  phase' = (phase - w -> src) + w -> dst
  repetitions' = (repetitions - w -> Int) + w -> plus[w.repetitions, 1]
  Saved' = Saved and Known' = Known and marked' = marked
}
// Операції 4-9: решта переходів діаграми Лаб. 5.
pred learningLearning[w: SavedWord, g: Grade]            { step[w, Learning, Learning, AGAIN + HARD, g] }
pred learningToReview[w: SavedWord, g: Grade]       { step[w, Learning, Review, GOOD + EASY, g] }
pred reviewReview[w: SavedWord, g: Grade]      { step[w, Review, Review, HARD + GOOD + EASY, g] }
pred reviewToRelearning[w: SavedWord, g: Grade]  { step[w, Review, Relearning, AGAIN, g] }
pred relearningRelearning[w: SavedWord, g: Grade]  { step[w, Relearning, Relearning, AGAIN + HARD, g] }
pred relearningToReview[w: SavedWord, g: Grade]  { step[w, Relearning, Review, GOOD + EASY, g] }

// Операція 10: внутрішній перехід позначитиВідомим().
pred markKnown[w: SavedWord, k: KnownWord] {
  w in Saved and no w.marked
  k not in Known
  Known' = Known + k
  marked' = marked + w -> k
  Saved' = Saved and phase' = phase and repetitions' = repetitions
}

// Операція 11: видалити() до кінцевого стану; ВідомеСлово лишається (Лаб. 7).
pred remove[w: SavedWord] {
  w in Saved
  Saved' = Saved - w
  phase' = phase - w -> Phase
  repetitions' = repetitions - w -> Int
  marked' = marked - w -> KnownWord
  Known' = Known
}

pred skip {
  Saved' = Saved and Known' = Known
  phase' = phase and repetitions' = repetitions and marked' = marked
}

pred answer[w: SavedWord, g: Grade] {
  newToLearning[w, g] or newToReview[w, g] or learningLearning[w, g] or learningToReview[w, g]
  or reviewReview[w, g] or reviewToRelearning[w, g]
  or relearningRelearning[w, g] or relearningToReview[w, g]
}

pred systemStep {
  skip
  or (some w: SavedWord | addWord[w] or remove[w]
        or (some g: Grade | answer[w, g])
        or (some k: KnownWord | markKnown[w, k]))
}

pred Trace { Init and always systemStep }

// ---- Безпека ----
assert InvariantPreserved { Trace implies always Inv }
check InvariantPreserved for 2 but 8 Int, 1.. 6 steps expect 0

assert RelearningOnlyAfterReview {
  Trace implies always (all w: SavedWord | w.phase = Relearning implies once w.phase = Review)
}
check RelearningOnlyAfterReview for 3 but 8 Int, 1.. 8 steps expect 0

assert CounterNeverDecreases {
  Trace implies always (all w: SavedWord | (w in Saved and w in Saved') implies gte[w.repetitions', w.repetitions])
}
check CounterNeverDecreases for 2 but 8 Int, 1.. 6 steps expect 0

// ---- Досяжність ----
pred canNew        { Trace and eventually (some w: Saved | no w.phase) }
pred canLearning     { Trace and eventually (some SavedWord.phase & Learning) }
pred canReview  { Trace and eventually (some phase.Review) }
pred canRelearning { Trace and eventually (some phase.Relearning) }
pred canRemoved    { Trace and eventually (some w: SavedWord | w not in Saved and once w in Saved) }
run canNew for 2 but 8 Int, 1.. 8 steps expect 1
run canLearning for 2 but 8 Int, 1.. 8 steps expect 1
run canReview for 2 but 8 Int, 1.. 8 steps expect 1
run canRelearning for 2 but 8 Int, 1.. 8 steps expect 1
run canRemoved for 2 but 8 Int, 1.. 8 steps expect 1

// Повний сценарій: Нова, Вчиться, Повторення, Перевчається, Повторення, видалення.
pred fullScenario {
  Trace
  some w: SavedWord |
    eventually (w.phase = Learning and eventually (w.phase = Review
      and eventually (w.phase = Relearning and eventually (w.phase = Review
        and eventually w not in Saved))))
}
run fullScenario for 1 but 8 Int, 1.. 8 steps expect 1

// ---- Живучість ----
// Слово у фазі «Вчиться» колись стане «Повторення» або буде видалене.
pred goal[w: SavedWord] { w.phase = Review or w not in Saved }

assert LearningTerminates {
  Trace implies always (all w: SavedWord | w.phase = Learning implies eventually goal[w])
}
check LearningTerminates for 2 but 8 Int, 1.. 8 steps expect 1

// Ф1: користувач не покидає слово назавжди (відповідь або видалення колись станеться).
pred F1 { all w: SavedWord | always (w.phase = Learning implies
  eventually ((some g: Grade | answer[w, g]) or remove[w])) }
assert LearningTerminatesF1 { (Trace and F1) implies always (all w: SavedWord | w.phase = Learning implies eventually goal[w]) }
// У межах аналізу достатньо Ф1: лічильник повторень лише зростає, а Int скінченний,
// тому траса з нескінченними відповідями AGAIN або HARD неможлива (артефакт межі Int).
check LearningTerminatesF1 for 2 but 8 Int, 1.. 8 steps expect 0

// Ф2 потрібна, коли лічильник необмежений (реальна система): серед відповідей на слово у «Вчиться» колись трапляється GOOD або EASY (або слово видалено).
pred F2 { all w: SavedWord | always (w.phase = Learning implies
  eventually ((some g: GOOD + EASY | answer[w, g]) or remove[w])) }
assert LearningTerminatesF1F2 { (Trace and F1 and F2) implies always (all w: SavedWord | w.phase = Learning implies eventually goal[w]) }
check LearningTerminatesF1F2 for 2 but 8 Int, 1.. 8 steps expect 0

// ---- Мутаційний експеримент ----
// Операція новаДоВчитьсяМутант: прибрано умову «с in Збережені» з передумови.
pred newToLearningMutant[w: SavedWord, g: Grade] {
  // с in Збережені  (закоментовано)
  no w.phase
  g in AGAIN + HARD
  phase' = phase + w -> Learning
  repetitions' = repetitions + w -> 1
  Saved' = Saved and Known' = Known and marked' = marked
}
pred mutantStep {
  skip
  or (some w: SavedWord | addWord[w] or remove[w]
        or (some g: Grade | answer[w, g] or newToLearningMutant[w, g])
        or (some k: KnownWord | markKnown[w, k]))
}
assert MutantPreservesInv { (Init and always mutantStep) implies always Inv }
check MutantPreservesInv for 2 but 8 Int, 1.. 8 steps expect 1
