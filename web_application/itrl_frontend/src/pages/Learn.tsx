// W3Schools-style tutorial page: /learn/:chapterId/:pageId
// Left: every chapter and its pages. Right: the page, with Previous / Next at top and bottom.
import { useEffect } from "react";
import { Link as RouterLink, Navigate, useLocation, useParams } from "react-router-dom";
import {
  Badge, Box, Button, Drawer, DrawerBody, DrawerCloseButton, DrawerContent, DrawerHeader, DrawerOverlay, Flex, Heading, HStack, Link, Text, useDisclosure, VStack,
} from "@chakra-ui/react";
import Header from "../components/Header";
import Blocks from "../components/course/Blocks";
import { Chapter, chapters, findPage, OLD_LESSON_IDS, pdfUrl, readingOrder, sources, sourcesChecked } from "../data/course";

function Sidebar({ chapterId, pageId, onPick }: { chapterId: string; pageId: string; onPick?: () => void }) {
  return (
    <VStack as="nav" aria-label="ಪಾಠಗಳ ಪಟ್ಟಿ" align="stretch" spacing={0} data-testid="learn-sidebar">
      {chapters.map((c, ci) => {
        const open = c.id === chapterId;
        return (
          <Box key={c.id}>
            <Link
              as={RouterLink}
              to={`/learn/${c.id}/${c.pages[0].id}`}
              onClick={onPick}
              display="flex"
              gap={2}
              px={3}
              py={2}
              mx={1}
              borderRadius="xl"
              fontWeight={open ? "bold" : "semibold"}
              bg={open ? "brand.50" : undefined}
              _hover={{ bg: "gray.100", textDecoration: "none" }}
            >
              <Text as="span" fontFamily="mono" color="gray.400" fontSize="xs" pt="3px">{String(ci + 1).padStart(2, "0")}</Text>
              <span aria-hidden>{c.icon}</span>
              <span>{c.title}</span>
            </Link>
            {open &&
              c.pages.map((p) => {
                const active = p.id === pageId;
                return (
                  <Link
                    key={p.id}
                    as={RouterLink}
                    to={`/learn/${c.id}/${p.id}`}
                    onClick={onPick}
                    display="block"
                    pl={8}
                    pr={3}
                    py={1.5}
                    mx={2}
                    my={0.5}
                    borderRadius="full"
                    fontSize="sm"
                    bg={active ? "brand.500" : undefined}
                    color={active ? "white" : "ink.800"}
                    aria-current={active ? "page" : undefined}
                    _hover={{ bg: active ? "brand.600" : "brand.100", textDecoration: "none" }}
                  >
                    {p.title}
                  </Link>
                );
              })}
          </Box>
        );
      })}
    </VStack>
  );
}

function PrevNext({ index }: { index: number }) {
  const prev = readingOrder[index - 1];
  const next = readingOrder[index + 1];
  return (
    <Flex justify="space-between" gap={2}>
      {prev ? (
        <Button as={RouterLink} to={`/learn/${prev.chapter.id}/${prev.page.id}`} colorScheme="green" size="sm" data-testid="prev-page">
          ❮ ಹಿಂದಿನದು
        </Button>
      ) : <span />}
      {next ? (
        <Button as={RouterLink} to={`/learn/${next.chapter.id}/${next.page.id}`} colorScheme="green" size="sm" data-testid="next-page">
          ಮುಂದಿನದು ❯
        </Button>
      ) : <span />}
    </Flex>
  );
}

