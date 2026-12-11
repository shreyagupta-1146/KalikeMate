import { API_BASE } from "../utils/api";
import React, { useEffect, useRef, useState } from "react";
import {
  Badge,
  Box,
  Button,
  Flex,
  HStack,
  IconButton,
  Input,
  Modal,
  ModalBody,
  ModalContent,
  ModalFooter,
  ModalHeader,
  ModalOverlay,
  Spinner,
  Text,
  Tooltip,
  VStack,
} from "@chakra-ui/react";

declare global {
  interface Window {
    loadPyodide?: (config: { indexURL: string }) => Promise<any>;
    __pyodideInstance?: any;
  }
}

// Pyodide (Python in the browser). The local copy in public/pyodide (copied from
// node_modules by tools/copy-pyodide.cjs) works offline; the CDN is the fallback.
const PYODIDE_SOURCES = ["/pyodide/", "https://cdn.jsdelivr.net/pyodide/v0.26.4/full/"];

const loadScript = (src: string): Promise<void> =>
  new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = src;
    script.async = true;
    script.onload = () => resolve();
    script.onerror = () => {
      script.remove();
      reject(new Error(`Failed to load ${src}`));
    };
    document.head.appendChild(script);
  });

let pyodidePromise: Promise<any> | null = null;

const getPyodide = async () => {
  if (window.__pyodideInstance) {
    return window.__pyodideInstance;
  }
  if (!pyodidePromise) {
    pyodidePromise = (async () => {
      let lastError: unknown = null;
      for (const indexURL of PYODIDE_SOURCES) {
        try {
          if (!window.loadPyodide) await loadScript(`${indexURL}pyodide.js`);
          if (!window.loadPyodide) throw new Error("Pyodide loader not available");
          const pyodide = await window.loadPyodide({ indexURL });
          window.__pyodideInstance = pyodide;
          console.info(`[pyodide] loaded from ${indexURL}`);
          return pyodide;
        } catch (e) {
          lastError = e;
          delete window.loadPyodide; // try the next source cleanly
        }
      }
      pyodidePromise = null;
      throw lastError ?? new Error("Pyodide could not be loaded");
    })();
  }
  return pyodidePromise;
};

const KEYWORDS = new Set([
  "if",
  "elif",
  "else",
  "for",
  "while",
  "def",
  "return",
  "import",
  "from",
  "as",
  "in",
  "is",
  "not",
  "and",
  "or",
  "True",
  "False",
  "None",
  "try",
  "except",
  "finally",
  "with",
  "class",
  "pass",
  "break",
  "continue",
  "lambda",
  "yield",
  "global",
  "nonlocal",
  "assert",
  "raise",
  "del",
]);

const BUILTINS = new Set([
  "print",
  "input",
  "int",
  "float",
  "str",
  "bool",
  "len",
  "range",
  "list",
  "dict",
  "set",
  "tuple",
  "type",
  "abs",
  "min",
  "max",
  "sum",
  "round",
  "sorted",
  "enumerate",
  "zip",
  "open",
]);

