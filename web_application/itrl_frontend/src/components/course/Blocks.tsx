// Renders one tutorial page's blocks (W3Schools-style): text, examples with "Try it Yourself",
// note boxes, tables, common mistakes and fill-in-the-blank exercises.
import { useState } from "react";
import { Link as RouterLink } from "react-router-dom";
import {
  Badge, Box, Button, Code, Flex, Heading, HStack, Input, ListItem, SimpleGrid, Table, Tbody, Td, Text, Th, Thead, Tr, UnorderedList, VStack,
} from "@chakra-ui/react";
import { Block, Chapter, ExampleBlock, tryItUrl } from "../../data/course";

export const CodeBox = ({ code, tone = "code", testid }: { code: string; tone?: "code" | "out" | "bad" | "good"; testid?: string }) => {
  const styles = {
    code: { bg: "#f8f9fb", color: "ink.900", borderLeft: "4px solid", borderColor: "brand.400" },
    out: { bg: "gray.900", color: "green.200" },
    bad: { bg: "red.50", color: "red.900", borderLeft: "4px solid", borderColor: "red.400" },
    good: { bg: "green.50", color: "green.900", borderLeft: "4px solid", borderColor: "green.400" },
  }[tone];
  return (
    <Code as="pre" display="block" whiteSpace="pre-wrap" p={3} borderRadius="md" fontSize="sm" overflowX="auto" lineHeight="1.6" {...styles} data-no-translate data-testid={testid}>
      {code}
    </Code>
  );
};

const NOTE_STYLE = {
  note: { bg: "blue.50", border: "blue.400", icon: "ℹ️", label: "ಗಮನಿಸಿ" },
  tip: { bg: "green.50", border: "green.400", icon: "💡", label: "ಸಲಹೆ" },
  warning: { bg: "orange.50", border: "orange.400", icon: "⚠️", label: "ಎಚ್ಚರಿಕೆ" },
};

function Example({ b, chapter }: { b: ExampleBlock; chapter: Chapter }) {
  return (
    <Box bg="gray.100" borderRadius="lg" p={{ base: 3, md: 4 }} data-testid="example">
      <Heading size="sm" mb={2}>ಉದಾಹರಣೆ <Text as="span" fontWeight="normal" color="gray.600">— {b.title}</Text></Heading>
      {b.algo.length > 0 ? (
        <SimpleGrid columns={{ base: 1, md: 2 }} spacing={3} mb={2}>
          <Box bg="white" borderRadius="md" p={3} borderLeft="4px solid" borderColor="purple.400" data-testid="algo">
            <HStack justify="space-between" mb={1} flexWrap="wrap">
              <Text fontSize="xs" fontWeight="bold" color="purple.700">ಕನ್ನಡ ಅಲ್ಗಾರಿದಮ್</Text>
              <Badge colorScheme="green" title="ಪ್ರತಿ ಹಂತವನ್ನು ಕಲಿಕೆಮೇಟ್‌ನ ಅನುವಾದ ಮತ್ತು ಕೋಡ್ ಜನರೇಟರ್ ಮೂಲಕ ಓಡಿಸಿ ಪರಿಶೀಲಿಸಲಾಗಿದೆ">✓ ಆಪ್‌ನಲ್ಲಿ ಪರಿಶೀಲಿತ</Badge>
            </HStack>
            <VStack align="stretch" spacing={1}>
              {b.algo.map((s, i) => (
                <Flex key={i} gap={2} fontSize="sm">
                  <Text color="gray.400" fontFamily="mono">{i + 1}.</Text>
                  <Box>
                    <Text>{s.kn}</Text>
                    <Text fontFamily="mono" fontSize="xs" color="brand.700" data-no-translate>→ {s.code.split("\n")[0]}</Text>
                  </Box>
                </Flex>
              ))}
            </VStack>
          </Box>
          <CodeBox code={b.code} />
        </SimpleGrid>
      ) : (
        <Box mb={2}><CodeBox code={b.code} /></Box>
      )}
      {b.inputs.length > 0 && (
        <Text fontSize="xs" color="gray.600" mb={1}>⌨️ ಬಳಕೆದಾರ ಟೈಪ್ ಮಾಡಿದ್ದು: <span data-no-translate>{b.inputs.join(" , ")}</span></Text>
      )}
      <Text fontSize="xs" fontWeight="bold" color="gray.500" mb={1}>ಔಟ್‌ಪುಟ್</Text>
      <CodeBox code={b.output} tone="out" />
      <Button as={RouterLink} to={tryItUrl(chapter, b.exId)} mt={3} size="sm" colorScheme="green" data-testid="tryit">
        ನೀವೇ ಪ್ರಯತ್ನಿಸಿ »
      </Button>
    </Box>
  );
}

