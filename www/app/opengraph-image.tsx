import { ImageResponse } from "next/og";

import { headline, title } from "./_lib/positioning";

export const alt = title;
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function Image() {
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          background: "#F7F4EE",
          padding: "72px 80px",
        }}
      >
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 14,
            fontSize: 26,
            color: "#16130F",
            fontWeight: 600,
          }}
        >
          Stash
        </div>

        <div
          style={{
            display: "flex",
            flexDirection: "column",
            fontSize: 76,
            fontWeight: 600,
            lineHeight: 1.05,
            letterSpacing: -2,
            color: "#16130F",
          }}
        >
          <span>{headline.lead}</span>
          <span style={{ color: "#C4421F" }}>{`${headline.subject}.`}</span>
        </div>

        <div style={{ fontSize: 26, color: "#7C7469" }}>
          Builders and researchers · San Francisco
        </div>
      </div>
    ),
    size,
  );
}
