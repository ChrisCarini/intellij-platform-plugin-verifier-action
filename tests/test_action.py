import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
IDE = "ideaIC:2019.3"
DEFAULT_LEVELS = "COMPATIBILITY_PROBLEMS INVALID_PLUGIN"
LATEST_RELEASE = "https://api.github.com/repos/JetBrains/intellij-plugin-verifier/releases/latest"
RATE_LIMIT = "https://api.github.com/rate_limit"


class ActionTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name) / "home"
        self.workspace = Path(temp.name) / "workspace"
        self.requests = self.workspace / "fixture-requests.log"
        self.output = Path(temp.name) / "github-output"
        self.home.mkdir()
        self.plugin = self.workspace / "build/distributions/sample.zip"
        self.plugin.parent.mkdir(parents=True)
        with ZipFile(self.plugin, "w") as archive:
            archive.writestr("fixture.txt", "plugin input")
        self.env = {
            "PATH": os.environ["PATH"],
            "HOME": str(self.home),
            "TMPDIR": temp.name,
            "GITHUB_WORKSPACE": str(self.workspace),
            "GITHUB_OUTPUT": str(self.output),
            "BASH_ENV": str(ROOT / "tests/fixtures/downloads.bash"),
        }

    def run_action(
        self, *, expected=0, version="1.255", plugin="build/distributions/*.zip",
        ides=IDE, levels=DEFAULT_LEVELS, mute="", prefixes="", **env,
    ):
        self.output.write_text("")
        result = subprocess.run(
            [ROOT / "entrypoint.sh", version, plugin, ides, levels, mute, prefixes],
            cwd=self.workspace, env={**self.env, **env}, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60,
        )
        self.assertEqual(result.returncode, expected, result.stdout)
        return result.stdout

    def verifier_log(self):
        key, filename = self.output.read_text().strip().split("=", 1)
        self.assertEqual(key, "verification-output-log-filename")
        return (self.workspace / filename).read_text().splitlines()

    def test_ide_file_plugin_glob_and_optional_flags(self):
        (self.workspace / "ides.txt").write_text(f"{IDE}\npycharmPC:LATEST-EAP-SNAPSHOT\n")
        plugin = self.plugin.rename(self.workspace / "custom-plugin.zip")
        self.run_action(
            ides="ides.txt", plugin="custom-*.zip",
            mute="TemplateWordInPluginId,TemplateWordInPluginName", prefixes="org.jetbrains.jps:com.example",
            TEST_VERIFIER_MESSAGE="Compatibility warnings",
        )
        self.assertNotIn("releases/latest", self.requests.read_text())
        ide_dirs = [self.home / "ides" / name for name in ("ideaIC-2019.3", "pycharmPC-LATEST-EAP-SNAPSHOT")]
        for directory in ide_dirs:
            self.assertTrue((directory / "build.txt").is_file())
        self.assertEqual(self.verifier_log(), [
            "check-plugin", str(plugin), *map(str, ide_dirs),
            "-mute", "TemplateWordInPluginId,TemplateWordInPluginName",
            "-external-prefixes", "org.jetbrains.jps:com.example",
            "Compatibility warnings", "Diagnostic from verifier stderr",
        ])

    def test_latest_with_authentication_disabled_and_no_optional_flags(self):
        self.run_action(version="LATEST", GITHUB_TOKEN="")
        requests = self.requests.read_text().splitlines()
        self.assertIn(LATEST_RELEASE, requests)
        self.assertIn(RATE_LIMIT, requests)
        self.assertIn("https://fixtures.invalid/verifier.jar", requests)
        self.assertEqual(self.verifier_log(), [
            "check-plugin", str(self.plugin), str(self.home / "ides/ideaIC-2019.3"),
            "Verification complete", "Diagnostic from verifier stderr",
        ])

    def test_latest_sends_bearer_token_only_to_github_api(self):
        token = "fixture-token"
        log = self.run_action(version="LATEST", GITHUB_TOKEN=token, TEST_EXPECTED_TOKEN=token)
        requests = self.requests.read_text().splitlines()
        self.assertIn(LATEST_RELEASE, requests)
        self.assertIn(RATE_LIMIT, requests)
        self.assertNotIn(token, log)

    def test_release_lookup_retries_transport_errors_before_failing(self):
        self.run_action(expected=69, version="LATEST", TEST_RELEASE_UNAVAILABLE="true")
        self.assertEqual(self.requests.read_text().splitlines(), [LATEST_RELEASE] * 3)
        self.assertEqual(self.output.read_text(), "")

    def test_selected_warning_fails_even_if_verifier_returns_zero(self):
        self.run_action(expected=67, levels="INVALID_PLUGIN\nCOMPATIBILITY_WARNINGS",
                        TEST_VERIFIER_MESSAGE="Compatibility warnings")
        self.assertIn("Compatibility warnings", self.verifier_log())

    def test_default_levels_reject_compatibility_problem_summary(self):
        message = "Plugin sample against IC-193: 1 compatibility problem"
        self.run_action(expected=67, TEST_VERIFIER_MESSAGE=message)
        self.assertIn(message, self.verifier_log())

    def test_default_levels_reject_invalid_plugin(self):
        message = "The following files specified for the verification are not valid plugins:"
        self.run_action(expected=67, TEST_VERIFIER_MESSAGE=message)
        self.assertIn(message, self.verifier_log())

    def test_unrecognized_verifier_error_is_not_masked_by_tee(self):
        log = self.run_action(expected=68, TEST_VERIFIER_EXIT="2")
        self.assertIn("verifier exited with a status code of 2", log)
        self.assertIn("Diagnostic from verifier stderr", self.verifier_log())

    def test_duplicate_ide_versions_stop_before_verification(self):
        log = self.run_action(expected=64, ides=f"{IDE}\n{IDE}")
        self.assertIn("Duplicate ide-versions found", log)
        self.assertFalse(self.requests.exists())
        self.assertEqual(self.output.read_text(), "")

    def test_corrupt_ide_archive_stops_before_verification(self):
        log = self.run_action(expected=66, TEST_INVALID_ZIP="true")
        self.assertIn("not a valid zip file", log)
        self.assertEqual(self.output.read_text(), "")


if __name__ == "__main__":
    unittest.main()
