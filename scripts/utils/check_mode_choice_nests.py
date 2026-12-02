"""Check ActivitySim mode choice nest structures.

For tour and trip mode choice, confirms that every nest coefficient named in the
yaml NESTS block exists in the coefficients file (and template, if any), and that
each nest coefficient is <= its parent's (root = 1), as required for a
consistent nested logit.

Usage: python scripts/utils/check_mode_choice_nests.py [configs_dir ...]
Defaults to inputs/model/activitysim/configs. Exits non-zero on any problem.
"""

import csv
import sys
from pathlib import Path

import yaml

MODELS = ["tour_mode_choice.yaml", "trip_mode_choice.yaml"]
REPO = Path(__file__).resolve().parents[2]
DEFAULT_DIRS = [REPO / "inputs/model/activitysim/configs"]


def read_coefficients(path):
    with open(path, newline="") as f:
        # values may be expressions (e.g. "2.00* c_ivt"); only nest values are parsed
        return {
            r["coefficient_name"]: r["value"]
            for r in csv.DictReader(f)
            if r["coefficient_name"]
        }


def read_template(path):
    with open(path, newline="") as f:
        return {r["coefficient_name"]: r for r in csv.DictReader(f)}


def walk(nest, parent_name, parent_value, coefs, template, problems):
    name = nest["coefficient"]
    if name not in coefs:
        problems.append(f"{name} (nest {nest['name']}) missing from coefficients file")
        return
    if template is not None and name not in template:
        problems.append(f"{name} (nest {nest['name']}) missing from coefficient template")
    try:
        value = float(coefs[name])
    except ValueError:
        problems.append(f"{name} (nest {nest['name']}) is not numeric: {coefs[name]!r}")
        return
    if not 0 < value <= 1:
        problems.append(f"{nest['name']}: {name}={value} is outside (0, 1]")
    if parent_value is not None and value > parent_value:
        problems.append(
            f"{nest['name']}: {name}={value} exceeds parent {parent_name}={parent_value}"
        )
    print(f"  {nest['name']:<14} {name:<32} {value}")
    for alt in nest.get("alternatives", []):
        if isinstance(alt, dict):
            walk(alt, name, value, coefs, template, problems)


def check(configs_dir):
    problems = []
    for model in MODELS:
        settings = yaml.safe_load(open(configs_dir / model))
        coefs = read_coefficients(configs_dir / settings["COEFFICIENTS"])
        template_file = settings.get("COEFFICIENT_TEMPLATE")
        template = read_template(configs_dir / template_file) if template_file else None
        print(f"{configs_dir.name}/{model}")
        walk(settings["NESTS"], None, None, coefs, template, problems)
    return problems


if __name__ == "__main__":
    dirs = [Path(d) for d in sys.argv[1:]] or DEFAULT_DIRS
    problems = [p for d in dirs for p in check(d)]
    for p in problems:
        print("PROBLEM:", p)
    sys.exit(1 if problems else 0)
