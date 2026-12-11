// About (/about): what KalikeMate is, how the Kannada -> Python pipeline works, honest test numbers, the team.
import { Avatar, Box, Container, Flex, Heading, HStack, SimpleGrid, Text, VStack, Wrap, WrapItem } from "@chakra-ui/react";
import Header from "../components/Header";
import { gridBg } from "../theme";
import AryaH from "../assets/AryaH.png";
import AryaV from "../assets/AryaV.jpg";
import Chandana from "../assets/Chandana.jpg";
import Goutami from "../assets/Goutami.jpg";
import Manvith from "../assets/Manvith.jpg";
import Nihar from "../assets/Nihar.jpg";
import Siri from "../assets/Siri.jpg";
import Ahana from "../assets/ahana.jpg";

const PIPELINE: [string, string, string][] = [
  ["1", "ಹೆಸರುಗಳ ರಕ್ಷಣೆ", "ವೇರಿಯಬಲ್ ಹೆಸರುಗಳು ಮತ್ತು \"ಉದ್ಧರಣ\" ಒಳಗಿನ ಪಠ್ಯವನ್ನು ಅನುವಾದದ ಮುನ್ನ ಮರೆಮಾಡಲಾಗುತ್ತದೆ, ಹಾಗಾಗಿ ಅವು ಬದಲಾಗುವುದಿಲ್ಲ."],
  ["2", "ಕನ್ನಡ → ಇಂಗ್ಲಿಷ್", "Google ಅನುವಾದ; ಇಂಟರ್ನೆಟ್ ಇಲ್ಲದಿದ್ದರೆ ಆಫ್‌ಲೈನ್ ಪದಕೋಶ. ಸಂಖ್ಯೆಗಳು ಕಳೆದುಹೋದರೆ ಆಪ್ ಎಚ್ಚರಿಸುತ್ತದೆ."],
  ["3", "ಇಂಗ್ಲಿಷ್ → ಪೈಥಾನ್", "ಮೊದಲು ನಿಯಮಗಳು; ಆಗದಿದ್ದರೆ CodeT5 ಮಾದರಿ; ನಂತರ ಡೇಟಾಸೆಟ್ ಹೊಂದಾಣಿಕೆ; ಕೊನೆಗೆ # ಕಾಮೆಂಟ್ (ಊಹಿಸಿ ತಪ್ಪು ಕೋಡ್ ಕೊಡುವುದಿಲ್ಲ)."],
  ["4", "ಓಡಿಸಿ ಮತ್ತು ಕಲಿಯಿರಿ", "Pyodide ಮೂಲಕ ಬ್ರೌಸರ್‌ನಲ್ಲೇ ಪೈಥಾನ್. ದೋಷಗಳು SVM + Random Forest ಮಾದರಿಯಿಂದ ವರ್ಗೀಕರಿಸಿ ಕನ್ನಡದಲ್ಲಿ ವಿವರಿಸಲ್ಪಡುತ್ತವೆ."],
];

// measured with itrl_wapp/eval_codegen.py, eval_translation.py and the error-classifier test (eval_results/)
const NUMBERS: [string, string, string][] = [
  ["94%", "ಕನ್ನಡ ವಾಕ್ಯ → ಸರಿಯಾದ ಕೋಡ್", "50 ‘ಬ್ಲೈಂಡ್’ ವಾಕ್ಯಗಳು (ನಿಯಮ ಬರೆಯುವಾಗ ನೋಡಿರದವು), ಆನ್‌ಲೈನ್"],
  ["90.8%", "ಕನ್ನಡ ವಾಕ್ಯ → ಸರಿಯಾದ ಕೋಡ್", "109 ಅಭಿವೃದ್ಧಿ ವಾಕ್ಯಗಳು, ಆನ್‌ಲೈನ್"],
  ["≈52%", "ಇಂಟರ್ನೆಟ್ ಇಲ್ಲದಾಗ (ಆಫ್‌ಲೈನ್)", "ಅದೇ 109 ವಾಕ್ಯಗಳು — ಆಫ್‌ಲೈನ್ ಪದಕೋಶ ಇನ್ನೂ ದುರ್ಬಲ"],
  ["93%", "ದೋಷ ಪ್ರಕಾರ ಗುರುತಿಸುವಿಕೆ", "73 ನಿಜವಾದ ಪೈಥಾನ್ ದೋಷಗಳು, hybrid ಮಾದರಿ"],
];

const TEAM: [string, string][] = [
  ["Arya H", AryaH], ["Arya V", AryaV], ["Chandana", Chandana], ["Goutami", Goutami],
  ["Manvith", Manvith], ["Nihar", Nihar], ["Siri", Siri], ["Ahana", Ahana],
];