function ChapterEnd({ chapter }: { chapter: Chapter }) {
  const pdf = pdfUrl(chapter);
  return (
    <Box bg="white" borderWidth="1px" borderRadius="xl" p={5} data-testid="chapter-end">
      <Heading size="md" mb={3}>🎯 ಈ ಅಧ್ಯಾಯ ಮುಗಿಯಿತು — ಮುಂದೇನು?</Heading>
      <HStack spacing={2} flexWrap="wrap" mb={5}>
        {chapter.quiz && <Button as={RouterLink} to={`/Quiz${chapter.quiz}`} colorScheme="brand" size="sm">🧩 ರಸಪ್ರಶ್ನೆ (50 ರಲ್ಲಿ 10)</Button>}
        <Button as={RouterLink} to={`/question/${chapter.practice ?? 1}`} variant="outline" size="sm">💻 ಅಭ್ಯಾಸ ಪ್ರಶ್ನೆಗಳು</Button>
        {pdf && <Button as="a" href={pdf} target="_blank" variant="outline" size="sm">📄 PDF ಟಿಪ್ಪಣಿ</Button>}
      </HStack>
      <Heading size="sm" mb={2}>📚 ಮೂಲಗಳು ಮತ್ತು ಹೆಚ್ಚಿನ ಓದು</Heading>
      <VStack align="stretch" spacing={2}>
        {chapter.sources.map(({ id, where }) => {
          const s = sources[id];
          return (
            <Box key={id} fontSize="sm" data-testid="lesson-source">
              <HStack spacing={2} flexWrap="wrap">
                <Link href={s.url} isExternal color="brand.700" fontWeight="semibold" data-no-translate>{s.title}</Link>
                <Badge colorScheme={s.lang.includes("ಕನ್ನಡ") ? "purple" : "gray"}>{s.lang}</Badge>
                <Badge colorScheme={s.free ? "green" : "orange"}>{s.free ? "ಉಚಿತ" : "ಪುಸ್ತಕ ಖರೀದಿ"}</Badge>
              </HStack>
              <Text color="gray.600"><span data-no-translate>{s.by} · {where}</span></Text>
              <Text color="gray.500" fontSize="xs">{s.note}</Text>
            </Box>
          );
        })}
      </VStack>
      <Text fontSize="xs" color="gray.500" mt={4}>
        ಕೊಂಡಿಗಳನ್ನು {sourcesChecked} ರಂದು ಪರಿಶೀಲಿಸಲಾಗಿದೆ. ಈ ಪಾಠಗಳ ಕನ್ನಡ ಬರಹವನ್ನು ಈ ಯೋಜನೆಗಾಗಿ ಬರೆಯಲಾಗಿದೆ; ಕನ್ನಡ ಶಿಕ್ಷಕರು ಇನ್ನೂ ಪರಿಶೀಲಿಸಿಲ್ಲ.
        ಎಲ್ಲಾ ಔಟ್‌ಪುಟ್‌ಗಳನ್ನು ಪೈಥಾನ್ 3.12 ನಲ್ಲಿ ಓಡಿಸಿ ಪಡೆಯಲಾಗಿದೆ.
      </Text>
    </Box>
  );
}

export default function Learn() {
  const { chapterId, pageId } = useParams();
  const { pathname } = useLocation();
  const drawer = useDisclosure();

  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);

  // old single-page lesson links (/learn/functions) keep working
  if (chapterId && !chapters.some((c) => c.id === chapterId) && OLD_LESSON_IDS[chapterId]) {
    const [c, p] = OLD_LESSON_IDS[chapterId];
    return <Navigate to={`/learn/${c}/${p}`} replace />;
  }
  const hit = findPage(chapterId ?? chapters[0].id, pageId);
  if (!hit) return <Navigate to={`/learn/${chapters[0].id}/${chapters[0].pages[0].id}`} replace />;
  const { chapter, page, index } = hit;
  const isLast = chapter.pages[chapter.pages.length - 1].id === page.id;
  const pageNo = chapter.pages.findIndex((p) => p.id === page.id) + 1;

  return (
    <Box>
      <Header />
      <Flex maxW="1400px" mx="auto">
        <Box
          display={{ base: "none", lg: "block" }}
          w="290px"
          flexShrink={0}
          position="sticky"
          top="57px"
          h="calc(100vh - 57px)"
          overflowY="auto"
          bg="white"
          borderRightWidth="1px"
          py={3}
        >
          <Text px={3} pb={2} fontSize="xs" fontWeight="bold" color="gray.500" letterSpacing="wider">ಪೈಥಾನ್ ಟ್ಯುಟೋರಿಯಲ್</Text>
          <Sidebar chapterId={chapter.id} pageId={page.id} />
        </Box>

        <Box flex="1" minW={0} px={{ base: 3, md: 8 }} py={6} maxW="960px" data-testid="learn-page">
          <Button display={{ base: "inline-flex", lg: "none" }} size="sm" mb={3} onClick={drawer.onOpen} variant="outline" bg="white">
            ☰ ಪಾಠಗಳ ಪಟ್ಟಿ
          </Button>
          <PrevNext index={index} />
          <Box mt={5} mb={6}>
            <Text fontSize="sm" color="gray.500">
              {chapter.icon} {chapter.title} · ಪುಟ {pageNo}/{chapter.pages.length}
            </Text>
            <Heading size="xl" mt={1}>{page.title}</Heading>
            <Text color="gray.500" fontFamily="mono" data-no-translate>{page.english}</Text>
            {pageNo === 1 && <Text mt={3} fontSize="lg" color="gray.700">{chapter.intro}</Text>}
          </Box>
          <Blocks blocks={page.blocks} chapter={chapter} />
          <Box mt={8}>{isLast && <ChapterEnd chapter={chapter} />}</Box>
          <Box mt={6} pt={4} borderTopWidth="1px"><PrevNext index={index} /></Box>
        </Box>
      </Flex>

      <Drawer isOpen={drawer.isOpen} placement="left" onClose={drawer.onClose}>
        <DrawerOverlay />
        <DrawerContent>
          <DrawerCloseButton />
          <DrawerHeader>ಪಾಠಗಳ ಪಟ್ಟಿ</DrawerHeader>
          <DrawerBody px={0}>
            <Sidebar chapterId={chapter.id} pageId={page.id} onPick={drawer.onClose} />
          </DrawerBody>
        </DrawerContent>
      </Drawer>
    </Box>
  );
}
