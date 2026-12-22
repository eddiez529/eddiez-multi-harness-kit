import json
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import subprocess
import sys
import tempfile
import time
import unittest
from uuid import UUID
from unittest.mock import Mock, patch

import publish_skills as publisher


class CurrentProfileTests(unittest.TestCase):
    def test_real_plans_distinguish_shared_skills_and_host_charters(self):
        charters = {
            "t3-codex": {"work-charter-t3"},
            "t3-agy": {"work-charter-t3"},
            "t3-opencode": {"work-charter-t3"},
            "t3-dsh": {"work-charter-t3"},
            "t3-claude": {"work-charter-t3"},
        }
        with tempfile.TemporaryDirectory() as td:
            destination = Path(td) / "skills"
            for profile, expected in charters.items():
                with self.subTest(profile=profile):
                    plan = publisher.get_plan(destination, publisher.PROFILES[profile])
                    changes = plan["changes"]
                    self.assertEqual(set(changes), {"work-charter-t3", "feishu-bot-messaging",
                                                   "harness-ops", "use-powershell-safely"})
                    self.assertEqual(set(changes) & {"work-charter", "work-charter-t3"}, expected)


class NativeVolumeTests(unittest.TestCase):
    def test_windows_unc_rejected_without_probing(self):
        for suffix in ('wsl.localhost/Ubuntu/home', 'wsl$/Ubuntu/home',
                       '?/UNC/server/share', 'server/share'):
            route = ('//' + suffix).replace('/', '\\')
            with self.subTest(route=route):
                kernel = Mock()
                with self.assertRaises(ValueError):
                    publisher.verify_windows_volume(PureWindowsPath(route), kernel)
                kernel.GetVolumePathNameW.assert_not_called()

    def test_windows_requires_both_fixed_drive_and_native_device(self):
        parent = PureWindowsPath(r'C:\skills-parent')
        for drive_type, device, valid in (
            (3, r'\Device\HarddiskVolume12', True),
            (4, r'\Device\HarddiskVolume12', False),
            (2, r'\Device\HarddiskVolume12', False),
            (3, r'\Device\Mup\server\share', False),
            (3, r'\Device\Plan9Redirector', False),
            (3, r'\??\C:\substitution', False),
        ):
            with self.subTest(drive_type=drive_type, device=device):
                kernel = Mock()
                kernel.GetDriveTypeW.return_value = drive_type

                def emit(value):
                    def fill(_path, buffer, _size):
                        buffer.value = value
                        return 1
                    return fill

                kernel.GetVolumePathNameW.side_effect = emit('C:\\')
                kernel.QueryDosDeviceW.side_effect = emit(device)
                kernel.GetVolumeNameForVolumeMountPointW.side_effect = emit(
                    chr(92).join(('', '', '?', f'Volume{{{UUID(int=0)}}}', '')))
                if valid:
                    publisher.verify_windows_volume(parent, kernel)
                    self.assertEqual(kernel.QueryDosDeviceW.call_count, 2)
                else:
                    with self.assertRaises(ValueError):
                        publisher.verify_windows_volume(parent, kernel)

    def test_linux_nested_mounts_and_statfs(self):
        base = '/dev/root / ext4 rw 0 0\n'
        for kind in ('drvfs', '9p', 'ntfs', 'ntfs3', 'fuseblk', 'cifs', 'smb3',
                     'nfs', 'vfat', 'msdos', 'overlay'):
            with self.subTest(kind=kind), patch.object(publisher, 'linux_statfs_type') as statfs:
                with self.assertRaises(ValueError):
                    publisher.verify_linux_volume(PurePosixPath('/mnt/c/work'),
                                                  base + f'C: /mnt/c {kind} rw 0 0\n')
                statfs.assert_not_called()
        parent = PurePosixPath('/mnt/local disk/work')
        table = base + '/dev/data /mnt/local' + r'\040' + 'disk xfs rw 0 0\n'
        with patch.object(publisher, 'linux_statfs_type', return_value=0x58465342):
            publisher.verify_linux_volume(parent, table)
        with patch.object(publisher, 'linux_statfs_type', return_value=0xEF53):
            with self.assertRaises(ValueError):
                publisher.verify_linux_volume(parent, table)
        with self.assertRaises(ValueError):
            publisher.linux_mount_type(parent, '')


CHILD = """
from pathlib import Path
import sys, time
import publish_skills as p
root, hook = Path(sys.argv[1]), sys.argv[2]
p.SOURCE = root / 'source' / 'skills'
p.PROFILES = {'sample': ('example',)}
sys.argv = [sys.argv[0], 'sample', str(root / 'dest' / 'skills'), *sys.argv[3:]]
def pause():
    (root / 'ready').touch()
    for _ in range(1000):
        if (root / 'continue').exists():
            return
        time.sleep(.02)
    raise RuntimeError('Timed out waiting for fixture')
if hook in ('rollback', 'receipt'):
    original = Path.rename
    def rename(path, target):
        if hook == 'rollback' and path.parent.name == 'incoming':
            raise OSError('Injected staging rename failure')
        if path.parent.name == 'backup':
            pause()
        return original(path, target)
    Path.rename = rename
    if hook == 'receipt':
        write_receipt = p.write_receipt
        def fail_applied(transaction, receipt):
            if receipt['status'] == 'applied':
                raise OSError('Injected applied receipt failure')
            return write_receipt(transaction, receipt)
        p.write_receipt = fail_applied
elif hook != '-':
    original = getattr(p, hook)
    def paused(*args):
        pause()
        return original(*args)
    setattr(p, hook, paused)
p.main()
"""


