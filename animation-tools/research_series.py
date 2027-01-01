"""Usage: research_series.py "SERIES TITLE" CHAPTER "short scene description" OUT_DIR
Looks up who is who on the public web and writes research.json. Facts only, own words, a source link for every fact, later-story facts marked."""
raise SystemExit('legacy provider route disabled; use registered studio source and reader authority')
import sys,json,subprocess,shutil
from pathlib import Path
from SCHEMA import o,a,s,e
title,ch,scene,out=sys.argv[1:5]; out=Path(out).resolve(); (out/'work').mkdir(parents=True,exist_ok=True)
FACT=o(fact=s,source_url=s,spoiler=e('before or during this chapter','later in the story','unclear'))
SC=o(series=o(korean_title=s,author=s,artist=s,publisher=s,source_urls=a(s)),story_so_far=a(FACT),this_scene=a(FACT),
 characters=a(o(name=s,korean_name=s,other_spellings=a(s),level=e('1 main','2 side','3 background'),role=s,looks_stated_by_sources=a(FACT),personality=a(FACT),weapons_and_techniques=a(FACT),relationships=a(FACT),in_this_chapter=a(FACT))),
 groups_and_places=a(o(name=s,facts=a(FACT))),not_found=a(s),sources_that_refused=a(s))
(out/'work/research-schema.json').write_text(json.dumps(SC))
ask=f'''Research the manhwa "{title}" for animators working on chapter {ch}. Scene: {scene}
Search the web in English and Korean: publisher page, fan wikis, encyclopedias, novel wikis (the manhwa is often adapted from a novel, so chapter numbers may differ; say which is meant).
Identify every named character, group and place that matters up to this chapter. Level 1 = drives the story, level 2 = side characters with a name or repeated role, level 3 = background figures (guards, disciples, crowds).
Rules: every fact needs the exact page you read it on. Your own words, no copied passages, no story text from pirate sites. If a site refuses, do not work around it: list it under sources_that_refused. Never fill a gap from memory or guesswork: put it under not_found. Mark spoilers. Do not run shell commands.'''
cx=shutil.which('codex') or '/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex'; cmd=[cx,'exec','-C',str(out/'work'),'--skip-git-repo-check','-s','read-only','--output-schema',str(out/'work/research-schema.json'),'-o',str(out/'research.json'),'-c','web_search="live"','-c','approval_policy="never"','-c','model_reasoning_effort="medium"']
for x in ('browser_use','browser_use_external','computer_use','in_app_browser','apps','plugins','image_generation'): cmd+=['--disable',x]
r=subprocess.run(cmd+['-'],input=ask,text=True,capture_output=True,timeout=1800); (out/'work/research-log.txt').write_text(r.stdout[-6000:]+r.stderr[-6000:])
d=json.loads((out/'research.json').read_text()); print(len(d['characters']),'characters;',sum(len(c[k]) for c in d['characters'] for k in c if isinstance(c[k],list)),'facts; refused:',d['sources_that_refused'],'; not found:',d['not_found'][:8]); [print(' ',c['level'],c['name'],c['korean_name'],'-',c['role'][:90]) for c in d['characters']]
