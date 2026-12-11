import { describe, expect, it } from "vitest";
import { kanglishToKannada } from "../utils/kanglish";

describe("Kanglish -> Kannada", () => {
  const cases: [string, string][] = [
    ["namaskaara", "ನಮಸ್ಕಾರ"],
    ["kannaDa", "ಕನ್ನಡ"],
    ["mudrisi", "ಮುದ್ರಿಸಿ"],
    ["vEriyabal", "ವೇರಿಯಬಲ್"],
    ["phalitaaMsha", "ಫಲಿತಾಂಶ"],
    ["emba", "ಎಂಬ"],
    ["amma", "ಅಮ್ಮ"],
    ["aksharagaLu", "ಅಕ್ಷರಗಳು"],
    ["oMdu vELe", "ಒಂದು ವೇಳೆ"],
    ["saMkhye", "ಸಂಖ್ಯೆ"],
    ["sankhye", "ಸಂಖ್ಯೆ"],
  ];
  it.each(cases)("%s -> %s", (latin, kn) => {
    expect(kanglishToKannada(latin)).toBe(kn);
  });

  it("keeps {braced} text in English (variable names)", () => {
    expect(kanglishToKannada("{a} mattu {b} na mottavannu mudrisi")).toBe("a ಮತ್ತು b ನ ಮೊತ್ತವನ್ನು ಮುದ್ರಿಸಿ");
  });

  it("keeps digits and punctuation", () => {
    expect(kanglishToKannada("1 riMda 10 ravarege")).toBe("1 ರಿಂದ 10 ರವರೆಗೆ");
    expect(kanglishToKannada("5", true)).toBe("೫");
  });

  it("puts a virama on a final consonant", () => {
    expect(kanglishToKannada("iMglish")).toBe("ಇಂಗ್ಲಿಶ್");
  });
});
