// Landing page: what KalikeMate is, a live-looking example of "Kannada -> Python",
// and big, clear doors into Learn / Practice / Quiz.
import { Badge, Box, Button, Code, Flex, Heading, HStack, SimpleGrid, Stack, Text, VStack } from "@chakra-ui/react";
import { Link as RouterLink } from "react-router-dom";
import Header from "../components/Header";
import { gridBg } from "../theme";
import { TOPICS } from "../data/topics";
import { chapters } from "../data/course";

const FEATURES = [
  { icon: "📘", title: "ಕನ್ನಡದಲ್ಲಿ ಪಾಠಗಳು", text: `${chapters.length} ಅಧ್ಯಾಯಗಳ, ${chapters.reduce((n, c) => n + c.pages.length, 0)} ಪುಟಗಳ ಟ್ಯುಟೋರಿಯಲ್ — ಓಡಿಸಿದ ಉದಾಹರಣೆಗಳು, ಸಾಮಾನ್ಯ ತಪ್ಪುಗಳು, ಅಭ್ಯಾಸ, ಮೂಲಗಳೊಂದಿಗೆ.`, to: "/Tutorials", cta: "ಕಲಿಯಲು ಶುರು" },
  { icon: "💻", title: "ಕನ್ನಡದಲ್ಲಿ ಬರೆಯಿರಿ, ಪೈಥಾನ್ ಪಡೆಯಿರಿ", text: "ಅಲ್ಗಾರಿದಮ್ ಅನ್ನು ಕನ್ನಡದಲ್ಲಿ (ಅಥವಾ ಕಂಗ್ಲಿಷ್‌ನಲ್ಲಿ) ಬರೆಯಿರಿ; ಅದು ಪೈಥಾನ್ ಕೋಡ್ ಆಗುತ್ತದೆ. ಬ್ರೌಸರ್‌ನಲ್ಲೇ ಓಡಿಸಿ.", to: "/question/1", cta: "ಅಭ್ಯಾಸ ಮಾಡಿ" },
  { icon: "🧩", title: "ರಸಪ್ರಶ್ನೆಗಳು", text: "ಪ್ರತಿ ವಿಷಯಕ್ಕೆ 50 ಪ್ರಶ್ನೆಗಳು; ಒಮ್ಮೆಗೆ 10. ಹೊಸ 10 ಬೇಕಾದಾಗ ‘ಶಫಲ್’ ಒತ್ತಿ.", to: "/quizzes", cta: "ರಸಪ್ರಶ್ನೆ ಆಡಿ" },
  { icon: "🐞", title: "ದೋಷಗಳು ಕನ್ನಡದಲ್ಲಿ", text: "ಪೈಥಾನ್ ದೋಷ ಸಂದೇಶದ ಅರ್ಥ, ಕಾರಣ ಮತ್ತು ಪರಿಹಾರ ಕನ್ನಡದಲ್ಲಿ; ಕೋಡ್‌ನ ಪ್ರತಿ ಸಾಲಿನ ವಿವರಣೆ.", to: "/question/1", cta: "ಪ್ರಯತ್ನಿಸಿ" },
  { icon: "⌨️", title: "ಕಂಗ್ಲಿಷ್ ಕೀಬೋರ್ಡ್", text: "ಕನ್ನಡ ಕೀಬೋರ್ಡ್ ಇಲ್ಲವೇ? ‘namaskaara’ ಎಂದು ಇಂಗ್ಲಿಷ್ ಅಕ್ಷರಗಳಲ್ಲಿ ಬರೆಯಿರಿ — ‘ನಮಸ್ಕಾರ’ ಆಗುತ್ತದೆ.", to: "/question/1", cta: "ಬಳಸಿ ನೋಡಿ" },
  { icon: "🌐", title: "English ನಲ್ಲಿ ಓದಿ", text: "ಮೇಲಿನ ‘English’ ಬಟನ್ ಒತ್ತಿದರೆ ಪುಟ ಇಂಗ್ಲಿಷ್‌ನಲ್ಲಿ ಕಾಣುತ್ತದೆ. ಕೋಡ್ ಎಂದಿಗೂ ಅನುವಾದವಾಗುವುದಿಲ್ಲ.", to: "/Tutorials", cta: "ಪಾಠಗಳಿಗೆ" },
];

