// Practice page: /question/:topicId  (optionally ?ex=<tutorial example id> from "Try it Yourself")
import { Box, Grid, GridItem } from "@chakra-ui/react";
import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import Header from "./components/Header";
import Question from "./components/Question";
import Editor from "./components/Editor";
import KannadaKeyboardIssue from "./components/KannadaKeyboardIssue";
import ErrorTranslation from "./components/ErrorTranslation";
import { activateModel } from "./services/ModelActivation";
import { findExample } from "./data/course";

function App() {
  const [questionResetKey, setQuestionResetKey] = useState(0);
  const [params] = useSearchParams();
  const exId = params.get("ex"); // in the URL, so it survives a refresh
  const example = findExample(exId)?.example ?? null;

  useEffect(() => {
    activateModel();
  }, []);

  const handleQuestionChange = () => setQuestionResetKey((prev) => prev + 1);
  const k = `${exId ?? "q"}-${questionResetKey}`;

  return (
    <Box>
      <Header />
      <Box bg="blue.600">
        <Question onQuestionChange={handleQuestionChange} exampleId={example ? exId : null} />
      </Box>
      <Grid templateColumns={{ base: "minmax(0, 1fr)", md: "minmax(0, 60%) minmax(0, 40%)" }} gap={1}>
        <GridItem w="100%" overflowX="auto">
          <KannadaKeyboardIssue key={`kb-${k}`} />
        </GridItem>
        <GridItem minHeight="80vh" bg="white" p={4}>
          <Editor key={`ed-${k}`} />
          <ErrorTranslation key={`err-${k}`} />
        </GridItem>
      </Grid>
    </Box>
  );
}

export default App;
