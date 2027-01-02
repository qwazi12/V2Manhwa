"""SOURCE-LEVEL SUITE RUNNER. Runs the regress suites that only read code and data, one at a time, and says plainly which it did not run.

  python3 regress/ci_source.py [--list] [--only NAME ...] [--timeout SECONDS] [--json FILE]

  DISCOVERY  every regress/*.py that is a suite. A file that only defines things, or that says it is "not a suite", is a HELPER and is listed.
  DEFERRED   a suite is read before it is run (never imported): its own source, the regress modules it imports, and the tool scripts it
             names in the commands it starts. It is DEFERRED, with the reasons, when any of them
               - imports a picture, film or sound codec library,
               - names a renderer, encoder or player (ffmpeg, Blender, Bloodshot, ...),
               - writes a picture or sound container by hand (PNG or WAV signature bytes),
               - names media files, writes binary files and can reach a codec library through its imports,
               - cannot be parsed, or runs other suites that are deferred.
             A deferred suite is not run and is never counted as passed. The reading errs on the side of deferring.
  GUARD      while a suite runs, the first folder on PATH holds stand-ins for the media tools that only leave a note and exit non-zero.
             A suite that reaches for one is reported BLOCKED-MEDIA (not passed, not failed): it belongs with the deferred ones.
             A tool called by absolute path is not caught by this; the reading above is the first line.
  RUN        each remaining suite in its own process, one after the other, never two at once, with PYTHONDONTWRITEBYTECODE=1 and a
             timeout (default 900 s). At the timeout the whole process group is stopped and the suite is recorded TIMEOUT.
  RECORD     exit code, seconds, and the case counts read from the suite's own output where it prints them.
  REPORT     a table and one JSON summary. Exit 1 if any suite failed or timed out, else 0. Deferred suites do not make it 0-with-a-pass:
             they are counted and named in the summary every time.

A suite that passes here has passed its own made-up cases on this source. That is not acceptance of the studio."""
import ast, hashlib, io, json, os, re, signal, stat, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SKIP_DIRS = {'out', 'archive', '__pycache__', '.git'}
CODECS = {'cv2', 'PIL', 'imageio', 'moviepy', 'av', 'bpy', 'wave', 'soundfile', 'pydub', 'matplotlib', 'skimage', 'pygame', 'sounddevice', 'audioop', 'aifc', 'sunau'}
TOOLS = ('ffmpeg', 'ffprobe', 'ffplay', 'blender', 'bloodshot', 'afconvert', 'afplay', 'sox', 'magick', 'x264', 'x265', 'prores')
TOOL_RE = re.compile(r'(?i)(?<![a-z])(' + '|'.join(TOOLS) + r'|libx26[45])(?![a-z])')
MAGIC = (b'\x89PNG', b'IHDR', b'IDAT', b'RIFF', b'WAVEfmt', b'ftyp', b'moov')
MEDIA_EXT = re.compile(r'(?i)\.(png|jpe?g|webp|gif|exr|tiff?|bmp|mp4|mov|mkv|webm|avi|m4v|wav|mp3|aac|m4a|flac|ogg)(?![a-z0-9])')
DATA_ONLY_REVIEWED = frozenset({
    'typed_prop_requests.py',
    'typed_component_catalog.py',
    'typed_component_returns.py',
    'typed_component_integrity.py',
    'typed_single_actor_setup.py',
    'typed_single_catalog.py',
    'typed_component_prerequisites.py',
    'typed_single_adoption.py',
    'typed_single_layout.py',
    'typed_resume_scope.py',
    'typed_full_scene_scope.py',
    'typed_preview_acceptance.py',
    'typed_single_wind.py',
    'typed_single_sound.py',
    'typed_wind_entry.py',
    'typed_sound_ancestry.py',
    'typed_scene_evidence.py',
    'production_cels.py',
    'typed_single_stems.py',
    'typed_sound_record.py',
    'typed_runner_fence.py',
    'typed_single_state.py',
    'typed_global_state.py',
    'typed_single_cels.py',
    'typed_cel_returns.py',
    'typed_single_composite.py',
    'typed_single_plates.py',
    'typed_single_performance.py',
    'typed_native_plan_scope.py',
    'typed_single_render_request.py',
    'typed_single_light.py',
    'typed_prop_render_requests.py',
    'typed_single_layers.py',
    'typed_empty_prop_scope.py',
    'typed_single_auxiliary.py',
    'typed_empty_readback.py',
    'typed_empty_amodal.py',
    'typed_single_ledger.py',
    'typed_shadow_source.py',
    'typed_single_frames.py',
    'typed_single_candidate.py',
    'typed_single_shadow.py',
    'typed_single_frame_proof.py',
    'typed_single_clip.py',
    'typed_single_receiver.py',
    'typed_single_record.py',
    'typed_prop_visual_admission.py',
    'typed_prop_visual_master.py',
    'typed_global_visual.py',
    'scene_global_visual_admission.py',
    'typed_story_scene_assembly.py',
    'scene_actor_global_work.py',
    'typed_single_final.py',
    'typed_source_asset_coverage.py',
    'typed_single_review.py',
    'typed_advance_guards.py',
    'typed_story_advance.py',
    'typed_motion_coverage.py',
    'typed_inventory_projection.py',
    'typed_design_projection.py',
    'typed_story_retake.py',
    'typed_edit_coverage.py',
    'typed_reserved_replay.py',
    'typed_settled_replay.py',
    'typed_source_inventory.py',
    'typed_source_continuity.py',
    'media_preflight.py',
    'typed_command_guards.py',
    'ordinary_scene_read_fence.py',
    'typed_component_inputs.py',
    'typed_component_projection.py',
    'typed_evidence_projection.py',
    'typed_actor_projection.py',
    'typed_component_lineage.py',
    'typed_actor_inputs.py',
    'typed_catalog_projection.py',
    'typed_catalog_return_guard.py',
    'typed_actor_membership.py',
    'typed_cast_projection.py',
    'typed_actor_views.py',
    'typed_cast_settlement.py',
    'typed_actor_view_roles.py',
    'typed_cast_retake.py',
    'typed_design_rejection.py',
    'typed_light_guard.py',
    'typed_scene_record_link.py',
    'typed_scene_link.py',
    'typed_prop_handoff.py',
    'typed_preview_receipt.py',
    'typed_actor_intent.py',
    'typed_retry_quote.py',
    'typed_pose_intake.py',
    'typed_rejection_submission.py',
    'typed_retake_scope.py',
    'typed_advance_problems.py',
    'typed_setup_frontier.py',
    'typed_multi_plan.py',
    'typed_multi_setup.py',
    'typed_multi_advance.py',
    'typed_multi_successor.py',
    'typed_preview_review.py',
    'typed_pose_projection.py',
    'typed_cel_settlement.py',
    'typed_painted_handoff.py',
    'typed_cel_provider.py',
    'typed_drawing_resume.py',
    'typed_plate_provider.py',
    'typed_plate_settlement.py',
    'typed_provider_partitions.py',
    'typed_review_retake.py',
    'typed_review_desk.py',
    'typed_painted_layers.py',
    'typed_painted_layer_binding.py',
    'qualified_shadow_inputs.py',
    'typed_occlusion_requests.py',
    'typed_shadow_intent.py',
    'typed_setup_census.py',
    'typed_calibrated_requests.py',
    'typed_reader_bootstrap.py',
    'typed_pose_approvals.py',
    'typed_reader_resume.py',
    'typed_reader_commitments.py',
    'typed_retake_history.py',
    'typed_retake_projection.py',
    'typed_reader_registration.py',
    'typed_reader_pair.py',
    'typed_path_coverage.py',
    'typed_reader_reveals.py',
    'typed_reader_disclosure.py',
    'typed_reader_accountability.py',
    'typed_reader_entry.py',
    'typed_reader_expansion.py',
    'typed_reader_roundtrip.py',
    'typed_reader_private.py',
    'typed_setup_progress.py',
    'typed_paint_sequence.py',
    'typed_paint_route.py',
    'typed_paint_projection.py',
    'typed_component_calibration.py',
    'typed_world_inputs.py',
    'typed_multi_wind.py',
    'typed_visible_identity.py',
    'typed_visible_replay.py',
    'typed_continuity_intake.py',
    'typed_wind_intake.py',
    'typed_directive_intake.py',
    'typed_air_intake.py',
    'typed_prop_intake.py',
    'typed_pending_amodal.py',
    'typed_continuity_proposals.py',
    'typed_pose_requirements.py',
    'typed_native_segment.py',
    'typed_native_tail.py',
    'typed_table_lineage.py',
    'typed_actor_owner_requests.py',
    'typed_paint_batch_requests.py',
    'typed_paint_charges.py',
    'typed_pose_declarations.py',
    'typed_actor_view_inputs.py',
    'typed_calibrated_path.py',
    'typed_choice_resume.py',
    'typed_paint_quote.py',
    'typed_present_shadow_link.py',
    'typed_component_evidence.py',
    'typed_pose_requests.py',
    'typed_metric_integrity.py',
    'typed_component_transport.py',
    'typed_cast_integrity.py',
    'provider_settlement_stage.py',
    'typed_single_design.py',
    'typed_component_requests.py',
    'typed_setup_successor.py',
    'provider_terminal_stage.py',
    'provider_start_requests.py',
    'typed_actor_requests.py',
    'typed_return_requests.py',
    'provider_eligibility.py',
    'setup_actor_hold.py',
    'provider_readiness_stage.py',
    'provider_preflight_stage.py',
    'typed_design_requests.py',
    'typed_metric_discovery.py',
    'provider_position.py',
    'typed_narration_requests.py',
    'provider_quote_input.py',
    'provider_spending_envelope.py',
    'typed_preview_requests.py',
    'typed_picture_requests.py',
    'typed_scene_successor.py',
    'typed_shot_requests.py',
    'typed_plan_bindings.py',
    'typed_scene_discovery.py',
    'provider_attestation.py',
    'provider_request_stage.py',
    'typed_layout_discovery.py',
    'typed_layout_inputs.py',
    'provider_tool_inputs.py',
    'provider_request_input.py',
    'typed_layout_requests.py',
    'chapter_environment_returns.py',
    'typed_audio_intent.py',
    'typed_metric_requests.py',
    'provider_tool_validation.py',
    'setup_standstill.py',
    'typed_local_requests.py',
    'chapter_setup_report.py',
    'chapter_advance.py',
    'provider_stage_requests.py',
    'prop_plan_scope.py',
    'character_inventory.py',
    'character_code_guards.py',
    'setup_shortfall.py',
    'chapter_prop_requests.py',
    'design_work_inputs.py',
    'prop_frame_clock.py',
    'chapter_frame_requests.py',
    'original_design_intent_worker.py',
    'prop_request_profile.py',
    'f_prop_raster_requests.py',
    'typed_stage_requests.py',
    'local_plan_scope.py',
    'character_raster_scope.py',
    'chapter_light_requests.py',
    'automatic_stage_audit.py',
    'character_batch_requests.py',
    'department_stage_bindings.py',
    'registered_stage_setup.py',
    'reader_stage_requests.py',
    'character_pose_requests.py',
    'department_stage_requests.py',
    'stage_one_coverage.py',
    'chapter_scene_record_checks.py',
    'chapter_scene_completion.py',
    'independent_reviewer.py',
    'chapter_visual_discovery.py',
    'character_stage_requests.py',
    'chapter_department_orders.py',
    'chapter_state_requests.py',
    'chapter_sound_requests.py',
    'character_orders.py',
    'chapter_final_requests.py',
    'finish_list.py',
    'chapter_join.py',
    'character_setup.py',
    'chapter_folder.py',
    'chapter_pipeline_requests.py',
    'chapter_visual_continuation.py',
    'chapter_visual_requests.py',
    'chapter_narrator_selector.py',
    'chapter_reuse.py',
    'chapter_two_location.py', 'chapter_scene_metric_scope.py', 'source_weather_work.py',
    'weather_rule_identity.py', 'ci_package_resolution.py',
    'f5_grounding_guard.py','f5_planner.py','f5_chapter_reader_execution.py',
    'f5_reader_launch.py','f5_chapter_reader_bridge.py','f5_reader_provider.py',
    'f5_narration.py','f6_metric_layout.py','f6_run_native.py','f6_hard_actions.py',
    'f6_loaded_catch.py','f6_morphology.py','f6_vertical_arrest.py','f6_plan_world.py',
    'f4_provider_guard.py','f4_production_preflight.py','dag_runner_adapter.py',
    'dag_process_worker.py','dag_sandbox_preflight.py','production_contract.py',
    'f4_project_factory.py','f_air_invariants.py','world_source_proof.py',
    'visibility_worker.py','prop_continuity.py','source_state_effects.py',
    'source_permission.py','f4_release_boundary.py','semantic_witness.py'
})
STUBS = ('ffmpeg', 'ffprobe', 'ffplay', 'blender', 'bloodshot', 'afconvert', 'afplay', 'sox', 'magick', 'convert', 'say', 'claude', 'codex', 'gemini', 'curl', 'wget')