const STEPS = [
  ["1", "ಕನ್ನಡದಲ್ಲಿ ಹಂತ ಬರೆಯಿರಿ", "ಎ ಮತ್ತು ಬಿ ಅನ್ನು ಕೂಡಿಸಿ"],
  ["2", "ಕೋಡ್ ಪಡೆಯಿರಿ", "result = a + b"],
  ["3", "ಓಡಿಸಿ ನೋಡಿ", "▶ ಔಟ್‌ಪುಟ್"],
  ["4", "ದೋಷ ಬಂದರೆ ಕನ್ನಡದಲ್ಲಿ ಅರ್ಥ", "NameError → ಹೆಸರಿನ ದೋಷ"],
];

const Homepage: React.FC = () => {
  return (
    <Box>
      <Header />

      {/* hero */}
      <Box {...gridBg} borderBottomWidth="1px" borderColor="gray.200">
        <Flex maxW="1200px" mx="auto" px={{ base: 4, md: 8 }} py={{ base: 10, md: 16 }} gap={10} align="center" direction={{ base: "column", lg: "row" }}>
          <VStack align="start" spacing={5} flex="1">
            <Badge colorScheme="yellow" fontSize="sm" px={3} py={1}>👋 ಹೊಸಬರಿಗೆ ಸ್ವಾಗತ</Badge>
            <Heading size="2xl" lineHeight="1.25">
              ಕನ್ನಡದಲ್ಲಿ ಯೋಚಿಸಿ, <Box as="span" color="brand.600">ಪೈಥಾನ್‌ನಲ್ಲಿ</Box> ಕೋಡ್ ಮಾಡಿ
            </Heading>
            <Text fontSize="lg" color="gray.700" maxW="560px">
              ಕಲಿಕೆಮೇಟ್ ಕನ್ನಡ ಮಾಧ್ಯಮದ ವಿದ್ಯಾರ್ಥಿಗಳಿಗೆ ಪ್ರೋಗ್ರಾಮಿಂಗ್ ಕಲಿಸುವ ಸರಳ ಸಾಧನ. ಪಾಠ ಓದಿ, ಕನ್ನಡದಲ್ಲಿ ಅಲ್ಗಾರಿದಮ್ ಬರೆಯಿರಿ,
              ಅದು ಪೈಥಾನ್ ಆಗುವುದನ್ನು ನೋಡಿ, ಓಡಿಸಿ, ತಪ್ಪುಗಳಿಂದ ಕಲಿಯಿರಿ — ನಿಮ್ಮದೇ ವೇಗದಲ್ಲಿ.
            </Text>
            <Stack direction={{ base: "column", sm: "row" }} spacing={3}>
              <Button as={RouterLink} to="/Tutorials" size="lg" colorScheme="brand" data-testid="start-learning">
                📘 ಕಲಿಯಲು ಶುರು ಮಾಡಿ
              </Button>
              <Button as={RouterLink} to="/question/1" size="lg" variant="outline" colorScheme="brand" bg="white">
                💻 ನೇರವಾಗಿ ಕೋಡ್ ಮಾಡಿ
              </Button>
            </Stack>
          </VStack>

          {/* example card: what the app does, in one glance */}
          <Box flex="1" w="100%" maxW="520px" bg="gray.900" color="gray.100" borderRadius="2xl" boxShadow="2xl" overflow="hidden">
            <HStack px={4} py={2} bg="gray.800" spacing={2}>
              <Box w="10px" h="10px" borderRadius="full" bg="red.400" />
              <Box w="10px" h="10px" borderRadius="full" bg="yellow.400" />
              <Box w="10px" h="10px" borderRadius="full" bg="green.400" />
              <Text fontSize="xs" color="gray.400" ml={2} fontFamily="mono" data-no-translate>kalikemate.py</Text>
            </HStack>
            <Box p={5} fontFamily="mono" fontSize="sm">
              {/* every Kannada line here was run through the app's own translator + code generator */}
              <Text color="yellow.300"># ಬಳಕೆದಾರರಿಂದ ಸಂಖ್ಯೆ ಎ ಅನ್ನು ಇನ್‌ಪುಟ್ ಆಗಿ ತೆಗೆದುಕೊಳ್ಳಿ</Text>
              <Text data-no-translate>a = int(input("Enter a: "))</Text>
              <Text color="yellow.300" mt={2}># ವೇರಿಯಬಲ್ ಬಿ ಗೆ ಸಂಖ್ಯೆ 5 ಅನ್ನು ನಿಯೋಜಿಸಿ</Text>
              <Text data-no-translate>b = 5</Text>
              <Text color="yellow.300" mt={2}># ಎ ಮತ್ತು ಬಿ ಯ ಮೊತ್ತವನ್ನು ಫಲಿತಾಂಶದಲ್ಲಿ ಸಂಗ್ರಹಿಸಿ</Text>
              <Text data-no-translate>result = a + b</Text>
              <Text color="yellow.300" mt={2}># ಫಲಿತಾಂಶವನ್ನು ಮುದ್ರಿಸಿ</Text>
              <Text data-no-translate>print(result)</Text>
              <Box mt={4} pt={3} borderTopWidth="1px" borderColor="gray.700" color="green.300" data-no-translate>
                {">>> Enter a: 7"}
                <br />
                {">>> 12"}
              </Box>
            </Box>
          </Box>
        </Flex>
      </Box>

      {/* how it works */}
      <Box maxW="1200px" mx="auto" px={{ base: 4, md: 8 }} py={10}>
        <Heading size="lg" mb={6}>ಇದು ಹೇಗೆ ಕೆಲಸ ಮಾಡುತ್ತದೆ?</Heading>
        <SimpleGrid columns={{ base: 1, sm: 2, md: 4 }} spacing={4}>
          {STEPS.map(([n, title, ex]) => (
            <Box key={n} bg="white" p={5} borderRadius="xl" borderWidth="1px">
              <Flex w="34px" h="34px" borderRadius="full" bg="brand.500" color="white" align="center" justify="center" fontWeight="bold" mb={3}>
                {n}
              </Flex>
              <Text fontWeight="bold">{title}</Text>
              <Code mt={2} colorScheme="purple" fontSize="sm">{ex}</Code>
            </Box>
          ))}
        </SimpleGrid>

        {/* features */}
        <Heading size="lg" mt={12} mb={6}>ಇಲ್ಲಿ ಏನೇನು ಮಾಡಬಹುದು</Heading>
        <SimpleGrid columns={{ base: 1, md: 2, lg: 3 }} spacing={5}>
          {FEATURES.map((f) => (
            <Flex key={f.title} direction="column" bg="white" p={6} borderRadius="xl" borderWidth="1px" _hover={{ boxShadow: "lg", transform: "translateY(-2px)" }} transition="all .15s">
              <Text fontSize="3xl" aria-hidden>{f.icon}</Text>
              <Heading size="md" mt={2} mb={2}>{f.title}</Heading>
              <Text color="gray.600" flex="1">{f.text}</Text>
              <Button as={RouterLink} to={f.to} mt={4} alignSelf="start" variant="link" colorScheme="brand">
                {f.cta} →
              </Button>
            </Flex>
          ))}
        </SimpleGrid>

        {/* topic path */}
        <Heading size="lg" mt={12} mb={2}>ಕಲಿಕೆಯ ದಾರಿ</Heading>
        <Text color="gray.600" mb={5}>ಮೇಲಿನಿಂದ ಕೆಳಗೆ ಕ್ರಮವಾಗಿ ಕಲಿತರೆ ಸುಲಭ.</Text>
        <Flex gap={3} wrap="wrap">
          {TOPICS.map((t, i) => (
            <Button key={t.id} as={RouterLink} to="/Tutorials" variant="outline" bg="white" size="md">
              <Box as="span" color="gray.400" mr={2} fontFamily="mono">{String(i + 1).padStart(2, "0")}</Box>
              {t.icon} {t.title}
            </Button>
          ))}
        </Flex>
      </Box>

      <Box as="footer" borderTopWidth="1px" borderColor="gray.200" py={6} textAlign="center" color="gray.500" fontSize="sm">
        ಕಲಿಕೆಮೇಟ್ · ಆರ್.ವಿ. ಇಂಜಿನಿಯರಿಂಗ್ ಕಾಲೇಜು · ಹ್ಯಾಪಿ ಕೋಡಿಂಗ್! <span data-no-translate>{"</>"}</span>
      </Box>
    </Box>
  );
};

export default Homepage;
