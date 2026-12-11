import { HStack, VStack, Text, Button, AlertDialog, AlertDialogOverlay, AlertDialogContent, AlertDialogHeader, AlertDialogBody, AlertDialogFooter, useDisclosure, Box, SimpleGrid, Spinner, Modal, ModalOverlay, ModalContent, ModalHeader, ModalCloseButton, ModalBody, ModalFooter } from "@chakra-ui/react";
import { useState, useEffect, useRef } from "react";
import { Link as RouterLink, useParams } from 'react-router-dom';
import { findExample } from "../data/course";
import { TopicData } from "./types";
import { API_BASE } from "../utils/api";

// const Question: React.FC = () => {
//   const { topicId } = useParams<{ topicId: string }>();
//   const { isOpen, onOpen, onClose } = useDisclosure();
//   const [isButtonActive, setIsButtonActive] = useState(false);
//   const [questions, setQuestions] = useState<TopicData[]>([]);
//   const [currentQuestionIndex, setCurrentQuestionIndex] = useState(0);
//   const [error, setError] = useState<string | null>(null);
//   const topicImportMap: { [key: string]: () => Promise<any> } = {
//     '1': () => import('../pages/PracticeQuestions/Topic1'),
//     '2': () => import('../pages/PracticeQuestions/Topic2'),
//     '3': () => import('../pages/PracticeQuestions/Topic3'),
//     '4': () => import('../pages/PracticeQuestions/Topic4'),
//     '5': () => import('../pages/PracticeQuestions/Topic5'),
//     '6': () => import('../pages/PracticeQuestions/Topic6'),
//   };

//   useEffect(() => {
//     const loadTopicData = async () => {
//       if (topicId && topicImportMap[topicId]) {  
//         try {
//           const topicModule = await topicImportMap[topicId]();
//           setQuestions(topicModule.practiceQuesData);
//         } catch (error) {
//           console.error("Failed to load topic data", error);
//         }
//       } else {
//         setError('Invalid topic ID');
//       }
//     };

//     loadTopicData();

//     // Set the button to be active after 2 minutes
//     const timer = setTimeout(() => {
//       setIsButtonActive(true);
//     }, 2 * 60 * 1000);

//     return () => clearTimeout(timer);
//   }, []); // Empty dependency array ensures the effect runs only once on component mount

//   const handleButtonClick = () => {
//     onOpen(); // Open the dialog box
//   };

//   const onCloseDialog = () => {
//     onClose(); // Close the dialog box
//   };

//   const leastDestructiveRef = useRef<HTMLElement | null>(null);

//   const nextQuestion = () => {
//     if (currentQuestionIndex < questions.length - 1) {
//       setCurrentQuestionIndex(currentQuestionIndex + 1);
//     }
//   };

//   const previousQuestion = () => {
//     if (currentQuestionIndex > 0) {
//       setCurrentQuestionIndex(currentQuestionIndex - 1);
//     }
//   };

//   if (questions.length === 0) {
//     return <Text>Loading...</Text>;
//   }

//   const currentQuestion = questions[currentQuestionIndex];
  
//   return (
//     <HStack
//       justifyContent="space-between" // Align items to the left and right ends
//       alignItems="center"
//       color="white"
//     >
//       <Box flex="1" minW="240px"> {/* Use Box to take remaining space */}
//         <Text textAlign="center"> ಪ್ರಶ್ನೆ: {currentQuestion.question} </Text>
//       </Box>
//       <Button onClick={handleButtonClick} isDisabled={!isButtonActive} colorScheme="teal">
//         ಸರಿಯಾದ ಉತ್ತರ
//       </Button>
  
//       <AlertDialog isOpen={isOpen} onClose={onCloseDialog} leastDestructiveRef={leastDestructiveRef}>
//         <AlertDialogOverlay>
//           <AlertDialogContent>
//             <AlertDialogHeader>ಸರಿಯಾದ ಉತ್ತರ</AlertDialogHeader>
//             <AlertDialogBody>
//             {currentQuestion.answer}
//             </AlertDialogBody>
//             <AlertDialogFooter>
//               <Button onClick={onCloseDialog}>ಮುಂದುವರೆಯಿರಿ</Button>
//             </AlertDialogFooter>
//           </AlertDialogContent>
//         </AlertDialogOverlay>
//       </AlertDialog>
  