def index():
    """{module name: [files]} of the tools, by file name; a name held by several files maps to all of them"""
    by = {}
    for p in ROOT.rglob('*.py'):
        if not SKIP_DIRS & set(p.relative_to(ROOT).parts): by.setdefault(p.stem, []).append(p)
    return by


def parse(p):
    try: return ast.parse(p.read_text())
    except (SyntaxError, UnicodeDecodeError, OSError): return None


def docstrings(tree):
    out = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant) and isinstance(n.body[0].value.value, str):
            out.add(id(n.body[0].value))
    return out


def constants(tree):
    doc = docstrings(tree)
    return [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, (str, bytes)) and id(n) not in doc]


def imported(tree):
    """names this file imports: top-level module names, and for `from a import b` also b and a.b"""
    out = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names: out.add(a.name); out.add(a.name.split('.')[0]); out.add(a.name.split('.')[-1])
        elif isinstance(n, ast.ImportFrom) and n.module:
            out.add(n.module); out.add(n.module.split('.')[0]); out.add(n.module.split('.')[-1])
            for a in n.names: out.add(a.name)
        elif isinstance(n, ast.Call) and getattr(n.func, 'id', getattr(n.func, 'attr', '')) in ('__import__', 'import_module') and n.args and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str):
            out.add(n.args[0].value.split('.')[0]); out.add(n.args[0].value.split('.')[-1])
    return out


