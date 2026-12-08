#!/usr/bin/env python3
"""Check that comparison runs isolate their backend evidence."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import compare_cpp_models as runner

class ModelRunnerTest(unittest.TestCase):
    def test_run_captures_only_new_backend_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'dev.log').write_text('offloaded 99/99 layers to GPU\n')
            model=root/'model.gguf'; model.write_bytes(b'fixture')
            class FakeProcess:
                def __init__(self, command, **kwargs):
                    profile=Path(command[command.index('--profile')+1])
                    profile.write_text(json.dumps({'embedding_backend':'CPU fallback','embedding_failures':0}))
                    with (root/'dev.log').open('a') as log:
                        log.write('offloaded 0/4 layers to GPU\n')
                    self.stdout=iter(['Query: fixture\n'])
                def wait(self): return 0
            question={'id':'q','question':'fixture'}
            row={'question_id':'q','precision_at_5':0,'recall_at_5':0,'reciprocal_rank':0}
            with patch.object(runner,'ROOT',root), patch.object(runner.subprocess,'Popen',FakeProcess), \
                 patch.object(runner,'parse_outputs',return_value={'q':[]}), \
                 patch.object(runner,'score_question',return_value=row):
                result=runner.run_condition(root/'binary',root,'test',[question],'sha',model,'model',root/'index',root)
            self.assertEqual(result['gpu_offload_fraction'],0.0)
            self.assertEqual(result['backend'],'CPU fallback')
            self.assertEqual((root/'model-test-dev.log').read_text(),'offloaded 0/4 layers to GPU\n')

if __name__=='__main__': unittest.main()
