"""Measure separate-chaining search costs at different load factors."""

import csv
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.hash_table import HashTable

CAPACITY = 4093
FAILURE_SEARCHES = 2000
RANDOM_SEED = 20261129
LOAD_FACTORS = tuple(step / 4 for step in range(1, 17))

_CSV_PATH = Path(__file__).resolve().with_name("results.csv")
_SVG_PATH = Path(__file__).resolve().with_name("results.svg")


def _random_url(rng: random.Random, index: int, domain: str) -> str:
    token = rng.getrandbits(128)
    return f"https://{domain}/{token:032x}/{index}"


def run_experiment() -> list[dict[str, float | int]]:
    """Run the experiment and return measurements plus theoretical estimates."""
    rng = random.Random(RANDOM_SEED)
    table: HashTable[int] = HashTable(
        max_load=None,
        initial_capacity=CAPACITY,
    )
    inserted_urls: list[str] = []
    failure_urls = [
        _random_url(rng, index, "missing.example")
        for index in range(FAILURE_SEARCHES)
    ]
    results: list[dict[str, float | int]] = []

    for target_load in LOAD_FACTORS:
        target_count = round(CAPACITY * target_load)
        while len(inserted_urls) < target_count:
            index = len(inserted_urls)
            url = _random_url(rng, index, "example.com")
            table.put(url, index)
            inserted_urls.append(url)

        successful_comparisons = 0
        for url in inserted_urls:
            table.get(url)
            successful_comparisons += table.last_comparisons
        average_success = successful_comparisons / len(inserted_urls)

        failed_comparisons = 0
        for url in failure_urls:
            table.get(url)
            failed_comparisons += table.last_comparisons
        average_failure = failed_comparisons / FAILURE_SEARCHES

        actual_load = table.load_factor
        results.append(
            {
                "target_load_factor": target_load,
                "actual_load_factor": actual_load,
                "item_count": len(table),
                "capacity": table.capacity,
                "success_searches": len(inserted_urls),
                "success_average_nodes": average_success,
                "success_theoretical_nodes": 1 + actual_load / 2,
                "failure_searches": FAILURE_SEARCHES,
                "failure_average_nodes": average_failure,
                "failure_theoretical_nodes": actual_load,
            }
        )

    return results


def write_csv(results: list[dict[str, float | int]]) -> None:
    """Write measured and theoretical values for every load factor."""
    fieldnames = (
        "target_load_factor",
        "actual_load_factor",
        "item_count",
        "capacity",
        "success_searches",
        "success_average_nodes",
        "success_theoretical_nodes",
        "failure_searches",
        "failure_average_nodes",
        "failure_theoretical_nodes",
    )
    with _CSV_PATH.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()
        for result in results:
            writer.writerow(
                {
                    **result,
                    "target_load_factor": f"{result['target_load_factor']:.2f}",
                    "actual_load_factor": f"{result['actual_load_factor']:.6f}",
                    "success_average_nodes": f"{result['success_average_nodes']:.6f}",
                    "success_theoretical_nodes": (
                        f"{result['success_theoretical_nodes']:.6f}"
                    ),
                    "failure_average_nodes": f"{result['failure_average_nodes']:.6f}",
                    "failure_theoretical_nodes": (
                        f"{result['failure_theoretical_nodes']:.6f}"
                    ),
                }
            )


