// Printable chapter (/print/:chapterId). tools/make_pdfs.py prints this page with Edge to make
// public/tutorials_pdf/<chapter>.pdf, so the PDF notes always match the on-screen tutorial.
import { useParams } from "react-router-dom";
import { Badge, Box, Code, Heading, HStack, Link, ListItem, SimpleGrid, Table, Tbody, Td, Text, Th, Thead, Tr, UnorderedList, VStack } from "@chakra-ui/react";
import { Block, findChapter, sources, sourcesChecked } from "../data/course";

const Pre = ({ code, tone }: { code: string; tone?: "out" | "bad" | "good" }) => (
  <Code as="pre" display="block" whiteSpace="pre-wrap" p={2} fontSize="11pt" borderRadius="sm"
    bg={tone === "out" ? "gray.100" : tone === "bad" ? "red.50" : tone === "good" ? "green.50" : "#f8f9fb"}
    borderLeft="3px solid" borderColor={tone === "bad" ? "red.400" : tone === "good" ? "green.500" : tone === "out" ? "gray.400" : "brand.400"}
    sx={{ breakInside: "avoid" }}>
    {code}
  </Code>
);

function PrintBlock({ b }: { b: Block }) {
  switch (b.type) {
    case "p": return <Text>{b.text}</Text>;
    case "h": return <Heading size="sm" mt={2}>{b.text}</Heading>;
    case "list": return <UnorderedList>{b.items.map((t, i) => <ListItem key={i}>{t}</ListItem>)}</UnorderedList>;
    case "table":
      return (
        <Table size="sm" sx={{ breakInside: "avoid" }}>
          <Thead><Tr>{b.head.map((h) => <Th key={h} textTransform="none">{h}</Th>)}</Tr></Thead>
          <Tbody>{b.rows.map((r, i) => <Tr key={i}>{r.map((c, j) => <Td key={j}>{c}</Td>)}</Tr>)}</Tbody>
        </Table>
      );
    case "note":
      return <Box borderLeft="4px solid" borderColor={b.kind === "warning" ? "orange.400" : b.kind === "tip" ? "green.400" : "blue.400"} pl={3} sx={{ breakInside: "avoid" }}>
        <b>{b.kind === "warning" ? "⚠️ ಎಚ್ಚರಿಕೆ" : b.kind === "tip" ? "💡 ಸಲಹೆ" : "ℹ️ ಗಮನಿಸಿ"}:</b> {b.text}
      </Box>;
    case "example":
      return (
        <Box sx={{ breakInside: "avoid" }}>
          <Text fontWeight="bold">ಉದಾಹರಣೆ — {b.title}</Text>
          {b.algo.length > 0 && (
            <Box my={1} pl={3} borderLeft="3px solid" borderColor="purple.300">
              <Text fontSize="sm" fontWeight="bold" color="purple.700">ಕನ್ನಡ ಅಲ್ಗಾರಿದಮ್ (ಆಪ್‌ನಲ್ಲಿ ಪರಿಶೀಲಿತ):</Text>
              {b.algo.map((s, i) => <Text key={i} fontSize="sm">{i + 1}. {s.kn} <Code fontSize="xs">→ {s.code.split("\n")[0]}</Code></Text>)}
            </Box>
          )}
          <Pre code={b.code} />
          {b.inputs.length > 0 && <Text fontSize="sm">ಇನ್‌ಪುಟ್: {b.inputs.join(" , ")}</Text>}
          <Text fontSize="sm" color="gray.600">ಔಟ್‌ಪುಟ್:</Text>
          <Pre code={b.output} tone="out" />
        </Box>
      );
    case "mistake":
      return (
        <Box sx={{ breakInside: "avoid" }}>
          <Text fontWeight="bold">🐞 ಸಾಮಾನ್ಯ ತಪ್ಪು — {b.title}</Text>
          <SimpleGrid columns={2} spacing={2}>
            <Box><Pre code={b.code} tone="bad" /><Text fontSize="xs" color="red.700">{b.error}</Text></Box>
            <Box><Pre code={b.fixedCode} tone="good" /></Box>
          </SimpleGrid>
          <Text fontSize="sm">👉 {b.fix}</Text>
        </Box>
      );
    case "exercise":
      return (
        <Box sx={{ breakInside: "avoid" }}>
          <Text fontWeight="bold">✍️ ಅಭ್ಯಾಸ: {b.question}</Text>
          <Pre code={b.code} />
        </Box>
      );
  }
}

