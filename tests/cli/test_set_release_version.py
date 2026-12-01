"""Version updates preserve business identities, history and reviewed example sources."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location('set_release_version', Path(__file__).resolve().parents[2] / 'scripts/set-release-version.py')
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class VersionTests(unittest.TestCase):
    def fixture(self, root, version='1.0.0-rc.1'):
        files = {
            'release/catalog.json': json.dumps({'version': version, 'status': 'candidate'}),
            'Directory.Build.props': f'<Project><Version>{version}</Version></Project>\n',
            'release/NOTES.md': f'# Enterprise Workflow {version}\n',
            'README.md': f'Framework {version}\nModule business release 1.0.0\n',
            'docs/validation/l12-recette-porteur.md': f'Example.Workflow {version}\n',
            'templates/module/WorkflowSampleModule.cs': f'WorkflowModuleInfo("business", "1.0.0", 1);\nRuntimeRequirement => new("EnterpriseWorkflow", "[{version},2.0.0)");\n',
            'wiki/examples/LeaveRequest/LeaveRequest.csproj': f'<PackageReference Include="EnterpriseWorkflow.Sdk" Version="{version}" />\n',
            'docs/evidence/old.md': f'Published {version}\n',
        }
        for name, text in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        snapshot = {'frameworkVersion': version, 'module': {'release': '1.8.0'}, 'files': {
            'LeaveRequest.csproj': hashlib.sha256(files['wiki/examples/LeaveRequest/LeaveRequest.csproj'].encode()).hexdigest()}}
        (root / 'wiki/examples/leave-request.snapshot.json').write_text(json.dumps(snapshot))

    def test_preview_then_apply_is_idempotent_and_preserves_business_history(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.fixture(root)
            _, changes = MODULE.plan(root, '1.0.0')
            self.assertIn('rc.1', (root / 'Directory.Build.props').read_text())
            self.assertNotIn(root / 'docs/evidence/old.md', changes)
            module = changes[root / 'templates/module/WorkflowSampleModule.cs'][1]
            self.assertIn('"business", "1.0.0", 1', module)
            self.assertIn('[1.0.0,2.0.0)', module)
            for path, (_, after) in changes.items():
                path.write_text(after)
            self.assertEqual('stable', json.loads((root / 'release/catalog.json').read_text())['status'])
            self.assertEqual({}, MODULE.plan(root, '1.0.0')[1])
            # A subsequent stable-to-stable change must preserve the business release too.
            _, next_changes = MODULE.plan(root, '1.0.1')
            self.assertIn('"business", "1.0.0", 1', next_changes[root / 'templates/module/WorkflowSampleModule.cs'][1])
            self.assertIn('Module business release 1.0.0', next_changes[root / 'README.md'][1])

    def test_drift_is_refused_without_rebaselining(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.fixture(root)
            (root / 'wiki/examples/LeaveRequest/LeaveRequest.csproj').write_text('unreviewed change')
            with self.assertRaisesRegex(ValueError, 'snapshot drift'):
                MODULE.plan(root, '1.0.0')
            self.assertIn('rc.1', (root / 'Directory.Build.props').read_text())

    def test_invalid_versions_are_refused(self):
        for version in ['v1.0.0', '01.0.0', '1.0', '1.0.0-rc.01', '1.0.0\n', '1.0.0+build']:
            with self.subTest(version=version), self.assertRaisesRegex(ValueError, 'SemVer'):
                MODULE.plan(Path('/unused'), version)


if __name__ == '__main__':
    unittest.main()
