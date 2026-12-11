"""Automated tests.  Run:  python manage.py test itrl_wapp

These tests never need the internet: Google Translate is switched off, so the offline
Kannada translator is what gets tested. The 900 MB CodeT5 model is also switched off here
(it is tested separately by eval_model_only.py).
"""
import json
import os
from unittest import mock

os.environ["ITRL_DISABLE_MODEL"] = "1"

from django.test import SimpleTestCase  # noqa: E402

from . import codegen, offline_kannada, translation  # noqa: E402
from .error_classifier import classify_error_hybrid  # noqa: E402
from .code_quality import predict_code_quality  # noqa: E402

NO_INTERNET = mock.patch.object(translation, "_google", return_value=None)


class RuleEngineTests(SimpleTestCase):
    """English sentence -> Python (the cases from the original bug report are first)."""

    cases = [
        ("print hello", "", 'print("hello")'),
        ("Take x from the user", "", 'x = input("Enter x: ")'),
        ("Take integer input for a from the user", "", 'a = int(input("Enter a: "))'),
        ("Add a and d and store it in result", "", "result = a + d"),
        ("Print the result", "result = a + d", "print(result)"),
        ('Print "Hello World"', "", 'print("Hello World")'),
        ("If n is greater than 0", "", "if n > 0:"),
        ("Else if n is less than 0", "", "elif n < 0:"),
        ("Otherwise print negative", "", 'else:\n    print("negative")'),
        ("For i from 1 to 10", "", "for i in range(1, 11):"),
        ("While n is greater than zero", "", "while n > 0:"),
        ("Repeat 5 times", "", "for i in range(5):"),
        ("Multiply a by 2", "", "a *= 2"),
        ("Find the largest of a, b and c and store it in big", "", "big = max(a, b, c)"),
        ("Add k to marks list", "", "marks.append(k)"),
    ]

    def test_cases(self):
        for text, ctx, want in self.cases:
            with self.subTest(text=text):
                self.assertEqual(codegen.generate_code(text, ctx, use_model=False)["code"], want)

    def test_unknown_sentence_falls_back_to_comment(self):
        res = codegen.generate_code("make me a sandwich please", use_model=False)
        self.assertIn(res["source"], {"fallback", "dataset"})

    def test_strings_keep_their_case(self):
        # the frontend used to lower-case the whole line, breaking "Hello"
        self.assertEqual(codegen.generate_code('Print "Hello KalikeMate"', use_model=False)["code"],
                         'print("Hello KalikeMate")')


class TranslationTests(SimpleTestCase):
    def test_variables_are_protected(self):
        protected, mapping = translation.protect_variables("ವೇರಿಯಬಲ್ ಎ ಗೆ 5 ನಿಯೋಜಿಸಿ")
        self.assertIn("VAR_A", protected)
        self.assertEqual(translation.restore_variables("Assign 5 to VAR_A", mapping), "Assign 5 to a")

    def test_quoted_text_is_not_translated(self):
        protected, mapping = translation.protect_variables('"ನಮಸ್ಕಾರ" ಎಂದು ಮುದ್ರಿಸಿ')
        self.assertNotIn("ನಮಸ್ಕಾರ", protected)
        self.assertIn('"ನಮಸ್ಕಾರ"', translation.restore_variables("Print QSTR0", mapping))

    def test_english_input_passes_through(self):
        self.assertEqual(translation.kannada_to_english("print a")[1], "english-input")

    def test_offline_fallback_when_no_internet(self):
        with NO_INTERNET:
            en, method = translation.kannada_to_english("ಎ ಮತ್ತು ಬಿ ನ ಮೊತ್ತವನ್ನು ಸಿ ನಲ್ಲಿ ಸಂಗ್ರಹಿಸಿ", offline_only=True)
        self.assertEqual(method, "offline")
        self.assertEqual(codegen.generate_code(en, use_model=False)["code"], "c = a + b")


