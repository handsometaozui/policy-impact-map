import { createRoot } from "react-dom/client";
import "./index.css";
import App from "./App.tsx";

// StrictMode intentionally disabled: G6 canvas lifecycle incompatible with
// double-effect execution (async render() gets destroyed before completing).
createRoot(document.getElementById("root")!).render(<App />);