@unittest.skipUnless(os.name == 'nt' or sys.platform == 'linux', 'Native Windows/Linux process tests')
class PublishProcessTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(dir='/tmp' if sys.platform == 'linux' else None)
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.target = self.root / 'dest' / 'skills'
        self.source = self.root / 'source' / 'skills' / 'example' / 'SKILL.md'
        self.source.parent.mkdir(parents=True)
        self.source.write_text('canonical', encoding='utf-8')
        self.target.parent.mkdir()
        preview = self.run_cli()
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.token = json.loads(preview.stdout)['plan_sha256']
        self.lock = self.target.parent / '.skill-publish.lock'
        self.assertFalse(self.lock.exists())

    def command(self, hook, args):
        return [sys.executable, '-B', '-c', CHILD, str(self.root), hook, *args]

    def run_cli(self, *args):
        return subprocess.run(self.command('-', args), capture_output=True,
                              text=True, timeout=10)

    def pause(self, hook):
        child = subprocess.Popen(self.command(hook, ['--apply-plan', self.token]),
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.addCleanup(child.communicate)
        self.addCleanup(child.kill)
        deadline = time.monotonic() + 10
        while not (self.root / 'ready').exists():
            if child.poll() is not None:
                self.fail(child.communicate()[1])
            if time.monotonic() >= deadline:
                self.fail(f'Child did not reach {hook}')
            time.sleep(.02)
        return child

    def resume(self, child):
        (self.root / 'continue').touch()
        return child.communicate(timeout=10)

    def test_apply_process_excludes_second_apply_and_keeps_lock(self):
        first = self.pause('publish')
        blocked = self.run_cli('--apply-plan', self.token)
        self.assertNotEqual(blocked.returncode, 0)
        self.assertIn('SKILL_PUBLISH_LOCK_BUSY', blocked.stderr)
        _, error = self.resume(first)
        self.assertEqual(first.returncode, 0, error)
        self.assertEqual((self.target / 'example' / 'SKILL.md').read_text(), 'canonical')
        self.assertTrue(self.lock.is_file())
        preview = self.run_cli()
        token = json.loads(preview.stdout)['plan_sha256']
        retried = self.run_cli('--apply-plan', token)
        self.assertEqual(retried.returncode, 0, retried.stderr)

    def test_plan_recomputed_under_lock_rejects_changed_target(self):
        first = self.pause('get_plan')
        blocked = self.run_cli('--apply-plan', self.token)
        self.assertIn('SKILL_PUBLISH_LOCK_BUSY', blocked.stderr)
        changed = self.target / 'example' / 'SKILL.md'
        changed.parent.mkdir(parents=True)
        changed.write_text('concurrent change', encoding='utf-8')
        _, error = self.resume(first)
        self.assertNotEqual(first.returncode, 0)
        self.assertIn('preview no longer matches current inputs under the publish lock', error)
        self.assertEqual(changed.read_text(), 'concurrent change')
        self.assertFalse(list(self.target.parent.glob('skill-publish-*')))

    def test_lock_alias_rejected(self):
        other = self.root / 'other'
        other.write_text('unrelated', encoding='utf-8')
        os.link(other, self.lock)
        result = self.run_cli('--apply-plan', self.token)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('publish lock file', result.stderr)
        self.assertEqual(other.read_text(), 'unrelated')
        self.assertFalse(self.target.exists())

    def test_rollback_keeps_lock_until_backups_restored(self):
        self.assert_rollback('rollback', 'Injected staging rename failure')

    def test_applied_receipt_failure_rolls_back_under_lock(self):
        self.assert_rollback('receipt', 'Injected applied receipt failure')

    def assert_rollback(self, hook, failure):
        current = self.target / 'example' / 'SKILL.md'
        current.parent.mkdir(parents=True)
        current.write_text('original', encoding='utf-8')
        self.token = json.loads(self.run_cli().stdout)['plan_sha256']
        first = self.pause(hook)
        self.assertFalse(current.exists())
        blocked = self.run_cli('--apply-plan', self.token)
        self.assertIn('SKILL_PUBLISH_LOCK_BUSY', blocked.stderr)
        _, error = self.resume(first)
        self.assertNotEqual(first.returncode, 0)
        self.assertIn(failure, error)
        self.assertEqual(current.read_text(), 'original')
        receipt, = self.target.parent.glob('skill-publish-*/plan.json')
        self.assertEqual(json.loads(receipt.read_bytes())['status'], 'rolled_back')
        retried = self.run_cli('--apply-plan', self.token)
        self.assertEqual(retried.returncode, 0, retried.stderr)


if __name__ == '__main__':
    unittest.main()
