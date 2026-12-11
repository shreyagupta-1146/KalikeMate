// The site's main navigation. Every page shows it (through Header), so a student can always
// reach Learn / Practice / Quiz / Help from anywhere.
import { Box, Button, Flex, HStack, Text } from "@chakra-ui/react";
import { NavLink as RouterNavLink, useLocation } from "react-router-dom";
import { TranslateToggle } from "./TranslateToEnglish";

export const NAV_ITEMS = [
  { to: "/", label: "ಮುಖಪುಟ", icon: "🏠", match: (p: string) => p === "/" },
  { to: "/Tutorials", label: "ಕಲಿಕೆ", icon: "📘", match: (p: string) => p.startsWith("/Tutorials") || p.startsWith("/learn") },
  { to: "/question/1", label: "ಅಭ್ಯಾಸ", icon: "💻", match: (p: string) => p.startsWith("/question") },
  { to: "/quizzes", label: "ರಸಪ್ರಶ್ನೆ", icon: "🧩", match: (p: string) => p.startsWith("/quiz") || /^\/Quiz\d/.test(p) },
  { to: "/about", label: "ನಮ್ಮ ಬಗ್ಗೆ", icon: "ℹ️", match: (p: string) => p.startsWith("/about") },
];

const NavBar = () => {
  const { pathname } = useLocation();
  return (
    <Flex as="nav" aria-label="ಮುಖ್ಯ ಮೆನು" align="center" gap={1} overflowX="auto" flex="1" minW={0} maxW="100%" justify={{ base: "flex-start", md: "flex-end" }}>
      <HStack spacing={1} flexShrink={0}>
        {NAV_ITEMS.map((item) => {
          const active = item.match(pathname);
          return (
            <Button
              key={item.to}
              as={RouterNavLink}
              to={item.to}
              size="sm"
              variant={active ? "solid" : "ghost"}
              colorScheme={active ? "brand" : "gray"}
              aria-current={active ? "page" : undefined}
              data-testid={`nav-${item.to.replace(/\W+/g, "") || "home"}`}
            >
              <Box as="span" aria-hidden mr={1.5}>{item.icon}</Box>
              <Text as="span" whiteSpace="nowrap">{item.label}</Text>
            </Button>
          );
        })}
      </HStack>
      <Box ml={2} flexShrink={0}>
        <TranslateToggle />
      </Box>
    </Flex>
  );
};

export default NavBar;
