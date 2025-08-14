#!/usr/bin/env python3
"""
ETL file analysis and cleanup suggestions
Analyze based on file creation time, size, content and functionality
"""
import os
import sys
import ast
import re
from datetime import datetime
from pathlib import Path
import json

class ETLFileAnalyzer:
    def __init__(self, etl_path):
        self.etl_path = Path(etl_path)
        self.files = {}
        self.analysis_result = {
            'core_production': [],
            'infrastructure': [],
            'analysis_tools': [],
            'test_files': [],
            'export_utilities': [],
            'deprecated': [],
            'temporary': [],
            'duplicates': []
        }
    
    def analyze_file(self, file_path):
        """Analyze individual file"""
        try:
            stat = file_path.stat()
            
            # Read file content
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Basic information
            info = {
                'path': str(file_path),
                'relative_path': str(file_path.relative_to(self.etl_path)),
                'name': file_path.name,
                'size': stat.st_size,
                'modified': datetime.fromtimestamp(stat.st_mtime),
                'content_lines': len(content.splitlines()),
                'description': self._extract_description(content),
                'imports': self._extract_imports(content),
                'functions': self._extract_functions(content),
                'classes': self._extract_classes(content),
                'keywords': self._extract_keywords(content)
            }
            
            return info
            
        except Exception as e:
            print(f"Analyze file failed {file_path}: {e}")
            return None
    
    def _extract_description(self, content):
        """Extract file description"""
        # Extract docstring
        lines = content.splitlines()
        description = ""
        
        # Find module-level docstring
        for i, line in enumerate(lines[:20]):  # Only check first 20 lines
            if '"""' in line:
                desc_lines = []
                if line.count('"""') == 2:
                    # Single line docstring
                    description = line.strip('"""').strip()
                    break
                else:
                    # Multi-line docstring
                    start = True
                    for j in range(i, min(i+10, len(lines))):
                        if start and '"""' in lines[j]:
                            desc_lines.append(lines[j].split('"""')[1])
                            start = False
                        elif not start and '"""' in lines[j]:
                            desc_lines.append(lines[j].split('"""')[0])
                            break
                        elif not start:
                            desc_lines.append(lines[j])
                    description = ' '.join(desc_lines).strip()
                    break
        
        return description[:200] if description else ""
    
    def _extract_imports(self, content):
        """Extract import statements"""
        imports = []
        try:
            tree = ast.parse(content)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.append(alias.name)
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        imports.append(node.module)
        except:
            pass
        return imports
    
    def _extract_functions(self, content):
        """Extract function names"""
        functions = []
        try:
            tree = ast.parse(content)
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    functions.append(node.name)
        except:
            pass
        return functions
    
    def _extract_classes(self, content):
        """Extract class names"""
        classes = []
        try:
            tree = ast.parse(content)
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    classes.append(node.name)
        except:
            pass
        return classes
    
    def _extract_keywords(self, content):
        """Extract keywords"""
        keywords = []
        content_lower = content.lower()
        
        # Key functional words
        key_patterns = [
            'kafka', 'consumer', 'producer', 'database', 'transform',
            'etl', 'pipeline', 'extract', 'load', 'wide', 'fact',
            'weather', 'academic', 'holiday', 'external', 'api',
            'test', 'analyze', 'export', 'validate', 'clean',
            'simulate', 'sensor', 'csv', 'completeness'
        ]
        
        for pattern in key_patterns:
            if pattern in content_lower:
                keywords.append(pattern)
        
        return keywords
    
    def categorize_file(self, file_info):
        """Categorize file based on file information"""
        name = file_info['name'].lower()
        path = file_info['relative_path'].lower()
        keywords = file_info['keywords']
        description = file_info['description'].lower()
        
        # Core production files
        if any(x in path for x in ['extract/kafka_consumer_v2.py', 'transform/fact_to_wide.py', 'external/weather_api.py', 'external/academic_calendar.py', 'external/holidays.py']):
            return 'core_production'
        
        # Infrastructure files
        if any(x in path for x in ['models.py', 'config/', 'utils/', '__init__.py']):
            return 'infrastructure'
        
        # Test files
        if name.startswith('test_') or 'test' in path:
            return 'test_files'
        
        # Analysis tools
        if any(x in name for x in ['analyze', 'analysis', 'completeness', 'comparison']):
            return 'analysis_tools'
        
        # Export utilities
        if any(x in name for x in ['export', 'dump']):
            return 'export_utilities'
        
        # Deprecated files
        if any(x in name for x in ['long_to_wide', 'kafka_consumer.py']):
            return 'deprecated'
        
        # Temporary files
        if any(x in name for x in ['quick_', 'temp_', 'tmp_']):
            return 'temporary'
        
        # Default to analysis tools
        return 'analysis_tools'
    
    def find_duplicates(self):
        """Find duplicate or similar functional files"""
        duplicates = []
        
        # Group by function
        groups = {
            'kafka_consumer': [],
            'export': [],
            'analysis': [],
            'test': [],
            'validate': []
        }
        
        for file_info in self.files.values():
            name = file_info['name'].lower()
            
            if 'kafka_consumer' in name:
                groups['kafka_consumer'].append(file_info)
            elif 'export' in name:
                groups['export'].append(file_info)
            elif any(x in name for x in ['analyze', 'analysis']):
                groups['analysis'].append(file_info)
            elif 'test' in name:
                groups['test'].append(file_info)
            elif 'validate' in name:
                groups['validate'].append(file_info)
        
        # Identify duplicates
        for group_name, files in groups.items():
            if len(files) > 1:
                # Sort by modified time, newer first
                files.sort(key=lambda x: x['modified'], reverse=True)
                duplicates.append({
                    'group': group_name,
                    'files': files,
                    'recommendation': f"Keep the latest {files[0]['name']}, delete others"
                })
        
        return duplicates
    
    def generate_cleanup_report(self):
        """Generate cleanup report"""
        # scan all Python files
        for py_file in self.etl_path.rglob("*.py"):
            if py_file.is_file():
                file_info = self.analyze_file(py_file)
                if file_info:
                    self.files[str(py_file)] = file_info
        
        # Categorize file
        for file_path, file_info in self.files.items():
            category = self.categorize_file(file_info)
            self.analysis_result[category].append(file_info)
        
        # Find duplicates
        self.analysis_result['duplicates'] = self.find_duplicates()
        
        # Generate report
        self._print_report()
        
        return self.analysis_result
    
    def _print_report(self):
        """Print analysis report"""
        print("\n" + "="*80)
        print("ETL file analysis and cleanup suggestions")
        print("="*80)
        
        total_files = len(self.files)
        total_size = sum(f['size'] for f in self.files.values())
        
        print(f"Total files: {total_files}")
        print(f"Total size: {total_size / 1024:.1f} KB")
        print()
        
        # Display by category
        category_names = {
            'core_production': 'Core production files (must be kept)',
            'infrastructure': 'Infrastructure files (must be kept)',
            'analysis_tools': 'Analysis tools (optional to keep)',
            'test_files': 'Test files (optional to keep)',
            'export_utilities': 'Export utilities (optional to keep)',
            'deprecated': 'Deprecated files (suggest to delete)',
            'temporary': 'Temporary files (suggest to delete)',
            'duplicates': 'Duplicate files analysis'
        }
        
        for category, files in self.analysis_result.items():
            if not files:
                continue
                
            print(f"\n{category_names.get(category, category)}:")
            
            if category == 'duplicates':
                for duplicate_group in files:
                    print(f"  {duplicate_group['group']} group:")
                    for file_info in duplicate_group['files']:
                        status = "Keep" if file_info == duplicate_group['files'][0] else "Delete"
                        print(f"    {status} {file_info['relative_path']} ({file_info['size']/1024:.1f}KB, {file_info['modified'].strftime('%m-%d %H:%M')})")
                    print(f"    Suggest: {duplicate_group['recommendation']}")
            else:
                for file_info in sorted(files, key=lambda x: x['modified'], reverse=True):
                    size_kb = file_info['size'] / 1024
                    modified = file_info['modified'].strftime('%m-%d %H:%M')
                    desc = file_info['description'][:50] + "..." if len(file_info['description']) > 50 else file_info['description']
                    
                    if category in ['deprecated', 'temporary']:
                        print(f"  Delete {file_info['relative_path']} ({size_kb:.1f}KB, {modified})")
                    elif category in ['analysis_tools', 'test_files', 'export_utilities']:
                        print(f"  Consider delete {file_info['relative_path']} ({size_kb:.1f}KB, {modified})")
                    else:
                        print(f"  Keep {file_info['relative_path']} ({size_kb:.1f}KB, {modified})")
                    
                    if desc:
                        print(f"     {desc}")
        
        # Delete suggestions
        print(f"\nDelete suggestions:")
        print("="*50)
        
        safe_to_delete = []
        consider_delete = []
        
        # Safe to delete
        for file_info in self.analysis_result['deprecated'] + self.analysis_result['temporary']:
            safe_to_delete.append(file_info['relative_path'])
        
        # Consider delete
        for file_info in self.analysis_result['analysis_tools']:
            if any(x in file_info['name'] for x in ['quick_', 'analyze_', 'time_aggregation']):
                consider_delete.append(file_info['relative_path'])
        
        if safe_to_delete:
            print("\nSafe to delete files:")
            for file_path in safe_to_delete:
                print(f"  Delete {file_path}")
        
        if consider_delete:
            print("\nConsider delete files (if not needed):")
            for file_path in consider_delete:
                print(f"  {file_path}")
        
        # Duplicate files delete suggestions
        if self.analysis_result['duplicates']:
            print("\nDuplicate files delete suggestions:")
            for duplicate_group in self.analysis_result['duplicates']:
                files_to_delete = duplicate_group['files'][1:]  # Except the first (newest)
                for file_info in files_to_delete:
                    print(f"  Delete {file_info['relative_path']} (duplicate function)")

def main():
    etl_path = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/ETL"
    
    analyzer = ETLFileAnalyzer(etl_path)
    result = analyzer.generate_cleanup_report()
    
    # Save analysis result
    output_file = os.path.join(etl_path, "file_cleanup_analysis.json")
    with open(output_file, 'w', encoding='utf-8') as f:
        # Convert datetime object to string
        json_result = {}
        for category, files in result.items():
            if category == 'duplicates':
                json_result[category] = []
                for dup in files:
                    dup_copy = dup.copy()
                    dup_copy['files'] = []
                    for file_info in dup['files']:
                        file_copy = file_info.copy()
                        file_copy['modified'] = file_info['modified'].isoformat()
                        dup_copy['files'].append(file_copy)
                    json_result[category].append(dup_copy)
            else:
                json_result[category] = []
                for file_info in files:
                    file_copy = file_info.copy()
                    file_copy['modified'] = file_info['modified'].isoformat()
                    json_result[category].append(file_copy)
        
        json.dump(json_result, f, indent=2, ensure_ascii=False)
    
    print(f"\nAnalysis result saved to: {output_file}")

if __name__ == "__main__":
    main()