import React, { useState } from "react";

export function RathinamLogo({ className = "w-10 h-10", watermark = false }) {
  const [imgFailed, setImgFailed] = useState(false);

  if (!imgFailed) {
    return (
      <img
        src="/assets/rathinam-logo.png"
        alt="Rathinam College logo"
        className={className}
        onError={() => setImgFailed(true)}
      />
    );
  }

  // Fallback placeholder: three interlinked circles
  return (
    <svg
      viewBox="0 0 100 100"
      className={className}
      aria-label="Rathinam College placeholder logo"
      fill="none"
    >
      <circle
        cx="38"
        cy="42"
        r="22"
        stroke={watermark ? "#0f766e" : "#0284c7"}
        strokeWidth="6.5"
      />
      <circle
        cx="62"
        cy="42"
        r="22"
        stroke={watermark ? "#0f766e" : "#0d9488"}
        strokeWidth="6.5"
      />
      <circle
        cx="50"
        cy="63"
        r="22"
        stroke={watermark ? "#0f766e" : "#0369a1"}
        strokeWidth="6.5"
      />
    </svg>
  );
}