class OfflineKannadaTests(SimpleTestCase):
    """Full Kannada -> code path with no internet (the demo-video sentences first)."""

    cases = [
        ("ವೇರಿಯಬಲ್ ಎ ಅನ್ನು ಘೋಷಿಸಿ ಮತ್ತು ಬಳಕೆದಾರರ ಇನ್‌ಪುಟ್ ಸಂಖ್ಯಾ ಮೌಲ್ಯವನ್ನು ನಿಯೋಜಿಸಿ", 'a = int(input("Enter a: "))'),
        ("ಎ ಮತ್ತು ಬಿ ನ ಮೊತ್ತವನ್ನು ಫಲಿತಾಂಶ ಎಂಬ ವೇರಿಯಬಲ್ ನಲ್ಲಿ ಸಂಗ್ರಹಿಸಿ", "result = a + b"),
        ("ಫಲಿತಾಂಶವನ್ನು ಮುದ್ರಿಸಿ", "print(result)"),
        ("ಐ 1 ರಿಂದ 10 ರವರೆಗೆ", "for i in range(1, 11):"),
        ("ಎನ್ 0 ಗಿಂತ ದೊಡ್ಡದಾಗಿರುವಾಗ", "while n > 0:"),
        ('"ನಮಸ್ಕಾರ" ಎಂದು ಮುದ್ರಿಸಿ', 'print("ನಮಸ್ಕಾರ")'),
        ("ಸಂಖ್ಯೆ ಏಳನ್ನು ವೇರಿಯಬಲ್ ಎ ನಲ್ಲಿ ಸಂಗ್ರಹಿಸಿ", "a = 7"),
    ]

    def test_cases(self):
        for kn, want in self.cases:
            with self.subTest(kn=kn), NO_INTERNET:
                en, _ = translation.kannada_to_english(kn, offline_only=True)
                en = translation.kannada_hints(kn, en)
                self.assertEqual(codegen.generate_code(en, use_model=False)["code"], want, msg=en)

    def test_compound_numbers(self):
        self.assertEqual(offline_kannada._number("ಇಪ್ಪತ್ತೈದು"), "25")
        self.assertEqual(offline_kannada._number("ತೊಂಬತ್ತು"), "90")

    def test_transliteration_of_unknown_names(self):
        self.assertEqual(offline_kannada.transliterate("ರವಿ"), "ravi")


class ErrorClassifierTests(SimpleTestCase):
    def test_real_tracebacks(self):
        samples = {
            "IndexError": "Traceback (most recent call last):\n  File \"main.py\", line 2, in <module>\nIndexError: pop from empty list",
            "ZeroDivisionError": "ZeroDivisionError: division by zero",
            "ImportError": "ModuleNotFoundError: No module named 'maths'",
            "IndentationError": "  File \"main.py\", line 2\n    print(1)\n    ^\nIndentationError: expected an indented block after 'if' statement on line 1",
        }
        for want, tb in samples.items():
            with self.subTest(want=want):
                r = classify_error_hybrid(tb, "")
                self.assertEqual(r["error_type"], want)
                self.assertTrue(r["kannada_title"])

    def test_model_only_path(self):
        # no exception name in the text: the trained models must decide
        r = classify_error_hybrid("name 'totl' is not defined", "print(totl)")
        self.assertEqual(r["decided_by"], "hybrid_model")
        self.assertEqual(r["error_type"], "NameError")


class CodeQualityTests(SimpleTestCase):
    def test_broken_code_is_poor(self):
        self.assertEqual(predict_code_quality("if x > 5\n    print(x)")["quality"], "Poor")

    def test_clean_code_is_not_poor(self):
        code = "def square(n):\n    return n * n\n\nprint(square(5))"
        self.assertNotEqual(predict_code_quality(code)["quality"], "Poor")


