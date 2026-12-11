// "Kanglish" (Baraha-style) transliteration: type Kannada using English letters.
//   namaskaara -> ನಮಸ್ಕಾರ   kannaDa -> ಕನ್ನಡ   muddrisi -> ಮುದ್ದ್ರಿಸಿ   vEriyabal -> ವೇರಿಯಬಲ್
// Capital letters mean the "heavier" sound: T D N L (ಟ ಡ ಣ ಳ), Sh (ಷ), aa = A, ee = I ...
// Text inside { } is kept in English, e.g. "{a} mattu {b}" -> "a ಮತ್ತು b".

const VOWELS: [string, string, string][] = [
  // [latin, independent vowel, vowel sign after a consonant]
  ["aa", "ಆ", "ಾ"], ["A", "ಆ", "ಾ"],
  ["ai", "ಐ", "ೈ"], ["au", "ಔ", "ೌ"], ["ou", "ಔ", "ೌ"],
  ["ii", "ಈ", "ೀ"], ["ee", "ಈ", "ೀ"], ["I", "ಈ", "ೀ"],
  ["uu", "ಊ", "ೂ"], ["oo", "ಊ", "ೂ"], ["U", "ಊ", "ೂ"],
  ["Ru", "ಋ", "ೃ"],
  ["E", "ಏ", "ೇ"], ["ae", "ಏ", "ೇ"], ["O", "ಓ", "ೋ"],
  ["a", "ಅ", ""], ["i", "ಇ", "ಿ"], ["u", "ಉ", "ು"], ["e", "ಎ", "ೆ"], ["o", "ಒ", "ೊ"],
];

const CONSONANTS: [string, string][] = [
  ["ksh", "ಕ್ಷ"], ["kSh", "ಕ್ಷ"], ["jn", "ಜ್ಞ"], ["kh", "ಖ"], ["gh", "ಘ"], ["~g", "ಙ"], ["chh", "ಛ"], ["Ch", "ಛ"], ["ch", "ಚ"], ["jh", "ಝ"], ["~j", "ಞ"],
  ["Th", "ಠ"], ["Dh", "ಢ"], ["th", "ಥ"], ["dh", "ಧ"], ["ph", "ಫ"], ["bh", "ಭ"],
  ["Sh", "ಷ"], ["sh", "ಶ"], ["S", "ಶ"],
  ["k", "ಕ"], ["g", "ಗ"], ["c", "ಚ"], ["j", "ಜ"], ["T", "ಟ"], ["D", "ಡ"], ["N", "ಣ"],
  ["t", "ತ"], ["d", "ದ"], ["n", "ನ"], ["p", "ಪ"], ["f", "ಫ"], ["b", "ಬ"], ["m", "ಮ"],
  ["y", "ಯ"], ["r", "ರ"], ["l", "ಲ"], ["v", "ವ"], ["w", "ವ"], ["s", "ಸ"], ["h", "ಹ"], ["L", "ಳ"],
  ["z", "ಜ಼"], ["q", "ಕ"], ["x", "ಕ್ಷ"],
];

const VIRAMA = "್";
const DIGITS = "೦೧೨೩೪೫೬೭೮೯";

function matchAt(text: string, i: number, table: [string, ...string[]][]) {
  for (const row of table) {
    if (text.startsWith(row[0], i)) return row;
  }
  return null;
}

/** Transliterate one run of Latin text. kannadaDigits=false keeps 0-9 as they are. */
export function kanglishToKannada(text: string, kannadaDigits = false): string {
  let out = "";
  let i = 0;
  let afterConsonant = false; // the last thing written is a consonant still waiting for its vowel
  while (i < text.length) {
    // {english} is kept as typed
    if (text[i] === "{") {
      const end = text.indexOf("}", i + 1);
      if (end !== -1) {
        if (afterConsonant) out += VIRAMA;
        afterConsonant = false;
        out += text.slice(i + 1, end);
        i = end + 1;
        continue;
      }
    }
    // anusvara / visarga
    if (text[i] === "M" || (text[i] === "H" && !afterConsonant)) {
      if (afterConsonant) out += VIRAMA;
      out += text[i] === "M" ? "ಂ" : "ಃ";
      afterConsonant = false;
      i += 1;
      continue;
    }
    const v = matchAt(text, i, VOWELS);
    if (v) {
      out += afterConsonant ? v[2] : v[1];
      afterConsonant = false;
      i += v[0].length;
      continue;
    }
    const c = matchAt(text, i, CONSONANTS);
    // 'm' before p/b and 'n' before k/g/ch/j/T/D/t/d are written as ಂ (emba -> ಎಂಬ, anta -> ಅಂತ)
    if (c && !afterConsonant && (c[0] === "m" || c[0] === "n")) {
      const rest = text.slice(i + 1);
      const nasal = c[0] === "m" ? /^(p|b)/.test(rest) : /^(k|g|c|j|T|D|t|d)/.test(rest);
      if (nasal && out.length > 0) {
        out += "ಂ";
        i += 1;
        continue;
      }
    }
    if (c) {
      if (afterConsonant) out += VIRAMA; // consonant cluster: ಸ್ಕ
      out += c[1];
      afterConsonant = true;
      i += c[0].length;
      continue;
    }
    // anything else (space, digits, punctuation)
    if (afterConsonant) out += VIRAMA;
    afterConsonant = false;
    const ch = text[i];
    out += kannadaDigits && ch >= "0" && ch <= "9" ? DIGITS[Number(ch)] : ch;
    i += 1;
  }
  if (afterConsonant) out += VIRAMA;
  return out;
}

/** Key guide shown under the Kanglish box. */
export const KANGLISH_HELP: [string, string][] = [
  ["a aa i ee u oo", "ಅ ಆ ಇ ಈ ಉ ಊ"],
  ["e E ai o O au", "ಎ ಏ ಐ ಒ ಓ ಔ"],
  ["ka kha ga gha", "ಕ ಖ ಗ ಘ"],
  ["cha ja", "ಚ ಜ"],
  ["Ta Da Na (capital)", "ಟ ಡ ಣ"],
  ["ta tha da dha na", "ತ ಥ ದ ಧ ನ"],
  ["pa ba bha ma", "ಪ ಬ ಭ ಮ"],
  ["ya ra la va", "ಯ ರ ಲ ವ"],
  ["sha Sha sa ha La", "ಶ ಷ ಸ ಹ ಳ"],
  ["M  H", "ಂ  ಃ"],
  ["{a}", "a (ಇಂಗ್ಲಿಷ್‌ನಲ್ಲೇ ಉಳಿಯುತ್ತದೆ)"],
];
