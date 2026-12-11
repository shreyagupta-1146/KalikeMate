// Quiz hub (/quizzes): one quiz per core chapter. Each quiz has 50 questions, shown 10 at a time.
import { Link as RouterLink } from "react-router-dom";
import { Box, Button, Container, Heading, HStack, SimpleGrid, Text } from "@chakra-ui/react";
import Header from "../components/Header";
import { chapters } from "../data/course";
import { gridBg } from "../theme";

export default function Quizzes() {
  const withQuiz = chapters.filter((c) => c.quiz).sort((a, b) => (a.quiz ?? 0) - (b.quiz ?? 0));
  return (
    <Box>
      <Header />
      <Box {...gridBg} borderBottomWidth="1px">
        <Container maxW="5xl" py={10}>
          <Heading size="xl">🧩 ರಸಪ್ರಶ್ನೆಗಳು</Heading>
          <Text color="gray.600" mt={2} maxW="3xl">
            ಪ್ರತಿ ವಿಷಯಕ್ಕೆ 50 ಪ್ರಶ್ನೆಗಳು. ಒಮ್ಮೆಗೆ 10 ಪ್ರಶ್ನೆಗಳು ಬರುತ್ತವೆ; ‘ಷಫಲ್’ ಒತ್ತುವವರೆಗೆ ಅದೇ 10 ಉಳಿಯುತ್ತವೆ, ಹಾಗಾಗಿ ತಪ್ಪಿದ ಪ್ರಶ್ನೆಗಳನ್ನು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಬಹುದು.
          </Text>
        </Container>
      </Box>
      <Container maxW="5xl" py={10}>
        <SimpleGrid columns={{ base: 1, sm: 2, md: 3 }} spacing={5}>
          {withQuiz.map((c) => (
            <Box key={c.id} bg="white" borderWidth="1px" borderRadius="xl" p={5} data-testid="quiz-card">
              <HStack>
                <Text fontSize="2xl">{c.icon}</Text>
                <Box>
                  <Text fontFamily="mono" fontSize="xs" color="gray.400">ರಸಪ್ರಶ್ನೆ {c.quiz}</Text>
                  <Heading size="sm">{c.title}</Heading>
                </Box>
              </HStack>
              <HStack mt={4} spacing={2}>
                <Button as={RouterLink} to={`/Quiz${c.quiz}`} colorScheme="brand" size="sm">ಆರಂಭಿಸಿ</Button>
                <Button as={RouterLink} to={`/learn/${c.id}/${c.pages[0].id}`} variant="ghost" size="sm">ಪಾಠ ಓದಿ</Button>
              </HStack>
            </Box>
          ))}
        </SimpleGrid>
      </Container>
    </Box>
  );
}