export default function PrintChapter() {
  const { chapterId } = useParams();
  const c = findChapter(chapterId);
  if (!c) return <Text p={8}>ಅಧ್ಯಾಯ ಸಿಗಲಿಲ್ಲ</Text>;
  const exercises = c.pages.flatMap((p) => p.blocks.filter((b) => b.type === "exercise")) as Extract<Block, { type: "exercise" }>[];
  return (
    <Box maxW="800px" mx="auto" p={6} bg="white" fontSize="12pt" data-testid="print-chapter" data-no-translate>
      <HStack justify="space-between" borderBottom="3px solid" borderColor="brand.500" pb={2} mb={4}>
        <Box>
          <Text fontSize="sm" color="gray.500">ಕಲಿಕೆಮೇಟ್ · ಪೈಥಾನ್ ಟಿಪ್ಪಣಿ</Text>
          <Heading size="lg">{c.icon} {c.title}</Heading>
          <Text color="gray.500" fontFamily="mono">{c.english}</Text>
        </Box>
        <Badge>{c.level}</Badge>
      </HStack>
      <Text fontSize="lg" mb={4}>{c.intro}</Text>
      <Box mb={4}>
        <Text fontWeight="bold">ಈ ಟಿಪ್ಪಣಿಯಲ್ಲಿ:</Text>
        <UnorderedList>{c.pages.map((p, i) => <ListItem key={p.id}>{i + 1}. {p.title}</ListItem>)}</UnorderedList>
      </Box>
      {c.pages.map((p, i) => (
        <Box key={p.id} mt={6}>
          <Heading size="md" borderBottomWidth="1px" pb={1} mb={3} sx={{ breakAfter: "avoid" }}>{i + 1}. {p.title} <Text as="span" fontSize="sm" color="gray.500" fontFamily="mono">({p.english})</Text></Heading>
          <VStack align="stretch" spacing={3}>{p.blocks.map((b, j) => <PrintBlock key={j} b={b} />)}</VStack>
        </Box>
      ))}
      <Box mt={8} sx={{ breakInside: "avoid" }}>
        <Heading size="sm" mb={2}>ಅಭ್ಯಾಸಗಳ ಉತ್ತರಗಳು</Heading>
        {exercises.map((e, i) => <Text key={i} fontSize="sm">{i + 1}. <Code>{e.answers[0]}</Code></Text>)}
      </Box>
      <Box mt={6} sx={{ breakInside: "avoid" }}>
        <Heading size="sm" mb={2}>ಮೂಲಗಳು ಮತ್ತು ಹೆಚ್ಚಿನ ಓದು</Heading>
        {c.sources.map(({ id, where }) => (
          <Text key={id} fontSize="sm">• <Link href={sources[id].url}>{sources[id].title}</Link> — {sources[id].by}; {where}</Text>
        ))}
        <Text fontSize="xs" color="gray.500" mt={3}>
          ಎಲ್ಲಾ ಔಟ್‌ಪುಟ್‌ಗಳನ್ನು ಪೈಥಾನ್ 3.12 ನಲ್ಲಿ ಓಡಿಸಿ ಪಡೆಯಲಾಗಿದೆ. ಕೊಂಡಿಗಳನ್ನು {sourcesChecked} ರಂದು ಪರಿಶೀಲಿಸಲಾಗಿದೆ. ಆನ್‌ಲೈನ್ ಆವೃತ್ತಿ: /learn/{c.id}
        </Text>
      </Box>
    </Box>
  );
}
