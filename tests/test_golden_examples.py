#!/usr/bin/env python3
"""
True golden tests for ftree.py - bit-exact output matching with separate golden files.
"""

import subprocess
import sys
import tempfile
import difflib
from pathlib import Path

# Get project root directory
PROJECT_ROOT = Path(__file__).parent.parent


def run_ftree(csv_file: str, depth_cols: str, extra_args: list = None) -> tuple[str, str, int]:
    """Run ftree.py and return (stdout, stderr, exit_code)."""
    cmd = [sys.executable, str(PROJECT_ROOT / "ftree.py"), csv_file, "-d", depth_cols]
    if extra_args:
        cmd.extend(extra_args)
    
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        cwd=PROJECT_ROOT
    )
    
    return result.stdout, result.stderr, result.returncode


def compare_with_golden(actual_output: str, expected_output: str, test_name: str) -> None:
    """Compare actual output with expected, showing diff if different."""
    if actual_output != expected_output:
        diff = list(difflib.unified_diff(
            expected_output.splitlines(keepends=True),
            actual_output.splitlines(keepends=True),
            fromfile=f"expected_{test_name}",
            tofile=f"actual_{test_name}",
            lineterm=""
        ))
        raise AssertionError(f"Output mismatch for {test_name}:\n{''.join(diff)}")


def test_data1_golden():
    """Test data1.csv produces exact bit-perfect expected output."""
    golden_file = PROJECT_ROOT / "tests" / "golden" / "data1.out"
    expected_output = golden_file.read_text(encoding='utf-8')
    
    stdout, stderr, exit_code = run_ftree("tests/data/data1.csv", "database,table,column")
    
    assert exit_code == 0, f"Expected exit code 0, got {exit_code}. stderr: {stderr}"
    assert stderr == "", f"Expected empty stderr, got: {stderr}"
    
    compare_with_golden(stdout, expected_output, "data1")
    print("✓ test_data1_golden passed")


def test_data2_golden():
    """Test data2.csv produces exact bit-perfect expected output."""
    golden_file = PROJECT_ROOT / "tests" / "golden" / "data2.out"
    expected_output = golden_file.read_text(encoding='utf-8')
    
    stdout, stderr, exit_code = run_ftree("tests/data/data2.csv", "a,b")
    
    assert exit_code == 0, f"Expected exit code 0, got {exit_code}. stderr: {stderr}"
    assert stderr == "", f"Expected empty stderr, got: {stderr}"
    
    compare_with_golden(stdout, expected_output, "data2")
    print("✓ test_data2_golden passed")


def test_multi_root_golden():
    """Test multi-root scenario produces exact expected output."""
    golden_file = PROJECT_ROOT / "tests" / "golden" / "multi_root.out"
    expected_output = golden_file.read_text(encoding='utf-8')
    
    stdout, stderr, exit_code = run_ftree("tests/data/multi_root.csv", "company,department,employee")
    
    assert exit_code == 0, f"Expected exit code 0, got {exit_code}. stderr: {stderr}"
    assert stderr == "", f"Expected empty stderr, got: {stderr}"
    
    compare_with_golden(stdout, expected_output, "multi_root")
    print("✓ test_multi_root_golden passed")


def test_deep_hierarchy_golden():
    """Test deep hierarchy (4 levels) produces exact expected output."""
    golden_file = PROJECT_ROOT / "tests" / "golden" / "deep.out"
    expected_output = golden_file.read_text(encoding='utf-8')
    
    stdout, stderr, exit_code = run_ftree("tests/data/deep.csv", "level1,level2,level3,level4")
    
    assert exit_code == 0, f"Expected exit code 0, got {exit_code}. stderr: {stderr}"
    assert stderr == "", f"Expected empty stderr, got: {stderr}"
    
    compare_with_golden(stdout, expected_output, "deep")
    print("✓ test_deep_hierarchy_golden passed")


def test_bom_handling_golden():
    """Test BOM handling produces exact expected output."""
    golden_file = PROJECT_ROOT / "tests" / "golden" / "bom.out"
    expected_output = golden_file.read_text(encoding='utf-8')
    
    stdout, stderr, exit_code = run_ftree("tests/data/bom.csv", "a,b")
    
    assert exit_code == 0, f"Expected exit code 0, got {exit_code}. stderr: {stderr}"
    assert stderr == "", f"Expected empty stderr, got: {stderr}"
    
    compare_with_golden(stdout, expected_output, "bom")
    print("✓ test_bom_handling_golden passed")


def test_quoted_commas_golden():
    """Test quoted commas parsing produces exact expected output."""
    golden_file = PROJECT_ROOT / "tests" / "golden" / "quoted.out"
    expected_output = golden_file.read_text(encoding='utf-8')
    
    stdout, stderr, exit_code = run_ftree("tests/data/quoted.csv", "category,subcategory")
    
    assert exit_code == 0, f"Expected exit code 0, got {exit_code}. stderr: {stderr}"
    assert stderr == "", f"Expected empty stderr, got: {stderr}"
    
    compare_with_golden(stdout, expected_output, "quoted")
    print("✓ test_quoted_commas_golden passed")


def test_empty_rows_golden():
    """Test empty rows handling produces exact expected output."""
    golden_file = PROJECT_ROOT / "tests" / "golden" / "empty_rows.out"
    expected_output = golden_file.read_text(encoding='utf-8')
    
    stdout, stderr, exit_code = run_ftree("tests/data/empty_rows.csv", "a,b")
    
    assert exit_code == 0, f"Expected exit code 0, got {exit_code}. stderr: {stderr}"
    assert stderr == "", f"Expected empty stderr, got: {stderr}"
    
    compare_with_golden(stdout, expected_output, "empty_rows")
    print("✓ test_empty_rows_golden passed")


if __name__ == "__main__":
    try:
        test_data1_golden()
        test_data2_golden()
        test_multi_root_golden()
        test_deep_hierarchy_golden()
        test_bom_handling_golden()
        test_quoted_commas_golden()
        test_empty_rows_golden()
        print("\n🎉 All golden tests passed!")
    except AssertionError as e:
        print(f"\n❌ Golden test failed: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n💥 Unexpected error: {e}")
        sys.exit(1)

