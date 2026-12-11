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
import { API_BASE } from "../utils/api";

interface ErrorTranslationProps {}

interface ErrorClassificationResult {
  error_type: string;
  confidence: number;
  kannada_title: string;
  kannada_explanation: string;
  kannada_fix: string;
  decided_by?: string;
  known_class?: boolean;
  uncertain?: boolean;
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
  // how the Kannada text was made: a hand-written template, machine translation, or nothing matched
  const [method, setMethod] = useState<string>("");

  const translateErrorMessage = async () => {
    const rawError = errorMessage.trim();
    if (!rawError) return;
    setIsLoading(true);
    try {
      const [translateResp, classifyResp] = await Promise.all([
        fetch(`${API_BASE}/api/translateError/`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({ text: rawError }),
        }),
        fetch(`${API_BASE}/api/classify-error/`, {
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
      setMethod(translateData.method ?? "");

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

      {method && (
        <Text fontSize="xs" color="gray.600" data-testid="error-method">
          {method === "template" && <Badge colorScheme="green" mr={1}>ಸಿದ್ಧ ವಿವರಣೆ</Badge>}
          {method === "machine" && <Badge colorScheme="orange" mr={1}>ಯಂತ್ರ ಅನುವಾದ</Badge>}
          {method === "none" && <Badge colorScheme="gray" mr={1}>ಅನುವಾದ ಸಿಗಲಿಲ್ಲ</Badge>}
          {method === "template" && "ಈ ದೋಷಕ್ಕೆ ಮೊದಲೇ ಬರೆದ ಕನ್ನಡ ವಿವರಣೆ."}
          {method === "machine" && "ಯಂತ್ರ ಅನುವಾದ — ತಪ್ಪಿರಬಹುದು. ದೋಷದ ಹೆಸರು ಇಂಗ್ಲಿಷ್‌ನಲ್ಲೇ ಉಳಿದಿದೆ."}
        </Text>
      )}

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
            {classification.known_class === false && (
              <Text fontSize="xs" color="purple.700" data-testid="error-unknown">
                ಈ ದೋಷ ಮಾದರಿ ಕಲಿತ 10 ಪ್ರಕಾರಗಳಲ್ಲಿ ಇಲ್ಲ; ದೋಷದ ಹೆಸರಿನಿಂದ ಗುರುತಿಸಲಾಗಿದೆ. ಕೆಳಗಿನ SVM/RF ಊಹೆಗಳನ್ನು ಗಮನಿಸಬೇಡಿ.
              </Text>
            )}
            {classification.uncertain && (
              <Text fontSize="xs" color="orange.700" data-testid="error-uncertain">
                ⚠️ ಮಾದರಿಗೆ ಖಚಿತವಿಲ್ಲ (ವಿಶ್ವಾಸ 50% ಕ್ಕಿಂತ ಕಡಿಮೆ). ಪೂರ್ಣ ದೋಷ ಸಂದೇಶವನ್ನು (ಕೊನೆಯ ಸಾಲು ಸಹಿತ) ಅಂಟಿಸಿದರೆ ಉತ್ತರ ಸುಧಾರಿಸುತ್ತದೆ.
              </Text>
            )}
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
