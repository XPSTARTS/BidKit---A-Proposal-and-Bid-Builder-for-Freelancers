import React, { useEffect, useId, useState } from "react";
import mermaid from "mermaid";

mermaid.initialize({
  startOnLoad: false,
  theme: "default",
  securityLevel: "loose",
  fontFamily: "Inter, Segoe UI, sans-serif",
});

interface MermaidDiagramProps {
  code: string;
}

export const MermaidDiagram: React.FC<MermaidDiagramProps> = ({ code }) => {
  const uniqueId = useId().replace(/:/g, "");
  const [svg, setSvg] = useState<string>("");
  const [renderError, setRenderError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function renderChart() {
      if (!code.trim()) {
        setSvg("");
        return;
      }
      try {
        setRenderError(null);
        const { svg: renderedSvg } = await mermaid.render(`bidkit-mmd-${uniqueId}`, code.trim());
        if (!cancelled) {
          setSvg(renderedSvg);
        }
      } catch (err) {
        if (!cancelled) {
          setRenderError(err instanceof Error ? err.message : "Invalid Mermaid diagram syntax.");
        }
      }
    }

    renderChart();
    return () => {
      cancelled = true;
    };
  }, [code, uniqueId]);

  if (renderError) {
    return (
      <div className="rounded border border-amber-300 bg-amber-50 p-3 text-left text-xs text-amber-900">
        <div className="font-semibold mb-1">Diagram Syntax Preview Notice</div>
        <pre className="whitespace-pre-wrap font-mono text-[11px] text-slate-700">{code}</pre>
      </div>
    );
  }

  return (
    <div
      className="flex justify-center overflow-x-auto py-1 [&_svg]:max-h-[230px] [&_svg]:max-w-full"
      dangerouslySetInnerHTML={{ __html: svg }}
    />
  );
};