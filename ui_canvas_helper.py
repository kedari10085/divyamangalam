"""
ui_canvas_helper.py
===================
Cross-platform crisp OpenType UI & Indic typography layer renderer.
Uses Windows DirectWrite / WPF for flawless Devanagari, Telugu, and Latin
shaping on Windows, with Pillow + libraqm fallback on Linux/CI containers.
"""

from __future__ import annotations

import json
import os
import subprocess
from typing import Any

from PIL import Image, ImageDraw, ImageFont

_WPF_CANVAS_PS1 = r'''
param([string]$ManifestJson)
Add-Type -AssemblyName PresentationCore, PresentationFramework, WindowsBase

$manifest = Get-Content -Path $ManifestJson -Raw -Encoding UTF8 | ConvertFrom-Json
$W = [int]$manifest.width
$H = [int]$manifest.height

$typefaceCache = @{}
function Get-Typeface($family, $bold) {
    $key = "$family|$bold"
    if ($typefaceCache.ContainsKey($key)) { return $typefaceCache[$key] }
    $ff = New-Object System.Windows.Media.FontFamily($family)
    $wt = if ($bold) { [System.Windows.FontWeights]::Bold } else { [System.Windows.FontWeights]::SemiBold }
    $tf = New-Object System.Windows.Media.Typeface($ff, [System.Windows.FontStyles]::Normal, $wt, [System.Windows.FontStretches]::Normal)
    $typefaceCache[$key] = $tf
    return $tf
}

function New-Brush($rgba) {
    $c = [System.Windows.Media.Color]::FromArgb([byte]$rgba[3], [byte]$rgba[0], [byte]$rgba[1], [byte]$rgba[2])
    return New-Object System.Windows.Media.SolidColorBrush($c)
}

foreach ($layer in $manifest.layers) {
    $dv = New-Object System.Windows.Media.DrawingVisual
    $dc = $dv.RenderOpen()

    foreach ($rc in $layer.rects) {
        $fill = if ($rc.fill) { New-Brush $rc.fill } else { $null }
        $pen = $null
        if ($rc.stroke) {
            $sw = if ($rc.stroke_w) { [double]$rc.stroke_w } else { 1.5 }
            $pen = New-Object System.Windows.Media.Pen((New-Brush $rc.stroke), $sw)
        }
        $rad = if ($rc.radius) { [double]$rc.radius } else { 0.0 }
        $rectObj = New-Object System.Windows.Rect([double]$rc.x, [double]$rc.y, [double]$rc.w, [double]$rc.h)
        $dc.DrawRoundedRectangle($fill, $pen, $rectObj, $rad, $rad)
    }

    foreach ($ln in $layer.lines) {
        $pen = New-Object System.Windows.Media.Pen((New-Brush $ln.color), [double]$ln.w)
        $dc.DrawLine($pen, (New-Object System.Windows.Point([double]$ln.x1, [double]$ln.y1)), (New-Object System.Windows.Point([double]$ln.x2, [double]$ln.y2)))
    }

    foreach ($el in $layer.circles) {
        $fill = if ($el.fill) { New-Brush $el.fill } else { $null }
        $pen = $null
        if ($el.stroke) {
            $pen = New-Object System.Windows.Media.Pen((New-Brush $el.stroke), [double]($el.stroke_w))
        }
        $dc.DrawEllipse($fill, $pen, (New-Object System.Windows.Point([double]$el.cx, [double]$el.cy)), [double]$el.rx, [double]$el.ry)
    }

    foreach ($tx in $layer.texts) {
        $fam = if ($tx.script -eq "indic") { "Nirmala UI" } else { "Segoe UI" }
        $tf = Get-Typeface $fam ([bool]$tx.bold)
        $brush = New-Brush $tx.color
        $sz = [double]$tx.size
        $ft = New-Object System.Windows.Media.FormattedText(
            [string]$tx.text,
            [System.Globalization.CultureInfo]::InvariantCulture,
            [System.Windows.FlowDirection]::LeftToRight,
            $tf, $sz, $brush, 1.0
        )
        if ($tx.max_w -and [double]$tx.max_w -gt 0) {
            $ft.MaxTextWidth = [double]$tx.max_w
            $ft.Trimming = [System.Windows.TextTrimming]::None
            if ($tx.align -eq "center") {
                $ft.TextAlignment = [System.Windows.TextAlignment]::Center
            } elseif ($tx.align -eq "right") {
                $ft.TextAlignment = [System.Windows.TextAlignment]::Right
            }
        }
        $px = [double]$tx.x
        $py = [double]$tx.y
        if (-not $tx.max_w -or [double]$tx.max_w -le 0) {
            if ($tx.align -eq "center") { $px -= $ft.Width / 2.0 }
            elseif ($tx.align -eq "right") { $px -= $ft.Width }
        }
        if ($tx.valign -eq "middle") { $py -= $ft.Height / 2.0 }
        $dc.DrawText($ft, (New-Object System.Windows.Point($px, $py)))
    }

    $dc.Close()
    $rtb = New-Object System.Windows.Media.Imaging.RenderTargetBitmap($W, $H, 96, 96, [System.Windows.Media.PixelFormats]::Pbgra32)
    $rtb.Render($dv)
    $enc = New-Object System.Windows.Media.Imaging.PngBitmapEncoder
    $enc.Frames.Add([System.Windows.Media.Imaging.BitmapFrame]::Create($rtb))
    $fs = [System.IO.File]::Open($layer.out_png, [System.IO.FileMode]::Create)
    $enc.Save($fs)
    $fs.Close()
}
'''


