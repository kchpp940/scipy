#!/usr/bin/env python
"""
Recommend pytest test targets based on modified files in scipy/optimize.

This script helps developers determine which tests to run after modifying
files in scipy/optimize. It maps specific source files to their corresponding
test files, with a generic fallback for other files.

Usage:
    python tools/recommend_tests.py scipy/optimize/_minimize.py
    python tools/recommend_tests.py scipy/optimize/_linprog.py scipy/optimize/_root.py
"""

import argparse
import os
import sys
from pathlib import Path
from collections import defaultdict

OPTIMIZE_DIR = Path("scipy/optimize")
TESTS_DIR = OPTIMIZE_DIR / "tests"

EXPLICIT_MAPPINGS = {
    "_minimize.py": [
        TESTS_DIR / "test_optimize.py",
        TESTS_DIR / "test_minimize_constrained.py",
        TESTS_DIR / "test_constraints.py",
        TESTS_DIR / "test_trustregion.py",
    ],
    "_root_scalar.py": [
        TESTS_DIR / "test_zeros.py",
        TESTS_DIR / "test_optimize.py",
    ],
    "_constraints.py": [
        TESTS_DIR / "test_constraints.py",
        TESTS_DIR / "test_minimize_constrained.py",
        TESTS_DIR / "test_optimize.py",
    ],
    "_optimize.py": [
        TESTS_DIR / "test_optimize.py",
        TESTS_DIR / "test_linesearch.py",
    ],
}


def get_base_name(file_path: str) -> str:
    """Extract the base filename from a path."""
    return os.path.basename(file_path)


def normalize_path(file_path: str) -> Path:
    """Normalize a file path to be relative to the project root."""
    path = Path(file_path).resolve()
    project_root = Path.cwd().resolve()
    
    try:
        return path.relative_to(project_root)
    except ValueError:
        return path


def is_in_optimize(path: Path) -> bool:
    """Check if a path is within scipy/optimize."""
    path_str = str(path)
    return path_str.startswith("scipy/optimize") or path_str.startswith("scipy" + os.sep + "optimize")


def is_test_file(path: Path) -> bool:
    """Check if a path is a test file."""
    path_str = str(path)
    tests_prefix = "scipy/optimize/tests/"
    if path_str.startswith(tests_prefix):
        return True
    if path_str.startswith("scipy" + os.sep + "optimize" + os.sep + "tests" + os.sep):
        return True
    return False


def map_file_to_tests(file_path: str) -> list:
    """Map a modified source file to its corresponding test files."""
    path = normalize_path(file_path)
    
    if not is_in_optimize(path):
        return []
    
    base_name = get_base_name(str(path))
    
    if is_test_file(path):
        return [path]
    
    if base_name in EXPLICIT_MAPPINGS:
        return EXPLICIT_MAPPINGS[base_name]
    
    return []


def get_generic_fallback() -> str:
    """Return the generic fallback test command."""
    return f"python -m pytest {TESTS_DIR} -v"


def get_pytest_command(test_files: list) -> str:
    """Generate the pytest command from a list of test files."""
    if not test_files:
        return get_generic_fallback()
    
    unique_tests = sorted(set(str(p) for p in test_files))
    
    if len(unique_tests) == 1:
        return f"python -m pytest {unique_tests[0]} -v"
    else:
        tests_str = " ".join(unique_tests)
        return f"python -m pytest {tests_str} -v"


def main():
    parser = argparse.ArgumentParser(
        description="Recommend pytest test targets based on modified files in scipy/optimize."
    )
    parser.add_argument(
        "files",
        nargs="+",
        help="Modified file paths (relative or absolute)"
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List test files without generating pytest command"
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Show detailed mapping information"
    )
    
    args = parser.parse_args()
    
    project_root = Path.cwd().resolve()
    if not (project_root / "scipy" / "optimize").exists():
        print("Error: Please run this script from the SciPy project root directory.", file=sys.stderr)
        sys.exit(1)
    
    explicit_tests = []
    fallback_files = []
    file_to_tests_map = defaultdict(list)
    
    for file_path in args.files:
        tests = map_file_to_tests(file_path)
        if tests:
            explicit_tests.extend(tests)
            file_to_tests_map[file_path] = tests
        else:
            path = normalize_path(file_path)
            if is_in_optimize(path):
                fallback_files.append(file_path)
    
    unique_explicit_tests = sorted(set(explicit_tests), key=str)
    
    if args.verbose:
        for file_path, tests in file_to_tests_map.items():
            print(f"\n{file_path}:")
            for test in sorted(set(tests), key=str):
                print(f"  -> {test}")
        if fallback_files:
            print(f"\nFiles using generic fallback:")
            for f in fallback_files:
                print(f"  - {f}")
    
    if args.list:
        if unique_explicit_tests:
            print("\nRecommended test files:")
            for test in unique_explicit_tests:
                print(f"  {test}")
        if fallback_files:
            print(f"\nGeneric fallback for: {', '.join(fallback_files)}")
            print(f"  {TESTS_DIR}")
    else:
        if unique_explicit_tests:
            print("\nRecommended pytest command:")
            print(f"  {get_pytest_command(unique_explicit_tests)}")
            
            if len(unique_explicit_tests) > 3:
                print("\nOr run tests individually:")
                for test in unique_explicit_tests:
                    print(f"  python -m pytest {test} -v")
        
        if fallback_files:
            if unique_explicit_tests:
                print(f"\nFor these files with no explicit mapping:")
            else:
                print("\nNo explicit mappings found. Using generic fallback:")
            for f in fallback_files:
                print(f"  - {f}")
            print(f"\nGeneric fallback command:")
            print(f"  {get_generic_fallback()}")


if __name__ == "__main__":
    main()
