import type { ComputeInstance } from "@/lib/types";

export const RUNTIMES: [ComputeInstance["runtime"], string, string][] = [
  ["vllm", "vLLM · OpenAI-compatible API", "High-throughput serving behind an OpenAI-compatible endpoint."],
  ["ollama", "Ollama", "Simple model runtime with a local model library."],
  ["open_webui", "Open WebUI with Ollama", "Browser chat interface for your team on top of Ollama."],
  [
    "managed",
    "Managed model",
    "You name the model; we install it, keep it updated, monitor it and fix problems. You only use the API.",
  ],
  ["none", "GPU server only", "A clean GPU server with drivers and Docker; you install the software."],
];

export const ACTIVE_STATUSES = ["requested", "awaiting_operator", "provisioning", "running", "terminating"];
export const TERMINABLE_STATUSES = ["requested", "awaiting_operator", "provisioning", "running"];

export const euro = (value: string | number, digits = 2) => `€${Number(value).toFixed(digits)}`;
