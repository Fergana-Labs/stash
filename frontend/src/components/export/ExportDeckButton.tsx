"use client";

import { useEffect, useRef, useState } from "react";

import { exportPageAsPdf, waitForTask } from "@/lib/integrations";

type Props = {
  pageId: string;
  layout?: string | null;
  contentType?: string | null;
};

function Spinner() {
  return (
    <svg
      className="h-3.5 w-3.5 animate-spin text-brand"
      viewBox="0 0 24 24"
      fill="none"
      aria-hidden
    >
      <circle
        cx="12"
        cy="12"
        r="10"
        stroke="currentColor"
        strokeOpacity="0.25"
        strokeWidth="4"
      />
      <path
        d="M22 12a10 10 0 0 1-10 10"
        stroke="currentColor"
        strokeWidth="4"
        strokeLinecap="round"
      />
    </svg>
  );
}

async function triggerDownload(url: string) {
  // Fetch as a blob so the browser saves the file instead of navigating
  // to it. Works because MinIO returns Access-Control-Allow-Origin for
  // our dev origin; a same-origin signed URL would also work.
  const filename = url.split("/").pop()?.split("?")[0] || "deck.pdf";
  const resp = await fetch(url, { credentials: "omit" });
  if (!resp.ok) throw new Error(`download failed: ${resp.status}`);
  const blob = await resp.blob();
  const objectUrl = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = objectUrl;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(objectUrl);
}

export default function ExportDeckButton({ pageId, layout, contentType }: Props) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [downloadUrl, setDownloadUrl] = useState<string | null>(null);
  const ref = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!downloadUrl && !error) return;
    function onDocClick(e: MouseEvent) {
      if (ref.current && !ref.current.contains(e.target as Node)) {
        setDownloadUrl(null);
        setError(null);
      }
    }
    document.addEventListener("mousedown", onDocClick);
    return () => document.removeEventListener("mousedown", onDocClick);
  }, [downloadUrl, error]);

  if (contentType !== "html" || layout !== "fixed-aspect") return null;

  async function downloadPdf() {
    setBusy(true);
    setError(null);
    setDownloadUrl(null);
    try {
      const { task_id } = await exportPageAsPdf(pageId);
      const task = await waitForTask(task_id);
      const result = task.result as { download_url?: string } | null;
      const url = result?.download_url;
      if (task.state !== "SUCCESS" || typeof url !== "string" || !url) {
        throw new Error(task.error || "PDF export failed");
      }
      setDownloadUrl(url);
      await triggerDownload(url);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div ref={ref} className="relative inline-block">
      <button
        type="button"
        onClick={downloadPdf}
        disabled={busy}
        className="inline-flex cursor-pointer items-center gap-2 rounded-md border border-border bg-surface px-3 py-1.5 text-[13px] font-medium text-foreground hover:bg-raised disabled:cursor-wait disabled:opacity-80"
      >
        {busy && <Spinner />}
        {busy ? "Rendering PDF…" : "Download PDF"}
      </button>
      {downloadUrl && (
        <div className="absolute right-0 top-[calc(100%+6px)] z-20 min-w-[200px] rounded-md border border-border bg-surface p-3 text-[12.5px] text-foreground shadow-[0_8px_20px_rgba(0,0,0,0.12)]">
          <div className="mb-1.5 font-medium">PDF ready</div>
          <a href={downloadUrl} className="text-brand hover:underline">
            Download again
          </a>
          <button
            type="button"
            onClick={() => setDownloadUrl(null)}
            className="ml-3 cursor-pointer text-muted-foreground hover:text-foreground"
          >
            Dismiss
          </button>
        </div>
      )}
      {error && (
        <div className="absolute right-0 top-[calc(100%+6px)] z-20 max-w-[360px] rounded-md bg-red-50 px-3 py-2 text-[12.5px] text-red-700 shadow-sm">
          {error}
          <button
            type="button"
            onClick={() => setError(null)}
            className="ml-2 cursor-pointer underline"
          >
            Dismiss
          </button>
        </div>
      )}
    </div>
  );
}
