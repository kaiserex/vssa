#!/usr/bin/env python3
"""
Validation tests for ftree.py - testing error conditions and edge cases.
Uses temporary files to avoid repository pollution.
"""

import subprocess
import sys
import tempfile
import os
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


def test_missing_depth_column():
    """Test error when depth column is missing from header."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("""a,b,c
1,,data""")
        csv_file = f.name
    
    try:
        stdout, stderr, exit_code = run_ftree(csv_file, "a,missing_column")
        
        assert exit_code == 3, f"Expected exit code 3, got {exit_code}"
        assert "header missing columns" in stderr, f"Expected missing column error, got: {stderr}"
        assert "missing_column" in stderr, f"Expected 'missing_column' in error, got: {stderr}"
        print("✓ test_missing_depth_column passed")
    finally:
        Path(csv_file).unlink()


def test_reserved_nodes_column():
    """Test error when input contains reserved 'nodes' column."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("""a,b,nodes
1,,should_error""")
        csv_file = f.name
    
    try:
        stdout, stderr, exit_code = run_ftree(csv_file, "a,b")
        
        assert exit_code == 3, f"Expected exit code 3, got {exit_code}"
        assert "reserved column 'nodes'" in stderr, f"Expected reserved column error, got: {stderr}"
        print("✓ test_reserved_nodes_column passed")
    finally:
        Path(csv_file).unlink()


def test_zero_filled_columns():
    """Test error when no depth columns are filled in a row."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("""a,b,c
1,,data1
,,data2""")
        csv_file = f.name
    
    try:
        stdout, stderr, exit_code = run_ftree(csv_file, "a,b")
        
        assert exit_code == 1, f"Expected exit code 1, got {exit_code}"
        assert "row 3:" in stderr, f"Expected row number in error, got: {stderr}"
        assert "expected exactly one" in stderr, f"Expected validation error, got: {stderr}"
        assert "got 0" in stderr, f"Expected '0 filled' in error, got: {stderr}"
        print("✓ test_zero_filled_columns passed")
    finally:
        Path(csv_file).unlink()


def test_multiple_filled_columns():
    """Test error when multiple depth columns are filled in a row."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("""a,b,c
1,2,data""")
        csv_file = f.name
    
    try:
        stdout, stderr, exit_code = run_ftree(csv_file, "a,b")
        
        assert exit_code == 1, f"Expected exit code 1, got {exit_code}"
        assert "row 2:" in stderr, f"Expected row number in error, got: {stderr}"
        assert "expected exactly one" in stderr, f"Expected validation error, got: {stderr}"
        assert "got 2" in stderr, f"Expected '2 filled' in error, got: {stderr}"
        print("✓ test_multiple_filled_columns passed")
    finally:
        Path(csv_file).unlink()


def test_empty_file():
    """Test error handling for empty file."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("")  # Completely empty file
        csv_file = f.name
    
    try:
        stdout, stderr, exit_code = run_ftree(csv_file, "a,b")
        
        assert exit_code == 1, f"Expected exit code 1, got {exit_code}"
        assert "no header found" in stderr, f"Expected empty file error, got: {stderr}"
        print("✓ test_empty_file passed")
    finally:
        Path(csv_file).unlink()


def test_whitespace_only_file():
    """Test error handling for whitespace-only file."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("   \n  \n\t  \n  ")  # Only whitespace
        csv_file = f.name
    
    try:
        stdout, stderr, exit_code = run_ftree(csv_file, "a,b")
        
        assert exit_code == 3, f"Expected exit code 3, got {exit_code}"
        assert "header missing columns" in stderr, f"Expected header error, got: {stderr}"
        print("✓ test_whitespace_only_file passed")
    finally:
        Path(csv_file).unlink()


def test_nonexistent_file():
    """Test error handling for non-existent file."""
    stdout, stderr, exit_code = run_ftree("absolutely_nonexistent_file.csv", "a,b")
    
    assert exit_code == 2, f"Expected exit code 2, got {exit_code}"
    assert "not found" in stderr, f"Expected file not found error, got: {stderr}"
    print("✓ test_nonexistent_file passed")


def test_na_values_validation():
    """Test validation with custom NA values."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("""a,b,c
1,NULL,item1
NA,1.1,item2
,1.2,item3""")
        csv_file = f.name
    
    try:
        stdout, stderr, exit_code = run_ftree(csv_file, "a,b", ["--na", ",NA,NULL,null"])
        
        assert exit_code == 0, f"Expected exit code 0, got {exit_code}. stderr: {stderr}"
        assert stderr == "", f"Expected empty stderr, got: {stderr}"
        
        # Should treat NA, NULL, null as empty values
        lines = stdout.strip().split('\n')
        assert len(lines) == 4, f"Expected 4 lines output, got {len(lines)}"
        print("✓ test_na_values_validation passed")
    finally:
        Path(csv_file).unlink()


def test_header_only_file():
    """Test file with only header (no data rows)."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("""a,b,c""")  # Only header, no data
        csv_file = f.name
    
    try:
        stdout, stderr, exit_code = run_ftree(csv_file, "a,b")
        
        assert exit_code == 0, f"Expected exit code 0, got {exit_code}. stderr: {stderr}"
        assert stderr == "", f"Expected empty stderr, got: {stderr}"
        
        # With no data rows, output should be empty (just header gets processed but no display)
        assert stdout.strip() == "", f"Expected empty output for header-only file, got: {stdout}"
        print("✓ test_header_only_file passed")
    finally:
        Path(csv_file).unlink()


def test_invalid_arguments():
    """Test error handling for invalid command line arguments."""
    # Test missing required argument
    result = subprocess.run(
        [sys.executable, str(PROJECT_ROOT / "ftree.py"), "dummy.csv"],
        capture_output=True,
        text=True,
        cwd=PROJECT_ROOT
    )
    
    assert result.returncode != 0, f"Expected non-zero exit code for missing -d argument"
    print("✓ test_invalid_arguments passed")


def test_bad_encoding():
    """Test handling of encoding errors."""
    with tempfile.NamedTemporaryFile(mode='wb', suffix='.csv', delete=False) as f:
        # Write invalid UTF-8 sequence
        f.write(b"a,b,c\n")
        f.write(b"1,,data\xff\xfe")  # Invalid UTF-8 bytes
        csv_file = f.name
    
    try:
        stdout, stderr, exit_code = run_ftree(csv_file, "a,b")
        
        assert exit_code == 2, f"Expected exit code 2 for encoding error, got {exit_code}"
        assert "encoding error" in stderr, f"Expected encoding error message, got: {stderr}"
        print("✓ test_bad_encoding passed")
    finally:
        Path(csv_file).unlink()


if __name__ == "__main__":
    try:
        test_missing_depth_column()
        test_reserved_nodes_column()
        test_zero_filled_columns()
        test_multiple_filled_columns()
        test_empty_file()
        test_whitespace_only_file()
        test_nonexistent_file()
        test_na_values_validation()
        test_header_only_file()
        test_invalid_arguments()
        test_bad_encoding()
        print("\n🎉 All validation tests passed!")
    except AssertionError as e:
        print(f"\n❌ Validation test failed: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n💥 Unexpected error: {e}")
        sys.exit(1)
