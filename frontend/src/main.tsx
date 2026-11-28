import { StrictMode } from "react";
import { QueryClientProvider } from "@tanstack/react-query";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import { client } from "./api";
import { App } from "./app";
import "./styles.css";

const root = document.getElementById("root");
if (!root) throw new Error("Missing application root.");
createRoot(root).render(<StrictMode><QueryClientProvider client={client}>
  <BrowserRouter><App /></BrowserRouter>
</QueryClientProvider></StrictMode>);
