import { beforeEach, describe, expect, it } from "vitest";
import bank from "../data/quizBank.json";
import { QUIZ_SIZE, QuizQuestion, loadSet, newShuffledSet, saveSet } from "../pages/QuizPageRender/quizSet";

const topics = bank as Record<string, { title: string; questions: QuizQuestion[] }>;

describe("quiz bank", () => {
  it("has 7 topics with 50 questions each, exactly one right answer, 4 distinct options", () => {
    expect(Object.keys(topics)).toHaveLength(7);
    for (const t of Object.values(topics)) {
      expect(t.questions).toHaveLength(50);
      expect(new Set(t.questions.map((q) => q.id)).size).toBe(50);
      for (const q of t.questions) {
        expect(q.options.filter((o) => o.isCorrect)).toHaveLength(1);
        expect(new Set(q.options.map((o) => o.answerText)).size).toBe(4);
      }
    }
  });
});

describe("10 at a time, same 10 until shuffled", () => {
  const qs = topics["1"].questions;
  beforeEach(() => localStorage.clear());

  it("first visit gives the first 10", () => {
    expect(loadSet("1", qs)).toEqual(qs.slice(0, QUIZ_SIZE).map((q) => q.id));
  });

  it("gives the same 10 again on the next visit", () => {
    const a = loadSet("1", qs);
    expect(loadSet("1", qs)).toEqual(a);
  });

  it("shuffle gives 10 new questions and they are remembered", () => {
    const first = loadSet("1", qs);
    const next = newShuffledSet(qs, first);
    expect(next).toHaveLength(QUIZ_SIZE);
    expect(new Set(next).size).toBe(QUIZ_SIZE);
    expect(next.some((id) => first.includes(id))).toBe(false); // 40 unseen are available
    saveSet("1", next);
    expect(loadSet("1", qs)).toEqual(next);
  });

  it("ignores a corrupt saved set", () => {
    localStorage.setItem("kalikemate-quiz-set-1", "not json");
    expect(loadSet("1", qs)).toHaveLength(QUIZ_SIZE);
    localStorage.setItem("kalikemate-quiz-set-1", JSON.stringify(["nope"]));
    expect(loadSet("1", qs)[0]).toBe(qs[0].id);
  });
});
