// Generated from paperseek_app.configuration. Do not edit.

export const providerDefaults = {
  "openai": ["gpt-6-luna", "openai_responses", "https://api.openai.com/v1"],
  "deepseek": ["deepseek-flash", "openai_chat", "https://api.deepseek.com"],
  "anthropic": ["claude-haiku-5-5", "anthropic_messages", "https://api.anthropic.com"],
  "google": ["gemini-3.8-flash", "openai_chat", "https://generativelanguage.googleapis.com/v1beta/openai"],
  "openrouter": ["openai/gpt-6-luna", "openai_chat", "https://openrouter.ai/api/v1"],
  "dashscope": ["qwen3.8-flash", "openai_chat", "https://dashscope.aliyuncs.com/compatible-mode/v1"],
  "zhipu": ["glm-5.3-flash", "openai_chat", "https://open.bigmodel.cn/api/paas/v4"],
  "moonshot": ["kimi-k2.6", "openai_chat", "https://api.moonshot.cn/v1"],
  "siliconflow": ["deepseek-ai/DeepSeek-V4.1-Flash", "openai_chat", "https://api.siliconflow.cn/v1"],
  "modelscope": ["Qwen/Qwen3-235B-A22B-Instruct-2507", "openai_chat", "https://api-inference.modelscope.cn/v1"],
  "nvidia": ["nvidia/nemotron-3.5-lightning-30b-a3b", "openai_chat", "https://integrate.api.nvidia.com/v1"],
  "volcengine": ["doubao-seed-2-0-mini-260428", "openai_chat", "https://ark.cn-beijing.volces.com/api/v3"],
  "hunyuan": ["hunyuan-turbos-latest", "openai_chat", "https://tokenhub.tencentmaas.com/v1"],
  "qianfan": ["ernie-5.0", "openai_chat", "https://qianfan.baidubce.com/v2"],
  "ollama": ["qwen3:8b", "openai_chat", "http://127.0.0.1:11434/v1"],
  "custom": ["", "openai_chat", ""],
} as const;

export const retrievalProviderDefaults = {
  "local": ["", ""],
  "openai": ["text-embedding-3-small", "https://api.openai.com/v1"],
  "siliconflow": ["BAAI/bge-m3", "https://api.siliconflow.cn/v1"],
  "dashscope": ["text-embedding-v4", "https://dashscope.aliyuncs.com/compatible-mode/v1"],
  "openrouter": ["openai/text-embedding-3-small", "https://openrouter.ai/api/v1"],
  "jina": ["jina-embeddings-v3", "https://api.jina.ai/v1"],
  "voyage": ["voyage-4-lite", "https://api.voyageai.com/v1"],
  "cohere": ["embed-v4.0", "https://api.cohere.com/v2"],
  "zhipu": ["embedding-3", "https://open.bigmodel.cn/api/paas/v4"],
  "modelscope": ["Qwen/Qwen3-Embedding-8B", "https://api-inference.modelscope.cn/v1"],
  "nvidia": ["nvidia/nemotron-3.5-embed-1b", "https://integrate.api.nvidia.com/v1"],
  "ollama": ["qwen3-embedding:0.6b", "http://127.0.0.1:11434/v1"],
  "custom": ["", ""],
} as const;

export const rerankerProviderDefaults = {
  "": ["", ""],
  "siliconflow": ["BAAI/bge-reranker-v2-m3", "https://api.siliconflow.cn/v1"],
  "cohere": ["rerank-v5.0-fast", "https://api.cohere.com/v2"],
  "jina": ["jina-reranker-v3.5", "https://api.jina.ai/v1"],
  "openrouter": ["cohere/rerank-5-fast", "https://openrouter.ai/api/v1"],
  "dashscope": ["qwen3-rerank", "https://dashscope.aliyuncs.com/compatible-api/v1"],
  "voyage": ["rerank-3-lite", "https://api.voyageai.com/v1"],
  "nvidia": ["nvidia/nemotron-3.5-rerank-8b", "https://ai.api.nvidia.com/v1/retrieval/nvidia/nemotron-3.5-rerank-8b/reranking"],
  "custom": ["", ""],
} as const;

export const decisionProviderDefaults = {
  "openrouter": ["typesafe/jev-1.16", "https://openrouter.ai/api/v1"],
  "typesafe": ["jev-1.16.0", "https://api.typesafe.ai/v1"],
  "siliconflow": ["SemIf", "https://api.siliconflow.cn/v1"],
  "dashscope": ["decision-model", "https://dashscope.aliyuncs.com/compatible-mode/v1"],
  "openai": ["gpt-6-luna", "https://api.openai.com/v1"],
  "google": ["gemini-decision-2", "https://generativelanguage.googleapis.com/v1beta"],
  "nvidia": ["nvidia/nemotron-3.5-decision-8b", "https://integrate.api.nvidia.com/v1"],
  "ollama": ["nimble", "http://127.0.0.1:11434/v1"],
  "custom": ["", ""],
} as const;

export const decisionModelOptions = {
  "typesafe": ["jev-1.16.0", "jev-latest", "jev-1.13.0"],
  "siliconflow": ["SemIf", "Kev-4B", "diffusiongemma"],
} as const;

export const searchProviderDefaults = {
  "tavily": ["search", "https://api.tavily.com"],
  "deepseek": ["search", "https://api.deepseek.com"],
  "openai": ["gpt-6-luna", "https://api.openai.com/v1"],
  "exa": ["search", "https://api.exa.ai"],
  "zhipu": ["search_std", "https://open.bigmodel.cn/api/paas/v4"],
  "brave": ["search", "https://api.search.brave.com/res/v1"],
  "serper": ["search", "https://google.serper.dev"],
  "searxng": ["search", ""],
  "custom": ["", ""],
} as const;
