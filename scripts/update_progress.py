#!/usr/bin/env python3
"""Regenera la sección «Progreso» del README a partir de las soluciones del repo.

Uso:  scripts/update_progress.py          reescribe el README si ha cambiado
      scripts/update_progress.py --check  sale con código 1 si el README está desactualizado

Una parte cuenta como resuelta cuando su función ya no es la de la plantilla, es decir,
cuando hace algo más que devolver «pendiente» (None / null / std::nullopt / "-").
Solo usa la biblioteca estándar: lo ejecuta el workflow .github/workflows/progress.yml.
"""
import re
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
START = "<!-- PROGRESS:START (generado por scripts/update_progress.py; no editar a mano) -->"
END = "<!-- PROGRESS:END -->"


@dataclass(frozen=True)
class Lang:
    key: str
    label: str       # cabecera de la tabla
    chart: str       # etiqueta en la gráfica (sin emoji)
    solution: str    # fichero enlazado en la tabla
    parts: str       # fichero donde viven part1/part2
    part_fn: tuple[str, str]
    style: str       # "python" (indentación) o "braces"


# Para añadir un lenguaje nuevo basta con añadirlo aquí (ver docs/CONVENCIONES.md).
LANGS = [
    Lang("java", "☕ Java", "Java", "java/src/year_{y}/Day_{d}_{y}.java",
         "java/src/utils_{y}/Utils_Day{d}.java", ("solvePart1", "solvePart2"), "braces"),
    Lang("python", "🐍 Python", "Python", "python/y{y}/day{d}.py",
         "python/y{y}/day{d}.py", ("part1", "part2"), "python"),
    Lang("rust", "🦀 Rust", "Rust", "rust/src/solutions/y{y}/day{d}.rs",
         "rust/src/solutions/y{y}/day{d}.rs", ("part1", "part2"), "braces"),
    Lang("csharp", "🟣 C#", "C#", "csharp/Solutions/Y{y}/Day{d}.cs",
         "csharp/Solutions/Y{y}/Day{d}.cs", ("Part1", "Part2"), "braces"),
    Lang("cpp", "⚙️ C++", "C++", "cpp/src/solutions/y{y}/day{d}.cpp",
         "cpp/src/solutions/y{y}/day{d}.cpp", ("part1", "part2"), "braces"),
]

# Lo que queda en una función «pendiente» de la plantilla (sin comentarios ni espacios).
PENDING_BODIES = {"", "pass", "None", "returnNone", "returnnull;", "returnstd::nullopt;", 'return"-";'}
# Sentencias de relleno de las plantillas que no cuentan como trabajo.
FILLER = [
    re.compile(r"let\s+_\s*=\s*\w+\s*;"),
    re.compile(r"List<String>\s+lines\s*=\s*Utils\.readInput\(\s*year\s*,\s*day\s*\)\s*;"),
]


def edition_days(year: int) -> int:
    """Desde 2025 Advent of Code tiene 12 días; antes, 25."""
    return 12 if year >= 2025 else 25


# ---------------------------------------------------------------- detección de partes

def _mask(src: str) -> str:
    """Sustituye comentarios y literales por espacios, conservando las posiciones."""
    pattern = re.compile(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])\'', re.S)
    return pattern.sub(lambda m: " " * len(m.group()), src)


def _strip_comments(code: str) -> str:
    return re.sub(r"//[^\n]*|/\*.*?\*/", "", code, flags=re.S)


def _brace_body(src: str, fn: str) -> str | None:
    masked = _mask(src)
    for m in re.finditer(rf"\b{fn}\s*\(", masked):
        i = m.end()
        # Salta la lista de parámetros y busca el «{» del cuerpo (o «;» si es una declaración).
        depth = 1
        while i < len(masked) and depth:
            depth += {"(": 1, ")": -1}.get(masked[i], 0)
            i += 1
        j = i
        while j < len(masked) and masked[j].isspace():
            j += 1
        if masked.startswith("=>", j):  # miembro con cuerpo de expresión (C#)
            depth, k = 0, j + 2
            while k < len(masked) and not (masked[k] == ";" and depth == 0):
                depth += {"(": 1, "[": 1, "{": 1, ")": -1, "]": -1, "}": -1}.get(masked[k], 0)
                k += 1
            return "return " + src[j + 2:k] + ";"
        while j < len(masked) and masked[j] not in "{;":
            j += 1
        if j >= len(masked) or masked[j] == ";":
            continue
        depth, k = 1, j + 1
        while k < len(masked) and depth:
            depth += {"{": 1, "}": -1}.get(masked[k], 0)
            k += 1
        return src[j + 1:k - 1]
    return None


