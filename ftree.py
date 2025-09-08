#!/usr/bin/env python3
"""
ftree.py - Tree structure processor for CSV files.

A command-line tool that reads CSV files containing hierarchical data
and outputs an ASCII table with a 'nodes' column showing child counts.
"""

import sys
import csv
import argparse
from typing import List, Dict, Optional, Any, Set
from dataclasses import dataclass


@dataclass
class Statistics:
    """Track processing statistics."""
    processed_rows: int = 0
    levels_found: Set[str] = None
    validation_errors: int = 0
    
    def __post_init__(self):
        if self.levels_found is None:
            self.levels_found = set()


class FTreeError(Exception):
    """Base exception for ftree errors."""
    pass


class ValidationError(FTreeError):
    """Validation error with row context."""
    def __init__(self, message: str, row_num: int):
        self.message = message
        self.row_num = row_num
        super().__init__(f"row {row_num}: {message}")


class ConfigError(FTreeError):
    """Configuration/argument error."""
    pass


def parse_arguments() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Process CSV files with hierarchical structure and add nodes column"
    )
    
    parser.add_argument(
        'input_file',
        help='Input CSV file path'
    )
    
    parser.add_argument(
        '-d', '--depth-columns',
        required=True,
        help='Comma-separated list of columns defining tree hierarchy (left=higher, right=lower)'
    )
    
    parser.add_argument(
        '--delimiter',
        default=',',
        help='CSV delimiter (default: comma)'
    )
    
    parser.add_argument(
        '--na',
        default='',
        help='Comma-separated list of values treated as empty/null (default: empty string only)'
    )
    
    parser.add_argument(
        '--stats',
        action='store_true',
        help='Print processing statistics at the end'
    )
    
    parser.add_argument(
        '--encoding',
        default='utf-8-sig',
        help='File encoding (default: utf-8-sig to handle BOM)'
    )
    
    return parser.parse_args()


def validate_header(header: List[str], depth_columns: List[str]) -> None:
    """Validate CSV header requirements."""
    header_set = set(header)
    
    # Check if all depth columns are present
    missing = [col for col in depth_columns if col not in header_set]
    if missing:
        raise ConfigError(f"header missing columns {missing} required by -d")
    
    # Check if 'nodes' column exists in input
    if 'nodes' in header_set:
        raise ConfigError("input contains reserved column 'nodes'")


def parse_na_values(na_string: str) -> Set[str]:
    """Parse NA values string into a set."""
    if not na_string.strip():
        return {''}
    return {val.strip() for val in na_string.split(',') if val.strip() or val == ''}


def is_empty_value(value: str, na_values: Set[str]) -> bool:
    """Check if value should be treated as empty."""
    return value.strip() in na_values


def determine_level(row: Dict[str, str], depth_columns: List[str], na_values: Set[str], row_num: int) -> int:
    """Determine hierarchy level from row data."""
    filled_columns = []
    
    for i, col in enumerate(depth_columns):
        value = row.get(col, '')
        if not is_empty_value(value, na_values):
            filled_columns.append((i, col))
    
    if len(filled_columns) == 0:
        raise ValidationError(f"expected exactly one of {depth_columns} to be filled; got 0", row_num)
    elif len(filled_columns) > 1:
        cols = [col for _, col in filled_columns]
        raise ValidationError(f"expected exactly one of {depth_columns} to be filled; got {len(filled_columns)}: {cols}", row_num)
    
    return filled_columns[0][0]  # Return column index as level


@dataclass
class StackEntry:
    """Entry in the processing stack."""
    level: int
    row_data: Dict[str, str]
    children_count: int = 0
    result_index: int = 0


