# Project Structure

## Source

- `app.py`: main Flask application
- `db.py`: database connection and adapter helpers
- `rfid_reader.py`: local NSCCN RFID reader integration
- `templates/`: frontend templates
- `db/`: schema files and live SQLite database
- `HOAFiles/`: original HOA form templates used by the app
- `scripts/`: maintenance and document-generation scripts

## Runtime Data

- `uploads/`: uploaded and generated document files
- `backups/`: database backup files
- `logs/`: runtime log output
- `exports/`: generated Excel export files

## Documentation

- `docs/`: manuals, visual PDFs, security notes, and manual assets

## Tools

- `tools/`: helper command files and vendor utilities
- `tools/vendor/`: external vendor executables kept separate from app source

## Notes

- Older document records that used `Application/uploads/...` were migrated to `uploads/...`.
- The app now writes payment exports to `exports/HOA_Report_Output.xlsx`.
- Manual screenshot assets now live under `docs/manual_assets/`.
