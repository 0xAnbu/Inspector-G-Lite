import "./lib/theme.css";
import { mount } from "svelte";
import App from "./lite/Workspace.svelte";

mount(App, { target: document.getElementById("app")! });
