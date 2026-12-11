import React from "react";
import ReactDOM from "react-dom/client";

import { ChakraProvider } from "@chakra-ui/react";
import { createBrowserRouter, RouterProvider } from "react-router-dom";

import App from "./App";
import Quiz from "./pages/QuizPageRender/Quiz";
import Learn from "./pages/Learn";
import PrintChapter from "./pages/PrintChapter";
import { TranslateProvider } from "./components/TranslateToEnglish";
import Tutorials from "./pages/Tutorials";
import About from "./pages/AboutUs";
import Homepage from "./pages/Homepage";
import Quizzes from "./pages/Quizzes";
import theme from "./theme";
import "@fontsource/nunito/400.css";
import "@fontsource/nunito/600.css";
import "@fontsource/nunito/700.css";
import "@fontsource/nunito/800.css";


const router = createBrowserRouter([
  {
    path: "/",
    element: <Homepage></Homepage>,
  },
  {
    path: "/Tutorials",
    element: <Tutorials></Tutorials>,
  },
  {
    path: "/Quiz1",
    element: <Quiz topic="1" />,
  },
  {
    path: "/Quiz2",
    element: <Quiz topic="2" />,
  },
  {
    path: "/Quiz3",
    element: <Quiz topic="3" />,
  },
  {
    path: "/Quiz4",
    element: <Quiz topic="4" />,
  },
  {
    path: "/Quiz5",
    element: <Quiz topic="5" />,
  },
  {
    path: "/Quiz6",
    element: <Quiz topic="6" />,
  },
  {
    path: "/Quiz7",
    element: <Quiz topic="7" />,
  },
  {
    path: "/quizzes",
    element: <Quizzes />,
  },
  {
    path: "/quiz/:topicId",
    element: <Quiz />,
  },
  { path: "/learn", element: <Learn /> },
  { path: "/learn/:chapterId", element: <Learn /> },
  { path: "/learn/:chapterId/:pageId", element: <Learn /> },
  { path: "/print/:chapterId", element: <PrintChapter /> }, // printable chapter, used to build the PDF notes
  {
    path: "/about",
    element: <About></About>,
  },
  {
    path: "/question/:topicId", // practice: Kannada algorithm -> Python, run, errors
    element: <App></App>,
  },
  {
    path: "*",
    element: <Homepage></Homepage>,
  },
]);

ReactDOM.createRoot(document.getElementById("root") as HTMLElement).render(
  <React.StrictMode>
    <ChakraProvider theme={theme}>
      <TranslateProvider>
        <RouterProvider router={router} />
      </TranslateProvider>
    </ChakraProvider>
  </React.StrictMode>
);
