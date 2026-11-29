import contextlib
import importlib.util
import io
import pathlib
import unittest
from unittest.mock import patch

path = pathlib.Path(__file__).parents[1] / 'scripts/provision-snapshot-reader.py'
spec = importlib.util.spec_from_file_location('provision', path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class ProvisionTests(unittest.TestCase):
    def responses(self):
        return [{'id': module.PROJECT, 'organization_id': module.ORGANIZATION,
                 'region': module.REGION, 'status': 'ACTIVE_HEALTHY'}, [],
                [{'database_type': 'PRIMARY', 'pool_mode': 'transaction',
                  'connection_string': 'postgresql://postgres.' + module.PROJECT + ':placeholder@aws-0-us-east-1.pooler.supabase.com:6543/postgres'}]]

    def test_wrong_organization_is_rejected_before_secret_access(self):
        project = {'id': module.PROJECT, 'organization_id': 'wrong',
                   'region': module.REGION, 'status': 'ACTIVE_HEALTHY'}
        with patch.dict('os.environ', {'SUPABASE_ACCESS_TOKEN': 'test-token'}), \
             patch('sys.argv', ['provision']), patch.object(module, 'api', return_value=project) as api:
            with self.assertRaises(RuntimeError):
                module.main()
            self.assertEqual(api.call_count, 1)

    def test_missing_token_changes_nothing(self):
        with patch.dict('os.environ', {}, clear=True), patch('sys.argv', ['provision']), patch.object(module, 'api') as api:
            with self.assertRaises(RuntimeError):
                module.main()
            api.assert_not_called()

    def test_preflight_does_not_write(self):
        with patch.dict('os.environ', {'SUPABASE_ACCESS_TOKEN': 'test-token'}), patch('sys.argv', ['provision']), patch.object(module, 'api', side_effect=self.responses()) as api, contextlib.redirect_stdout(io.StringIO()):
            module.main()
            self.assertTrue(all(len(call.args) == 2 for call in api.call_args_list))

    def test_existing_secret_not_rotated(self):
        responses = self.responses()[:1] + [[{'name': module.SECRET}]]
        with patch.dict('os.environ', {'SUPABASE_ACCESS_TOKEN': 'test-token'}), patch('sys.argv', ['provision', '--apply']), patch.object(module, 'api', side_effect=responses) as api:
            with self.assertRaises(RuntimeError):
                module.main()
            self.assertEqual(api.call_count, 2)

    def test_apply_keeps_credentials_out_of_output(self):
        output = io.StringIO()
        responses = self.responses() + [None, None, [{'name': module.SECRET}]]
        with patch.dict('os.environ', {'SUPABASE_ACCESS_TOKEN': 'test-token'}), patch('sys.argv', ['provision', '--apply']), patch.object(module, 'api', side_effect=responses) as api, patch.object(module.secrets, 'token_urlsafe', return_value='generated-password'), contextlib.redirect_stdout(output):
            module.main()
            self.assertNotIn('generated-password', output.getvalue())
            self.assertNotIn('test-token', output.getvalue())
            self.assertEqual(api.call_count, 6)
            secret = api.call_args_list[4].args[2][0]
            self.assertEqual(secret['name'], module.SECRET)
            self.assertIn('ea_snapshot_reader.' + module.PROJECT, secret['value'])

if __name__ == '__main__':
    unittest.main()
