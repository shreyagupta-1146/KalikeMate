// Sticky top bar used by every page: college logo, app name, main navigation, English toggle.
import { Box, Flex, HStack, Image, Text } from "@chakra-ui/react";
import { Link as RouterLink } from "react-router-dom";
import headerlogo from "../assets/RVCE NEW-HEADER.jpeg";
import NavBar from "./NavBar";
import { TranslateToggle } from "./TranslateToEnglish";

export const Brand = ({ size = "xl" }: { size?: string }) => (
  <Text as="span" fontSize={size} fontWeight="800" whiteSpace="nowrap" data-no-translate data-testid="brand">
    <Box as="span" color="brand.600">Kalike</Box>
    <Box as="span" color="teal.500">Mate</Box>
  </Text>
);

const Header = () => {
  return (
    <Box as="header" position="sticky" top={0} zIndex={20} bg="whiteAlpha.900" backdropFilter="saturate(180%) blur(8px)" borderBottomWidth="1px" borderColor="gray.200">
      <Flex maxW="1400px" mx="auto" px={{ base: 3, md: 5 }} py={2} align="center" gap={3} wrap={{ base: "wrap", lg: "nowrap" }}>
        <HStack as={RouterLink} to="/" spacing={3} flexShrink={0} _hover={{ textDecoration: "none" }}>
          <Image src={headerlogo} alt="RV College of Engineering" h="38px" objectFit="contain" display={{ base: "none", sm: "block" }} />
          <Brand />
        </HStack>
        {/* the English toggle sits outside the scrollable menu so it is always visible */}
        <Box order={{ base: 2, lg: 3 }} ml="auto" flexShrink={0}>
          <TranslateToggle />
        </Box>
        <Box order={{ base: 3, lg: 2 }} flex={{ base: "0 0 100%", lg: "1 1 0" }} minW={0} display="flex">
          <NavBar />
        </Box>
      </Flex>
    </Box>
  );
};

export default Header;
