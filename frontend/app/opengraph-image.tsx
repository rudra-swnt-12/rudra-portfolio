import { ImageResponse } from "next/og";

export const size = { width: 1200, height: 630 };
export const contentType = "image/png";
export const alt = "Rudra Sawant. I build AI that has to defend its answers.";

export default function Image() {
  return new ImageResponse(
    (
      <div style={{ width: "100%", height: "100%", display: "flex", flexDirection: "column", justifyContent: "space-between", background: "#F2F0E9", color: "#171717", padding: 72, border: "16px solid #171717" }}>
        <div style={{ display: "flex", fontSize: 36 }}>Rudra Sawant</div>
        <div style={{ display: "flex", fontSize: 84, lineHeight: 1.05, maxWidth: 960 }}>I build AI that has to defend its answers.</div>
        <div style={{ display: "flex", alignItems: "center", gap: 24, fontSize: 34 }}>
          <div style={{ width: 64, height: 64, background: "#C7F464", border: "5px solid #171717" }} />
          <div style={{ width: 64, height: 64, borderRadius: 64, background: "#FF704D", border: "5px solid #171717" }} />
          Rudra Sawant, engineering and design
        </div>
      </div>
    ),
    size,
  );
}
