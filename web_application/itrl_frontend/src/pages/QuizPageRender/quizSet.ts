// Which 10 questions a student sees. Kept separate from the page so it can be unit-tested.
export const QUIZ_SIZE = 10;

export interface QuizQuestion {
  id: string;
  question: string;
  code?: string;
  options: { answerText: string; isCorrect: boolean }[];
}

const key = (topic: string) => `kalikemate-quiz-set-${topic}`;

/** The saved set for a topic, or the first 10 of the bank the first time. */
export function loadSet(topic: string, bank: QuizQuestion[]): string[] {
  try {
    const raw = localStorage.getItem(key(topic));
    if (raw) {
      const ids = JSON.parse(raw) as string[];
      const known = new Set(bank.map((q) => q.id));
      if (Array.isArray(ids) && ids.length === Math.min(QUIZ_SIZE, bank.length) && ids.every((id) => known.has(id))) {
        return ids;
      }
    }
  } catch {
    /* localStorage blocked or corrupt: fall through to the default set */
  }
  return bank.slice(0, QUIZ_SIZE).map((q) => q.id);
}

export function saveSet(topic: string, ids: string[]): void {
  try {
    localStorage.setItem(key(topic), JSON.stringify(ids));
  } catch {
    /* ignore */
  }
}

/** A new random 10, preferring questions that were not in the current set. */
export function newShuffledSet(bank: QuizQuestion[], current: string[], random: () => number = Math.random): string[] {
  const shuffle = <T,>(arr: T[]): T[] => {
    const a = [...arr];
    for (let i = a.length - 1; i > 0; i--) {
      const j = Math.floor(random() * (i + 1));
      [a[i], a[j]] = [a[j], a[i]];
    }
    return a;
  };
  const cur = new Set(current);
  const fresh = shuffle(bank.filter((q) => !cur.has(q.id)).map((q) => q.id));
  const old = shuffle(bank.filter((q) => cur.has(q.id)).map((q) => q.id));
  return [...fresh, ...old].slice(0, Math.min(QUIZ_SIZE, bank.length));
}