def local(names, by):
    return {p for n in names for p in by.get(n, [])}


def direct(p, tree, *, names=None, values=None):
    """reasons found in this one file"""
    why = []
    libs = sorted((imported(tree) if names is None else names) & CODECS)
    if libs: why.append(f"{p.name} imports {', '.join(libs)}")
    C = constants(tree) if values is None else values
    tools = sorted({m.group(1).lower() for c in C if isinstance(c, str) for m in TOOL_RE.finditer(c)} | {m.group(1).lower() for c in C if isinstance(c, bytes) for m in TOOL_RE.finditer(c.decode('latin1'))})
    if tools: why.append(f"{p.name} names {', '.join(tools)}")
    magic = sorted({k.decode('latin1').strip('\x89') for c in C for k in MAGIC if (k in c if isinstance(c, bytes) else k.decode('latin1') in c)})
    if magic: why.append(f"{p.name} holds container signature bytes ({', '.join(magic)})")
    return why


def binary_writes(tree):
    for n in ast.walk(tree):
        if not isinstance(n, ast.Call): continue
        name = getattr(n.func, 'attr', getattr(n.func, 'id', ''))
        if name in ('write_bytes', 'imwrite', 'imencode', 'writeframes', 'tofile', 'savefig'): return True
        if name == 'open' and any(isinstance(a, ast.Constant) and isinstance(a.value, str) and 'b' in a.value and ('w' in a.value or 'a' in a.value or '+' in a.value) for a in list(n.args[1:]) + [k.value for k in n.keywords]): return True
    return False