class ApiTests(SimpleTestCase):
    def post(self, url, body):
        return self.client.post(url, data=json.dumps(body), content_type="application/json")

    def test_translate_endpoint(self):
        r = self.post("/api/translate/", {"text": "Print the result", "context": "result = 1"})
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data["generatedText"], "print(result)")
        self.assertEqual(data["source"], "rules")
        self.assertIn("english", data)

    def test_translate_endpoint_offline_kannada(self):
        with NO_INTERNET:
            r = self.post("/api/translate/", {"text": "ಫಲಿತಾಂಶವನ್ನು ಮುದ್ರಿಸಿ", "offline": True})
        self.assertEqual(r.json()["generatedText"], "print(result)")

    def test_translate_rejects_empty_and_get(self):
        self.assertEqual(self.post("/api/translate/", {"text": ""}).status_code, 400)
        self.assertEqual(self.client.get("/api/translate/").status_code, 405)

    def test_translate_batch(self):
        with mock.patch.object(translation, "translate", side_effect=lambda t, s, g: (t.upper(), "test")):
            r = self.post("/api/translate-batch/", {"texts": ["ab", "cd"]})
        self.assertEqual(r.json()["translations"], ["AB", "CD"])
        self.assertEqual(self.post("/api/translate-batch/", {"texts": ["x"] * 401}).status_code, 400)

    def test_error_endpoints(self):
        r = self.post("/api/translateError/", {"text": "ZeroDivisionError: division by zero"})
        self.assertIn("0", r.json()["translatedText"])
        r = self.post("/api/classify-error/", {"text": "IndexError: list index out of range", "code": ""})
        self.assertEqual(r.status_code, 200)
        self.assertIn("IndexError", json.dumps(r.json()))

    def test_quality_endpoint(self):
        r = self.post("/api/predict-quality/", {"code": "print(1)"})
        self.assertEqual(r.status_code, 200)


