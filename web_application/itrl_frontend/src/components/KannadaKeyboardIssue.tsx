import React, { useState, useEffect, useRef } from "react";
import { ChangeEvent } from "react";
import {
  Box,
  Input,
  Button,
  VStack,
  HStack,
  Text,
  StackDivider,
  Badge,
  ButtonGroup,
  Code,
  SimpleGrid,
} from "@chakra-ui/react";
import { kanglishToKannada, KANGLISH_HELP } from "../utils/kanglish";
import { API_BASE } from "../utils/api";
import { SEND_TO_EDITOR } from "./Editor";

interface KannadaKeyboardIssueProps {
  /** Kannada algorithm steps of a tutorial example ("Try it Yourself"); each can be put into the input box */
  steps?: string[];
}

const KannadaKeyboardIssue: React.FC<KannadaKeyboardIssueProps> = ({ steps = [] }) => {
  const [voiceInput, setVoiceInput] = useState<string>("");
  const [recognizedText, setRecognizedText] = useState<string[]>([]);
  const [generatedText, setGeneratedText] = useState(""); //translated text display
  const [translatedTexts, setTranslatedTexts] = useState<string[]>([]); //collection of all algorithms
  const [PyCodeList, setPyCodeList] = useState<string[]>([]); //collection of all python code lines
  const [generatedPyCode, setGeneratedPyCode] = useState<string[]>([]);
  const [showFirstSection, setShowFirstSection] = useState(true);
  const [isListening, setIsListening] = useState(false);
  const [voiceMsg, setVoiceMsg] = useState<string | null>(null);
  const [mode, setMode] = useState<"kannada" | "kanglish">("kannada");
  const [kanglish, setKanglish] = useState("");
  const [understood, setUnderstood] = useState<{ english: string; source: string; missing: string[] } | null>(null);
  const [busy, setBusy] = useState(false);
  const recognitionRef = useRef<any>(null);

  const kannadaLettersData = [
    "ಅ",
    "ಆ",
    "ಇ",
    "ಈ",
    "ಉ",
    "ಊ",
    "ಋ",
    "ಎ",
    "ಏ",
    "ಐ",
    "ಒ",
    "ಓ",
    "ಔ",
    "ಅಂ",
    "ಅಃ",
  ];

  const kannadaLettersData1 = [
    "ಕ",
    "ಖ",
    "ಗ",
    "ಘ",
    "ಙ",
    "ಚ",
    "ಛ",
    "ಜ",
    "ಝ",
    "ಞ",
    "ಟ",
    "ಠ",
    "ಡ",
    "ಢ",
    "ಣ",
    "ತ",
  ];

  const kannadaLettersData2 = [
    "ಥ",
    "ದ",
    "ಧ",
    "ನ",
    "ಪ",
    "ಫ",
    "ಬ",
    "ಭ",
    "ಮ",
    "ಯ",
    "ರ",
    "ಲ",
    "ವ",
    "ಶ",
    "ಷ",
  ];
  const kannadaLettersData3 = [
    "ಸ",
    "ಹ",
    "ಳ",
    "೦",
    "೧",
    "೨",
    "೩",
    "೪",
    "೫",
    "೬",
    "೭",
    "೮",
    "೯",
  ];

  const kannadaOthersData = [
    "್",
    "ಾ",
    "ಿ",
    "ೀ",
    "ು",
    "ೂ",
    "ೃ",
    "ೆ",
    "ೇ",
    "ೈ",
    "ೊ",
    "ೋ",
    "ೌ",
    "್ಕ",
    "್ಖ",
  ];
  const kannadaOthersData1 = [
    "್ಗ",
    "್ಘ",
    "್ಙ",
    "್ಚ",
    "್ಛ",
    "್ಜ",
    "್ಝ",
    "್ಞ",
    "್ಟ",
    "್ಠ",
    "್ಡ",
    "್ಣ",
    "್ತ",
    "್ಥ",
  ];
  const kannadaOthersData2 = [
    "್ದ",
    "್ನ",
    "್ಪ",
    "್ಬ",
    "್ಮ",
    "್ಯ",
    "್ರ",
    "್ಲ",
    "್ವ",
    "್ಶ",
    "್ಷ",
    "್ಸ",
    "್ಹ",
  ];

  const handleKeyClick = (character: string) => {
    const inputField = document.getElementById(
      "voiceInputField"
    ) as HTMLInputElement;

    if (inputField) {
      const start = inputField.selectionStart || 0;
      const end = inputField.selectionEnd || 0;

      const currentText = inputField.value;

      const newText =
        currentText.substring(0, start) +
        character +
        currentText.substring(end);

      inputField.value = newText;
      const newCursorPosition = start + character.length;

      // Focus on the input field after updating its value
      inputField.focus();

      inputField.setSelectionRange(newCursorPosition, newCursorPosition);

      setVoiceInput(newText);

      // Update recognizedText with the modified input only if it's from the Kannada keyboard
      if (character !== "") {
        setRecognizedText([newText]);
      }
    }
  };

  const handleInputChange = (e: ChangeEvent<HTMLInputElement>) => {
    // Update recognizedText with the modified input using the computer keyboard
    setRecognizedText([e.target.value]);
    setVoiceInput(e.target.value);
  };

  const startVoiceRecognition = () => {
    if (isListening && recognitionRef.current) {
      recognitionRef.current.stop();
      setIsListening(false);
      return;
    }
    setVoiceMsg(null);

    const SpeechRecognitionCtor =
      (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRecognitionCtor) {
      setVoiceMsg("ಈ ಬ್ರೌಸರ್‌ನಲ್ಲಿ ಧ್ವನಿ ಇನ್‌ಪುಟ್ ಇಲ್ಲ. Google Chrome ಅಥವಾ Microsoft Edge ನಲ್ಲಿ ತೆರೆಯಿರಿ. (Voice input needs Chrome or Edge.)");
      return;
    }
    if (!window.isSecureContext) {
      // the microphone only works on https:// or http://localhost, not on a LAN address like http://192.168.x.x
      setVoiceMsg(`ಮೈಕ್ರೊಫೋನ್ http://localhost ಅಥವಾ https:// ನಲ್ಲಿ ಮಾತ್ರ ಕೆಲಸ ಮಾಡುತ್ತದೆ. http://localhost:${location.port || 5173} ತೆರೆಯಿರಿ.`);
      return;
    }

    const recognitionInstance = new SpeechRecognitionCtor();
    recognitionInstance.lang = "kn-IN";
    recognitionInstance.interimResults = true; // show the words while the student is speaking
    recognitionInstance.continuous = false;
    recognitionInstance.maxAlternatives = 1;
    const startText = voiceInput;

    recognitionInstance.onstart = () => {
      setIsListening(true);
      setVoiceMsg("🎤 ಕೇಳುತ್ತಿದೆ… ಕನ್ನಡದಲ್ಲಿ ಮಾತನಾಡಿ (Listening, speak in Kannada)");
    };

    recognitionInstance.onresult = (event: any) => {
      let heard = "";
      for (let i = 0; i < event.results.length; i++) heard += event.results[i][0].transcript;
      heard = heard.trim();
      setVoiceInput(startText ? `${startText} ${heard}` : heard);
      if (event.results[event.results.length - 1].isFinal) {
        setRecognizedText((prevText) => [...prevText, heard]);
        setVoiceMsg(null);
      }
    };

    recognitionInstance.onerror = (event: any) => {
      console.error("Speech recognition error:", event.error);
      setIsListening(false);
      const msgs: Record<string, string> = {
        "not-allowed":
          "ಮೈಕ್ರೊಫೋನ್ ಅನುಮತಿ ಇಲ್ಲ. ವಿಳಾಸ ಪಟ್ಟಿಯ 🔒 ಒತ್ತಿ Microphone → Allow ಮಾಡಿ. (Claude ಆ್ಯಪ್‌ನ ಒಳಗಿನ ಬ್ರೌಸರ್ ಮೈಕ್ರೊಫೋನ್ ಬಳಸಲು ಬಿಡುವುದಿಲ್ಲ: Chrome/Edge ನಲ್ಲಿ ತೆರೆಯಿರಿ.)",
        "service-not-allowed": "ಈ ಬ್ರೌಸರ್ ಧ್ವನಿ ಗುರುತಿಸುವಿಕೆಯನ್ನು ತಡೆದಿದೆ. Google Chrome ಅಥವಾ Microsoft Edge ನಲ್ಲಿ ತೆರೆಯಿರಿ.",
        "audio-capture": "ಮೈಕ್ರೊಫೋನ್ ಸಿಗಲಿಲ್ಲ. ಮೈಕ್ರೊಫೋನ್ ಸಂಪರ್ಕಿಸಿ ಮತ್ತು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
        "no-speech": "ಧ್ವನಿ ಕೇಳಿಸಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಮಾತನಾಡಿ.",
        network: "ಧ್ವನಿ ಗುರುತಿಸುವಿಕೆಗೆ ಇಂಟರ್ನೆಟ್ ಬೇಕು. ಸಂಪರ್ಕ ಪರಿಶೀಲಿಸಿ.",
        "language-not-supported": "ಈ ಬ್ರೌಸರ್ ಕನ್ನಡ ಧ್ವನಿಯನ್ನು ಬೆಂಬಲಿಸುವುದಿಲ್ಲ. Google Chrome ಬಳಸಿ.",
      };
      if (event.error !== "aborted") setVoiceMsg(msgs[event.error] ?? `ಧ್ವನಿ ದೋಷ: ${event.error}`);
    };

    recognitionInstance.onend = () => {
      setIsListening(false);
      setVoiceMsg((m) => (m && m.startsWith("🎤") ? null : m));
    };

    recognitionRef.current = recognitionInstance;
    try {
      recognitionInstance.start();
    } catch (e) {
      console.error(e);
      setVoiceMsg("ಧ್ವನಿ ಪ್ರಾರಂಭಿಸಲು ಆಗಲಿಲ್ಲ. ಮತ್ತೆ ಒತ್ತಿ.");
    }
  };

  const translateAlgorithm = async () => {
    // in Kanglish mode, whatever is still in the English-letters box is sent too
    const pending = mode === "kanglish" && kanglish.trim() ? kanglishToKannada(kanglish) : "";
    const sentence = [voiceInput.trim(), pending].filter(Boolean).join(" ");
    if (!sentence || busy) return;
    setBusy(true);
    try {
      const response = await fetch(`${API_BASE}/api/translate/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        // the code written so far lets the generator know which names are variables
        body: JSON.stringify({ text: sentence, context: PyCodeList.join("\n") }),
      });
      const data = await response.json();
      const pythonCode: string | undefined = data.generatedText;
      if (!response.ok || !pythonCode) {
        setGeneratedText("ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ"); //try again
        setUnderstood(null);
      } else {
        // keep the code exactly as generated: lower-casing broke strings like print("Hello")
        setGeneratedText(pythonCode);
        setGeneratedPyCode([pythonCode]);
        setUnderstood({ english: data.english ?? "", source: data.source ?? "", missing: data.missingNumbers ?? [] });
        setTranslatedTexts((prevTexts) => [...prevTexts, sentence]);
        setRecognizedText([]);
        setVoiceInput("");
        setKanglish("");
      }
    } catch (error) {
      console.error("Backend error:", error);
      setGeneratedText("ಸರ್ವರ್ ಸಂಪರ್ಕ ಸಿಗಲಿಲ್ಲ (backend not reachable)");
    } finally {
      setBusy(false);
    }
  };

  const insertKanglish = () => {
    if (!kanglish.trim()) return;
    const kn = kanglishToKannada(kanglish);
    setVoiceInput((prev) => (prev ? `${prev} ${kn}` : kn));
    setKanglish("");
  };

  useEffect(() => {
    return () => {
      if (recognitionRef.current) {
        try {
          recognitionRef.current.stop();
        } catch {
          // ignore cleanup errors
        }
      }
    };
  }, []);

  useEffect(() => {
    setPyCodeList((prevTexts) => [...prevTexts, ...generatedPyCode]);
  }, [generatedPyCode]);

  const handleSectionSwitch = () => {
    setShowFirstSection((prevShowFirstSection) => !prevShowFirstSection);
  };

  const getKeyboardSection = () => {
    if (showFirstSection) {
      return (
        <VStack className="keyboard-section" w="100%" px={2} spacing={2} data-no-translate>
          {/* Render buttons for the first section */}
          <HStack flexWrap="wrap" justify="center" spacing={1.5} rowGap={1.5}>
            {kannadaLettersData.map((character, index) => (
              <Button
                key={character}
                className="key"
                onClick={() => {
                  handleKeyClick(character);
                }}
              >
                {character}
              </Button>
            ))}
          </HStack>
          <HStack flexWrap="wrap" justify="center" spacing={1.5} rowGap={1.5}>
            {kannadaLettersData1.map((character, index) => (
              <Button
                key={character}
                className="key"
                onClick={() => {
                  handleKeyClick(character);
                }}
              >
                {character}
              </Button>
            ))}
          </HStack>
          <HStack flexWrap="wrap" justify="center" spacing={1.5} rowGap={1.5}>
            {kannadaLettersData2.map((character, index) => (
              <Button
                key={character}
                className="key"
                onClick={() => {
                  handleKeyClick(character);
                }}
              >
                {character}
              </Button>
            ))}
          </HStack>
          <HStack flexWrap="wrap" justify="center" spacing={1.5} rowGap={1.5}>
            {kannadaLettersData3.map((character, index) => (
              <Button
                key={character}
                className="key"
                onClick={() => {
                  handleKeyClick(character);
                }}
              >
                {character}
              </Button>
            ))}
          </HStack>
        </VStack>
      );
    } else {
      return (
        <VStack className="keyboard-section" w="100%" px={2} spacing={2} data-no-translate>
          {/* Render buttons for the second section */}
          <HStack flexWrap="wrap" justify="center" spacing={1.5} rowGap={1.5}>
            {kannadaOthersData.map((character, index) => (
              <Button
                key={character}
                className="key"
                onClick={() => {
                  handleKeyClick(character);
                }}
              >
                {character}
              </Button>
            ))}
          </HStack>
          <HStack flexWrap="wrap" justify="center" spacing={1.5} rowGap={1.5}>
            {kannadaOthersData1.map((character, index) => (
              <Button
                key={character}
                className="key"
                onClick={() => {
                  handleKeyClick(character);
                }}
              >
                {character}
              </Button>
            ))}
          </HStack>
          <HStack flexWrap="wrap" justify="center" spacing={1.5} rowGap={1.5}>
            {kannadaOthersData2.map((character, index) => (
              <Button
                key={character}
                className="key"
                onClick={() => {
                  handleKeyClick(character);
                }}
              >
                {character}
              </Button>
            ))}
          </HStack>
        </VStack>
      );
    }
  };

  return (
    <Box textAlign="center" padding="4">
      <Text fontSize="2xl" fontWeight="bold">
        ಕನ್ನಡ ಅಲ್ಗಾರಿದಮ್: ಬರೆಯಿರಿ ಅಥವಾ ಮಾತನಾಡಿ
      </Text>
      <VStack spacing="4" align="center" className="container">
        <HStack className="text-box" flexWrap="wrap" justify="center" w="100%">
          <Input
            type="text"
            className="input-field"
            id="voiceInputField"
            value={voiceInput}
            placeholder="ಇಲ್ಲಿ ಬರೆಯಿರಿ"
            onChange={handleInputChange}
          />
          <Button
            className="record-button"
            onClick={startVoiceRecognition}
            colorScheme={isListening ? "red" : "teal"}
            minW="110px"
          >
            {isListening ? "ಕೇಳುತ್ತಿದೆ..." : "ಮಾತನಾಡಿ"}
          </Button>

          <Button
            className="submit-button"
            onClick={translateAlgorithm}
            isLoading={busy}
            colorScheme="teal"
            minW="100px"
          >
            ಸಲ್ಲಿಸಿ
          </Button>

          <Input
            type="text"
            className="input-field"
            id="translatedInputField"
            value={generatedText}
            onChange={(e) => setGeneratedText(e.target.value)}
            readOnly
          />
        </HStack>

        {voiceMsg && (
          <Text fontSize="sm" maxW="760px" px={3} py={1.5} borderRadius="md" data-testid="voice-msg" role="status"
            bg={isListening ? "teal.50" : "orange.50"} color={isListening ? "teal.800" : "orange.800"}>
            {voiceMsg}
          </Text>
        )}

        {steps.length > 0 && (
          <Box w="100%" maxW="900px" textAlign="left" bg="purple.50" borderLeft="4px solid" borderColor="purple.400" borderRadius="md" p={3} data-testid="example-steps">
            <Text fontSize="sm" fontWeight="bold" mb={2}>ಪಾಠದ ಅಲ್ಗಾರಿದಮ್ ಹಂತಗಳು — ಒಂದನ್ನು ಒತ್ತಿ, ನಂತರ ‘ಸಲ್ಲಿಸಿ’:</Text>
            <VStack align="stretch" spacing={1}>
              {steps.map((s, i) => (
                <Button key={i} size="sm" variant="outline" bg="white" justifyContent="flex-start" whiteSpace="normal" h="auto" py={1.5} textAlign="left"
                  onClick={() => setVoiceInput(s)} data-testid="example-step">
                  {i + 1}. {s}
                </Button>
              ))}
            </VStack>
          </Box>
        )}

        {understood && (
          <Text fontSize="sm" color="gray.600" data-testid="understood">
            ಅರ್ಥಮಾಡಿಕೊಂಡದ್ದು (English): <b data-no-translate>{understood.english}</b>{" "}
            <Badge colorScheme={understood.source === "fallback" ? "red" : "green"}>{understood.source}</Badge>
          </Text>
        )}
        {understood && understood.missing.length > 0 && (
          <Text fontSize="sm" color="orange.700" bg="orange.50" px={3} py={1} borderRadius="md" data-testid="missing-numbers">
            ⚠️ ನೀವು ಬರೆದ ಸಂಖ್ಯೆ <b data-no-translate>{understood.missing.join(", ")}</b> ಕೋಡ್‌ನಲ್ಲಿ ಇಲ್ಲ — ಅನುವಾದದಲ್ಲಿ ಕಳೆದುಹೋಗಿರಬಹುದು. ಕೋಡ್ ಪರಿಶೀಲಿಸಿ.
          </Text>
        )}

        <ButtonGroup size="sm" isAttached variant="outline" data-testid="keyboard-mode" maxW="100%" flexWrap="wrap" justifyContent="center">
          <Button
            colorScheme={mode === "kannada" ? "teal" : "gray"}
            variant={mode === "kannada" ? "solid" : "outline"}
            onClick={() => setMode("kannada")}
          >
            ಕನ್ನಡ ಕೀಬೋರ್ಡ್
          </Button>
          <Button
            colorScheme={mode === "kanglish" ? "teal" : "gray"}
            variant={mode === "kanglish" ? "solid" : "outline"}
            onClick={() => setMode("kanglish")}
            data-testid="kanglish-mode-btn"
          >
            English ಅಕ್ಷರಗಳಲ್ಲಿ ಕನ್ನಡ (Kanglish)
          </Button>
        </ButtonGroup>

        <VStack
          spacing="2"
          divider={<StackDivider borderColor="gray.200" />}
          className="keyboard-container"
          width="100%"
          maxWidth="760px"
        >
          {mode === "kannada" ? (
            <>
              {getKeyboardSection()}
              <HStack>
                <Button onClick={handleSectionSwitch}>ವಿಭಾಗವನ್ನು ಬದಲಾಯಿಸಿ</Button>
              </HStack>
            </>
          ) : (
            <Box width="100%" maxW="560px" textAlign="left" data-testid="kanglish-panel" data-no-translate>
              <HStack>
                <Input
                  value={kanglish}
                  onChange={(e) => setKanglish(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") insertKanglish();
                  }}
                  placeholder="ಉದಾ: {a} mattu {b} na mottavannu mudrisi"
                  fontFamily="mono"
                  data-testid="kanglish-input"
                />
                <Button colorScheme="purple" onClick={insertKanglish} data-testid="kanglish-insert">
                  ಸೇರಿಸಿ ↵
                </Button>
              </HStack>
              <Box mt={2} p={3} bg="purple.50" borderRadius="md" minH="48px" fontSize="xl" data-testid="kanglish-preview">
                {kanglish ? kanglishToKannada(kanglish) : <Text as="span" color="gray.400" fontSize="md">ಕನ್ನಡ ಇಲ್ಲಿ ಕಾಣಿಸುತ್ತದೆ…</Text>}
              </Box>
              <SimpleGrid columns={2} spacing={1} mt={2} fontSize="xs">
                {KANGLISH_HELP.map(([latin, kn]) => (
                  <Text key={latin}>
                    <Code>{latin}</Code> → {kn}
                  </Text>
                ))}
              </SimpleGrid>
            </Box>
          )}

          <VStack w="100%">
            <HStack flexWrap="wrap" justify="center" w="100%">
              <Box
                className="algorithms-field"
                id="collectedInputField"
                data-no-translate // the student's own Kannada steps stay as written
                borderWidth="1px"
                borderRadius="lg"
                p="4"
                whiteSpace="pre-line"
                width="400px"
                maxW="100%"
              >
                <Text>{translatedTexts.join("\n")}</Text>
              </Box>

              <Box
                className="pycode-field"
                id="collectedPycodeField"
                borderWidth="1px"
                borderRadius="lg"
                p="4"
                whiteSpace="pre-wrap"
                width="400px"
                maxW="100%"
              >
                <Text textAlign="left" data-no-translate>{PyCodeList.join("\n").trim()}</Text>
              </Box>
            </HStack>
            {PyCodeList.join("").trim() && (
              <Button
                size="sm"
                colorScheme="purple"
                data-testid="send-to-editor"
                onClick={() => window.dispatchEvent(new CustomEvent(SEND_TO_EDITOR, { detail: PyCodeList.join("\n").trim() + "\n" }))}
              >
                ಈ ಕೋಡ್ ಅನ್ನು ಎಡಿಟರ್‌ಗೆ ಹಾಕಿ →
              </Button>
            )}
          </VStack>
        </VStack>
      </VStack>
    </Box>
  );
};

export default KannadaKeyboardIssue;