function Exercise({ b }: { b: Extract<Block, { type: "exercise" }> }) {
  const [value, setValue] = useState("");
  const [state, setState] = useState<"idle" | "right" | "wrong" | "shown">("idle");
  const [before, after] = b.code.split("____");
  const clean = (s: string) => s.trim().replace(/[“”]/g, '"').replace(/[‘’]/g, "'");
  const check = () => setState(b.answers.some((a) => clean(a) === clean(value)) ? "right" : "wrong");
  return (
    <Box borderWidth="2px" borderColor="brand.200" borderRadius="lg" p={4} bg="white" data-testid="exercise">
      <Heading size="sm" mb={2}>✍️ ಅಭ್ಯಾಸ</Heading>
      <Text mb={2}>{b.question}</Text>
      <Box as="pre" bg="#f8f9fb" p={3} borderRadius="md" fontFamily="mono" fontSize="sm" whiteSpace="pre-wrap" data-no-translate>
        {before}
        <Input
          value={value}
          onChange={(e) => { setValue(e.target.value); setState("idle"); }}
          onKeyDown={(e) => e.key === "Enter" && check()}
          size="xs"
          w={`${Math.max(4, ...b.answers.map((a) => a.length)) + 3}ch`}
          display="inline-block"
          fontFamily="mono"
          bg="yellow.50"
          borderColor={state === "right" ? "green.400" : state === "wrong" ? "red.400" : "gray.300"}
          aria-label="ಖಾಲಿ ಜಾಗ"
          data-testid="exercise-input"
        />
        {after}
      </Box>
      <HStack mt={3} spacing={2} flexWrap="wrap">
        <Button size="sm" colorScheme="brand" onClick={check} data-testid="exercise-check">ಉತ್ತರ ಪರಿಶೀಲಿಸಿ</Button>
        <Button size="sm" variant="ghost" onClick={() => setState("shown")}>ಉತ್ತರ ತೋರಿಸಿ</Button>
        {state === "right" && <Text color="green.600" fontWeight="bold" data-testid="exercise-result">✅ ಸರಿ!</Text>}
        {state === "wrong" && <Text color="red.600" fontWeight="bold" data-testid="exercise-result">❌ ಇನ್ನೊಮ್ಮೆ ಪ್ರಯತ್ನಿಸಿ</Text>}
      </HStack>
      {(state === "right" || state === "shown") && (
        <Box mt={3}>
          <Text fontSize="sm">ಉತ್ತರ: <Code data-no-translate>{b.answers[0]}</Code> · ಔಟ್‌ಪುಟ್:</Text>
          <CodeBox code={b.solutionOutput} tone="out" />
        </Box>
      )}
    </Box>
  );
}

function Mistake({ b }: { b: Extract<Block, { type: "mistake" }> }) {
  return (
    <Box borderWidth="1px" borderRadius="lg" p={4} bg="white" data-testid="mistake">
      <Heading size="sm" mb={2}>🐞 ಸಾಮಾನ್ಯ ತಪ್ಪು: {b.title}</Heading>
      <SimpleGrid columns={{ base: 1, md: 2 }} spacing={3}>
        <Box>
          <Text fontSize="xs" fontWeight="bold" color="red.600" mb={1}>❌ ತಪ್ಪು</Text>
          <CodeBox code={b.code} tone="bad" />
          <Text fontSize="sm" color="red.700" mt={1} fontFamily="mono" data-no-translate>{b.error}</Text>
        </Box>
        <Box>
          <Text fontSize="xs" fontWeight="bold" color="green.700" mb={1}>✅ ಸರಿ</Text>
          <CodeBox code={b.fixedCode} tone="good" />
          {b.fixedOutput && <Box mt={1}><CodeBox code={b.fixedOutput} tone="out" /></Box>}
        </Box>
      </SimpleGrid>
      <Text mt={2} fontSize="sm">👉 {b.fix}</Text>
    </Box>
  );
}

export default function Blocks({ blocks, chapter }: { blocks: Block[]; chapter: Chapter }) {
  return (
    <VStack align="stretch" spacing={5}>
      {blocks.map((b, i) => {
        switch (b.type) {
          case "p":
            return <Text key={i} fontSize="md" lineHeight="1.9">{b.text}</Text>;
          case "h":
            return <Heading key={i} size="md" mt={3} pb={1} borderBottomWidth="1px">{b.text}</Heading>;
          case "list":
            return (
              <UnorderedList key={i} spacing={1} pl={2}>
                {b.items.map((t, j) => <ListItem key={j}>{t}</ListItem>)}
              </UnorderedList>
            );
          case "table":
            return (
              <Box key={i} overflowX="auto" borderWidth="1px" borderRadius="md" bg="white">
                <Table size="sm">
                  <Thead bg="gray.50"><Tr>{b.head.map((h) => <Th key={h} textTransform="none" fontSize="sm">{h}</Th>)}</Tr></Thead>
                  <Tbody>
                    {b.rows.map((r, j) => (
                      <Tr key={j} _even={{ bg: "gray.50" }}>
                        {r.map((c, k) => <Td key={k} fontFamily={k === 0 ? "mono" : undefined}>{c}</Td>)}
                      </Tr>
                    ))}
                  </Tbody>
                </Table>
              </Box>
            );
          case "note": {
            const s = NOTE_STYLE[b.kind];
            return (
              <Box key={i} bg={s.bg} borderLeft="6px solid" borderColor={s.border} p={4} borderRadius="md" data-testid={`note-${b.kind}`}>
                <Text fontWeight="bold" mb={1}>{s.icon} {s.label}</Text>
                <Text>{b.text}</Text>
              </Box>
            );
          }
          case "example":
            return <Example key={i} b={b} chapter={chapter} />;
          case "mistake":
            return <Mistake key={i} b={b} />;
          case "exercise":
            return <Exercise key={i} b={b} />;
          default:
            return null;
        }
      })}
    </VStack>
  );
}
