// Остаточна статична модель Alloy (курсова робота, МАПЗ). Походить з ЛР8, частина А.
// Сутності: SavedWord, ReviewCard, KnownWord, User; фази – стани діаграми станів ReviewCard.
// Стан New не є значенням Phase: це слово без розписання. Ідентифікатори – glossary.md.
// Камінський Олексій Дмитрович, група ВТ-23-2

abstract sig Phase {}
one sig Learning, Review, Relearning extends Phase {}

sig ReviewCard {
  phase: one Phase,
  repetitions: one Int
}

sig KnownWord {}

sig SavedWord {
  schedule: lone ReviewCard,
  marked: lone KnownWord
}

sig User {
  known: set KnownWord
}

// Композиція: кожне розписання належить рівно одному слову (з боку цілого «1»).
fact ScheduleBelongsToOneWord { all c: ReviewCard | one schedule.c }

// Запис відомого слова має не більше одного власника (0..1 з боку користувача, Лаб. 2).
fact KnownWordAtMostOneOwner { all k: KnownWord | lone known.k }

// Часткова ін'єкція Лаб. 7: різні слова не ділять один запис.
fact MarkedInjective { all k: KnownWord | lone marked.k }

// Бізнес-правило Лаб. 7: лічильник повторень не менший за 1.
fact RepetitionsAtLeastOne { all c: ReviewCard | gte[c.repetitions, 1] }

pred showWord {
  some w: SavedWord | some w.schedule and some w.marked
  some SavedWord.schedule
}
run showWord for 3 but 5 Int expect 1

pred wordWithoutSchedule {
  some w: SavedWord | no w.schedule
  some u: User | some u.known
}
run wordWithoutSchedule for 3 but 5 Int expect 1

assert ScheduleNotShared {
  all disj a, b: SavedWord | no (a.schedule & b.schedule)
}
check ScheduleNotShared for 4 but 5 Int expect 0

assert RepetitionsPositive {
  all w: SavedWord | some w.schedule implies gte[w.schedule.repetitions, 1]
}
check RepetitionsPositive for 4 but 5 Int expect 0

// Хибне твердження: у моделі є слова без розписання («Нова»).
assert EveryWordHasSchedule { all w: SavedWord | some w.schedule }
check EveryWordHasSchedule for 3 but 5 Int expect 1

// Хибне твердження: запис відомого слова може не мати власника (відмітка до входу, 0..1).
assert MarkedHasOwner { all k: SavedWord.marked | some known.k }
check MarkedHasOwner for 3 but 5 Int expect 1