//       <Button onClick={previousQuestion} isDisabled={currentQuestionIndex === 0} colorScheme="teal">
//         ಹಿಂದಿನ ಪ್ರಶ್ನೆ
//       </Button>
//       <Button onClick={nextQuestion} isDisabled={currentQuestionIndex === questions.length - 1} colorScheme="teal">
//         ಮುಂದಿನ ಪ್ರಶ್ನೆ
//       </Button>
//     </HStack>/

interface QuestionProps {
  onQuestionChange?: () => void;
  /** a tutorial example id ("loops.while.2") opened with "Try it Yourself" */
  exampleId?: string | null;
}

/** The question bar when the student came from a tutorial example. */
const ExampleBar: React.FC<{ exampleId: string }> = ({ exampleId }) => {
  const { topicId } = useParams<{ topicId: string }>();
  const { isOpen, onOpen, onClose } = useDisclosure();
  const hit = findExample(exampleId)!;
  const ex = hit.example;
  return (
    <Box color="white" px={4} py={3} data-testid="example-question">
      <HStack justifyContent="space-between" alignItems="flex-start" flexWrap="wrap" gap={3}>
        <Box flex="1" minW="260px">
          <Text fontSize="xs" opacity={0.85}>
            ಪಾಠದ ಉದಾಹರಣೆ · {hit.chapter.icon} {hit.chapter.title} › {hit.page.title}
          </Text>
          <Text fontWeight="bold" fontSize="lg" data-testid="example-task">
            ಪ್ರಶ್ನೆ: {ex.title}
          </Text>
          <Text fontSize="sm" opacity={0.95}>
            ಕೆಳಗಿನ ಔಟ್‌ಪುಟ್ ಬರುವಂತೆ ಪ್ರೋಗ್ರಾಂ ಬರೆಯಿರಿ — ಕನ್ನಡ ಕೀಬೋರ್ಡ್‌ನಲ್ಲಿ ಅಲ್ಗಾರಿದಮ್ ಅನ್ನು ಒಂದೊಂದು ಹಂತವಾಗಿ ಬರೆದು ಸಲ್ಲಿಸಿ, ನಂತರ ಕೋಡ್ ಓಡಿಸಿ.
          </Text>
        </Box>
        <HStack flexWrap="wrap" gap={2}>
          <Button onClick={onOpen} size="sm" colorScheme="yellow" data-testid="example-answer-btn">ಸರಿಯಾದ ಉತ್ತರ</Button>
          <Button as={RouterLink} to={`/learn/${hit.chapter.id}/${hit.page.id}`} size="sm" colorScheme="whiteAlpha" variant="solid">
            ← ಪಾಠಕ್ಕೆ ಹಿಂದಿರುಗಿ
          </Button>
          <Button as={RouterLink} to={`/question/${topicId ?? 1}`} size="sm" colorScheme="teal">
            ಅಭ್ಯಾಸ ಪ್ರಶ್ನೆಗಳು →
          </Button>
        </HStack>
      </HStack>
      <SimpleGrid columns={{ base: 1, md: ex.inputs.length ? 2 : 1 }} spacing={3} mt={2}>
        <Box bg="blackAlpha.300" borderRadius="lg" px={3} py={2}>
          <Text fontSize="xs" opacity={0.85} mb={1}>ನಿರೀಕ್ಷಿತ ಔಟ್‌ಪುಟ್</Text>
          <Box as="pre" fontFamily="mono" fontSize="sm" whiteSpace="pre-wrap" m={0} data-no-translate data-testid="example-expected">{ex.output || "(ಔಟ್‌ಪುಟ್ ಇಲ್ಲ)"}</Box>
        </Box>
        {ex.inputs.length > 0 && (
          <Box bg="blackAlpha.300" borderRadius="lg" px={3} py={2} data-testid="example-inputs">
            <Text fontSize="xs" opacity={0.85} mb={1}>ಪ್ರೋಗ್ರಾಂ ಓಡುವಾಗ ಈ ಇನ್‌ಪುಟ್ ಕೊಡಿ</Text>
            <Text fontFamily="mono" fontSize="sm" data-no-translate>{ex.inputs.join(" , ")}</Text>
          </Box>
        )}
      </SimpleGrid>

      <Modal isOpen={isOpen} onClose={onClose} size="3xl" scrollBehavior="inside">
        <ModalOverlay />
        <ModalContent borderRadius="2xl" data-testid="example-answer">
          <ModalHeader>ಸರಿಯಾದ ಉತ್ತರ — {ex.title}</ModalHeader>
          <ModalCloseButton />
          <ModalBody>
            {ex.algo.length > 0 ? (
              <Box mb={4}>
                <Text fontWeight="bold" mb={2}>ಕನ್ನಡ ಅಲ್ಗಾರಿದಮ್</Text>
                <VStack align="stretch" spacing={1}>
                  {ex.algo.map((s, i) => (
                    <HStack key={i} align="flex-start" bg="purple.50" borderRadius="lg" px={3} py={2} spacing={3}>
                      <Text fontWeight="bold" color="purple.600">{i + 1}.</Text>
                      <Box flex="1">
                        <Text>{s.kn}</Text>
                        <Text fontFamily="mono" fontSize="sm" color="gray.600" data-no-translate>→ {s.code}</Text>
                      </Box>
                    </HStack>
                  ))}
                </VStack>
              </Box>
            ) : (
              <Text fontSize="sm" color="gray.600" mb={3}>ಈ ಉದಾಹರಣೆಗೆ ಪರಿಶೀಲಿಸಿದ ಕನ್ನಡ ಹಂತಗಳಿಲ್ಲ — ಕೋಡ್ ನೋಡಿ ನಿಮ್ಮದೇ ಹಂತಗಳನ್ನು ಬರೆಯಿರಿ.</Text>
            )}
            <Text fontWeight="bold" mb={2}>ಪೈಥಾನ್ ಕೋಡ್</Text>
            <Box as="pre" bg="gray.900" color="green.100" borderRadius="lg" p={3} fontFamily="mono" fontSize="sm" whiteSpace="pre-wrap" data-no-translate data-testid="example-answer-code">{ex.code}</Box>
            <Text fontWeight="bold" mt={3} mb={2}>ಔಟ್‌ಪುಟ್</Text>
            <Box as="pre" bg="gray.100" borderRadius="lg" p={3} fontFamily="mono" fontSize="sm" whiteSpace="pre-wrap" data-no-translate>{ex.output}</Box>
          </ModalBody>
          <ModalFooter>
            <Button onClick={onClose} colorScheme="purple">ಮುಚ್ಚಿ</Button>
          </ModalFooter>
        </ModalContent>
      </Modal>
    </Box>
  );
};