export default function About() {
  return (
    <Box>
      <Header />
      <Box {...gridBg} borderBottomWidth="1px">
        <Container maxW="5xl" py={{ base: 8, md: 12 }}>
          <Heading size="2xl">ಕಲಿಕೆಮೇಟ್ ಬಗ್ಗೆ</Heading>
          <Text fontSize="lg" color="gray.600" mt={3} maxW="3xl">
            ಇಂಗ್ಲಿಷ್ ಇನ್ನೂ ಕಷ್ಟವಾಗಿರುವ ಕನ್ನಡ ಮಾಧ್ಯಮದ ವಿದ್ಯಾರ್ಥಿಗಳು ತಮ್ಮದೇ ಭಾಷೆಯಲ್ಲಿ ಯೋಚಿಸಿ ಪ್ರೋಗ್ರಾಮಿಂಗ್ ಕಲಿಯಲು ಈ ಆಪ್ ಮಾಡಲಾಗಿದೆ:
            ಕನ್ನಡದಲ್ಲಿ ಅಲ್ಗಾರಿದಮ್ ಬರೆಯಿರಿ, ಅದು ಪೈಥಾನ್ ಆಗುವುದನ್ನು ನೋಡಿ, ಓಡಿಸಿ, ದೋಷಗಳನ್ನು ಕನ್ನಡದಲ್ಲಿ ಅರ್ಥಮಾಡಿಕೊಳ್ಳಿ.
          </Text>
        </Container>
      </Box>

      <Container maxW="5xl" py={10}>
        <Heading size="lg" mb={5}>ಇದು ಹೇಗೆ ಕೆಲಸ ಮಾಡುತ್ತದೆ</Heading>
        <SimpleGrid columns={{ base: 1, md: 2 }} spacing={4}>
          {PIPELINE.map(([n, t, d]) => (
            <Flex key={n} gap={4} bg="white" borderWidth="1px" borderRadius="xl" p={5}>
              <Flex w="36px" h="36px" flexShrink={0} borderRadius="full" bg="brand.500" color="white" align="center" justify="center" fontWeight="bold">{n}</Flex>
              <Box>
                <Heading size="sm" mb={1}>{t}</Heading>
                <Text fontSize="sm" color="gray.600">{d}</Text>
              </Box>
            </Flex>
          ))}
        </SimpleGrid>

        <Heading size="lg" mt={12} mb={2}>ಪ್ರಾಮಾಣಿಕ ಪರೀಕ್ಷಾ ಫಲಿತಾಂಶಗಳು</Heading>
        <Text color="gray.600" mb={5}>ಅನುವಾದ ಸುಲಭವಲ್ಲ; ಆಪ್ ಎಲ್ಲಿ ಸರಿ, ಎಲ್ಲಿ ತಪ್ಪುತ್ತದೆ ಎಂದು ಅಳೆದು ಇಲ್ಲಿ ತೋರಿಸಲಾಗಿದೆ.</Text>
        <SimpleGrid columns={{ base: 1, sm: 2, md: 4 }} spacing={4}>
          {NUMBERS.map(([v, t, d]) => (
            <Box key={t + d} bg="white" borderWidth="1px" borderRadius="xl" p={5} data-testid="about-number">
              <Text fontSize="3xl" fontWeight="bold" color="brand.600" fontFamily="mono">{v}</Text>
              <Text fontWeight="semibold" fontSize="sm">{t}</Text>
              <Text fontSize="xs" color="gray.500" mt={1}>{d}</Text>
            </Box>
          ))}
        </SimpleGrid>
        <VStack align="stretch" spacing={1} mt={4} fontSize="sm" color="gray.600">
          <Text>• ಉತ್ತಮ ಫಲಿತಾಂಶಕ್ಕೆ: ‘ವೇರಿಯಬಲ್ ಎ ಗೆ ಸಂಖ್ಯೆ 5 ಅನ್ನು ನಿಯೋಜಿಸಿ’ ಎಂಬಂತೆ ಚಿಕ್ಕ, ಸ್ಪಷ್ಟ ವಾಕ್ಯಗಳನ್ನು ಬರೆಯಿರಿ.</Text>
          <Text>• ‘ಅರ್ಥಮಾಡಿಕೊಂಡದ್ದು (English)’ ಸಾಲನ್ನು ಯಾವಾಗಲೂ ನೋಡಿ — ತಪ್ಪು ಅನುವಾದ ಅಲ್ಲೇ ಕಾಣುತ್ತದೆ.</Text>
          <Text>• ಪಾಠಗಳಲ್ಲಿನ ಪ್ರತಿ ಕನ್ನಡ ಅಲ್ಗಾರಿದಮ್ ಹಂತವನ್ನು ಈ ಆಪ್‌ನಲ್ಲೇ ಓಡಿಸಿ ಪರಿಶೀಲಿಸಲಾಗಿದೆ.</Text>
        </VStack>

        <Heading size="lg" mt={12} mb={5}>ತಂಡ</Heading>
        <Text color="gray.600" mb={5}>ಆರ್.ವಿ. ಕಾಲೇಜ್ ಆಫ್ ಎಂಜಿನಿಯರಿಂಗ್</Text>
        <Wrap spacing={6}>
          {TEAM.map(([name, img]) => (
            <WrapItem key={name}>
              <VStack w="110px">
                <Avatar src={img} name={name} size="xl" />
                <HStack><Text fontWeight="semibold" data-no-translate>{name}</Text></HStack>
              </VStack>
            </WrapItem>
          ))}
        </Wrap>
      </Container>
    </Box>
  );
}
