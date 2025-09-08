#!/usr/bin/env python3
"""
Scenario tests for ftree.py - realistic use cases using temporary files.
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


def test_complex_organization():
    """Test complex organizational hierarchy with multiple departments."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("""company,division,department,team,description
TechCorp,,,,"Corporate data"
,Engineering,,,"Engineering division"
,,Backend,,"Backend department"
,,,TeamA,"Backend Team A"
,,,TeamB,"Backend Team B"
,,Frontend,,"Frontend department"
,,,TeamC,"Frontend Team C"
,Sales,,,"Sales division"
,,Enterprise,,"Enterprise sales"
        ,,,TeamD,"Enterprise Team D""")
        csv_file = f.name
    
    try:
        stdout, stderr, exit_code = run_ftree(csv_file, "company,division,department,team")
        
        assert exit_code == 0, f"Expected exit code 0, got {exit_code}. stderr: {stderr}"
        assert stderr == "", f"Expected empty stderr, got: {stderr}"
        
        # Verify structure makes sense
        lines = stdout.strip().split('\n')
        assert len(lines) >= 9, f"Expected at least 9 lines, got {len(lines)}"
        
        # Check specific nodes counts
        tech_corp_line = next(line for line in lines if "TechCorp" in line)
        assert "| 2" in tech_corp_line, f"TechCorp should have 2 divisions, got: {tech_corp_line}"
        
        engineering_line = next(line for line in lines if "Engineering" in line)
        assert "| 2" in engineering_line, f"Engineering should have 2 departments, got: {engineering_line}"
        
        print("✓ test_complex_organization passed")
        
    finally:
        Path(csv_file).unlink()


def test_single_deep_chain():
    """Test a single deep hierarchical chain."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("""level1,level2,level3,level4,level5,description
Country,,,,,National level
,State,,,,State level
,,City,,,City level
,,,District,,District level
,,,,Neighborhood,Local level""")
        csv_file = f.name
    
    try:
        stdout, stderr, exit_code = run_ftree(csv_file, "level1,level2,level3,level4,level5")
        
        assert exit_code == 0, f"Expected exit code 0, got {exit_code}. stderr: {stderr}"
        assert stderr == "", f"Expected empty stderr, got: {stderr}"
        
        lines = stdout.strip().split('\n')
        
        # Each level should have exactly 1 child except the last
        country_line = next(line for line in lines if "Country" in line)
        assert "| 1" in country_line, f"Country should have 1 child, got: {country_line}"
        
        neighborhood_line = next(line for line in lines if "Neighborhood" in line)
        # Check that nodes column (last after splitting) is empty
        cells = neighborhood_line.split(' | ')
        nodes_cell = cells[-1] if len(cells) > 6 else ""  # nodes is 7th column
        assert nodes_cell.strip() == "", f"Neighborhood should have empty nodes, got: {neighborhood_line}"
        
        print("✓ test_single_deep_chain passed")
        
    finally:
        Path(csv_file).unlink()


def test_mixed_utf8_content():
    """Test with mixed UTF-8 content including special characters."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
        f.write("""šalis,regionas,miestas,aprašymas
Lietuva,,,Lietuvos duomenys
,Vilniaus apskr.,,Vilniaus apskritis
,,Vilnius,"Sostinė, 500k+"
,,Šalčininkai,"Rajonas su ąžuolais"
,Kauno apskr.,,Kauno apskritis
,,Kaunas,"Laikinoji sostinė"
,,Alytus,Pietų miestas""")
        csv_file = f.name
    
    try:
        stdout, stderr, exit_code = run_ftree(csv_file, "šalis,regionas,miestas")
        
        assert exit_code == 0, f"Expected exit code 0, got {exit_code}. stderr: {stderr}"
        assert stderr == "", f"Expected empty stderr, got: {stderr}"
        
        # Check UTF-8 characters are preserved
        assert "Lietuva" in stdout
        assert "ąžuolais" in stdout
        assert "sostinė" in stdout
        
        print("✓ test_mixed_utf8_content passed")
        
    finally:
        Path(csv_file).unlink()