def process_csv_data(file_path: str, depth_columns: List[str], delimiter: str, 
                    encoding: str, na_values: Set[str], stats: Statistics) -> tuple[List[str], List[Dict[str, Any]]]:
    """Process CSV file and calculate nodes."""
    
    try:
        with open(file_path, 'r', encoding=encoding, newline='') as file:
            reader = csv.DictReader(file, delimiter=delimiter)
            
            if reader.fieldnames is None:
                raise ValidationError("no header found in CSV", 0)
                
            header = list(reader.fieldnames)
            validate_header(header, depth_columns)
            
            # Track discovered levels
            for col in depth_columns:
                stats.levels_found.add(col)
            
            # Processing stack and results
            stack: List[StackEntry] = []
            results: List[Dict[str, Any]] = []
            
            def finalize_parent(entry: StackEntry):
                """Finalize parent when its block closes."""
                if entry.level == len(depth_columns) - 1:  # Leaf level
                    results[entry.result_index]['nodes'] = ''
                else:
                    results[entry.result_index]['nodes'] = str(entry.children_count) if entry.children_count > 0 else ''
            
            for row_num, row in enumerate(reader, start=2):  # Start at 2 because header is row 1
                # Skip empty rows
                if not any(value.strip() for value in row.values()):
                    continue
                
                stats.processed_rows += 1
                
                try:
                    level = determine_level(row, depth_columns, na_values, row_num)
                    
                    # Truncate stack to current level and finalize closed blocks
                    while stack and stack[-1].level >= level:
                        finalize_parent(stack.pop())
                    
                    # Orphan check: if level > 0 and no parent at level-1
                    if level > 0 and (not stack or stack[-1].level != level - 1):
                        raise ValidationError("child before parent (orphan entry)", row_num)
                    
                    # Increment parent's children count
                    if stack:
                        stack[-1].children_count += 1
                    
                    # Add to results first to get index
                    result_row = row.copy()
                    result_index = len(results)
                    results.append(result_row)
                    
                    # Create new stack entry
                    entry = StackEntry(level=level, row_data=row.copy(), children_count=0, result_index=result_index)
                    stack.append(entry)
                    
                except ValidationError as e:
                    stats.validation_errors += 1
                    print(f"ERROR: {e}", file=sys.stderr)
                    sys.exit(1)
            
            # Finalize remaining stack entries
            while stack:
                finalize_parent(stack.pop())
            
            return header, results
            
    except ValidationError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)
    except FileNotFoundError:
        print(f"ERROR: file '{file_path}' not found", file=sys.stderr)
        sys.exit(2)
    except PermissionError:
        print(f"ERROR: permission denied reading '{file_path}'", file=sys.stderr)
        sys.exit(2)
    except UnicodeDecodeError as e:
        print(f"ERROR: encoding error in '{file_path}': {e}", file=sys.stderr)
        sys.exit(2)


def calculate_column_widths(header: List[str], data: List[Dict[str, Any]]) -> Dict[str, int]:
    """Calculate column widths for ASCII table formatting."""
    widths = {}
    
    # Initialize with header widths
    for col in header:
        widths[col] = len(col)
    
    # Add nodes column
    widths['nodes'] = len('nodes')
    
    # Check data widths
    for row in data:
        for col, value in row.items():
            if col in widths:
                # Ensure empty strings don't reduce column width below header
                val_str = str(value) if value else ''
                widths[col] = max(widths[col], len(val_str))
    
    return widths


def format_ascii_table(header: List[str], data: List[Dict[str, Any]]) -> str:
    """Format data as ASCII table with proper alignment."""
    if not data:
        return ""
    
    # Calculate column widths
    output_header = header + ['nodes']
    widths = calculate_column_widths(header, data)
    
    # Build output
    lines = []
    
    # Header line
    header_parts = []
    for col in output_header:
        header_parts.append(col.ljust(widths[col]))
    lines.append(' | '.join(header_parts))
    
    # Data lines
    for row in data:
        row_parts = []
        for col in output_header:
            value = str(row.get(col, ''))
            row_parts.append(value.ljust(widths[col]))
        lines.append(' | '.join(row_parts))
    
    return '\n'.join(lines)


def print_statistics(stats: Statistics) -> None:
    """Print processing statistics."""
    print(f"\nStatistics:", file=sys.stderr)
    print(f"- Processed: {stats.processed_rows:,} rows", file=sys.stderr)
    print(f"- Levels found: {len(stats.levels_found)} ({', '.join(sorted(stats.levels_found))})", file=sys.stderr)
    print(f"- Validation errors: {stats.validation_errors}", file=sys.stderr)


def main():
    """Main entry point."""
    try:
        args = parse_arguments()
        
        # Parse depth columns
        depth_columns = [col.strip() for col in args.depth_columns.split(',')]
        if not depth_columns or any(not col for col in depth_columns):
            raise ConfigError("depth columns cannot be empty")
        
        # Parse NA values
        na_values = parse_na_values(args.na)
        
        # Initialize statistics
        stats = Statistics()
        
        # Process CSV
        original_header, data = process_csv_data(
            args.input_file,
            depth_columns,
            args.delimiter,
            args.encoding,
            na_values,
            stats
        )
        
        # Format and print output
        output = format_ascii_table(original_header, data)
        print(output)
        
        # Print statistics if requested
        if args.stats:
            print_statistics(stats)
        
        sys.exit(0)
        
    except ConfigError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(3)
    except KeyboardInterrupt:
        print("\nInterrupted", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"INTERNAL ERROR: {e}", file=sys.stderr)
        sys.exit(2)


if __name__ == '__main__':
    main()
