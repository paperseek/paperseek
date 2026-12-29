// Password inputs strip line breaks before Vue sees them. Preserve key boundaries on paste.
export function pasteApiKeys(event: ClipboardEvent) {
  const text = event.clipboardData?.getData("text") ?? "";
  if (!/[\r\n]/.test(text)) return;
  const input = event.currentTarget as HTMLInputElement;
  event.preventDefault();
  input.setRangeText(text.trim().replace(/[\r\n]+/g, ","), input.selectionStart ?? 0, input.selectionEnd ?? 0, "end");
  input.dispatchEvent(new Event("input", { bubbles: true }));
}