def _find_pil_font(script: str, bold: bool, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    if script == "indic":
        cands = [
            "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf" if bold else "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",
            "/usr/share/fonts/truetype/noto/NotoSansTelugu-Bold.ttf",
            r"C:\Windows\Fonts\NirmalaB.ttf" if bold else r"C:\Windows\Fonts\Nirmala.ttc",
        ]
    else:
        cands = [
            r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    for path in cands:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, int(size))
            except Exception:
                pass
    return ImageFont.load_default()


def _wrap_text_pil(text: str, font: Any, max_w: float) -> list[str]:
    if not max_w or max_w <= 0:
        return [text]
    lines: list[str] = []
    for para in text.split("\n"):
        words = para.split(" ")
        cur = ""
        for w in words:
            cand = (cur + " " + w).strip() if cur else w
            if font.getlength(cand) <= max_w or not cur:
                cur = cand
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
    return lines or [text]


def _render_layer_pil(spec: dict[str, Any], width: int, height: int) -> Image.Image:
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    for rc in spec.get("rects", []):
        fill = tuple(rc["fill"]) if rc.get("fill") else None
        outline = tuple(rc["stroke"]) if rc.get("stroke") else None
        sw = int(round(rc.get("stroke_w", 1.5))) if outline else 0
        rad = int(round(rc.get("radius", 0)))
        box = [int(rc["x"]), int(rc["y"]), int(rc["x"] + rc["w"]), int(rc["y"] + rc["h"])]
        draw.rounded_rectangle(box, radius=rad, fill=fill, outline=outline, width=sw)

    for ln in spec.get("lines", []):
        draw.line([(ln["x1"], ln["y1"]), (ln["x2"], ln["y2"])], fill=tuple(ln["color"]), width=max(1, int(round(ln["w"]))))

    for el in spec.get("circles", []):
        fill = tuple(el["fill"]) if el.get("fill") else None
        outline = tuple(el["stroke"]) if el.get("stroke") else None
        sw = int(round(el.get("stroke_w", 1))) if outline else 0
        box = [el["cx"] - el["rx"], el["cy"] - el["ry"], el["cx"] + el["rx"], el["cy"] + el["ry"]]
        draw.ellipse(box, fill=fill, outline=outline, width=sw)

    for tx in spec.get("texts", []):
        font = _find_pil_font(tx.get("script", "ui"), bool(tx.get("bold", True)), int(tx.get("size", 24)))
        col = tuple(tx["color"])
        max_w = float(tx.get("max_w", 0) or 0)
        lines = _wrap_text_pil(str(tx["text"]), font, max_w)
        line_h = int(tx.get("size", 24) * 1.28)
        y = float(tx["y"])
        if tx.get("valign") == "middle":
            y -= (len(lines) * line_h) / 2.0
        for line in lines:
            align = tx.get("align", "left")
            if max_w > 0 and align == "center":
                x = float(tx["x"]) + max_w / 2.0
                anc = "ma"
            elif align == "center":
                x = float(tx["x"])
                anc = "ma"
            elif align == "right":
                x = float(tx["x"]) + (max_w if max_w > 0 else 0.0)
                anc = "ra"
            else:
                x = float(tx["x"])
                anc = "la"
            draw.text((x, y), line, fill=col, font=font, anchor=anc)
            y += line_h

    return img


def render_rgba_layers(layers: list[dict[str, Any]], width: int, height: int, tmp_dir: str) -> list[Image.Image]:
    """
    Render transparent RGBA overlay layers using Windows DirectWrite WPF (exact Indic
    OpenType shaping & crisp anti-aliasing) with automatic Pillow fallback on Linux.
    """
    os.makedirs(tmp_dir, exist_ok=True)
    if os.name == "nt":
        manifest_path = os.path.join(tmp_dir, "canvas_manifest.json")
        ps1_path = os.path.join(tmp_dir, "canvas_render.ps1")
        out_paths: list[str] = []
        enriched_layers: list[dict[str, Any]] = []
        for idx, layer in enumerate(layers):
            out_png = os.path.join(tmp_dir, f"layer_{idx}.png")
            out_paths.append(out_png)
            enriched_layers.append({
                "rects": layer.get("rects", []),
                "lines": layer.get("lines", []),
                "circles": layer.get("circles", []),
                "texts": layer.get("texts", []),
                "out_png": out_png,
            })
        manifest = {"width": int(width), "height": int(height), "layers": enriched_layers}
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2)
        with open(ps1_path, "w", encoding="utf-8-sig") as f:
            f.write(_WPF_CANVAS_PS1)
        try:
            subprocess.run(
                ["powershell", "-ExecutionPolicy", "Bypass", "-File", ps1_path, "-ManifestJson", manifest_path],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=45,
            )
            return [Image.open(p).convert("RGBA") for p in out_paths]
        except Exception as e:
            print(f"[UI CANVAS] DirectWrite fallback notice: {e}")

    return [_render_layer_pil(layer, width, height) for layer in layers]
