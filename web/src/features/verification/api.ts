import { json } from "../../api/client";
import type { VerificationJob, VerificationDetail, VerificationPage, VerificationSummary } from "../../api/generated";

const path = "/api/v1/verification/history";
const headers = { "Content-Type": "application/json" };

export const verificationApi = {
  run(payload: VerificationJob) {
    return json<VerificationSummary>("/api/v1/verification/jobs", {
      method: "POST", headers, body: JSON.stringify(payload),
    });
  },
  pause(id: string) {
    return json<void>(path + "/" + encodeURIComponent(id) + "/pause", { method: "POST" });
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