def reach(p, by, seen):
    """every tools file this file imports, all the way down"""
    if p in seen: return seen
    seen.add(p); t = parse(p)
    if t is not None:
        for q in local(imported(t), by): reach(q, by, seen)
    return seen


def is_helper(tree, text):
    if 'not a suite' in (ast.get_docstring(tree) or '').lower(): return True
    plain = (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Assign, ast.AnnAssign)
    path_call = lambda n: isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and ast.unparse(n.value.func) in ('sys.path.insert', 'sys.path.append')
    return all(isinstance(n, plain) or path_call(n) or (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)) for n in tree.body)


def commands(tree):
    """the strings of this file that are part of a command it starts: arguments of a subprocess call, and lists that hold this Python
    (sys.executable, or the runner's {py}), which is how a stage's command is written. A file merely listed elsewhere is not a command."""
    out = []
    starts = ('run', 'Popen', 'call', 'check_call', 'check_output', 'system', 'popen', 'execv', 'execvp', 'spawnv')
    for n in ast.walk(tree):
        hit = isinstance(n, ast.Call) and getattr(n.func, 'attr', getattr(n.func, 'id', '')) in starts
        if isinstance(n, (ast.List, ast.Tuple)):
            hit = any((isinstance(e, ast.Constant) and e.value == '{py}') or (isinstance(e, ast.Attribute) and ast.unparse(e) == 'sys.executable') or (isinstance(e, ast.Name) and e.id in ('PY', 'PYTHON')) for e in n.elts)
        if hit: out += [c.value for c in ast.walk(n) if isinstance(c, ast.Constant) and isinstance(c.value, str)]
    return out


