# Archive Folder

## File Types
This folder contains files that can be optionally cleaned up. These files may be needed in the future but are not essential for the current production environment.

## File Categories

### Database Table Creation Scripts
- `create_tables.py` - Can be archived if database tables are already created

### One-time Check Scripts
- `check_academic_columns.py` - Check complete information of academic-related columns
- `detailed_comparison.py` - Detailed comparison between optimal dataset and exported wide table
- `verify_30min_quality.py` - Verify quality of 30-minute aggregated dataset

### Dataset Filtering Scripts
- `filter_optimal_dataset.py` - Filter optimal dataset
- `filter_optimal_dataset_30min.py` - Filter and aggregate optimal dataset to 30-minute intervals

## Restoration
To reuse these files, simply move them back from the archive folder to the ETL root directory.

## Notes
- All files are complete and functional
- Primarily used for historical data analysis and quality verification
- Can be deleted if no longer needed