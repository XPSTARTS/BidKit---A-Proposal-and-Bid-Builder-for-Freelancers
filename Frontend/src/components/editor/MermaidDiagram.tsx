import React, { useEffect, useId, useState } from "react";
import mermaid from "mermaid";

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
        mermaid.initialize({
          startOnLoad: false,
          securityLevel: "loose",
          theme: "base",
          themeVariables: {
            fontFamily: "Inter, DejaVu Sans, Arial, sans-serif",
            fontSize: "13px",
            primaryColor: "#F8FAFC",
            primaryTextColor: "#0F172A",
            primaryBorderColor: accentColor,
            lineColor: accentColor,
            secondaryColor: "#F1F5F9",
            tertiaryColor: "#FFFFFF",
            clusterBkg: "#F8FAFC",
            clusterBorder: "#CBD5E1",
            actorBorder: accentColor,
            actorBkg: "#F8FAFC",
            actorTextColor: "#0F172A",
            signalColor: "#0F172A",
            signalTextColor: "#0F172A",
          },
        });

        const { svg } = await mermaid.render(`bidkit-mermaid-${uniqueId}-${Date.now()}`, trimmed);
        if (!cancelled) {
          setSvgContent(svg);
          setRenderError(null);
          onSvgRendered?.(svg);
        }
      } catch (err) {
        if (!cancelled) {
          setRenderError(err instanceof Error ? err.message : "Invalid Mermaid diagram syntax.");
          setSvgContent("");
          onSvgRendered?.("");
        }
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
        <pre className="whitespace-pre-wrap font-mono text-[11px] text-slate-700">{code}</pre>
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