class AnalysisChanged(ValueError):
    """The source tree changed while it was being classified. Refresh."""


def _inventory(by):
    return {k:tuple(sorted(map(str,v))) for k,v in by.items()}


def _stamp(p):
    try:
        s=p.stat()
        return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_mode)
    except OSError:return None


class FrozenAnalysis:
    """One read-only analysis run. ASTs/metadata/graph edges are memoized
    only under its exact source-byte digest and path inventory. No persistent
    cache, timestamp-only cache hit, or stale result across invocations.
    """
    def __init__(self,by):
        self.by={k:tuple(v) for k,v in by.items()}
        self.inventory=_inventory(by)
        if self.inventory!=_inventory(index()):raise AnalysisChanged('source index changed; refresh before classification')
        self.sources={};self.metadata={};self.adjacency={};self.families={};self.reaches={};self.probes={};self.resolved={}
    def source(self,p):
        if p in self.sources:return self.sources[p]
        before=_stamp(p)
        try:raw=p.read_bytes()
        except OSError:raw=None
        after=_stamp(p)
        if before!=after:raise AnalysisChanged(f'{p}: source changed during static read')
        digest=hashlib.sha256(raw).hexdigest() if raw is not None else None
        try:
            # Match Path.read_text() default encoding/universal newline behavior.
            text=io.TextIOWrapper(io.BytesIO(raw)).read() if raw is not None else None
            tree=ast.parse(text) if text is not None else None
        except (SyntaxError,UnicodeDecodeError,OSError):text=None;tree=None
        row=(before,digest,tree)
        self.sources[p]=row
        return row
    def tree(self,p):return self.source(p)[2]
    def info(self,p):
        row=self.source(p);key=(p,row[1])
        if key not in self.metadata:
            t=row[2];self.metadata[key]={'imports':frozenset(imported(t)) if t is not None else frozenset()}
        return self.metadata[key]
    def children(self,p):
        if p not in self.adjacency:self.adjacency[p]=frozenset(local(self.info(p)['imports'],self.by))
        return self.adjacency[p]
    def detail(self,p):
        d=self.info(p)
        if 'details' not in d:
            t=self.tree(p);C=constants(t)
            d['details']=dict(reasons=tuple(direct(p,t,names=d['imports'],values=C)),
                extensions=frozenset(m.group(1).lower() for c in C if isinstance(c,str) for m in MEDIA_EXT.finditer(c)),
                binary=binary_writes(t),commands=tuple(commands(t)))
        return d['details']
    def resolve(self,p):
        if p not in self.resolved:self.resolved[p]=p.resolve()
        return self.resolved[p]
    def named(self,p):
        d=self.detail(p)
        if 'named' not in d:
            names=set()
            for c in d['commands']:
                for w in re.findall(r'[A-Za-z0-9_./-]+\.py\b',c):
                    probe=ROOT/w
                    if probe not in self.probes:self.probes[probe]=probe.is_file()
                    cands=[probe] if self.probes[probe] else self.by.get(Path(w).stem,())
                    names.update(self.resolve(x) for x in cands)
            d['named']=frozenset(names)
        return d['named']
    def regression_imports(self, p):
        """Resolve qualified modules by exact path. Retain all candidates
        for bare, relative or unresolved imports, and the conservative
        codec traversal even for same-named modules.
        """
        info = self.info(p)
        if 'regression_imports' not in info:
            found = set()
            for node in ast.walk(self.tree(p)):
                if isinstance(node, ast.Import):
                    modules = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom):
                    base = node.module or ''
                    modules = [base] + [base + '.' + a.name for a in node.names]
                    if node.level:
                        found.update(local([a.name for a in node.names] + base.split('.'), self.by))
                elif isinstance(node, ast.Call):
                    if getattr(node.func, 'id', getattr(node.func, 'attr', '')) in ('__import__', 'import_module'):
                        found.update(local(imported(node), self.by))
                    continue
                else:
                    continue
                for name in modules:
                    parts = name.split('.')
                    leaf = parts[-1]
                    exact = ROOT.joinpath(*parts).with_suffix('.py') if leaf else None
                    candidates = self.by.get(leaf, ())
                    if len(parts) > 1 and exact in candidates and parts[0]:
                        found.add(exact)
                    else:
                        found.update(candidates)
                    found.update(self.by.get(parts[0], ()))
                    for n in range(1, len(parts)):
                        init = ROOT.joinpath(*parts[:n], '__init__.py')
                        if init in self.by.get('__init__', ()):
                            found.add(init)
            info['regression_imports'] = frozenset(x for x in found if x.parent == HERE)
        return info['regression_imports']
    def family(self,p,files):
        if p not in self.families:
            found=set();todo=[p]
            while todo:
                q=todo.pop()
                if q in found or q not in files or self.tree(q) is None:continue
                found.add(q);todo.extend(self.regression_imports(q).intersection(files))
            self.families[p]=frozenset(found)
        return self.families[p]
    def reach_codecs(self,p):
        if p not in self.reaches:
            seen=set();todo=[p];libs=set()
            while todo:
                q=todo.pop()
                if q in seen:continue
                seen.add(q);libs.update(self.info(q)['imports']&CODECS);todo.extend(self.children(q)-seen)
            self.reaches[p]=frozenset(libs)
        return self.reaches[p]
    def verify_unchanged(self):
        # Re-read exact bytes, not merely mtime. Rename, change-and-restore,
        # absent/transient files, or changed command existence all fail closed.
        if self.inventory!=_inventory(index()):raise AnalysisChanged('source index changed during classification')
        for p,(stamp,digest,_) in self.sources.items():
            if _stamp(p)!=stamp:raise AnalysisChanged(f'{p}: source identity changed during classification')
            try:raw=p.read_bytes()
            except OSError:raw=None
            now=hashlib.sha256(raw).hexdigest() if raw is not None else None
            if now!=digest or _stamp(p)!=stamp:raise AnalysisChanged(f'{p}: source bytes changed during classification')
        if any(p.is_file()!=yes for p,yes in self.probes.items()) or any(p.resolve()!=r for p,r in self.resolved.items()):raise AnalysisChanged('command source path changed during classification')
        if self.inventory!=_inventory(index()):raise AnalysisChanged('source index changed at end of classification')