class SafetyGuardTests(SimpleTestCase):
    """The checks borrowed from the MT practice: never lose a number, keep names fixed, label machine output."""

    def test_sentences_found_while_writing_lesson_steps(self):
        """Each of these used to give a broken string or invalid Python."""
        from . import codegen
        cases = [
            ("Print the number 25", "", "print(25)"),
            ("Print a blank line", "", "print()"),
            ('Print "My name" and name', 'name = "x"', 'print("My name", name)'),
            ('Print "=" 20 times', "", 'print("=" * 20)'),
            ("Divide 10 by 2 and print", "", "print(10 / 2)"),
            ("Print a and b", "a = 1\nb = 2", "print(a, b)"),
            ("If age is above or equal to 18", "age = 1", "if age >= 18:"),
            ('If ch is in "aeiou"', 'ch = "e"', 'if ch in "aeiou":'),
            ("If x is not in the list nums", "x = 1\nnums = []", "if x not in nums:"),
            ("Go to the next round", "", "continue"),
            ("For each m in the marks list", "marks = []", "for m in marks:"),
            ("Print hello and welcome", "", 'print("hello and welcome")'),  # plain words stay text
            ("Print the length of word", 'word = "x"', "print(len(word))"),  # was print("length of")
            ("Print the message two plus two", "", 'print("2 plus 2")'),  # a message stays text
            ("Swap a and b", "a = 1\nb = 2", "a, b = b, a"),
            ("Call the greet function", "def greet():", "greet()"),
            ("Create an empty dictionary called counts", "", "counts = {}"),
            ("Define a function area with length and width parameters", "", "def area(length, width):"),
            ("Define a function called is_even with a n parameter", "", "def is_even(n):"),  # was def is_even(a, n)
            ("For each row from 1 to 4", "", "for row in range(1, 5):"),
        ]
        for english, ctx, expected in cases:
            self.assertEqual(codegen.generate_code(english, ctx, use_model=False)["code"], expected, english)

    def test_range_explanation_does_not_include_the_end(self):
        """range(3) is 0, 1, 2: the explanation used to say '0 to 3'."""
        from .code_explainer import explain_code_line_by_line
        first = lambda code: explain_code_line_by_line(code)["lines"][0]["kannada_explanation"]
        self.assertIn("0 ದಿಂದ 2 ರವರೆಗೆ", first("for i in range(3):\n    pass"))
        self.assertIn("1 ದಿಂದ 5 ರವರೆಗೆ", first("for i in range(1, 6):\n    pass"))

    def test_or_equal_comparisons_make_valid_python(self):
        """'more than or equal to' used to give 'if marks > = 35:' (a SyntaxError)."""
        import ast
        from . import codegen
        for english, expected in [("If marks are more than or equal to 35", "if marks >= 35:"),
                                  ("If x is less than or equal to 10", "if x <= 10:")]:
            code = codegen.generate_code(english, use_model=False)["code"]
            self.assertEqual(code, expected)
            ast.parse(code + "\n    pass")
        # text inside quotes is the student's own and is never changed
        self.assertEqual(codegen.generate_code('Print "a > = b"', use_model=False)["code"], 'print("a > = b")')

    def post(self, url, body):
        return self.client.post(url, data=json.dumps(body), content_type="application/json")

    def test_numbers_are_found_in_kannada_digits(self):
        self.assertEqual(translation.numbers("ಎ ಗೆ ೧೦ ಸೇರಿಸಿ 2.5"), {"10", "2.5"})
        self.assertEqual(translation.missing_numbers("ಎ ಗೆ 10 ಸೇರಿಸಿ", "add ten to a"), [])
        self.assertEqual(translation.missing_numbers("ಎ ಗೆ 10 ಸೇರಿಸಿ", "add to a"), ["10"])

    def test_lost_number_is_flagged_not_hidden(self):
        with NO_INTERNET:
            en, method = translation.kannada_to_english("a ಅನ್ನು 7 ಕ್ಕೆ ಸಮಾನವಾಗಿ ಮಾಡಿ", offline_only=True)
        if "7" not in en:
            self.assertTrue(method.endswith("+lost-numbers"), method)

    def test_api_reports_missing_numbers(self):
        r = self.post("/api/translate/", {"text": "Print the result", "context": "result = 1"})
        self.assertEqual(r.json()["missingNumbers"], [])

    def test_kannada_noun_used_as_a_name_is_fixed(self):
        # experiment only (off by default): it gave no measured gain
        prot, mapping = translation.protect_variables("ವೇರಿಯಬಲ್ ಅಂಕಗಳು ಅನ್ನು ಮುದ್ರಿಸಿ", force_names=True)
        self.assertIn("VAR_MARKS", prot)
        prot, mapping = translation.protect_variables("ಸರಾಸರಿಯನ್ನು ಮುದ್ರಿಸಿ", {"average"}, force_names=True)
        self.assertIn("VAR_AVERAGE", prot)
        prot, _ = translation.protect_variables("ವೇರಿಯಬಲ್ ಅಂಕಗಳು ಅನ್ನು ಮುದ್ರಿಸಿ")  # default: off
        self.assertNotIn("VAR_MARKS", prot)
        prot, _ = translation.protect_variables("ಎರಡು ಸಂಖ್ಯೆಗಳ ಸರಾಸರಿ ಕಂಡುಹಿಡಿಯಿರಿ", force_names=True)  # ordinary word, not a name
        self.assertNotIn("VAR_", prot)

    def test_unknown_exception_is_not_forced_into_a_known_class(self):
        r = classify_error_hybrid("RecursionError: maximum recursion depth exceeded")
        self.assertEqual(r["error_type"], "RecursionError")
        self.assertFalse(r["known_class"])

    def test_empty_error_is_rejected(self):
        self.assertEqual(self.post("/api/classify-error/", {"text": "  "}).status_code, 400)

    def test_error_explanation_is_labelled(self):
        r = self.post("/api/translateError/", {"text": "ZeroDivisionError: division by zero"}).json()
        self.assertEqual(r["method"], "template")
        with NO_INTERNET:
            r = self.post("/api/translateError/", {"text": "RecursionError: maximum recursion depth exceeded"}).json()
        self.assertTrue(r["translatedText"].startswith("RecursionError"))
