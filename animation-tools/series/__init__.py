"""SERIES: chapter intake, the series registry (production bible) and reuse of assets across chapters.
  intake.py    original-project chapter folder -> normalised, hashed chapter manifest (no pixels copied, no API, no text copied)
  registry.py  versioned, content-addressed registry of characters, costumes/states, props, locations, effects and their design assets
  adapters.py  reads what the original project (series_bible.py / series_research.py) and Dot's bible draft already store and maps it in
  reuse.py     which of a chapter's needs resolve to existing assets and which are new work
  shotseed.py  chapter manifest + panel records -> draft shot list a planner refines
  cli.py       python3 series/cli.py intake|load|asset|resolve|seed|check
Gate records: dict(rule, verdict PASS|FAIL|NEEDS REVIEW, subject, expected, observed). Unknowns are None, never invented.
Real series data never lives here: it goes under the private root (SERIES_ROOT, which must be set; there is no default)."""
RULES = 'ser-1'