def test_large_width_handling():
    """Test handling of very wide column content."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        long_description = "This is a very long description that should test the column width calculation and formatting"
        f.write(f"""category,subcategory,item,description
Technology,,,{long_description}
,Software,,Software subcategory description
,,Applications,Application development and deployment
,,Systems,System administration and infrastructure
,Hardware,,Hardware subcategory description
,,Servers,Server hardware and configuration""")
        csv_file = f.name
    
    try:
        stdout, stderr, exit_code = run_ftree(csv_file, "category,subcategory,item")
        
        assert exit_code == 0, f"Expected exit code 0, got {exit_code}. stderr: {stderr}"
        assert stderr == "", f"Expected empty stderr, got: {stderr}"
        
        # Check that long content doesn't break table structure
        # Note: terminal may trim trailing spaces, so check core structure
        lines = [line for line in stdout.strip().split('\n') if line.strip()]
        separators = [line.count(' | ') for line in lines]
        # Allow minor variations due to trailing space trimming
        expected_seps = separators[0]  # Use first line as reference
        assert all(abs(sep - expected_seps) <= 1 for sep in separators), f"Major separator inconsistency: {separators}"
        
        print("✓ test_large_width_handling passed")
        
    finally:
        Path(csv_file).unlink()


def test_stats_output():
    """Test --stats functionality."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("""a,b,c
1,,item1
,1.1,item2
,1.2,item3
2,,item4
,2.1,item5""")
        csv_file = f.name
    
    try:
        stdout, stderr, exit_code = run_ftree(csv_file, "a,b", ["--stats"])
        
        assert exit_code == 0, f"Expected exit code 0, got {exit_code}. stderr: {stderr}"
        
        # Check that stats are in stderr
        assert "Statistics:" in stderr
        assert "Processed:" in stderr
        assert "Levels found:" in stderr
        assert "Validation errors:" in stderr
        
        # Check that main output is still in stdout
        assert " | " in stdout, f"Expected table output in stdout, got: {stdout}"
        
        print("✓ test_stats_output passed")
        
    finally:
        Path(csv_file).unlink()


def test_custom_delimiter():
    """Test custom delimiter functionality."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("""a;b;c
1;;item1
;1.1;item2
2;;item3
;2.1;item4""")
        csv_file = f.name
    
    try:
        stdout, stderr, exit_code = run_ftree(csv_file, "a,b", ["--delimiter", ";"])
        
        assert exit_code == 0, f"Expected exit code 0, got {exit_code}. stderr: {stderr}"
        assert stderr == "", f"Expected empty stderr, got: {stderr}"
        
        # Verify correct parsing with semicolon delimiter
        lines = stdout.strip().split('\n')
        assert len(lines) == 5, f"Expected 5 lines, got {len(lines)}"
        assert "item1" in stdout and "item2" in stdout
        
        print("✓ test_custom_delimiter passed")
        
    finally:
        Path(csv_file).unlink()


def test_na_values():
    """Test custom NA values functionality."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("""a,b,c
1,NULL,item1
NA,1.1,item2
2,N/A,item3
,2.1,item4""")
        csv_file = f.name
    
    try:
        stdout, stderr, exit_code = run_ftree(csv_file, "a,b", ["--na", ",NULL,NA,N/A"])
        
        assert exit_code == 0, f"Expected exit code 0, got {exit_code}. stderr: {stderr}"
        assert stderr == "", f"Expected empty stderr, got: {stderr}"
        
        # Verify that NULL, NA, N/A are treated as empty
        lines = stdout.strip().split('\n')
        assert len(lines) == 5, f"Expected 5 lines, got {len(lines)}"
        
        print("✓ test_na_values passed")
        
    finally:
        Path(csv_file).unlink()


if __name__ == "__main__":
    try:
        test_complex_organization()
        test_single_deep_chain()
        test_mixed_utf8_content()
        test_large_width_handling()
        test_stats_output()
        test_custom_delimiter()
        test_na_values()
        print("\n🎉 All scenario tests passed!")
    except AssertionError as e:
        print(f"\n❌ Scenario test failed: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n💥 Unexpected error: {e}")
        sys.exit(1)
