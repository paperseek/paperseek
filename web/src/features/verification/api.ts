import { json } from "../../api/client";
import type { Reference, VerificationDetail, VerificationPage, VerificationSummary } from "../../api/generated";

const path = "/api/v1/verification/history";
const headers = { "Content-Type": "application/json" };

export const verificationApi = {
  create(references: Reference[], use_model: boolean, signal: AbortSignal) {
    return json<VerificationSummary>(path, {
      method: "POST", headers, signal, body: JSON.stringify({ references, use_model }),
    });
  },
  list(query: string, offset: number, signal: AbortSignal) {
    return json<VerificationPage>(path + "?" + new URLSearchParams({ query, offset: String(offset) }), { signal });
  },
  get(id: string, signal?: AbortSignal) {
    return json<VerificationDetail>(path + "/" + encodeURIComponent(id), { signal });
  },
  rename(id: string, title: string) {
    return json<void>(path + "/" + id, { method: "PATCH", headers, body: JSON.stringify({ title }) });
  },
  remove(id: string) {
    return json<void>(path + "/" + id, { method: "DELETE" });
  },
};
