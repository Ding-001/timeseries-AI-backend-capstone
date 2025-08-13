# Archive Directory

## File Types Stored

This directory contains files that can be optionally cleaned up. These files may be needed in the future, but are not currently essential for the core production environment.

## File Categories

### Database Table Creation Scripts
- `create_tables.py` - Can be archived if database tables are already established

### One-time Verification Scripts  
- `check_academic_columns.py` - Check completeness of academic-related columns
- `detailed_comparison.py` - Detailed comparison between optimal dataset and exported wide table
- `verify_30min_quality.py` - Verify quality of 30-minute aggregated dataset

### Dataset Filtering Scripts
- `filter_optimal_dataset.py` - Filter optimal dataset
- `filter_optimal_dataset_30min.py` - Filter and aggregate optimal dataset to 30-minute intervals

### Development Status Documentation
- `todo.md` - ETL system development history and task completion status

## Recovery Usage

If you need to reuse these files, simply move them from the archive folder back to the ETL root directory.

## Notes

- All files are complete and functional
- Primarily used for historical data analysis and quality verification
- Can be deleted if confirmed no longer needed
- Kept as backup for potential future requirements

## Purpose

This archive serves as a clean separation between:
- **Production Files**: Currently active in ETL root directory
- **Development/Historical Files**: Preserved here for reference and potential reuse