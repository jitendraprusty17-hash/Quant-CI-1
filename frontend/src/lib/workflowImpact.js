import { requestJson } from "./api";

export function scanWorkflowImpact(url, previous, signal) {
  return requestJson("/api/v1/intelligence/workflow-impact", {
    method: "POST",
    signal,
    timeout: 210000,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url, previous }),
  });
}

export async function downloadRouter(policy) {
  const response = await fetch("/api/v1/intelligence/workflow-router", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(policy),
    signal: AbortSignal.timeout(30000),
  });
  if (
    !response.ok ||
    !response.headers.get("content-type")?.startsWith("application/zip")
  ) {
    throw new Error(
      "Could not build the router. Check the workflow names and page assignments.",
    );
  }
  const link = document.createElement("a");
  link.href = URL.createObjectURL(await response.blob());
  link.download = "quantci-pages.zip";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}
