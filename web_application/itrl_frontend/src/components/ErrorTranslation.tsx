import React, { useState } from "react";
import {
  Badge,
  Box,
  Button,
  Flex,
  HStack,
  Textarea,
  Text,
  VStack,
} from "@chakra-ui/react";

interface ErrorTranslationProps {}

interface ErrorClassificationResult {
  error_type: string;
  confidence: number;
  kannada_title: string;
  kannada_explanation: string;
  kannada_fix: string;
  models: {
    linear_svm: { name: string; label: string; confidence: number };
    random_forest: { name: string; label: string; confidence: number };
    hybrid: { name: string; label: string; confidence: number };
  };
}

const ErrorTranslation: React.FC<ErrorTranslationProps> = () => {
  const [errorMessage, setErrorMessage] = useState<string>("");
  const [classification, setClassification] =
    useState<ErrorClassificationResult | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);

  const translateErrorMessage = async () => {
    const rawError = errorMessage.trim();
    if (!rawError) return;
    setIsLoading(true);
    try {
      const [translateResp, classifyResp] = await Promise.all([
        fetch("http://127.0.0.1:8001/api/translateError/", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({ text: rawError }),
        }),
        fetch("http://127.0.0.1:8001/api/classify-error/", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({ text: rawError }),
        }),
      ]);

      const translateData = await translateResp.json();
      if (translateData.translatedText) {
        setErrorMessage(translateData.translatedText);
      }

      if (classifyResp.ok) {
        const classifyData = await classifyResp.json();
        setClassification(classifyData);
      }
    } catch (error) {
      console.error("Backend error:", error);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <VStack align="stretch" spacing={2}>
      <HStack className="text-box">
        <Textarea
          className="error-input-field"
          id="errorInputField"
          value={errorMessage}
          placeholder="ದೋಷ ಸಂದೇಶವನ್ನು ಇಲ್ಲಿ ಹಾಕಿ"
          onChange={(e) => setErrorMessage(e.target.value)}
          height="auto"
          minHeight="40px"
          resize="vertical"
        />

        <Button
          className="translate-button"
          onClick={translateErrorMessage}
          colorScheme="teal"
          isLoading={isLoading}
          style={{ width: "190px" }}
        >
          ಅನುವಾದಿಸಿ
        </Button>
      </HStack>

      {classification && (
        <Box
          p={2.5}
          borderWidth="1px"
          borderColor="#cbd5e0"
          borderRadius="md"
          bg="#f8fafc"
        >
          <VStack align="stretch" spacing={1.5}>
            <Flex align="center" justify="space-between" wrap="wrap" gap={2}>
              <HStack spacing={2}>
                <Text fontSize="xs" fontWeight="bold" color="gray.700">
                  Error Class:
                </Text>
                <Badge colorScheme="red" fontSize="xs" px={2} py={0.5}>
                  {classification.error_type} ({classification.confidence}%)
                </Badge>
              </HStack>
              <HStack spacing={3} fontSize="xs" color="gray.600">
                <Text>
                  SVM: <b>{classification.models.linear_svm.label}</b> (
                  {classification.models.linear_svm.confidence}%)
                </Text>
                <Text>
                  RF: <b>{classification.models.random_forest.label}</b> (
                  {classification.models.random_forest.confidence}%)
                </Text>
              </HStack>
            </Flex>
            <Text fontSize="xs" fontWeight="semibold" color="teal.800">
              {classification.kannada_title}
            </Text>
            <Text fontSize="xs" color="gray.700">
              {classification.kannada_explanation}
            </Text>
            {classification.kannada_fix && (
              <Text fontSize="xs" color="blue.700">
                • ಪರಿಹಾರ: {classification.kannada_fix}
              </Text>
            )}
          </VStack>
        </Box>
      )}
    </VStack>
  );
};

export default ErrorTranslation;
