#!/usr/bin/env python3
"""Generate colors.html from colors.css so the docs stay in sync."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COLORS_CSS = ROOT / "colors.css"
OUT_HTML = ROOT / "colors.html"

# Preferred Radix-style order; any remaining scales append alphabetically.
SCALE_ORDER = [
    "gray",
    "mauve",
    "slate",
    "sage",
    "olive",
    "sand",
    "tomato",
    "red",
    "ruby",
    "crimson",
    "pink",
    "plum",
    "purple",
    "violet",
    "iris",
    "indigo",
    "blue",
    "cyan",
    "teal",
    "jade",
    "green",
    "grass",
    "mint",
    "lime",
    "yellow",
    "amber",
    "orange",
    "brown",
    "bronze",
    "gold",
    "sky",
]

STEP_GROUPS = [
    ("Backgrounds", range(1, 3)),
    ("Interactive components", range(3, 6)),
    ("Borders and separators", range(6, 9)),
    ("Solid colors", range(9, 11)),
    ("Accessible text", range(11, 13)),
]


def extract_block(css: str, selector: str) -> str:
    marker = f".{selector} {{"
    start = css.find(marker)
    if start < 0:
        raise SystemExit(f"Missing .{selector} block in colors.css")
    start += len(marker)
    depth = 1
    i = start
    while i < len(css) and depth:
        if css[i] == "{":
            depth += 1
        elif css[i] == "}":
            depth -= 1
        i += 1
    return css[start : i - 1]


def parse_vars(block: str) -> dict[str, str]:
    return {
        name: re.sub(r"\s+", " ", value).strip()
        for name, value in re.findall(r"--([A-Za-z0-9-]+):\s*([^;]+);", block)
    }


def collect_scales(vars_: dict[str, str], prefix: str) -> dict[str, dict[int, str]]:
    scales: dict[str, dict[int, str]] = {}
    pattern = re.compile(rf"^{re.escape(prefix)}([A-Za-z]+)-(\d+)$")
    for name, value in vars_.items():
        match = pattern.fullmatch(name)
        if not match:
            continue
        family, step = match.group(1), int(match.group(2))
        if 1 <= step <= 12:
            scales.setdefault(family, {})[step] = value
    return {
        family: steps
        for family, steps in scales.items()
        if set(steps) == set(range(1, 13))
    }


def ordered_families(families: set[str]) -> list[str]:
    by_key = {name.casefold(): name for name in families}
    ordered: list[str] = []
    for name in SCALE_ORDER:
        key = name.casefold()
        if key in by_key:
            ordered.append(by_key.pop(key))
    ordered.extend(sorted(by_key.values(), key=str.casefold))
    return ordered


def swatch_cell(css_var: str, step: int, family: str) -> str:
    return (
        f'<button type="button" class="color-swatch" '
        f'style="background: var(--{css_var})" '
        f'title="--{css_var}" '
        f'data-token="--{css_var}" '
        f'aria-label="{family} {step}"></button>'
    )


def render_scale_table(families: list[str], var_prefix: str) -> str:
    group_cells = []
    for label, steps in STEP_GROUPS:
        group_cells.append(
            f'<th class="color-group" colspan="{len(list(steps))}">{label}</th>'
        )

    step_cells = [
        f'<th class="color-step-num typography-numeric-xs">{step}</th>'
        for step in range(1, 13)
    ]

    rows = []
    for family in families:
        cells = [
            swatch_cell(f"{var_prefix}{family}-{step}", step, family)
            for step in range(1, 13)
        ]
        rows.append(
            "<tr>"
            f'<th scope="row" class="color-row-label">{family}</th>'
            + "".join(f"<td>{cell}</td>" for cell in cells)
            + "</tr>"
        )

    return f"""
          <div class="color-scale-scroll">
            <table class="color-scale-table">
              <thead>
                <tr>
                  <th class="color-row-label" rowspan="2"></th>
                  {"".join(group_cells)}
                </tr>
                <tr>
                  {"".join(step_cells)}
                </tr>
              </thead>
              <tbody>
                {"".join(rows)}
              </tbody>
            </table>
          </div>"""


def render_overlay_table(kind: str, prefix: str) -> str:
    step_cells = [
        f'<th class="color-step-num typography-numeric-xs">{step}</th>'
        for step in range(1, 13)
    ]
    cells = [
        (
            f'<td class="color-overlay-cell">'
            f'<button type="button" class="color-swatch color-swatch-overlay" '
            f'style="background: var(--{prefix}{step})" '
            f'title="--{prefix}{step}" '
            f'data-token="--{prefix}{step}" '
            f'aria-label="{kind} alpha {step}"></button>'
            f"</td>"
        )
        for step in range(1, 13)
    ]
    return f"""
            <tr>
              <th scope="row" class="color-row-label">{kind}</th>
              {"".join(cells)}
            </tr>"""


def collect_semantic(vars_: dict[str, str]) -> dict[str, list[tuple[str, str]]]:
    groups: dict[str, list[tuple[str, str]]] = {
        "bg": [],
        "fg": [],
        "border": [],
    }
    for name, value in vars_.items():
        if name.startswith("color-bg-"):
            groups["bg"].append((name, value))
        elif name.startswith("color-fg-"):
            groups["fg"].append((name, value))
        elif name.startswith("color-border-"):
            groups["border"].append((name, value))
    for key in groups:
        groups[key].sort(key=lambda item: item[0])
    return groups


def render_semantic_section(
    section_id: str,
    title: str,
    description: str,
    tokens: list[tuple[str, str]],
    kind: str,
) -> str:
    if not tokens:
        return ""

    rows = []
    for name, value in tokens:
        preview = ""
        if kind == "bg":
            preview = (
                f'<div class="semantic-swatch" style="background: var(--{name})"></div>'
            )
        elif kind == "fg":
            preview = (
                f'<div class="semantic-fg-preview" style="color: var(--{name})">Aa</div>'
            )
        else:
            preview = (
                f'<div class="semantic-border-preview" '
                f'style="border-color: var(--{name})"></div>'
            )

        rows.append(
            "<tr>"
            f'<td><span class="pill">{name}</span></td>'
            f'<td><span class="pill">{value}</span></td>'
            f"<td>{preview}</td>"
            "</tr>"
        )

    return f"""
        <section id="{section_id}" class="type-group">
          <h2 class="type-group-title">{title}</h2>
          <p class="body-copy">{description}</p>
          <table class="token-table">
            <thead>
              <tr>
                <th>Token</th>
                <th>Value</th>
                <th>Preview</th>
              </tr>
            </thead>
            <tbody>
              {"".join(rows)}
            </tbody>
          </table>
        </section>"""


def build_html(dark_vars: dict[str, str]) -> str:
    scales = collect_scales(dark_vars, "color-")
    families = ordered_families(set(scales))
    semantic = collect_semantic(dark_vars)

    overlay_black = all(
        f"overlays-Black-Alpha-{step}" in dark_vars for step in range(1, 13)
    )
    overlay_white = all(
        f"overlays-White-Alpha-{step}" in dark_vars for step in range(1, 13)
    )

    overlay_rows = []
    if overlay_black:
        overlay_rows.append(
            render_overlay_table("Black", "overlays-Black-Alpha-")
        )
    if overlay_white:
        overlay_rows.append(
            render_overlay_table("White", "overlays-White-Alpha-")
        )

    overlay_section = ""
    if overlay_rows:
        overlay_section = f"""
        <section id="overlays" class="type-group">
          <h2 class="type-group-title">Shadows, highlights, and overlays</h2>
          <p class="body-copy">
            Black and white alpha scales for overlays, sourced from
            <code class="inline-code">colors.css</code>.
          </p>
          <div class="color-scale-scroll">
            <table class="color-scale-table color-overlay-table">
              <thead>
                <tr>
                  <th class="color-row-label"></th>
                  {"".join(f'<th class="color-step-num typography-numeric-xs">{s}</th>' for s in range(1, 13))}
                </tr>
              </thead>
              <tbody>
                {"".join(overlay_rows)}
              </tbody>
            </table>
          </div>
        </section>"""

    bg_section = render_semantic_section(
        "bg",
        "Background",
        "Semantic background tokens from <code class=\"inline-code\">colors.css</code>.",
        semantic["bg"],
        "bg",
    )
    fg_section = render_semantic_section(
        "fg",
        "Foreground",
        "Semantic foreground / text tokens from <code class=\"inline-code\">colors.css</code>.",
        semantic["fg"],
        "fg",
    )
    border_section = render_semantic_section(
        "border",
        "Border",
        "Semantic border tokens from <code class=\"inline-code\">colors.css</code>.",
        semantic["border"],
        "border",
    )

    nav_items = [
        '<li><a href="#scales">Color scales</a></li>',
    ]
    if bg_section:
        nav_items.append('<li><a href="#bg">Background</a></li>')
    if fg_section:
        nav_items.append('<li><a href="#fg">Foreground</a></li>')
    if border_section:
        nav_items.append('<li><a href="#border">Border</a></li>')
    if overlay_section:
        nav_items.append('<li><a href="#overlays">Overlays</a></li>')

    return f"""<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Colors – Theme</title>
    <script>
      (function () {{
        try {{
          document.documentElement.classList.add(
            localStorage.getItem("theme") || "dark"
          );
        }} catch (e) {{
          document.documentElement.classList.add("dark");
        }}
      }})();
    </script>
    <link rel="preconnect" href="https://rsms.me/" />
    <link rel="stylesheet" href="https://rsms.me/inter/inter.css" />
    <link rel="preconnect" href="https://fonts.googleapis.com" />
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
    <link
      href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500&display=swap"
      rel="stylesheet"
    />
    <link rel="stylesheet" href="figma_styles.css" />
    <link rel="stylesheet" href="colors.css" />
    <link rel="stylesheet" href="styles.css" />
  </head>
  <body class="styles">
    <div class="page">
      <aside class="sidebar">
        <nav class="sidebar-nav" aria-label="Primary">
          <div class="nav-group">
            <h2 class="nav-group-title">Theme</h2>
            <ul>
              <li><a href="typography.html">Typography</a></li>
              <li><a href="index.html">Shadows</a></li>
              <li><a href="radius.html">Radius</a></li>
              <li><a href="space.html">Space</a></li>
              <li>
                <a href="colors.html" class="active" aria-current="page"
                  >Colors</a
                >
              </li>
            </ul>
          </div>
        </nav>
        <div class="sidebar-footer">
          <div class="theme-switch" role="group" aria-label="Color theme">
            <button type="button" data-theme-set="light" aria-pressed="false">
              Light
            </button>
            <button type="button" data-theme-set="dark" aria-pressed="true">
              Dark
            </button>
          </div>
        </div>
      </aside>

      <main class="content content-wide content-colors">
        <header class="content-header">
          <h1>Colors</h1>
          <p class="lede">
            Scales are generated from
            <code class="inline-code">colors.css</code>. Run
            <code class="inline-code">python3 scripts/generate-colors.py</code>
            after updating tokens.
          </p>
        </header>

        <section id="scales" class="content-section">
          <h2 class="section-title">Color scales</h2>
          <p class="body-copy">
            Each scale has 12 steps. Steps map to backgrounds, interactive
            surfaces, borders, solid accents, and accessible text.
          </p>
          {render_scale_table(families, "color-")}
        </section>
        {bg_section}
        {fg_section}
        {border_section}
        {overlay_section}
      </main>

      <aside class="toc">
        <nav aria-label="On this page">
          <h2 class="toc-title">Quick nav</h2>
          <ul>
            {"".join(nav_items)}
          </ul>
        </nav>
      </aside>
    </div>
    <script src="toc.js"></script>
    <script src="theme.js"></script>
    <script>
      document.querySelectorAll("[data-token]").forEach((el) => {{
        el.addEventListener("click", async () => {{
          const token = el.getAttribute("data-token");
          try {{
            await navigator.clipboard.writeText(token);
            el.classList.add("is-copied");
            setTimeout(() => el.classList.remove("is-copied"), 700);
          }} catch {{}}
        }});
      }});
    </script>
  </body>
</html>
"""


def main() -> None:
    css = COLORS_CSS.read_text()
    dark_vars = parse_vars(extract_block(css, "dark"))
    OUT_HTML.write_text(build_html(dark_vars))
    print(f"Wrote {OUT_HTML.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
