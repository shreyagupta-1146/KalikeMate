// Learn hub (/Tutorials): every chapter of the tutorial, with its pages, PDF notes, quiz and practice.
import { Link as RouterLink } from "react-router-dom";
import { Badge, Box, Button, Container, Heading, HStack, Link, SimpleGrid, Text, VStack, Wrap } from "@chakra-ui/react";
import Header from "../components/Header";
import { chapters, pdfUrl } from "../data/course";
import { gridBg } from "../theme";

const count = (type: string) => chapters.reduce((n, c) => n + c.pages.reduce((m, p) => m + p.blocks.filter((b) => b.type === type).length, 0), 0);

export default function Tutorials() {
  const pages = chapters.reduce((n, c) => n + c.pages.length, 0);
  return (
    <Box>
      <Header />
      <Box {...gridBg} borderBottomWidth="1px">
        <Container maxW="6xl" py={{ base: 8, md: 12 }}>
          <Text fontFamily="mono" color="brand.600" fontSize="sm" data-no-translate>&gt;&gt;&gt; import python_in_kannada</Text>
          <Heading size="2xl" mt={2}>ಪೈಥಾನ್ ಟ್ಯುಟೋರಿಯಲ್</Heading>
          <Text fontSize="lg" color="gray.600" mt={3} maxW="3xl">
            ಮೊದಲಿನಿಂದ ಹಂತ ಹಂತವಾಗಿ: ಪ್ರತಿ ಪುಟದಲ್ಲಿ ವಿವರಣೆ, ಓಡಿಸಿದ ಉದಾಹರಣೆಗಳು, ಕನ್ನಡ ಅಲ್ಗಾರಿದಮ್, ಸಾಮಾನ್ಯ ತಪ್ಪುಗಳು ಮತ್ತು ಅಭ್ಯಾಸ.
            ಯಾವುದೇ ಉದಾಹರಣೆಯಲ್ಲಿ ‘ನೀವೇ ಪ್ರಯತ್ನಿಸಿ’ ಒತ್ತಿದರೆ ಅದು ಅಭ್ಯಾಸ ಪುಟದಲ್ಲಿ ತೆರೆಯುತ್ತದೆ.
          </Text>
          <Wrap mt={5} spacing={3}>
            <Badge colorScheme="brand" fontSize="sm" px={2} py={1}>{chapters.length} ಅಧ್ಯಾಯಗಳು</Badge>
            <Badge colorScheme="purple" fontSize="sm" px={2} py={1}>{pages} ಪುಟಗಳು</Badge>
            <Badge colorScheme="green" fontSize="sm" px={2} py={1}>{count("example")} ಉದಾಹರಣೆಗಳು</Badge>
            <Badge colorScheme="orange" fontSize="sm" px={2} py={1}>{count("exercise")} ಅಭ್ಯಾಸಗಳು</Badge>
            <Badge colorScheme="red" fontSize="sm" px={2} py={1}>{count("mistake")} ಸಾಮಾನ್ಯ ತಪ್ಪುಗಳು</Badge>
          </Wrap>
          <Button as={RouterLink} to={`/learn/${chapters[0].id}/${chapters[0].pages[0].id}`} colorScheme="brand" size="lg" mt={6} data-testid="start-tutorial">
            ಮೊದಲ ಪಾಠದಿಂದ ಆರಂಭಿಸಿ →
          </Button>
        </Container>
      </Box>

      <Container maxW="6xl" py={10}>
        <SimpleGrid columns={{ base: 1, md: 2 }} spacing={5}>
          {chapters.map((c, i) => {
            const pdf = pdfUrl(c);
            return (
              <Box key={c.id} bg="white" borderWidth="1px" borderRadius="xl" p={5} _hover={{ shadow: "md" }} data-testid="chapter-card">
                <HStack justify="space-between" align="start">
                  <HStack align="start" spacing={3}>
                    <Text fontSize="3xl" lineHeight={1}>{c.icon}</Text>
                    <Box>
                      <Text fontFamily="mono" fontSize="xs" color="gray.400">ಅಧ್ಯಾಯ {i + 1}</Text>
                      <Link as={RouterLink} to={`/learn/${c.id}/${c.pages[0].id}`}>
                        <Heading size="md">{c.title}</Heading>
                      </Link>
                      <Text fontSize="sm" color="gray.500" data-no-translate>{c.english}</Text>
                    </Box>
                  </HStack>
                  <Badge colorScheme={c.level === "ಆರಂಭ" ? "green" : "orange"}>{c.level}</Badge>
                </HStack>
                <Text fontSize="sm" color="gray.600" mt={3}>{c.intro}</Text>
                <VStack align="stretch" spacing={0} mt={3}>
                  {c.pages.map((p, j) => (
                    <Link key={p.id} as={RouterLink} to={`/learn/${c.id}/${p.id}`} fontSize="sm" py={1} color="brand.700">
                      <Text as="span" color="gray.400" fontFamily="mono" mr={2}>{i + 1}.{j + 1}</Text>{p.title}
                    </Link>
                  ))}
                </VStack>
                <HStack mt={4} spacing={2} flexWrap="wrap">
                  {c.quiz && <Button as={RouterLink} to={`/Quiz${c.quiz}`} size="xs" colorScheme="brand" variant="outline">🧩 ರಸಪ್ರಶ್ನೆ</Button>}
                  {c.practice && <Button as={RouterLink} to={`/question/${c.practice}`} size="xs" variant="outline">💻 ಅಭ್ಯಾಸ</Button>}
                  {pdf && <Button as="a" href={pdf} target="_blank" size="xs" variant="outline">📄 PDF</Button>}
                </HStack>
              </Box>
            );
          })}
        </SimpleGrid>
      </Container>
    </Box>
  );
}
