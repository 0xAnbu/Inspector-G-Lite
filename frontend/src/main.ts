import "./lib/theme.css";
import "./lite/v8.css";
import { mount } from "svelte";
import App from "./lite/Workspace.svelte";
import { enhanceSelects } from "./lite/selects";

mount(App, { target: document.getElementById("app")! });
enhanceSelects();
