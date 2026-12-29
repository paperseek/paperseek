import type { ConnectionKind } from "./store";

export type ProviderSite = "cn" | "intl";

export const KIND_LABELS: Record<ConnectionKind, string> = {
  llm: "LLM",
  embedding: "Embedding",
  reranker: "Rerank",
  decision: "Decision",
  search: "Search",
};

interface SiteConfig {
  baseUrls: Partial<Record<ConnectionKind, string>>;
  models?: Partial<Record<ConnectionKind, string>>;
  keyUrl: string;
}

export const DUAL_SITE_PROVIDERS: Record<string, Record<ProviderSite, SiteConfig>> = {
  moonshot: {
    cn: {
      baseUrls: { llm: "https://api.moonshot.cn/v1" },
      keyUrl: "https://platform.moonshot.cn/console/api-keys",
    },
    intl: {
      baseUrls: { llm: "https://api.moonshot.ai/v1" },
      keyUrl: "https://platform.moonshot.ai/console/api-keys",
    },
  },
  dashscope: {
    cn: {
      baseUrls: {
        llm: "https://dashscope.aliyuncs.com/compatible-mode/v1",
        embedding: "https://dashscope.aliyuncs.com/compatible-mode/v1",
        reranker: "https://dashscope.aliyuncs.com/compatible-api/v1",
        decision: "https://dashscope.aliyuncs.com/compatible-mode/v1",
      },
      keyUrl: "https://bailian.console.aliyun.com/?tab=model#/api-key",
    },
    intl: {
      baseUrls: {
        llm: "https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
        embedding: "https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
        reranker: "https://dashscope-intl.aliyuncs.com/compatible-api/v1",
        decision: "https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
      },
      keyUrl: "https://modelstudio.console.alibabacloud.com/?tab=dashboard#/api-key",
    },
  },
  zhipu: {
    cn: {
      baseUrls: {
        llm: "https://open.bigmodel.cn/api/paas/v4",
        embedding: "https://open.bigmodel.cn/api/paas/v4",
        search: "https://open.bigmodel.cn/api/paas/v4",
      },
      keyUrl: "https://open.bigmodel.cn/usercenter/proj-mgmt/apikeys",
    },
    intl: {
      baseUrls: {
        llm: "https://api.z.ai/api/paas/v4",
        embedding: "https://api.z.ai/api/paas/v4",
      },
      keyUrl: "https://z.ai/manage-apikey/apikey-list",
    },
  },
  siliconflow: {
    cn: {
      baseUrls: {
        llm: "https://api.siliconflow.cn/v1",
        embedding: "https://api.siliconflow.cn/v1",
        reranker: "https://api.siliconflow.cn/v1",
        decision: "https://api.siliconflow.cn/v1",
      },
      keyUrl: "https://cloud.siliconflow.cn/account/ak",
    },
    intl: {
      baseUrls: {
        llm: "https://api.siliconflow.com/v1",
        embedding: "https://api.siliconflow.com/v1",
        reranker: "https://api.siliconflow.com/v1",
      },
      keyUrl: "https://cloud.siliconflow.com/account/ak",
    },
  },
  volcengine: {
    cn: {
      baseUrls: {
        llm: "https://ark.cn-beijing.volces.com/api/v3",
        embedding: "https://ark.cn-beijing.volces.com/api/v3",
      },
      models: { llm: "doubao-seed-2-0-mini-260428" },
      keyUrl: "https://console.volcengine.com/ark/region:ark+cn-beijing/apiKey",
    },
    intl: {
      baseUrls: {
        llm: "https://ark.ap-southeast.bytepluses.com/api/v3",
      },
      models: { llm: "seed-2-0-lite-260428" },
      keyUrl: "https://ai.byteplus.com/ark/region:ap-southeast-1/apikey",
    },
  },
};

export const SINGLE_SITE_KEY_URLS: Record<string, string> = {
  openai: "https://platform.openai.com/api-keys",
  deepseek: "https://platform.deepseek.com/api_keys",
  anthropic: "https://console.anthropic.com/settings/keys",
  google: "https://aistudio.google.com/apikey",
  openrouter: "https://openrouter.ai/settings/keys",
  nvidia: "https://build.nvidia.com/",
  hunyuan: "https://console.cloud.tencent.com/hunyuan/api-key",
  qianfan: "https://console.bce.baidu.com/iam/#/iam/apikey/list",
  modelscope: "https://modelscope.cn/my/myaccesstoken",
  cohere: "https://dashboard.cohere.com/api-keys",
  voyage: "https://dash.voyageai.com/api-keys",
  jina: "https://jina.ai/api-dashboard/key-manager",
  tavily: "https://app.tavily.com/home",
  brave: "https://api-dashboard.search.brave.com/app/keys",
  exa: "https://dashboard.exa.ai/api-keys",
  serper: "https://serper.dev/api-key",
};

const cleanUrl = (value: string) => value.trim().replace(/\/$/, "");

export function defaultSiteForLanguage(language: "zh" | "en"): ProviderSite {
  return language === "zh" ? "cn" : "intl";
}

export function hasDualSites(provider: string, kind: ConnectionKind): boolean {
  const sites = DUAL_SITE_PROVIDERS[provider];
  return Boolean(sites?.cn.baseUrls[kind] && sites?.intl.baseUrls[kind]);
}

export function detectProviderSite(provider: string, kind: ConnectionKind, baseUrl: string): ProviderSite | "" {
  const sites = DUAL_SITE_PROVIDERS[provider];
  if (!sites) return "";
  const url = cleanUrl(baseUrl);
  if (!url) return "";
  if (sites.cn.baseUrls[kind] === url) return "cn";
  if (sites.intl.baseUrls[kind] === url) return "intl";
  return "";
}

export function sitePreset(provider: string, kind: ConnectionKind, site: ProviderSite): { base_url?: string; model?: string } {
  const config = DUAL_SITE_PROVIDERS[provider]?.[site];
  if (!config) return {};
  return {
    base_url: config.baseUrls[kind],
    model: config.models?.[kind],
  };
}

export function officialEndpointSite(
  item: { provider: string; kind: ConnectionKind; base_url: string },
  defaultPresetUrl: string,
): string {
  if (["custom", "ollama", "searxng"].includes(item.provider)) return "";
  const url = cleanUrl(item.base_url);
  if (!url) return "";
  if (item.provider in DUAL_SITE_PROVIDERS) {
    return detectProviderSite(item.provider, item.kind, url);
  }
  if (url === cleanUrl(defaultPresetUrl) || (item.provider === "deepseek" && url === "https://api.deepseek.com/v1")) {
    return "default";
  }
  return "";
}

export function providerKeyLink(
  provider: string,
  kind: ConnectionKind,
  baseUrl: string,
): { url: string; site: ProviderSite | "" } {
  if (provider in DUAL_SITE_PROVIDERS) {
    const detected = detectProviderSite(provider, kind, baseUrl);
    if (detected) {
      return { url: DUAL_SITE_PROVIDERS[provider][detected].keyUrl, site: detected };
    }
    if (!hasDualSites(provider, kind) && DUAL_SITE_PROVIDERS[provider].cn.baseUrls[kind]) {
      return { url: DUAL_SITE_PROVIDERS[provider].cn.keyUrl, site: "" };
    }
    return { url: "", site: "" };
  }
  return { url: SINGLE_SITE_KEY_URLS[provider] || "", site: "" };
}