def classify(by):
    """One frozen exact source analysis; no reuse across calls."""
    A=FrozenAnalysis(by)
    files=sorted(p for p in HERE.glob('*.py') if p.resolve()!=Path(__file__).resolve())
    trees={p:A.tree(p) for p in files};out={}
    helpers={p for p,t in trees.items() if t is not None and is_helper(t,'')}
    for p in files:
        if p in helpers:out[p.name]=dict(kind='HELPER',defer=[]);continue
        if trees[p] is None:out[p.name]=dict(kind='SUITE',defer=['it cannot be parsed, so it cannot be read before it is run']);continue
        why=[];fam=A.family(p,trees);resolved={A.resolve(f) for f in fam};named=set()
        for q in sorted(fam):
            why.extend(A.detail(q)['reasons']);named.update(A.named(q)-resolved)
        for q in sorted(named):
            tq=A.tree(q)
            if tq is None:continue
            why.extend(f'its commands name {q.relative_to(ROOT)}: {w}' for w in A.detail(q)['reasons'])
            if q.parent==HERE:
                for r in sorted(A.family(q,trees)-{q}) if q in trees else []:
                    why.extend(f'its commands name {q.name}, which imports: {w}' for w in A.detail(r)['reasons'])
        ext=sorted({m for q in fam for m in A.detail(q)['extensions']})
        if ext and any(A.detail(q)['binary'] for q in fam):
            libs=sorted(A.reach_codecs(p))
            if libs:why.append(f"it names media files (.{', .'.join(ext)}), writes binary files and reaches {', '.join(libs)} through its imports")
        out[p.name]=dict(kind='SUITE',defer=list(dict.fromkeys(why)),runs=sorted(q.name for q in named if q.parent==HERE and q not in helpers and q.name!=p.name))
    changed=True
    while changed:
        changed=False
        for n,c in out.items():
            if c['kind']=='SUITE' and not c['defer']:
                d=[r for r in c.get('runs',[]) if out.get(r,{}).get('defer')]
                if d:c['defer']=[f"it runs {', '.join(d)}, which is deferred"];changed=True
    A.verify_unchanged()
    return out