def _python_body(src: str, fn: str) -> str | None:
    lines = src.splitlines()
    for idx, line in enumerate(lines):
        m = re.match(rf"(\s*)def\s+{fn}\s*\(", line)
        if not m:
            continue
        indent = len(m.group(1))
        body = []
        for nxt in lines[idx + 1:]:
            if nxt.strip() and len(nxt) - len(nxt.lstrip()) <= indent:
                break
            body.append(nxt)
        code = "\n".join(body)
        code = re.sub(r'(?s)^\s*(""".*?"""|\'\'\'.*?\'\'\')', "", code)  # docstring
        return "\n".join(re.sub(r"#.*", "", ln) for ln in code.splitlines())
    return None


def part_done(path: Path, fn: str, style: str) -> bool:
    if not path.is_file():
        return False
    src = path.read_text(encoding="utf-8", errors="replace")
    body = _python_body(src, fn) if style == "python" else _brace_body(src, fn)
    if body is None:
        return False
    if style == "braces":
        body = _strip_comments(body)
    for filler in FILLER:
        body = filler.sub("", body)
    return re.sub(r"\s+", "", body) not in PENDING_BODIES


# ---------------------------------------------------------------- modelo

@dataclass
class Cell:
    link: str | None   # ruta de la solución si existe
    p1: bool
    p2: bool


def scan_year(year: int) -> dict[int, dict[str, Cell]]:
    grid = {}
    for day in range(1, edition_days(year) + 1):
        d = f"{day:02d}"
        row = {}
        for lang in LANGS:
            sol = lang.solution.format(y=year, d=d)
            parts = ROOT / lang.parts.format(y=year, d=d)
            exists = (ROOT / sol).is_file()
            row[lang.key] = Cell(
                sol if exists else None,
                exists and part_done(parts, lang.part_fn[0], lang.style),
                exists and part_done(parts, lang.part_fn[1], lang.style),
            )
        grid[day] = row
    return grid


def discover_years() -> list[int]:
    years = set()
    for lang in LANGS:
        pattern = lang.solution.replace("{y}", "*").replace("{d}", "*")
        for p in ROOT.glob(pattern):
            m = re.search(r"(20\d\d)", str(p.relative_to(ROOT)))
            if m:
                years.add(int(m.group(1)))
    return sorted(years, reverse=True)


def cell_complete(cell: Cell, last_day: bool) -> bool:
    # La parte 2 del último día es la estrella final gratuita: no tiene puzzle.
    return cell.p1 and (cell.p2 or last_day)


@dataclass
class YearStats:
    year: int
    total_days: int
    days_done: int
    stars: int
    verified_langs: int
    langs_with_work: int
    per_lang: dict[str, int]
    grid: dict[int, dict[str, Cell]]


def year_stats(year: int) -> YearStats:
    grid = scan_year(year)
    total = edition_days(year)
    stars_by_day, complete_days = {}, set()
    for day, row in grid.items():
        best = max(cell.p1 + cell.p2 for cell in row.values())
        stars_by_day[day] = best
        if any(cell_complete(c, day == total) for c in row.values()):
            complete_days.add(day)
    # La última estrella solo se consigue con todas las demás.
    if stars_by_day[total] >= 1 and all(stars_by_day[d] == 2 for d in range(1, total)):
        stars_by_day[total] = 2
    elif stars_by_day[total] == 2:
        stars_by_day[total] = 1
    per_lang = {
        lang.key: sum(cell_complete(grid[d][lang.key], d == total) for d in grid) for lang in LANGS
    }
    verified = sum(
        1 for lang in LANGS
        if complete_days and all(cell_complete(grid[d][lang.key], d == total) for d in complete_days)
    )
    with_work = sum(1 for lang in LANGS if any(grid[d][lang.key].link for d in grid))
    return YearStats(year, total, len(complete_days), sum(stars_by_day.values()),
                     verified, with_work, per_lang, grid)


