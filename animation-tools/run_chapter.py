"""One command for a chapter:  run_chapter.py CROPS_DIR CAST_NAME OUT_DIR ["SERIES TITLE" CHAPTER "scene"]
Needs CAST_NAME.md (how to recognise people) and CAST_NAME.json (three levels). Safe to re-run: finished panels are skipped."""
import sys,subprocess
from pathlib import Path
H=Path(__file__).parent; crops,cast,out=sys.argv[1:4]; go=lambda f,*a:subprocess.run([sys.executable,str(H/f),*a],check=True)
if len(sys.argv)>4 and not (Path(out)/'research.json').exists(): go('research_series.py',*sys.argv[4:7],out)
go('analyse_chapter.py',crops,cast+'.md',out); go('make_sheets.py',crops,out); go('make_characters.py',crops,cast+'.json',out)