def counts(text):
    """(passed, total) as the suite itself printed them, or (None, None)"""
    m = re.findall(r'(\d+)\s+of\s+(\d+)\s+(?:passed|ok|caught)', text, re.I)
    if m: return int(m[-1][0]), int(m[-1][1])
    m = re.findall(r'(?im)^.*?(\d+)\s*/\s*(\d+)\s*(?:passed|pass|ok)\b', text) or re.findall(r'(?im)^.*?(?:passed|pass|ok)\D{0,12}(\d+)\s*/\s*(\d+)', text)
    if m: return int(m[-1][0]), int(m[-1][1])
    m = re.findall(r'(?m)^Ran (\d+) tests? in', text)
    if m:
        total = int(m[-1]); f = re.search(r'FAILED \(([^)]*)\)', text); bad = sum(int(x) for x in re.findall(r'(?:failures|errors)=(\d+)', f.group(1))) if f else 0
        return total - bad, total
    good = len(re.findall(r'(?m)^\s*(?:PASS|ok|OK|CAUGHT)\b', text)); bad = len(re.findall(r'(?m)^\s*(?:FAIL|not ok|MISSED|NOT CAUGHT|ERROR)\b', text))
    return (good, good + bad) if good + bad else (None, None)


def guard_dir(folder):
    """stand-ins for the media tools: leave a note and refuse"""
    d = Path(folder) / 'bin'; d.mkdir(); note = Path(folder) / 'reached'
    for name in STUBS:
        f = d / name; f.write_text(f'#!/bin/sh\necho "{name}" >> "{note}"\necho "ci_source: {name} is not run by the source-level runner" >&2\nexit 97\n'); f.chmod(f.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return d, note


def run_one(name, timeout, keep):
    with tempfile.TemporaryDirectory() as t:
        d, note = guard_dir(t); log = Path(t) / 'out.txt'
        # Do not carry API/provider credentials or shell config into tests.
        env = {k:os.environ[k] for k in ('HOME','TMPDIR','LANG','LC_ALL','TZ','SYSTEMROOT') if k in os.environ}
        env.update(PYTHONDONTWRITEBYTECODE='1',PATH=str(d)+os.pathsep+os.defpath,CI_SOURCE='1')
        began = time.monotonic(); state = None
        with open(log, 'wb') as f:
            p = subprocess.Popen([sys.executable, str(HERE / name)], cwd=ROOT, stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=env, start_new_session=True)
            try: rc = p.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                state = 'TIMEOUT'
                for sig in (signal.SIGTERM, signal.SIGKILL):
                    try: os.killpg(p.pid, sig)
                    except (ProcessLookupError, PermissionError): pass
                    try: p.wait(timeout=10); break
                    except subprocess.TimeoutExpired: pass
                rc = p.returncode
            else:
                try: os.killpg(p.pid, signal.SIGKILL)               # nothing a suite started is left running beside the next one
                except (ProcessLookupError, PermissionError): pass
        secs = round(time.monotonic() - began, 1); text = log.read_text(errors='replace')
        reached = sorted(set(note.read_text().split())) if note.exists() else []
        if keep: Path(keep).mkdir(parents=True, exist_ok=True); (Path(keep) / (Path(name).stem + '.log')).write_text(text)
    ok, total = counts(text)
    if state is None: state = 'BLOCKED-MEDIA' if reached else 'PASSED' if rc == 0 else 'FAILED'
    if state == 'PASSED' and (not isinstance(total,int) or total<=0): state='UNVERIFIED'
    if state == 'PASSED' and ok!=total: state='FAILED'      # exit 0 with failing cases printed is not a pass
    return dict(suite=name, state=state, exit=rc, seconds=secs, passed=ok, total=total, reached=reached, tail=[l[:200] for l in text.strip().splitlines()[-(20 if state == 'FAILED' else 3):]])


def main(argv):
    arg = lambda k, d=None: argv[argv.index(k) + 1] if k in argv and len(argv) > argv.index(k) + 1 else d
    timeout = float(arg('--timeout', 900)); only = []
    if '--only' in argv:
        for a in argv[argv.index('--only') + 1:]:
            if a.startswith('--'): break
            only.append(a if a.endswith('.py') else a + '.py')
    if not only and '--list' not in argv:
        print('Source-only runner requires an explicit --only list of reviewed suites; use --list for inventory.',file=sys.stderr)
        return 2
    available={x.name for x in HERE.glob('*.py') if x.resolve()!=Path(__file__).resolve()}
    unknown=sorted(set(only)-available)
    if unknown:
        print('UNKNOWN SUITES (not run): '+', '.join(unknown),file=sys.stderr)
        return 2
    try:C = classify(index())
    except AnalysisChanged as e:
        print('SOURCE ANALYSIS CHANGED (not run): '+str(e),file=sys.stderr);return 2
    rows = []
    for name, c in C.items():
        if only and name not in only: continue
        if c['kind'] == 'HELPER': rows.append(dict(suite=name, state='HELPER', why=['defines things for suites; nothing to run'])); continue
        # Static AST classification is advisory; it cannot prove that dynamic
        # Python calls do not emit media. Only explicitly reviewed data-only
        # suite names may run, and static concerns still cause deferral.
        if name not in DATA_ONLY_REVIEWED:
            rows.append(dict(suite=name,state='DEFERRED',why=['not in explicitly reviewed data-only suite allowlist']+c['defer']));continue
        if c['defer']: rows.append(dict(suite=name, state='DEFERRED', why=c['defer'])); continue
        if '--list' in argv: rows.append(dict(suite=name, state='WOULD RUN')); continue
        print(f'running {name} ...', file=sys.stderr, flush=True)
        rows.append(run_one(name, timeout, arg('--logs')))
        print(f"  {rows[-1]['state']} in {rows[-1]['seconds']} s", file=sys.stderr, flush=True)
    num = lambda r: f"{r['passed']}/{r['total']}" if r.get('total') is not None else '-'
    print(f"{'suite':36}{'state':15}{'exit':>5}{'cases':>10}{'seconds':>9}  note")
    for r in rows:
        note = '; '.join(r.get('why', []))[:150] or ('reached for ' + ', '.join(r['reached']) if r.get('reached') else (r['tail'][-1][:110] if r.get('tail') and r['state'] != 'PASSED' else ''))
        print(f"{r['suite']:36}{r['state']:15}{str(r.get('exit', '')):>5}{num(r):>10}{str(r.get('seconds', '')):>9}  {note}")
    S = {k: [r['suite'] for r in rows if r['state'] == k] for k in ('PASSED', 'FAILED', 'UNVERIFIED', 'TIMEOUT', 'BLOCKED-MEDIA', 'DEFERRED', 'HELPER', 'WOULD RUN')}
    summary = dict(python=sys.version.split()[0], timeout_s=timeout, one_at_a_time=True,
                   counts={k.lower(): len(v) for k, v in S.items()},
                   cases=dict(passed=sum(r.get('passed') or 0 for r in rows if r['state'] in ('PASSED', 'FAILED')), total=sum(r.get('total') or 0 for r in rows if r['state'] in ('PASSED', 'FAILED')), suites_without_counts=[r['suite'] for r in rows if r['state'] in ('PASSED', 'FAILED') and r.get('total') is None]),
                   failed=S['FAILED'], timeout=S['TIMEOUT'], blocked_media=S['BLOCKED-MEDIA'], deferred_not_run_not_passed=S['DEFERRED'], suites=rows)
    print('\nSUMMARY ' + ', '.join(f'{k.lower()} {len(v)}' for k, v in S.items() if v) + '. Deferred and blocked suites were not judged: they are not passes.')
    js = json.dumps(summary, indent=1)
    if arg('--json'): Path(arg('--json')).write_text(js + '\n')
    print(js)
    if '--list' in argv:return 0
    if S['FAILED'] or S['UNVERIFIED'] or S['TIMEOUT'] or S['BLOCKED-MEDIA']:return 1
    if S['DEFERRED'] or not S['PASSED']:return 3
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
