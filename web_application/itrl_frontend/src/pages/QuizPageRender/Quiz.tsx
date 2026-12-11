// One quiz page for every topic.
// Each topic has 50 questions (src/data/quizBank.json, built by tools/make_quiz_bank.py).
// A student gets 10 at a time. The same 10 come back on every visit / restart until the
// student presses "Shuffle", which picks a new 10 (saved in localStorage).
import { useMemo, useState } from "react";
import { useParams, Link as RouterLink } from "react-router-dom";
import { Badge, Box, Button, Code, Flex, Heading, HStack, Progress, Text, VStack } from "@chakra-ui/react";
import Header from "../../components/Header";
import bankJson from "../../data/quizBank.json";
import { QUIZ_SIZE, QuizQuestion, loadSet, newShuffledSet, saveSet } from "./quizSet";

type Bank = Record<string, { title: string; questions: QuizQuestion[] }>;
const bank = bankJson as Bank;

export default function Quiz({ topic: topicProp }: { topic?: string }) {
  const params = useParams();
  const topic = topicProp ?? params.topicId ?? "1";
  return <QuizTopic key={topic} topic={topic} />;
}

function QuizTopic({ topic }: { topic: string }) {
  const entry = bank[topic];

  const [ids, setIds] = useState<string[]>(() => (entry ? loadSet(topic, entry.questions) : []));
  const [current, setCurrent] = useState(0);
  const [score, setScore] = useState(0);
  const [picked, setPicked] = useState<number | null>(null);
  const [done, setDone] = useState(false);

  const questions = useMemo(
    () => ids.map((id) => entry?.questions.find((q) => q.id === id)).filter(Boolean) as QuizQuestion[],
    [ids, entry]
  );

  if (!entry) {
    return (
      <Box>
        <Header />
        <Box p={6}>ಈ ರಸಪ್ರಶ್ನೆ ಇಲ್ಲ (quiz not found).</Box>
      </Box>
    );
  }

  const restart = (nextIds?: string[]) => {
    if (nextIds) setIds(nextIds);
    setCurrent(0);
    setScore(0);
    setPicked(null);
    setDone(false);
  };

  const shuffle = () => {
    const next = newShuffledSet(entry.questions, ids);
    saveSet(topic, next);
    restart(next);
  };

  const q = questions[current];

  const choose = (i: number) => {
    if (picked !== null) return;
    setPicked(i);
    if (q.options[i].isCorrect) setScore((s) => s + 1);
  };

  const next = () => {
    if (current + 1 < questions.length) {
      setCurrent(current + 1);
      setPicked(null);
    } else {
      setDone(true);
    }
  };

  return (
    <Box>
      <Header />
      <Box maxW="820px" mx="auto" p={4} data-testid="quiz-page">
        <Flex justify="space-between" align="center" wrap="wrap" gap={2} mb={3}>
          <Heading size="md">{entry.title}</Heading>
          <HStack>
            <Badge colorScheme="purple" data-testid="bank-size">
              {entry.questions.length} ಪ್ರಶ್ನೆಗಳ ಸಂಗ್ರಹ · {QUIZ_SIZE} ಒಂದು ಬಾರಿಗೆ
            </Badge>
            <Button size="sm" colorScheme="orange" onClick={shuffle} data-testid="shuffle-btn">
              🔀 ಷಫಲ್ (ಹೊಸ 10 ಪ್ರಶ್ನೆಗಳು)
            </Button>
          </HStack>
        </Flex>

        {done ? (
          <VStack spacing={4} py={8} data-testid="quiz-score">
            <Heading as="h1">
              ನಿಮ್ಮ ಅಂಕ: {questions.length} ರಲ್ಲಿ {score}
            </Heading>
            <HStack>
              <Button colorScheme="teal" onClick={() => restart()} data-testid="restart-btn">
                ಅದೇ 10 ಪ್ರಶ್ನೆಗಳನ್ನು ಮತ್ತೆ ಮಾಡಿ
              </Button>
              <Button colorScheme="orange" onClick={shuffle}>
                ಹೊಸ 10 ಪ್ರಶ್ನೆಗಳು
              </Button>
            </HStack>
            <Button as={RouterLink} to="/Tutorials" variant="link">
              ← ಕಲಿಕೆ ಪುಟಕ್ಕೆ
            </Button>
          </VStack>
        ) : (
          q && (
            <Box>
              <Progress value={(current / questions.length) * 100} size="sm" colorScheme="teal" mb={3} />
              <Text fontWeight="bold" mb={1} data-testid="question-number">
                ಪ್ರಶ್ನೆ {current + 1}/{questions.length}
              </Text>
              <Box bg="gray.100" p={4} borderRadius="md" data-testid="question-text" data-qid={q.id}>
                <Text>{q.question}</Text>
                {q.code && (
                  <Code as="pre" display="block" whiteSpace="pre" mt={3} p={3} fontSize="md" data-no-translate>
                    {q.code}
                  </Code>
                )}
              </Box>
              <VStack mt={4} spacing={2} align="stretch">
                {q.options.map((o, i) => {
                  let scheme = "teal";
                  if (picked !== null) scheme = o.isCorrect ? "green" : i === picked ? "red" : "gray";
                  return (
                    <Button
                      key={i}
                      onClick={() => choose(i)}
                      colorScheme={scheme}
                      size="lg"
                      whiteSpace="pre-wrap"
                      height="auto"
                      py={3}
                      fontFamily={/[{}()=\[\]]|^[\w\s.,-]+$/.test(o.answerText) ? "mono" : undefined}
                      data-testid="option"
                    >
                      {o.answerText === "" ? "(ಖಾಲಿ)" : o.answerText}
                    </Button>
                  );
                })}
              </VStack>
              {picked !== null && (
                <Flex mt={4} justify="space-between" align="center" data-testid="feedback">
                  <Text fontWeight="bold" color={q.options[picked].isCorrect ? "green.600" : "red.600"}>
                    {q.options[picked].isCorrect ? "ಸರಿಯಾದ ಉತ್ತರ! 🎉" : "ತಪ್ಪಾಗಿದೆ — ಹಸಿರು ಬಣ್ಣದ ಉತ್ತರ ಸರಿ."}
                  </Text>
                  <Button colorScheme="blue" onClick={next} data-testid="next-btn">
                    {current + 1 < questions.length ? "ಮುಂದಿನ ಪ್ರಶ್ನೆ →" : "ಫಲಿತಾಂಶ ನೋಡಿ"}
                  </Button>
                </Flex>
              )}
            </Box>
          )
        )}
      </Box>
    </Box>
  );
}
