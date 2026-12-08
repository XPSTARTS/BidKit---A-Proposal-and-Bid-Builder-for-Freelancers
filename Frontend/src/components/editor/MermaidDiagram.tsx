import React, { useEffect, useId, useState } from "react";
import mermaid from "mermaid";

mermaid.initialize({
  startOnLoad: false,
  securityLevel: "loose",
  theme: "base",
  htmlLabels: false,
  flowchart: {
    htmlLabels: false,
    useMaxWidth: true,
    curve: "basis",
  },
  sequence: {
    useMaxWidth: true,
  },
  themeVariables: {
    fontFamily: "Helvetica, Arial, sans-serif",
    fontSize: "13px",
    primaryColor: "#f8fafc",
    primaryTextColor: "#0f172a",
    primaryBorderColor: "#334155",
    lineColor: "#334155",
    secondaryColor: "#f1f5f9",
    secondaryTextColor: "#0f172a",
    secondaryBorderColor: "#64748b",
    tertiaryColor: "#ffffff",
    tertiaryTextColor: "#0f172a",
    tertiaryBorderColor: "#94a3b8",
    clusterBkg: "#f8fafc",
    clusterBorder: "#94a3b8",
    edgeLabelBackground: "#ffffff",
    nodeTextColor: "#0f172a",
  },
});

const normalizeMermaidSvg = (svg: string): string =>
  svg
    // Replace the FIRST style attribute (the root <svg> carries it) with a
    // predictable, print-friendly one.
    .replace(
      /style="[^"]*"/i,
      'style="max-width: 100%; height: auto; display: block; margin: 0 auto;"'
    )
    // Strip the root <svg>'s fixed width and force width="100%".
    .replace(/<svg\b([^>]*)>/i, (_match: string, attrs: string) => {
      const withoutWidth = attrs.replace(/\swidth="[^"]*"/i, "");
      return `<svg${withoutWidth} width="100%">`;
    });

interface MermaidRendererProps {
  code: string;
  accentColor?: string;
  onSvgRendered?: (svg: string) => void;
}

export const MermaidRenderer: React.FC<MermaidRendererProps> = ({
  code,
  accentColor = "#0F172A",
  onSvgRendered,
}) => {
  const uniqueId = useId().replace(/:/g, "");
  const [svgContent, setSvgContent] = useState<string>("");
  const [renderError, setRenderError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    const renderDiagram = async () => {
      const trimmed = code.trim();
      if (!trimmed) {
        setSvgContent("");
        onSvgRendered?.("");
        return;
      }

      try {
        const { svg } = await mermaid.render(
          `bidkit-mermaid-${uniqueId}-${Date.now()}`,
          trimmed
        );

        if (cancelled) return;

        const cleanedSvg = normalizeMermaidSvg(svg);

        setSvgContent(cleanedSvg);
        setRenderError(null);
        onSvgRendered?.(cleanedSvg);
      } catch (err) {
        if (cancelled) return;
        setRenderError(
          err instanceof Error ? err.message : "Invalid Mermaid diagram syntax."
        );
        setSvgContent("");
        onSvgRendered?.("");
      }
    };

    renderDiagram();
    return () => {
      cancelled = true;
    };
  }, [code, accentColor, uniqueId, onSvgRendered]);

  if (renderError) {
    return (
      <div className="rounded-lg border border-amber-300 bg-amber-50 p-3 text-xs text-amber-900">
        <div className="font-semibold mb-1">Diagram Syntax Preview Fallback</div>
        <pre className="whitespace-pre-wrap font-mono text-[11px] text-slate-700">
          {code}
        </pre>
      </div>
    );
  }

  if (!svgContent) {
    return (
      <div className="py-6 text-center text-xs text-slate-400">
        Rendering vector diagram...
      </div>
    );
  }

  return (
    <div
      className="w-full overflow-x-auto flex justify-center [&_svg]:max-w-full [&_svg]:h-auto"
      dangerouslySetInnerHTML={{ __html: svgContent }}
    />
  );
};