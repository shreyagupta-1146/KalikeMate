import { HStack, VStack, Text, Button, AlertDialog, AlertDialogOverlay, AlertDialogContent, AlertDialogHeader, AlertDialogBody, AlertDialogFooter, useDisclosure, Box, SimpleGrid, Spinner } from "@chakra-ui/react";
import { useState, useEffect, useRef } from "react";
import { useParams } from 'react-router-dom';
import { TopicData } from "./types";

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
//       <Box flex="1"> {/* Use Box to take remaining space */}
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
}

const Question: React.FC<QuestionProps> = ({ onQuestionChange }) => {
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
          const response = await fetch("http://127.0.0.1:8001/api/translate/", {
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
    >
      <Box flex="1"> {/* Use Box to take remaining space */}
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