# ---------------------------------------------------------------- render

def verified_text(s: YearStats) -> str:
    n = s.verified_langs
    if s.days_done == 0:
        return "sin días completos todavía"
    if n == 0:  # hay días completos, pero ningún lenguaje los tiene todos
        return f"repartido entre {s.langs_with_work} lenguajes"
    if n == len(LANGS):
        return f"verificado en los {n} lenguajes"
    return f"verificado en {n} lenguaje" + ("s" if n != 1 else "")


def render_cell(cell: Cell, last_day: bool) -> str:
    if cell.link is None:
        return "⬜"
    if cell_complete(cell, last_day):
        icon = "✅"
    elif cell.p1 or cell.p2:
        icon = "🟡"
    else:
        icon = "⬜"
    return f"[{icon}]({cell.link})"


def mermaid_bar(title: str, x_labels: list[str], y_label: str, y_max: int, values: list[int]) -> list[str]:
    xs = ", ".join(f'"{x}"' for x in x_labels)
    return [
        "```mermaid",
        "xychart-beta",
        f'    title "{title}"',
        f"    x-axis [{xs}]",
        f'    y-axis "{y_label}" 0 --> {max(y_max, 1)}',
        f"    bar [{', '.join(map(str, values))}]",
        "```",
    ]


def render_year(s: YearStats) -> list[str]:
    out = [
        "<details>",
        f"<summary><b>🎅 Progreso {s.year}</b> — {s.days_done}/{s.total_days} días · "
        f"{s.stars} ⭐ · {verified_text(s)}</summary>",
        "",
        "| Día | " + " | ".join(lang.label for lang in LANGS) + " |",
        "|:---:|" + ":---:|" * len(LANGS),
    ]
    for day, row in s.grid.items():
        link = f"[{day:02d}](https://adventofcode.com/{s.year}/day/{day})"
        cells = [render_cell(row[lang.key], day == s.total_days) for lang in LANGS]
        out.append(f"| {link} | " + " | ".join(cells) + " |")
    out += [""]
    out += mermaid_bar(f"{s.year}: días completos por lenguaje", [lang.chart for lang in LANGS],
                       "Días", s.total_days, [s.per_lang[lang.key] for lang in LANGS])
    out += ["", "</details>", ""]
    return out


def render(stats: list[YearStats]) -> str:
    stars = sum(s.stars for s in stats)
    possible = sum(2 * s.total_days for s in stats)
    days = sum(s.days_done for s in stats)
    out = [START, ""]
    if stats:
        chrono = sorted(stats, key=lambda s: s.year)
        out += mermaid_bar("Estrellas por edición", [str(s.year) for s in chrono], "Estrellas",
                           max(2 * s.total_days for s in chrono), [s.stars for s in chrono])
        out += [""]
    for s in stats:
        out += render_year(s)
    out += [
        "**Leyenda:** ✅ resuelto (enlaza al código) · 🟡 una parte pendiente · ⬜ pendiente",
        "",
        f"**Totales:** {stars} ⭐ de {possible} posibles en {len(stats)} ediciones · {days} días completos.",
        "La parte 2 del último día de cada edición es la estrella final gratuita (no tiene puzzle).",
        "",
        END,
    ]
    return "\n".join(out)


def main(argv: list[str]) -> int:
    if argv not in ([], ["--check"]):
        print(__doc__)
        return 2
    text = README.read_text(encoding="utf-8")
    if START not in text or END not in text:
        print(f"No encuentro los marcadores de progreso en {README.name}", file=sys.stderr)
        return 2
    before, rest = text.split(START, 1)
    _, after = rest.split(END, 1)
    new = before + render([year_stats(y) for y in discover_years()]) + after
    if new == text:
        print("README al día")
        return 0
    if argv == ["--check"]:
        print("README desactualizado: ejecuta scripts/update_progress.py", file=sys.stderr)
        return 1
    README.write_text(new, encoding="utf-8")
    print("README actualizado")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
