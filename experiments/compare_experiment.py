"""Compare separate chaining and linear probing search costs."""

import csv
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.hash_table import HashTable
from src.linear_probing import LinearProbing

TABLE_CAPACITY = 4093
FAILURE_SEARCHES = 2000
RANDOM_SEED = 20261129
LOAD_FACTORS = tuple(step / 10 for step in range(1, 10))

_CSV_PATH = Path(__file__).resolve().with_name("comparison.csv")
_SVG_PATH = Path(__file__).resolve().with_name("comparison.svg")


def _random_key(rng: random.Random, index: int, namespace: str) -> str:
    return f"https://{namespace}.example/{rng.getrandbits(128):032x}/{index}"


def run_experiment() -> list[dict[str, float | int]]:
    """Run reproducible, matched searches against both hash-table strategies."""
    rng = random.Random(RANDOM_SEED)
    chaining: HashTable[int] = HashTable(
        max_load=None,
        initial_capacity=TABLE_CAPACITY,
    )
    linear: LinearProbing[int] = LinearProbing(
        max_load=None,
        initial_capacity=TABLE_CAPACITY,
    )
    keys: list[str] = []
    failures = [
        _random_key(rng, index, "missing")
        for index in range(FAILURE_SEARCHES)
    ]
    results: list[dict[str, float | int]] = []

    for target_load in LOAD_FACTORS:
        target_count = round(TABLE_CAPACITY * target_load)
        while len(keys) < target_count:
            index = len(keys)
            key = _random_key(rng, index, "stored")
            chaining.put(key, index)
            linear.put(key, index)
            keys.append(key)

        chain_success_total = 0
        linear_success_total = 0
        for key in keys:
            chaining.get(key)
            chain_success_total += chaining.last_comparisons
            linear.get(key)
            linear_success_total += linear.last_comparisons

        chain_failure_total = 0
        linear_failure_total = 0
        for key in failures:
            chaining.get(key)
            chain_failure_total += chaining.last_comparisons
            linear.get(key)
            linear_failure_total += linear.last_comparisons

        actual_load = len(keys) / TABLE_CAPACITY
        results.append(
            {
                "target_load_factor": target_load,
                "actual_load_factor": actual_load,
                "item_count": len(keys),
                "chaining_capacity": chaining.capacity,
                "linear_capacity": linear.capacity,
                "success_searches": len(keys),
                "chaining_success_average": chain_success_total / len(keys),
                "chaining_success_theory": 1 + actual_load / 2,
                "linear_success_average": linear_success_total / len(keys),
                "linear_success_theory": (
                    1 + 1 / (1 - actual_load)
                ) / 2,
                "failure_searches": FAILURE_SEARCHES,
                "chaining_failure_average": (
                    chain_failure_total / FAILURE_SEARCHES
                ),
                "chaining_failure_theory": actual_load,
                "linear_failure_average": (
                    linear_failure_total / FAILURE_SEARCHES
                ),
                "linear_failure_theory": (
                    1 + 1 / (1 - actual_load) ** 2
                ) / 2,
            }
        )

    return results


def write_csv(results: list[dict[str, float | int]]) -> None:
    """Save experiment and theoretical costs for both strategies."""
    fieldnames = (
        "target_load_factor",
        "actual_load_factor",
        "item_count",
        "chaining_capacity",
        "linear_capacity",
        "success_searches",
        "chaining_success_average",
        "chaining_success_theory",
        "linear_success_average",
        "linear_success_theory",
        "failure_searches",
        "chaining_failure_average",
        "chaining_failure_theory",
        "linear_failure_average",
        "linear_failure_theory",
    )
    with _CSV_PATH.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()
        for result in results:
            row = dict(result)
            for name in (
                "target_load_factor",
                "actual_load_factor",
                "chaining_success_average",
                "chaining_success_theory",
                "linear_success_average",
                "linear_success_theory",
                "chaining_failure_average",
                "chaining_failure_theory",
                "linear_failure_average",
                "linear_failure_theory",
            ):
                row[name] = f"{float(result[name]):.6f}"
            writer.writerow(row)


