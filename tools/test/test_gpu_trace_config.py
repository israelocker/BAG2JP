"""Central configuration and opt-in argv boundary; never launches a game."""
from pathlib import Path
import tempfile
import unittest
import json
import os

from tools.workflow import project_config


class GpuTraceConfigTest(unittest.TestCase):
    def test_registered_budgets(self) -> None:
        for key, maximum in (("gpu_trace.max_events",16000000),
                             ("gpu_trace.max_bytes",1073741824),
                             ("gpu_trace.max_frames",54000)):
            self.assertIn(key, project_config.FIELDS, "Missing central GPU trace budget (feature RED)")
            self.assertEqual(project_config.FIELDS[key].maximum, maximum)

    def test_opt_in_paths_and_defaults(self) -> None:
        from tools.test.gpu_trace_config import build_argv
        config = project_config.load_config()
        self.assertEqual(build_argv(config, enabled=False, output=None), [])
        work = config.values["paths.work_root"]
        with tempfile.TemporaryDirectory(dir=work, prefix="gpu-config-") as td:
            path = Path(td) / "trace space.jsonl"
            args = build_argv(config, enabled=True, output=path)
            self.assertEqual(args, ["--gpu-trace-file",str(path.resolve()),
                "--gpu-trace-max-events","2000000","--gpu-trace-max-bytes","268435456",
                "--gpu-trace-max-frames","36000"])
            self.assertFalse(path.exists())
            path.write_bytes(b"preserve")
            with self.assertRaises(project_config.ConfigError):
                build_argv(config, enabled=True, output=path)
        with self.assertRaises(project_config.ConfigError):
            build_argv(config, enabled=True, output=config.values["paths.stable_install"] / "trace.jsonl")

    def test_invalid_budgets_fail_before_effects(self) -> None:
        work=project_config.load_config().values['paths.work_root']
        for key,maximum in (('max_events',16000000),('max_bytes',1073741824),('max_frames',54000)):
            for raw in ("0", "-1", "true", "1.5", str(maximum+1)):
                with self.subTest(key=key,raw=raw), tempfile.TemporaryDirectory(dir=work) as td:
                    root = Path(td); (root/"config").mkdir()
                    (root/"config/project.toml").write_text(
                        'schema_version=1\n[gpu_trace]\n'+key+'='+raw+'\n',encoding="utf-8")
                    with self.assertRaises(project_config.ConfigError):
                        project_config.load_config(repo_root=root)

    def test_relocated_root_cwd_and_local_overrides(self) -> None:
        from tools.test.gpu_trace_config import build_argv
        config=project_config.load_config()
        with tempfile.TemporaryDirectory(dir=config.values['paths.work_root']) as td:
            root=Path(td).resolve(); (root/'config').mkdir(); (root/'evidence').mkdir()
            (root/'config/project.toml').write_text((config.repo_root/'config/project.toml').read_text(),encoding='utf-8')
            (root/'config/project.local.toml').write_text(
                '[paths]\nwork_root="evidence"\nstable_install="stable"\n'
                '[gpu_trace]\nmax_events=17\nmax_bytes=900\nmax_frames=9\n',encoding='utf-8')
            moved=project_config.load_config(repo_root=root)
            previous=Path.cwd()
            try:
                os.chdir(root/'config')
                args=build_argv(moved,enabled=True,output=Path('trace.jsonl'))
            finally:
                os.chdir(previous)
            self.assertEqual(args[1],str(root/'evidence/trace.jsonl'))
            self.assertEqual(args[3::2],['17','900','9'])
            self.assertFalse((root/'evidence/trace.jsonl').exists())

    def test_module_cli_is_the_usable_bridge(self) -> None:
        import subprocess, sys
        config = project_config.load_config()
        work = config.values["paths.work_root"]
        with tempfile.TemporaryDirectory(dir=work, prefix="gpu-cli-") as td:
            target = Path(td) / "trace.jsonl"
            enabled = subprocess.run(
                [sys.executable, "-B", "-m", "tools.test.gpu_trace_config",
                 "--enable", "--output", str(target)],
                cwd=config.repo_root, check=True, capture_output=True, text=True)
            argv = json.loads(enabled.stdout)
            self.assertEqual(argv[0], "--gpu-trace-file")
            self.assertEqual(argv[1], str(target.resolve()))
            self.assertEqual(argv[3::2], ["2000000", "268435456", "36000"])
            self.assertFalse(target.exists())
            disabled = subprocess.run(
                [sys.executable, "-B", "-m", "tools.test.gpu_trace_config"],
                cwd=config.repo_root, check=True, capture_output=True, text=True)
            self.assertEqual(json.loads(disabled.stdout), [])

    def test_missing_keys_are_not_invented_and_disabled_needs_none(self) -> None:
        from tools.test.gpu_trace_config import build_argv
        work=project_config.load_config().values['paths.work_root']
        with tempfile.TemporaryDirectory(dir=work) as td:
            root=Path(td); (root/'config').mkdir()
            (root/'config/project.toml').write_text('schema_version=1\n',encoding='utf-8')
            config=project_config.load_config(repo_root=root)
            self.assertEqual(build_argv(config,enabled=False,output=None),[])
            with self.assertRaises(project_config.ConfigError):
                build_argv(config,enabled=True,output=root/'trace.jsonl')
            self.assertFalse((root/'trace.jsonl').exists())

    def test_stream_verifier_rejects_gap_drop_missing_footer_ack_and_uncovered(self) -> None:
        from tools.test import gpu_trace_config
        self.assertTrue(hasattr(gpu_trace_config, "verify_submission_trace"), "Missing completeness verifier")
        verify_submission_trace = gpu_trace_config.verify_submission_trace
        config=project_config.load_config()
        header={"kind":"header","schema":1,"semantics":"guest_submission",
                "uncovered":["backend_direct_producers"],"allocation_complete":False}
        event={"kind":"initial","domain":"guest_gpu","seq":1,"frame":0,"count":37,"words":[0]*37}
        footer={"kind":"footer","attempted":1,"written":1,"dropped":0,"errors":0,
                "complete":True,"allocation_complete":False,"requires_close_ack":True}
        ack="GPU_DIAG_CLOSE close_ok=1 complete=1 attempted=1 written=1 dropped=0 errors=0"
        with tempfile.TemporaryDirectory(dir=config.values['paths.work_root']) as td:
            path=Path(td)/'trace.jsonl'
            def put(rows): path.write_text(''.join(json.dumps(row)+'\n' for row in rows),encoding='utf-8')
            put([header,event,footer])
            result=verify_submission_trace(config,path,close_ack=ack)
            self.assertTrue(result['stream_complete'])
            self.assertFalse(result['allocation_complete'])
            self.assertFalse(verify_submission_trace(config,path,close_ack=None)['stream_complete'])
            for rows in ([header,event], [header,{**event,"seq":2},footer],
                         [header,event,{**footer,"dropped":1}],
                         [header,{**event,"kind":"unknown"},footer],
                         [header,{**event,"domain":"synthetic_wide"},footer],
                         [header,{**event,"count":36},footer],
                         [header,event,footer,event]):
                put(rows)
                self.assertFalse(verify_submission_trace(config,path,close_ack=ack)['stream_complete'])
            footer2={**footer,"attempted":2,"written":2}
            ack2="GPU_DIAG_CLOSE close_ok=1 complete=1 attempted=2 written=2 dropped=0 errors=0"
            for kind,words in (("gp1",[]),("gp0_packet",[0x3c00ffff]),("gp1",[0x3f000000])):
                bad={"kind":kind,"domain":"guest_gpu","seq":2,"frame":0,"count":len(words),"words":words}
                put([header,event,bad,footer2])
                self.assertFalse(verify_submission_trace(config,path,close_ack=ack2)['stream_complete'])
            # A discontinuity is invalid even with a matching, complete-looking footer.
            disc={"kind":"discontinuity","domain":"guest_gpu","seq":2,"frame":0,"count":1,"words":[16]}
            put([header,event,disc,footer2])
            self.assertFalse(verify_submission_trace(config,path,close_ack=ack2)['stream_complete'])
            # Only the first row may be the initial state vector.
            later={"kind":"initial","domain":"guest_gpu","seq":2,"frame":0,"count":37,"words":[0]*37}
            put([header,event,later,footer2])
            self.assertFalse(verify_submission_trace(config,path,close_ack=ack2)['stream_complete'])
            # An unterminated polyline is invalid even with a complete-looking footer.
            head={"kind":"polyline_word","domain":"guest_gpu","seq":2,"frame":0,"count":1,"words":[0x4800007f]}
            vertex={"kind":"polyline_word","domain":"guest_gpu","seq":3,"frame":0,"count":1,"words":[1 | (2 << 16)]}
            end={"kind":"polyline_word","domain":"guest_gpu","seq":4,"frame":0,"count":1,"words":[0x55555555]}
            footer4={**footer,"attempted":3,"written":3}
            ack4="GPU_DIAG_CLOSE close_ok=1 complete=1 attempted=3 written=3 dropped=0 errors=0"
            put([header,event,head,vertex,footer4])
            self.assertFalse(verify_submission_trace(config,path,close_ack=ack4)['stream_complete'])
            # A properly terminated polyline remains valid (initial + 3 words).
            footer5={**footer,"attempted":4,"written":4}
            ack5="GPU_DIAG_CLOSE close_ok=1 complete=1 attempted=4 written=4 dropped=0 errors=0"
            put([header,event,head,vertex,end,footer5])
            self.assertTrue(verify_submission_trace(config,path,close_ack=ack5)['stream_complete'])
