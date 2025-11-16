import os
import json
from pathlib import Path
from textwrap import indent

TOKENS_PATH = Path("ios/DesignSystem/tokens.json")
OUT_PATH = Path("ios/DesignSystem/DesignSystem.swift")

HEADER = """//
//  DesignSystem.swift
//  ParentingAssistant
//
//  AUTO-GENERATED FILE. DO NOT EDIT BY HAND.
//  Generated from ios/DesignSystem/tokens.json
//
//  Usage examples:
//  - background:    Color(DS.Colors.bgSurface)
//  - padding:       .padding(DS.Spacing.lg)
//  - corner radius: .cornerRadius(DS.Radius.md)
//  - text style:    Text("Title").font(DS.Typography.title.font)
//

import SwiftUI

// Namespace for design tokens generated from Figma.
public enum DS {

"""

FOOTER = """
}
"""

def load_tokens():
    if not TOKENS_PATH.exists():
        raise SystemExit(f"[gen_designsystem_swift] ERROR: {TOKENS_PATH} not found. Run `make figma.tokens` first.")
    with TOKENS_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)

def swift_identifier(name: str) -> str:
    # basic sanitization: replace invalid chars with underscore
    out = []
    for ch in name:
        if ch.isalnum():
            out.append(ch)
        else:
            out.append("_")
    s = "".join(out)
    if s and s[0].isdigit():
        s = "_" + s
    return s

def gen_colors(colors: dict) -> str:
    lines = []
    lines.append("public enum Colors {")
    # hex string constants
    for key, value in colors.items():
        ident = swift_identifier(key)
        if not isinstance(value, str):
            continue
        lines.append(f'    public static let {ident} = Color(hex: "{value}")')
    lines.append("}")
    return "\n".join(lines)

def gen_spacing(spacing: dict) -> str:
    lines = []
    lines.append("public enum Spacing {")
    for key, value in spacing.items():
        ident = swift_identifier(key)
        try:
            val = float(value)
        except Exception:
            continue
        if val.is_integer():
            val_str = str(int(val))
        else:
            val_str = str(val)
        lines.append(f"    public static let {ident}: CGFloat = {val_str}")
    lines.append("}")
    return "\n".join(lines)

def gen_radius(radius: dict) -> str:
    lines = []
    lines.append("public enum Radius {")
    for key, value in radius.items():
        ident = swift_identifier(key)
        try:
            val = float(value)
        except Exception:
            continue
        if val.is_integer():
            val_str = str(int(val))
        else:
            val_str = str(val)
        lines.append(f"    public static let {ident}: CGFloat = {val_str}")
    lines.append("}")
    return "\n".join(lines)

def gen_typography(typography: dict) -> str:
    """
    Expects entries like:
    "title": {
      "fontFamily": "SF Pro",
      "fontSize": 24,
      "fontWeight": 700,
      "lineHeight": 30
    }
    We will map fontWeight to common SwiftUI weights based on numeric value.
    """
    lines = []
    lines.append("public enum Typography {")

    def weight_to_swift(weight):
        # crude mapping; can be refined
        try:
            w = int(weight)
        except Exception:
            return ".regular"
        if w >= 800:
            return ".heavy"
        if w >= 700:
            return ".bold"
        if w >= 600:
            return ".semibold"
        if w >= 500:
            return ".medium"
        if w >= 300:
            return ".light"
        return ".regular"

    for key, meta in typography.items():
        ident = swift_identifier(key)
        if not isinstance(meta, dict):
            continue
        size = meta.get("fontSize", 16)
        weight = weight_to_swift(meta.get("fontWeight", 400))
        line_height = meta.get("lineHeight", size * 1.2)

        # Ensure numeric
        try:
            size_f = float(size)
        except Exception:
            size_f = 16.0
        try:
            lh_f = float(line_height)
        except Exception:
            lh_f = size_f * 1.2

        size_str = str(int(size_f)) if size_f.is_integer() else str(size_f)
        lh_str = str(int(lh_f)) if lh_f.is_integer() else str(lh_f)

        lines.append(f"    public struct {ident} {{")
        lines.append(f"        public static let font: Font = .system(size: {size_str}, weight: {weight})")
        lines.append(f"        public static let lineHeight: CGFloat = {lh_str}")
        lines.append("    }")

    lines.append("}")
    return "\n".join(lines)

def gen_color_hex_extension() -> str:
    return """fileprivate extension Color {
    init(hex: String) {
        let r, g, b, a: Double

        var hexColor = hex.trimmingCharacters(in: .whitespacesAndNewlines)
        if hexColor.hasPrefix("#") {
            hexColor.removeFirst()
        }

        if hexColor.count == 6 {
            hexColor += "FF"
        }

        if hexColor.count == 8, let intVal = UInt64(hexColor, radix: 16) {
            r = Double((intVal & 0xff000000) >> 24) / 255.0
            g = Double((intVal & 0x00ff0000) >> 16) / 255.0
            b = Double((intVal & 0x0000ff00) >> 8) / 255.0
            a = Double(intVal & 0x000000ff) / 255.0
        } else {
            r = 0; g = 0; b = 0; a = 1
        }

        self.init(.sRGB, red: r, green: g, blue: b, opacity: a)
    }
}
"""

def main():
    tokens = load_tokens()
    colors = tokens.get("colors", {})
    spacing = tokens.get("spacing", {})
    radius = tokens.get("radius", {})
    typography = tokens.get("typography", {})

    parts = []

    if colors:
        parts.append(gen_colors(colors))
    if spacing:
        parts.append(gen_spacing(spacing))
    if radius:
        parts.append(gen_radius(radius))
    if typography:
        parts.append(gen_typography(typography))

    body = "\n\n".join(parts)
    ext = gen_color_hex_extension()

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8") as f:
        f.write(HEADER)
        f.write(indent(body, "    "))
        f.write("\n")
        f.write(ext)
        f.write(FOOTER)

    print(f"[gen_designsystem_swift] Wrote {OUT_PATH}")

if __name__ == "__main__":
    main()