def _svg_chart(results: list[dict[str, float | int]]) -> str:
    width, height = 960, 560
    left, right, top, bottom = 85, 690, 55, 450
    x_max, y_max = 4.0, 4.5

    def x_position(value: float) -> float:
        return left + value / x_max * (right - left)

    def y_position(value: float) -> float:
        return bottom - value / y_max * (bottom - top)

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
        f'height="{height}" viewBox="0 0 {width} {height}">',
        "<title>Separate chaining search cost by load factor</title>",
        '<rect width="100%" height="100%" fill="white"/>',
        '<text x="480" y="28" text-anchor="middle" font-size="18" '
        'font-family="sans-serif">Separate chaining: experiment and theory</text>',
    ]

    for tick in range(9):
        y_value = tick * 0.5
        y = y_position(y_value)
        lines.append(
            f'<line x1="{left}" y1="{y:.2f}" x2="{right}" y2="{y:.2f}" '
            'stroke="#dddddd"/>'
        )
        lines.append(
            f'<text x="{left - 12}" y="{y + 4:.2f}" text-anchor="end" '
            f'font-size="12" font-family="sans-serif">{y_value:.1f}</text>'
        )

    for tick in range(9):
        x_value = tick * 0.5
        x = x_position(x_value)
        lines.append(
            f'<line x1="{x:.2f}" y1="{top}" x2="{x:.2f}" y2="{bottom}" '
            'stroke="#eeeeee"/>'
        )
        lines.append(
            f'<text x="{x:.2f}" y="{bottom + 22}" text-anchor="middle" '
            f'font-size="12" font-family="sans-serif">{x_value:.1f}</text>'
        )

    lines.extend(
        [
            f'<line x1="{left}" y1="{top}" x2="{left}" y2="{bottom}" '
            'stroke="#333333"/>',
            f'<line x1="{left}" y1="{bottom}" x2="{right}" y2="{bottom}" '
            'stroke="#333333"/>',
            f'<text x="{(left + right) / 2:.2f}" y="{bottom + 52}" '
            'text-anchor="middle" font-size="14" font-family="sans-serif">'
            'Load factor (α)</text>',
            f'<text x="20" y="{(top + bottom) / 2:.2f}" '
            'text-anchor="middle" font-size="14" font-family="sans-serif" '
            'transform="rotate(-90 20 '
            f'{(top + bottom) / 2:.2f})">Average node comparisons</text>',
        ]
    )

    series = (
        ("success_average_nodes", "#1769aa", "Success: experiment", ""),
        (
            "success_theoretical_nodes",
            "#1769aa",
            "Success: theory (1 + α/2)",
            "7 5",
        ),
        ("failure_average_nodes", "#d05a00", "Failure: experiment", ""),
        ("failure_theoretical_nodes", "#d05a00", "Failure: theory (α)", "7 5"),
    )
    for field, color, label, dash in series:
        points = [
            (
                x_position(float(row["actual_load_factor"])),
                y_position(float(row[field])),
            )
            for row in results
        ]
        point_string = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
        dash_attribute = f' stroke-dasharray="{dash}"' if dash else ""
        lines.append(
            f'<polyline points="{point_string}" fill="none" stroke="{color}" '
            f'stroke-width="2.5"{dash_attribute}/>'
        )
        if "experiment" in label:
            for x, y in points:
                lines.append(
                    f'<circle cx="{x:.2f}" cy="{y:.2f}" r="2.5" '
                    f'fill="{color}"/>'
                )

    for index, (field, color, label, dash) in enumerate(series):
        y = 95 + index * 34
        dash_attribute = f' stroke-dasharray="{dash}"' if dash else ""
        lines.append(
            f'<line x1="725" y1="{y}" x2="765" y2="{y}" stroke="{color}" '
            f'stroke-width="2.5"{dash_attribute}/>'
        )
        lines.append(
            f'<text x="775" y="{y + 4}" font-size="13" '
            f'font-family="sans-serif">{label}</text>'
        )

    lines.append("</svg>")
    return "\n".join(lines)


def write_svg(results: list[dict[str, float | int]]) -> None:
    """Write an SVG line chart using only the standard library."""
    _SVG_PATH.write_text(_svg_chart(results), encoding="utf-8")


def print_comparison_table(results: list[dict[str, float | int]]) -> None:
    """Print measured averages beside the theoretical estimates."""
    print(
        "target α | actual α | success (measured / theory) "
        "| failure (measured / theory)"
    )
    for result in results:
        print(
            f"{result['target_load_factor']:8.2f} | "
            f"{result['actual_load_factor']:8.4f} | "
            f"{result['success_average_nodes']:7.3f} / "
            f"{result['success_theoretical_nodes']:7.3f} | "
            f"{result['failure_average_nodes']:7.3f} / "
            f"{result['failure_theoretical_nodes']:7.3f}"
        )


def main() -> None:
    results = run_experiment()
    write_csv(results)
    write_svg(results)
    print_comparison_table(results)
    print(f"\nCSV: {_CSV_PATH}")
    print(f"SVG: {_SVG_PATH}")


if __name__ == "__main__":
    main()
