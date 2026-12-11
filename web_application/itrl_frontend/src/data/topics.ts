// The 7 core topics of the course. Each has PDF notes (public/tutorials_pdf), a 50-question
// quiz bank (10 asked at a time), and — for topics 1-6 — Kannada practice questions.
export interface Topic {
  id: number;
  title: string; // Kannada (same words as the original Tutorials page)
  english: string;
  icon: string;
  pdf: string;
  blurb: string;
  practice: boolean;
  snippet: string; // a one-line taste of the topic, shown on cards
}

export const TOPICS: Topic[] = [
  { id: 1, title: "ಮುದ್ರಿಸಿ ಹೇಳಿಕೆ", english: "Print statement", icon: "🖨️", pdf: "print.pdf", practice: true,
    blurb: "ಪರದೆಯ ಮೇಲೆ ಪಠ್ಯ ಮತ್ತು ಸಂಖ್ಯೆಗಳನ್ನು ತೋರಿಸುವುದು.", snippet: 'print("ನಮಸ್ಕಾರ")' },
  { id: 2, title: "ಡೇಟಾಟೈಪ್", english: "Data types", icon: "🔢", pdf: "datatypes.pdf", practice: true,
    blurb: "int, float, str, bool — ಮೌಲ್ಯಗಳ ಪ್ರಕಾರಗಳು.", snippet: "type(3.5)" },
  { id: 3, title: "ವೇರಿಯಬಲ್", english: "Variables", icon: "📦", pdf: "variables.pdf", practice: true,
    blurb: "ಮೌಲ್ಯಗಳನ್ನು ಹೆಸರಿನ ಪೆಟ್ಟಿಗೆಯಲ್ಲಿ ಇಡುವುದು.", snippet: "age = 15" },
  { id: 4, title: "ನಿರ್ವಾಹಕಗಳು", english: "Operators", icon: "➗", pdf: "operators.pdf", practice: true,
    blurb: "+ − × ÷, ಹೋಲಿಕೆ ಮತ್ತು ತಾರ್ಕಿಕ ನಿರ್ವಾಹಕಗಳು.", snippet: "a % 2 == 0" },
  { id: 5, title: "ಷರತ್ತುಬದ್ಧ ಹೇಳಿಕೆಗಳು", english: "Conditional statements", icon: "🔀", pdf: "conditional.pdf", practice: true,
    blurb: "if, elif, else ನಿಂದ ನಿರ್ಧಾರ ತೆಗೆದುಕೊಳ್ಳುವುದು.", snippet: "if marks >= 35:" },
  { id: 6, title: "ಲೂಪ್ ಹೇಳಿಕೆಗಳು", english: "Loop statements", icon: "🔁", pdf: "loops.pdf", practice: true,
    blurb: "for ಮತ್ತು while ನಿಂದ ಕೆಲಸವನ್ನು ಪುನರಾವರ್ತಿಸುವುದು.", snippet: "for i in range(5):" },
  { id: 7, title: "ದೋಷ ಪ್ರಕಾರಗಳು", english: "Error types", icon: "🐞", pdf: "error handling.pdf", practice: false,
    blurb: "SyntaxError, NameError... ದೋಷ ಓದಿ ಸರಿಪಡಿಸುವುದು.", snippet: "NameError: name 'x'..." },
];

export const pdfUrl = (t: Topic) => `/tutorials_pdf/${encodeURIComponent(t.pdf)}`;