const Question: React.FC<QuestionProps> = ({ onQuestionChange, exampleId }) => {
  if (exampleId && findExample(exampleId)) return <ExampleBar exampleId={exampleId} />;
  return <TopicQuestions onQuestionChange={onQuestionChange} />;
};

const TopicQuestions: React.FC<QuestionProps> = ({ onQuestionChange }) => {
  const { topicId } = useParams<{ topicId: string }>();
  const { isOpen, onOpen, onClose } = useDisclosure();
  const [questions, setQuestions] = useState<TopicData[]>([]);
  const [currentQuestionIndex, setCurrentQuestionIndex] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [translatedAnswer, setTranslatedAnswer] = useState<string>("");
  const [isTranslatingAnswer, setIsTranslatingAnswer] = useState<boolean>(false);
  const topicImportMap: { [key: string]: () => Promise<any> } = {
    '1': () => import('../pages/PracticeQuestions/Topic1'),
    '2': () => import('../pages/PracticeQuestions/Topic2'),
    '3': () => import('../pages/PracticeQuestions/Topic3'),
    '4': () => import('../pages/PracticeQuestions/Topic4'),
    '5': () => import('../pages/PracticeQuestions/Topic5'),
    '6': () => import('../pages/PracticeQuestions/Topic6'),
  };

  useEffect(() => {
    const loadTopicData = async () => {
      if (topicId && topicImportMap[topicId]) {  
        try {
          const topicModule = await topicImportMap[topicId]();
          setQuestions(topicModule.practiceQuesData);
        } catch (error) {
          console.error("Failed to load topic data", error);
        }
      } else {
        setError('Invalid topic ID');
      }
    };

    loadTopicData();
  }, [topicId]); // Include topicId in the dependency array

  const handleButtonClick = async () => {
    onOpen(); // Open the dialog box
    const answerText = questions[currentQuestionIndex]?.answer || "";
    const lines = answerText
      .split("\n")
      .map((l) => l.trim())
      .filter((l) => l.length > 0);

    if (lines.length === 0) {
      setTranslatedAnswer("");
      return;
    }

    setIsTranslatingAnswer(true);
    setTranslatedAnswer("");
    try {
      const results = await Promise.all(
        lines.map(async (line) => {
          const response = await fetch(`${API_BASE}/api/translate/`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ text: line }),
          });
          if (!response.ok) return `# ${line}`;
          const data = await response.json();
          return data.generatedText || `# ${line}`;
        })
      );
      setTranslatedAnswer(results.join("\n"));
    } catch (err) {
      console.error("Failed to translate answer:", err);
      setTranslatedAnswer("ಅನುವಾದಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ (Backend unavailable)");
    } finally {
      setIsTranslatingAnswer(false);
    }
  };

  const onCloseDialog = () => {
    onClose(); // Close the dialog box
  };

  const leastDestructiveRef = useRef<HTMLElement | null>(null);

  const nextQuestion = () => {
    if (currentQuestionIndex < questions.length - 1) {
      setCurrentQuestionIndex(currentQuestionIndex + 1);
      onQuestionChange?.();
    }
  };

  const previousQuestion = () => {
    if (currentQuestionIndex > 0) {
      setCurrentQuestionIndex(currentQuestionIndex - 1);
      onQuestionChange?.();
    }
  };

  if (questions.length === 0) {
    return <Text>Loading...</Text>;
  }

  const currentQuestion = questions[currentQuestionIndex];
  
  return (
    <HStack
      justifyContent="space-between" // Align items to the left and right ends
      alignItems="center"
      color="white"
      flexWrap="wrap"
      gap={2}
      px={3}
      py={2}
    >
      <Box flex="1" minW="240px"> {/* Use Box to take remaining space */}
        <Text textAlign="center"> ಪ್ರಶ್ನೆ: {currentQuestion.question} </Text>
      </Box>
      <Button onClick={handleButtonClick} colorScheme="teal">
        ಸರಿಯಾದ ಉತ್ತರ
      </Button>
  
      <AlertDialog isOpen={isOpen} onClose={onCloseDialog} leastDestructiveRef={leastDestructiveRef} size="3xl" isCentered>
        <AlertDialogOverlay>
          <AlertDialogContent bg="white" color="gray.800">
            <AlertDialogHeader borderBottomWidth="1px">ಸರಿಯಾದ ಉತ್ತರ</AlertDialogHeader>
            <AlertDialogBody py={4}>
              <SimpleGrid columns={{ base: 1, md: 2 }} spacing={4}>
                <VStack align="stretch" spacing={2}>
                  <Text fontWeight="bold" fontSize="sm" color="blue.700">
                    ಕನ್ನಡ ಕೋಡ್ (Kannada Code)
                  </Text>
                  <Box
                    p={3}
                    bg="gray.50"
                    borderWidth="1px"
                    borderRadius="md"
                    whiteSpace="pre-wrap"
                    minH="120px"
                  >
                    {currentQuestion.answer}
                  </Box>
                </VStack>
                <VStack align="stretch" spacing={2}>
                  <HStack justify="space-between">
                    <Text fontWeight="bold" fontSize="sm" color="teal.700">
                      ಪೈಥಾನ್ ಕೋಡ್ (Python Code)
                    </Text>
                    {translatedAnswer && !isTranslatingAnswer && (
                      <Button
                        size="xs"
                        colorScheme="teal"
                        variant="outline"
                        onClick={() => navigator.clipboard.writeText(translatedAnswer)}
                      >
                        Copy Code
                      </Button>
                    )}
                  </HStack>
                  <Box
                    p={3}
                    bg="gray.50"
                    borderWidth="1px"
                    borderRadius="md"
                    whiteSpace="pre-wrap"
                    fontFamily="monospace"
                    minH="120px"
                  >
                    {isTranslatingAnswer ? (
                      <HStack spacing={2}>
                        <Spinner size="sm" />
                        <Text fontFamily="sans-serif" fontSize="sm">Loading...</Text>
                      </HStack>
                    ) : (
                      translatedAnswer
                    )}
                  </Box>
                </VStack>
              </SimpleGrid>
            </AlertDialogBody>
            <AlertDialogFooter borderTopWidth="1px">
              <Button colorScheme="teal" onClick={onCloseDialog}>ಮುಂದುವರೆಯಿರಿ</Button>
            </AlertDialogFooter>
          </AlertDialogContent>
        </AlertDialogOverlay>
      </AlertDialog>
  
      <Button onClick={previousQuestion} isDisabled={currentQuestionIndex === 0} colorScheme="teal">
        ಹಿಂದಿನ ಪ್ರಶ್ನೆ
      </Button>
      <Button onClick={nextQuestion} isDisabled={currentQuestionIndex === questions.length - 1} colorScheme="teal">
        ಮುಂದಿನ ಪ್ರಶ್ನೆ
      </Button>
    </HStack>
  );
};

export default Question;