const highlightPythonLine = (line: string): React.ReactNode[] => {
  const tokenRegex =
    /(#.*$)|("""[\s\S]*?"""|'''[\s\S]*?'''|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')|\b(\d+(?:\.\d+)?)\b|\b([A-Za-z_][A-Za-z0-9_]*)\b/g;

  const nodes: React.ReactNode[] = [];
  let lastIndex = 0;
  let match: RegExpExecArray | null;
  let key = 0;

  while ((match = tokenRegex.exec(line)) !== null) {
    if (match.index > lastIndex) {
      nodes.push(line.slice(lastIndex, match.index));
    }

    const [full, comment, str, num, ident] = match;
    if (comment) {
      nodes.push(
        <span key={key++} style={{ color: "#6a9955", fontStyle: "italic" }}>
          {comment}
        </span>
      );
    } else if (str) {
      nodes.push(
        <span key={key++} style={{ color: "#c41a16" }}>
          {str}
        </span>
      );
    } else if (num) {
      nodes.push(
        <span key={key++} style={{ color: "#1c00cf" }}>
          {num}
        </span>
      );
    } else if (ident) {
      if (KEYWORDS.has(ident)) {
        nodes.push(
          <span key={key++} style={{ color: "#aa0d91", fontWeight: 500 }}>
            {ident}
          </span>
        );
      } else if (BUILTINS.has(ident)) {
        nodes.push(
          <span key={key++} style={{ color: "#5c2699" }}>
            {ident}
          </span>
        );
      } else {
        nodes.push(
          <span key={key++} style={{ color: "#222222" }}>
            {ident}
          </span>
        );
      }
    } else {
      nodes.push(full);
    }

    lastIndex = tokenRegex.lastIndex;
  }

  if (lastIndex < line.length) {
    nodes.push(line.slice(lastIndex));
  }

  return nodes.length > 0 ? nodes : [" "];
};

const DEFAULT_CODE = "";

/** The algorithm panel sends its collected code here with this window event. */
export const SEND_TO_EDITOR = "kalikemate:send-to-editor";

interface EditorProps {
  /** code to start with, e.g. a tutorial example opened with "Try it Yourself" */
  initialCode?: string;
}

const Editor: React.FC<EditorProps> = ({ initialCode = DEFAULT_CODE }) => {
  const [code, setCode] = useState<string>(initialCode);
  useEffect(() => {
    const take = (e: Event) => setCode((e as CustomEvent<string>).detail);
    window.addEventListener(SEND_TO_EDITOR, take);
    return () => window.removeEventListener(SEND_TO_EDITOR, take);
  }, []);
  const [output, setOutput] = useState<string>("");
  const [hasError, setHasError] = useState<boolean>(false);
  const [isLoadingPyodide, setIsLoadingPyodide] = useState<boolean>(false);
  const [isRunning, setIsRunning] = useState<boolean>(false);
  const [activeLine, setActiveLine] = useState<number>(1);
  const [showOutput, setShowOutput] = useState<boolean>(true);
  const [qualityResult, setQualityResult] = useState<{
    quality: string;
    kannada_label: string;
    confidence: number;
    best_model: string;
    models: {
      random_forest: { name: string; label: string; kannada_label: string; confidence: number };
      xgboost: { name: string; label: string; kannada_label: string; confidence: number };
    };
    suggestions: string[];
  } | null>(null);
  const [isCheckingQuality, setIsCheckingQuality] = useState<boolean>(false);
  const [qualityError, setQualityError] = useState<string>("");
  const [explainLines, setExplainLines] = useState<
    Array<{
      line_no: number;
      code: string;
      kannada_explanation: string;
      is_error?: boolean;
    }>
  >([]);
  const [isExplaining, setIsExplaining] = useState<boolean>(false);
  const [explainError, setExplainError] = useState<string>("");

  // White-theme input modal state
  const [inputModalOpen, setInputModalOpen] = useState<boolean>(false);
  const [inputPromptText, setInputPromptText] = useState<string>("");
  const [inputValue, setInputValue] = useState<string>("");
  const inputResolverRef = useRef<((val: string) => void) | null>(null);
  const modalInputRef = useRef<HTMLInputElement | null>(null);

  const textareaRef = useRef<HTMLTextAreaElement | null>(null);
  const highlightRef = useRef<HTMLPreElement | null>(null);
  const gutterRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    setIsLoadingPyodide(true);
    getPyodide()
      .catch((err) => {
        console.error("Pyodide preload error:", err);
      })
      .finally(() => {
        setIsLoadingPyodide(false);
      });
  }, []);

  const requestUserInput = (promptText = ""): Promise<string> => {
    return new Promise((resolve) => {
      setInputPromptText(String(promptText));
      setInputValue("");
      inputResolverRef.current = resolve;
      setInputModalOpen(true);
    });
  };

  const handleInputSubmit = () => {
    setInputModalOpen(false);
    if (inputResolverRef.current) {
      inputResolverRef.current(inputValue);
      inputResolverRef.current = null;
    }
  };

  const handleInputCancel = () => {
    setInputModalOpen(false);
    if (inputResolverRef.current) {
      inputResolverRef.current("");
      inputResolverRef.current = null;
    }
  };

  const syncScroll = () => {
    if (!textareaRef.current) return;
    const { scrollTop, scrollLeft } = textareaRef.current;
    if (highlightRef.current) {
      highlightRef.current.scrollTop = scrollTop;
      highlightRef.current.scrollLeft = scrollLeft;
    }
    if (gutterRef.current) {
      gutterRef.current.scrollTop = scrollTop;
    }
  };

  const updateActiveLine = (target: HTMLTextAreaElement) => {
    const pos = target.selectionStart || 0;
    const lineNum = target.value.slice(0, pos).split("\n").length;
    setActiveLine(lineNum);
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    const target = e.currentTarget;
    const start = target.selectionStart;
    const end = target.selectionEnd;

    if (e.key === "Tab") {
      e.preventDefault();
      const updated = code.substring(0, start) + "    " + code.substring(end);
      setCode(updated);
      requestAnimationFrame(() => {
        if (textareaRef.current) {
          textareaRef.current.selectionStart = start + 4;
          textareaRef.current.selectionEnd = start + 4;
        }
      });
    } else if (e.key === "Enter") {
      const currentLine = code.slice(0, start).split("\n").pop() || "";
      const indentMatch = currentLine.match(/^(\s*)/);
      let indent = indentMatch ? indentMatch[1] : "";
      if (currentLine.trimEnd().endsWith(":")) {
        indent += "    ";
      }
      if (indent.length > 0) {
        e.preventDefault();
        const updated =
          code.substring(0, start) + "\n" + indent + code.substring(end);
        setCode(updated);
        requestAnimationFrame(() => {
          if (textareaRef.current) {
            const newPos = start + 1 + indent.length;
            textareaRef.current.selectionStart = newPos;
            textareaRef.current.selectionEnd = newPos;
            updateActiveLine(textareaRef.current);
          }
        });
      }
    }
  };

  const runCode = async () => {
    setIsRunning(true);
    setHasError(false);
    setShowOutput(true);
    setOutput("");
    let capturedOut = "";
    let capturedErr = "";

    try {
      const pyodide = await getPyodide();

      pyodide.setStdout({
        batched: (text: string) => {
          capturedOut += text + "\n";
          setOutput((capturedOut + capturedErr).trimEnd());
        },
      });
      pyodide.setStderr({
        batched: (text: string) => {
          capturedErr += text + "\n";
          setHasError(true);
          setOutput((capturedOut + capturedErr).trimEnd());
        },
      });

      pyodide.globals.set("__ui_input__", async (promptText = "") => {
        const val = await requestUserInput(String(promptText));
        capturedOut += `${promptText}${val}\n`;
        setOutput((capturedOut + capturedErr).trimEnd());
        return val;
      });
      pyodide.globals.set("__user_code_str__", code);

      await pyodide.runPythonAsync(`
import ast

class __InputToAwait__(ast.NodeTransformer):
    def visit_FunctionDef(self, node):
        # Leave sync functions untouched unless needed
        return self.generic_visit(node)

    def visit_Call(self, node):
        self.generic_visit(node)
        if isinstance(node.func, ast.Name) and node.func.id == "input":
            return ast.Await(
                value=ast.Call(
                    func=ast.Name(id="__ui_input__", ctx=ast.Load()),
                    args=node.args,
                    keywords=node.keywords,
                )
            )
        return node

__tree__ = ast.parse(__user_code_str__, filename="main.py", mode="exec")
__tree__ = __InputToAwait__().visit(__tree__)
__wrapper__ = ast.Module(
    body=[
        ast.AsyncFunctionDef(
            name="__user_main__",
            args=ast.arguments(posonlyargs=[], args=[], kwonlyargs=[], kw_defaults=[], defaults=[]),
            body=__tree__.body if __tree__.body else [ast.Pass()],
            decorator_list=[],
        )
    ],
    type_ignores=[],
)
ast.fix_missing_locations(__wrapper__)
__ns__ = {"__ui_input__": __ui_input__}
exec(compile(__wrapper__, "main.py", "exec"), __ns__)
await __ns__["__user_main__"]()
`);

      const combined = (capturedOut + capturedErr).trimEnd();
      if (capturedErr) {
        setHasError(true);
      }
      setOutput(combined || "(Program finished with no output)");
    } catch (err: any) {
      setHasError(true);
      const rawMsg = err?.message ? String(err.message) : String(err);
      const mainPyIndex = rawMsg.indexOf('File "main.py"');
      const errText = mainPyIndex !== -1 ? rawMsg.slice(mainPyIndex) : rawMsg;
      // keep what the program printed before it crashed (it used to be replaced by the error)
      const before = capturedOut.trimEnd();
      setOutput(before ? `${before}\n${errText}` : errText);
    } finally {
      setIsRunning(false);
    }
  };

  const checkCodeQuality = async () => {
    if (!code.trim()) {
      setQualityResult(null);
      setQualityError("ಕೋಡ್ ಖಾಲಿಯಾಗಿದೆ. ದಯವಿಟ್ಟು ಮೊದಲು ಪೈಥಾನ್ ಕೋಡ್ ಬರೆಯಿರಿ.");
      return;
    }
    setIsCheckingQuality(true);
    setQualityError("");
    try {
      const response = await fetch(`${API_BASE}/api/predict-quality/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ code }),
      });
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }
      const data = await response.json();
      setQualityResult(data);
    } catch (err) {
      console.error("Quality check error:", err);
      setQualityError("ಕೋಡ್ ಗುಣಮಟ್ಟ ಪರೀಕ್ಷಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ.");
    } finally {
      setIsCheckingQuality(false);
    }
  };

  const explainPythonCode = async () => {
    if (!code.trim()) {
      setExplainLines([]);
      setExplainError("ಕೋಡ್ ಖಾಲಿಯಾಗಿದೆ. ದಯವಿಟ್ಟು ಮೊದಲು ಪೈಥಾನ್ ಕೋಡ್ ಬರೆಯಿರಿ.");
      return;
    }
    setIsExplaining(true);
    setExplainError("");
    try {
      const response = await fetch(`${API_BASE}/api/explain-code/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ code }),
      });
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }
      const data = await response.json();
      setExplainLines(data.lines || []);
    } catch (err) {
      console.error("Explain code error:", err);
      setExplainError("ಕೋಡ್ ವಿವರಣೆ ಪಡೆಯಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ.");
    } finally {
      setIsExplaining(false);
    }
  };

  const clearEditor = () => {
    setCode("");
    setOutput("");
    setHasError(false);
    setQualityResult(null);
    setQualityError("");
    setExplainLines([]);
    setExplainError("");
    setActiveLine(1);
    textareaRef.current?.focus();
  };

  const downloadCode = () => {
    const blob = new Blob([code], { type: "text/x-python" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "main.py";
    a.click();
    URL.revokeObjectURL(url);
  };

  const lines = code.split("\n");

  return (
    <Box
      borderWidth="1px"
      borderColor="#d4d4d4"
      borderRadius="2px"
      bg="#ffffff"
      mb={3}
      overflow="hidden"
      boxShadow="xs"
    >
      {/* Top Toolbar */}
      <Flex
        align="center"
        justify="space-between"
        bg="#ffffff"
        borderBottom="1px solid #d4d4d4"
        h="38px"
      >
        <HStack spacing={0} h="100%" flex="1" minW={0} overflowX="auto" overflowY="hidden" sx={{ scrollbarWidth: "thin", "& > *": { flexShrink: 0 } }}>
          {/* Logo / Python Badge */}
          <Flex
            align="center"
            justify="center"
            px={3}
            h="100%"
            borderRight="1px solid #e2e2e2"
            color="#4a5568"
            fontSize="sm"
            fontWeight="bold"
            userSelect="none"
          >
            <Box
              w="10px"
              h="10px"
              borderRadius="full"
              bg="#3776ab"
              mr={1.5}
            />
            <Text fontSize="xs" color="#333">
              Py
            </Text>
          </Flex>

          {/* Edit / Focus button */}
          <Tooltip label="Focus Editor">
            <IconButton
              aria-label="Focus Editor"
              variant="ghost"
              size="sm"
              h="100%"
              px={3}
              borderRadius={0}
              borderRight="1px solid #e2e2e2"
              onClick={() => textareaRef.current?.focus()}
              icon={<span style={{ fontSize: "15px" }}>✎</span>}
            />
          </Tooltip>

          {/* Run Button */}
          <Tooltip label="Run Code (ರನ್ ಮಾಡಿ)">
            <IconButton
              aria-label="Run Code"
              variant="ghost"
              size="sm"
              h="100%"
              px={4}
              borderRadius={0}
              borderRight="1px solid #e2e2e2"
              onClick={runCode}
              isDisabled={isRunning}
              _hover={{ bg: "#edf2f7" }}
              icon={
                isRunning ? (
                  <Spinner size="xs" color="#333" />
                ) : (
                  <span
                    style={{
                      fontSize: "14px",
                      color: "#333",
                      lineHeight: 1,
                    }}
                  >
                    ▶
                  </span>
                )
              }
            />
          </Tooltip>

          {/* Toggle Output Console */}
          <Tooltip label={showOutput ? "Hide Console" : "Show Console"}>
            <IconButton
              aria-label="Toggle Console"
              variant="ghost"
              size="sm"
              h="100%"
              px={3}
              borderRadius={0}
              borderRight="1px solid #e2e2e2"
              bg={showOutput ? "#f7fafc" : "transparent"}
              onClick={() => setShowOutput((v) => !v)}
              icon={
                <span
                  style={{
                    fontSize: "12px",
                    fontFamily: "monospace",
                    fontWeight: "bold",
                  }}
                >
                  &gt;_
                </span>
              }
            />
          </Tooltip>

          {/* Check Code Quality */}
          <Tooltip label="Check Code Quality (Random Forest & XGBoost)">
            <Button
              variant="ghost"
              size="sm"
              h="100%"
              px={3}
              borderRadius={0}
              borderRight="1px solid #e2e2e2"
              fontSize="xs"
              fontWeight="semibold"
              color="teal.700"
              onClick={checkCodeQuality}
              isLoading={isCheckingQuality}
            >
              ಕೋಡ್ ಗುಣಮಟ್ಟ
            </Button>
          </Tooltip>

          {/* Line-by-line Kannada Explanation */}
          <Tooltip label="Line-by-line Kannada explanation of your Python code">
            <Button
              variant="ghost"
              size="sm"
              h="100%"
              px={3}
              borderRadius={0}
              borderRight="1px solid #e2e2e2"
              fontSize="xs"
              fontWeight="semibold"
              color="blue.700"
              onClick={explainPythonCode}
              isLoading={isExplaining}
            >
              ಕೋಡ್ ವಿವರಣೆ
            </Button>
          </Tooltip>

          {isLoadingPyodide && (
            <HStack spacing={1.5} px={3} color="gray.500" fontSize="xs">
              <Spinner size="xs" />
              <Text>Loading Python...</Text>
            </HStack>
          )}
        </HStack>

        {/* Right Toolbar Actions */}
        <HStack spacing={0} h="100%" flexShrink={0}>
          <Tooltip label="Download main.py">
            <IconButton
              aria-label="Download main.py"
              variant="ghost"
              size="sm"
              h="100%"
              px={3}
              borderRadius={0}
              borderLeft="1px solid #e2e2e2"
              onClick={downloadCode}
              icon={<span style={{ fontSize: "14px" }}>💾</span>}
            />
          </Tooltip>
          <Tooltip label="Clear Code & Output">
            <IconButton
              aria-label="Clear"
              variant="ghost"
              size="sm"
              h="100%"
              px={3}
              borderRadius={0}
              borderLeft="1px solid #e2e2e2"
              onClick={clearEditor}
              icon={<span style={{ fontSize: "14px" }}>✕</span>}
            />
          </Tooltip>
        </HStack>
      </Flex>

      {/* File Tab Bar */}
      <Flex
        align="center"
        justify="space-between"
        bg="#f4f4f4"
        borderBottom="1px solid #d4d4d4"
        h="32px"
      >
        <HStack spacing={0} h="100%">
          <Flex
            align="center"
            px={2}
            h="100%"
            color="#888"
            fontSize="xs"
            userSelect="none"
          >
            &lt; &gt;
          </Flex>
          <Flex
            align="center"
            px={4}
            h="100%"
            bg="#ffffff"
            borderTop="2px solid #222222"
            borderRight="1px solid #d4d4d4"
            borderLeft="1px solid #d4d4d4"
            fontSize="13px"
            fontFamily="sans-serif"
            color="#333333"
          >
            main.py
          </Flex>
        </HStack>

        <HStack spacing={1} pr={2}>
          <Tooltip label="Reset Sample Code">
            <IconButton
              aria-label="Reset Sample"
              variant="ghost"
              size="xs"
              onClick={() => {
                setCode(initialCode);
                setOutput("");
                setHasError(false);
              }}
              icon={<span style={{ fontSize: "14px", fontWeight: "bold" }}>+</span>}
            />
          </Tooltip>
        </HStack>
      </Flex>

      {/* Code Editor with Line Numbers & Syntax Highlighting */}
      <Flex position="relative" height="250px" bg="#ffffff">
        {/* Line Numbers Gutter */}
        <Box
          ref={gutterRef}
          w="40px"
          bg="#f5f5f5"
          borderRight="1px solid #e5e5e5"
          py="8px"
          overflow="hidden"
          userSelect="none"
          flexShrink={0}
        >
          {lines.map((_, idx) => {
            const lineNum = idx + 1;
            const isActive = lineNum === activeLine;
            return (
              <Text
                key={lineNum}
                fontFamily='Consolas, "Courier New", monospace'
                fontSize="13px"
                lineHeight="21px"
                textAlign="right"
                pr={2}
                color={isActive ? "#333333" : "#888888"}
                bg={isActive ? "#eaeaea" : "transparent"}
              >
                {lineNum}
              </Text>
            );
          })}
        </Box>

        {/* Highlight Layer + Transparent Textarea */}
        <Box position="relative" flex="1" overflow="hidden">
          <Box
            as="pre"
            ref={highlightRef}
            m={0}
            p="8px 12px"
            fontFamily='Consolas, "Courier New", monospace'
            fontSize="14px"
            lineHeight="21px"
            whiteSpace="pre"
            overflow="hidden"
            pointerEvents="none"
            position="absolute"
            top={0}
            left={0}
            right={0}
            bottom={0}
            zIndex={1}
          >
            {lines.map((line, idx) => {
              const isActive = idx + 1 === activeLine;
              return (
                <Box
                  key={idx}
                  bg={isActive ? "#f5f5f5" : "transparent"}
                  minH="21px"
                >
                  {highlightPythonLine(line)}
                </Box>
              );
            })}
          </Box>

          <Box
            as="textarea"
            ref={textareaRef}
            value={code}
            onChange={(e: React.ChangeEvent<HTMLTextAreaElement>) => {
              setCode(e.target.value);
              updateActiveLine(e.target);
            }}
            onClick={(e: React.MouseEvent<HTMLTextAreaElement>) =>
              updateActiveLine(e.currentTarget)
            }
            onKeyUp={(e: React.KeyboardEvent<HTMLTextAreaElement>) =>
              updateActiveLine(e.currentTarget)
            }
            onKeyDown={handleKeyDown}
            onScroll={syncScroll}
            spellCheck={false}
            autoCapitalize="off"
            autoComplete="off"
            autoCorrect="off"
            position="absolute"
            top={0}
            left={0}
            w="100%"
            h="100%"
            p="8px 12px"
            m={0}
            border="none"
            outline="none"
            resize="none"
            bg="transparent"
            color="transparent"
            sx={{
              caretColor: "#222222",
              fontFamily: 'Consolas, "Courier New", monospace',
              fontSize: "14px",
              lineHeight: "21px",
              whiteSpace: "pre",
              overflow: "auto",
            }}
            zIndex={2}
          />
        </Box>
      </Flex>

      {/* Output Console */}
      {showOutput && (
        <VStack
          align="stretch"
          spacing={0}
          borderTop="1px solid #d4d4d4"
          bg="#fafafa"
        >
          <Flex
            align="center"
            justify="space-between"
            px={3}
            py={1}
            bg="#f0f0f0"
            borderBottom="1px solid #e0e0e0"
          >
            <Text fontSize="xs" fontWeight="semibold" color="#555">
              Console Output (ಫಲಿತಾಂಶ)
            </Text>
            <Text
              as="button"
              fontSize="xs"
              color="blue.600"
              onClick={() => {
                setOutput("");
                setHasError(false);
              }}
            >
              Clear
            </Text>
          </Flex>
          <Box
            as="pre"
            m={0}
            p={3}
            fontFamily='Consolas, "Courier New", monospace'
            fontSize="13px"
            lineHeight="19px"
            minHeight="90px"
            maxHeight="160px"
            overflowY="auto"
            whiteSpace="pre-wrap"
            wordBreak="break-word"
            bg={hasError ? "#fff5f5" : "#ffffff"}
            color={hasError ? "#c53030" : "#222222"}
          >
            {output || "Click ▶ above to run main.py"}
          </Box>
        </VStack>
      )}

      {/* Code Quality Prediction Panel */}
      {(qualityResult || qualityError) && (
        <Box
          borderTop="1px solid #d4d4d4"
          bg="#f8fafc"
          px={3}
          py={2.5}
        >
          {qualityError ? (
            <Text fontSize="xs" color="red.600">
              {qualityError}
            </Text>
          ) : (
            qualityResult && (
              <VStack align="stretch" spacing={2}>
                <Flex align="center" justify="space-between" wrap="wrap" gap={2}>
                  <HStack spacing={2}>
                    <Text fontSize="xs" fontWeight="bold" color="gray.700">
                      Code Quality:
                    </Text>
                    <Badge
                      colorScheme={
                        qualityResult.quality === "Good"
                          ? "green"
                          : qualityResult.quality === "Moderate"
                          ? "yellow"
                          : "red"
                      }
                      fontSize="xs"
                      px={2}
                      py={0.5}
                      borderRadius="md"
                    >
                      {qualityResult.kannada_label} ({qualityResult.confidence}%)
                    </Badge>
                  </HStack>
                  <HStack spacing={3} fontSize="xs" color="gray.600">
                    <Text>
                      RF: <b>{qualityResult.models.random_forest.label}</b> (
                      {qualityResult.models.random_forest.confidence}%)
                    </Text>
                    <Text>
                      XGBoost: <b>{qualityResult.models.xgboost.label}</b> (
                      {qualityResult.models.xgboost.confidence}%)
                    </Text>
                  </HStack>
                </Flex>
                {qualityResult.suggestions?.length > 0 && (
                  <VStack align="stretch" spacing={0.5}>
                    {qualityResult.suggestions.map((tip, idx) => (
                      <Text key={idx} fontSize="xs" color="gray.700">
                        • {tip}
                      </Text>
                    ))}
                  </VStack>
                )}
              </VStack>
            )
          )}
        </Box>
      )}

      {/* Side-by-Side Line-by-Line Kannada Explanation Panel */}
      {(explainLines.length > 0 || explainError) && (
        <Box
          borderTop="1px solid #d4d4d4"
          bg="#ffffff"
          px={3}
          py={2.5}
        >
          {explainError ? (
            <Text fontSize="xs" color="red.600">
              {explainError}
            </Text>
          ) : (
            <VStack align="stretch" spacing={1.5}>
              <Flex align="center" justify="space-between">
                <Text fontSize="xs" fontWeight="bold" color="blue.700">
                  ಸಾಲು-ಸಾಲಿನ ಕನ್ನಡ ವಿವರಣೆ (Line-by-Line Explanation)
                </Text>
                <Text
                  as="button"
                  fontSize="xs"
                  color="gray.500"
                  onClick={() => setExplainLines([])}
                >
                  Hide
                </Text>
              </Flex>
              <Box
                borderWidth="1px"
                borderColor="#e2e8f0"
                borderRadius="md"
                maxHeight="220px"
                overflowY="auto"
              >
                {explainLines.map((item) => (
                  <Flex
                    key={item.line_no}
                    borderBottom="1px solid #edf2f7"
                    bg={item.is_error ? "#fff5f5" : "white"}
                    fontSize="xs"
                    align="stretch"
                  >
                    <Box
                      w="45%"
                      p={1.5}
                      borderRight="1px solid #e2e8f0"
                      fontFamily='Consolas, "Courier New", monospace'
                      bg="#f8fafc"
                      whiteSpace="pre-wrap"
                      wordBreak="break-word"
                    >
                      <Text as="span" color="gray.500" mr={2}>
                        {item.line_no}.
                      </Text>
                      {item.code}
                    </Box>
                    <Box
                      w="55%"
                      p={1.5}
                      color={item.is_error ? "red.700" : "gray.800"}
                    >
                      {item.kannada_explanation}
                    </Box>
                  </Flex>
                ))}
              </Box>
            </VStack>
          )}
        </Box>
      )}

      {/* White-theme Input Modal */}
      <Modal
        isOpen={inputModalOpen}
        onClose={handleInputCancel}
        initialFocusRef={modalInputRef}
        isCentered
      >
        <ModalOverlay bg="blackAlpha.400" />
        <ModalContent
          bg="#ffffff"
          color="#1a202c"
          borderRadius="lg"
          boxShadow="xl"
          borderWidth="1px"
          borderColor="#e2e8f0"
        >
          <ModalHeader fontSize="md" fontWeight="semibold" pb={2} color="#1a202c">
            Python Input
          </ModalHeader>
          <ModalBody pb={4}>
            {inputPromptText && (
              <Text mb={2} fontSize="sm" color="#2d3748">
                {inputPromptText}
              </Text>
            )}
            <Input
              ref={modalInputRef}
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  e.preventDefault();
                  handleInputSubmit();
                }
              }}
              bg="#ffffff"
              color="#1a202c"
              borderColor="#cbd5e0"
              focusBorderColor="#3182ce"
              placeholder="Enter value..."
            />
          </ModalBody>
          <ModalFooter pt={0}>
            <Button
              size="sm"
              colorScheme="blue"
              mr={2}
              onClick={handleInputSubmit}
            >
              OK
            </Button>
            <Button
              size="sm"
              variant="outline"
              color="#4a5568"
              borderColor="#cbd5e0"
              bg="#ffffff"
              onClick={handleInputCancel}
            >
              Cancel
            </Button>
          </ModalFooter>
        </ModalContent>
      </Modal>
    </Box>
  );
};

export default Editor;