def _svg_chart(results: list[dict[str, float | int]]) -> str:
    width, height = 1240, 760
    left, right, top, bottom = 90, 850, 65, 640
    x_max, y_max = 0.9, 55.0

    def x_position(value: float) -> float:
        return left + value / x_max * (right - left)

    def y_position(value: float) -> float:
        return bottom - value / y_max * (bottom - top)

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
        f'height="{height}" viewBox="0 0 {width} {height}">',
        "<title>Separate chaining and linear probing search cost</title>",
        '<rect width="100%" height="100%" fill="white"/>',
        '<text x="620" y="32" text-anchor="middle" font-size="20" '
        'font-family="sans-serif">Hash-table search cost: experiment and theory</text>',
    ]

    for tick in range(12):
        y_value = tick * 5
        y = y_position(y_value)
        lines.extend(
            [
                f'<line x1="{left}" y1="{y:.2f}" x2="{right}" y2="{y:.2f}" '
                'stroke="#dddddd"/>',
                f'<text x="{left - 12}" y="{y + 4:.2f}" text-anchor="end" '
                f'font-size="12" font-family="sans-serif">{y_value}</text>',
            ]
        )

    for tick in range(1, 10):
        x_value = tick / 10
        x = x_position(x_value)
        lines.extend(
            [
                f'<line x1="{x:.2f}" y1="{top}" x2="{x:.2f}" y2="{bottom}" '
                'stroke="#eeeeee"/>',
                f'<text x="{x:.2f}" y="{bottom + 22}" text-anchor="middle" '
                f'font-size="12" font-family="sans-serif">{x_value:.1f}</text>',
            ]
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
            f'<text x="22" y="{(top + bottom) / 2:.2f}" '
            'text-anchor="middle" font-size="14" font-family="sans-serif" '
            'transform="rotate(-90 22 '
            f'{(top + bottom) / 2:.2f})">Average probes / node comparisons</text>',
        ]
    )

    series = (
        (
            "chaining_success_average",
            "#145da0",
            "Chaining success: experiment",
            "",
        ),
        (
            "chaining_success_theory",
            "#145da0",
            "Chaining success: theory",
            "7 5",
        ),
        (
            "chaining_failure_average",
            "#e0701a",
            "Chaining failure: experiment",
            "",
        ),
        (
            "chaining_failure_theory",
            "#e0701a",
            "Chaining failure: theory",
            "7 5",
        ),
        (
            "linear_success_average",
            "#238636",
            "Linear probing success: experiment",
            "",
        ),
        (
            "linear_success_theory",
            "#238636",
            "Linear probing success: theory",
            "7 5",
        ),
        (
            "linear_failure_average",
            "#a21caf",
            "Linear probing failure: experiment",
            "",
        ),
        (
            "linear_failure_theory",
            "#a21caf",
            "Linear probing failure: theory",
            "7 5",
        ),
    )
    for field, color, label, dash in series:
        points = [
            (
                x_position(float(row["actual_load_factor"])),
                y_position(float(row[field])),
            )
            for row in results
        ]
        points_attribute = " ".join(
            f"{x:.2f},{y:.2f}" for x, y in points
        )
        dash_attribute = f' stroke-dasharray="{dash}"' if dash else ""
        lines.append(
            f'<polyline points="{points_attribute}" fill="none" '
            f'stroke="{color}" stroke-width="2.5"{dash_attribute}/>'
        )
        if "experiment" in label:
            for x, y in points:
                lines.append(
                    f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3" '
                    f'fill="{color}"/>'
                )

    for index, (_, color, label, dash) in enumerate(series):
        y = 105 + index * 38
        dash_attribute = f' stroke-dasharray="{dash}"' if dash else ""
        lines.extend(
            [
                f'<line x1="885" y1="{y}" x2="930" y2="{y}" '
                f'stroke="{color}" stroke-width="2.5"{dash_attribute}/>',
                f'<text x="942" y="{y + 4}" font-size="13" '
                f'font-family="sans-serif">{label}</text>',
            ]
        )

    lines.append("</svg>")
    return "\n".join(lines)


def write_svg(results: list[dict[str, float | int]]) -> None:
    """Write the comparison chart as a dependency-free SVG."""
    _SVG_PATH.write_text(_svg_chart(results), encoding="utf-8")


def main() -> None:
    results = run_experiment()
    write_csv(results)
    write_svg(results)
    print(
        "α | chaining success exp/theory | chaining failure exp/theory "
        "| linear success exp/theory | linear failure exp/theory"
    )
    for result in results:
        print(
            f"{result['target_load_factor']:.1f} | "
            f"{result['chaining_success_average']:.3f}/"
            f"{result['chaining_success_theory']:.3f} | "
            f"{result['chaining_failure_average']:.3f}/"
            f"{result['chaining_failure_theory']:.3f} | "
            f"{result['linear_success_average']:.3f}/"
            f"{result['linear_success_theory']:.3f} | "
            f"{result['linear_failure_average']:.3f}/"
            f"{result['linear_failure_theory']:.3f}"
        )
    print(f"\nCSV: {_CSV_PATH}")
    print(f"SVG: {_SVG_PATH}")


if __name__ == "__main__":
    main()
