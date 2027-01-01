#!/usr/bin/env python3
"""Verify validation-only registry setup without publishing credentials."""

import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ValidationOnlyRegistryAuth(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.home = self.root / "home"
        self.home.mkdir()
        self.package = self.root / "package.json"
        self.package.write_text(json.dumps({"name": "registry-validation-fixture", "version": "1.0.0"}))
        self.output = self.root / "outputs"
        self.output.touch()
        self.env = {
            **os.environ,
            "HOME": str(self.home),
            "XDG_CONFIG_HOME": str(self.root / "config"),
            "PACKAGE_PATH": str(self.package),
            "PACKAGE_SCOPE": "",
            "REGISTRY": "both",
            "NPM_AUTH_METHOD": "token",
            "NPM_REGISTRY_URL": "https://registry.npmjs.org",
            "GITHUB_REGISTRY_URL": "https://npm.pkg.github.com",
            "GITHUB_REPOSITORY_OWNER": "fixture",
            "NPM_TOKEN": "",
            "GITHUB_TOKEN": "",
            "PUBLISH_ENABLED": "true",
            "DRY_RUN": "false",
            "BOT_DRY_RUN": "false",
            "GITHUB_OUTPUT": str(self.output),
            "ACTION_PATH": str(ROOT),
        }

    def run_configure(self, expected=0):
        result = subprocess.run(
            ["bash", str(ROOT / "scripts/configure-registries.sh")],
            cwd=self.root,
            env=self.env,
            text=True,
            capture_output=True,
            timeout=30,
        )
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        backup_dir = next(
            (line.split("=", 1)[1] for line in self.output.read_text().splitlines()
             if line.startswith("registry-backup-dir=")),
            "",
        )
        if backup_dir:
            subprocess.run(
                ["bash", str(ROOT / "scripts/registry-config-backup.sh"), "restore", backup_dir],
                cwd=self.root,
                env=self.env,
                check=True,
                capture_output=True,
            )
        return result

    def test_no_publish_modes_accept_missing_credentials_for_every_registry(self):
        for registry in ("npm", "github", "both"):
            for mode in ("disabled", "dry-run", "bot"):
                with self.subTest(registry=registry, mode=mode):
                    self.env.update(REGISTRY=registry, PUBLISH_ENABLED="true", DRY_RUN="false", BOT_DRY_RUN="false")
                    if mode == "disabled":
                        self.env["PUBLISH_ENABLED"] = "false"
                    elif mode == "dry-run":
                        self.env["DRY_RUN"] = "true"
                    else:
                        self.env["BOT_DRY_RUN"] = "true"
                    result = self.run_configure()
                    self.assertIn("registry configuration complete", result.stdout.lower())

    def test_oidc_validation_does_not_require_or_request_publish_credentials(self):
        for registry in ("npm", "both"):
            with self.subTest(registry=registry):
                self.env.update(REGISTRY=registry, NPM_AUTH_METHOD="oidc", DRY_RUN="true")
                result = self.run_configure()
                self.assertIn("no NPM token is configured", result.stdout)
                self.assertNotIn("OIDC token", result.stdout)

    def test_real_token_publication_still_requires_each_selected_token(self):
        for registry in ("npm", "github", "both"):
            with self.subTest(registry=registry):
                self.env.update(REGISTRY=registry, NPM_AUTH_METHOD="token", PUBLISH_ENABLED="true", DRY_RUN="false", BOT_DRY_RUN="false")
                result = self.run_configure(expected=1)
                missing = "NPM_TOKEN" if registry in ("npm", "both") else "GITHUB_TOKEN"
                self.assertIn(f"{missing} is required", result.stdout)

    def test_bot_build_uses_local_dry_run_and_reports_no_publication(self):
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        calls = self.root / "npm-calls"
        npm = bin_dir / "npm"
        npm.write_text(
            "#!/bin/sh\n"
            f"printf '%s\\n' \"$*\" >> '{calls}'\n"
            "if [ \"$1\" = audit ]; then printf '%s\\n' '{\"metadata\":{\"vulnerabilities\":{}}}'; exit 0; fi\n"
            "if [ \"$1\" = install ]; then exit 0; fi\n"
            "if [ \"$1\" = publish ]; then case \" $* \" in *' --dry-run '*) exit 0 ;; esac; exit 97; fi\n"
            "exit 0\n"
        )
        npm.chmod(0o755)
        self.env.update(
            PATH=f"{bin_dir}:{self.env['PATH']}",
            PACKAGE_VERSION="1.0.0-wip.1234567",
            NPM_TAG="wip",
            PACKAGE_MANAGER="npm",
            PKG_MANAGER="npm",
            BUILD_SCRIPT="",
            ACCESS="public",
            BOT_DRY_RUN="true",
        )
        result = subprocess.run(
            ["bash", str(ROOT / "scripts/build-and-publish.sh")],
            cwd=self.root,
            env=self.env,
            text=True,
            capture_output=True,
            timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        output = self.output.read_text()
        self.assertIn("npm-published=false", output)
        self.assertIn("github-published=false", output)
        self.assertIn("install", calls.read_text())
        self.assertIn("--dry-run", calls.read_text())

    def test_monorepo_bot_build_keeps_build_and_audit_without_npm_publish_token(self):
        package_dir = self.root / "packages" / "pkg"
        package_dir.mkdir(parents=True)
        package = package_dir / "package.json"
        package.write_text(json.dumps({"name": "@fixture/pkg", "version": "1.0.0"}))
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        calls = self.root / "npm-calls"
        npm = bin_dir / "npm"
        npm.write_text(
            "#!/bin/sh\n"
            f"printf '%s\\n' \"$*\" >> '{calls}'\n"
            "if [ \"$1\" = audit ]; then printf '%s\\n' '{\"metadata\":{\"vulnerabilities\":{}}}'; exit 0; fi\n"
            "if [ \"$1\" = install ]; then exit 0; fi\n"
            "if [ \"$1\" = publish ]; then case \" $* \" in *' --dry-run '*) exit 0 ;; esac; exit 97; fi\n"
            "exit 0\n"
        )
        npm.chmod(0o755)
        self.env.update(
            PATH=f"{bin_dir}:{self.env['PATH']}",
            PACKAGE_PATH=str(package),
            PACKAGE_PATHS=str(package),
            WORKSPACE_DETECTION="false",
            CHANGED_ONLY="false",
            DEPENDENCY_ORDER="false",
            BUILD_SCRIPT="",
            PACKAGE_MANAGER="npm",
            REGISTRY="both",
            NPM_AUTH_METHOD="token",
            NPM_TOKEN="",
            GITHUB_TOKEN="fixture-read-token",
            PUBLISH_ENABLED="true",
            DRY_RUN="false",
            BOT_DRY_RUN="true",
            AUDIT_ENABLED="true",
            FAIL_ON_AUDIT="true",
            GITHUB_CONTEXT='{"event_name":"push","ref_name":"dev","sha":"1234567890abcdef"}',
            MAIN_BRANCH="main",
            DEV_BRANCH="dev",
            WORKSPACE_ROOT=str(self.root),
        )
        result = subprocess.run(
            ["bash", str(ROOT / "scripts/monorepo-orchestrator.sh")],
            cwd=self.root,
            env=self.env,
            text=True,
            capture_output=True,
            timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        calls_text = calls.read_text()
        self.assertIn("install", calls_text)
        self.assertIn("--dry-run", calls_text)
        self.assertIn("audit --json", calls_text)
        results = next(
            line.split("=", 1)[1] for line in self.output.read_text().splitlines()
            if line.startswith("build-results=")
        )
        package_result = json.loads(results)[0]
        self.assertEqual(package_result["result"], "success")
        self.assertEqual(package_result["npm-published"], "false")
        self.assertEqual(package_result["github-published"], "false")

    def test_oidc_bot_build_skips_publish_and_oidc_exchange(self):
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        calls = self.root / "npm-calls"
        npm = bin_dir / "npm"
        npm.write_text(
            "#!/bin/sh\n"
            f"printf '%s\\n' \"$*\" >> '{calls}'\n"
            "[ \"$1\" = install ] && exit 0\n"
            "exit 97\n"
        )
        npm.chmod(0o755)
        node = bin_dir / "node"
        node.write_text("#!/bin/sh\necho 'unexpected Node invocation' >&2\nexit 98\n")
        node.chmod(0o755)
        self.env.update(
            PATH=f"{bin_dir}:{self.env['PATH']}",
            REGISTRY="npm",
            NPM_AUTH_METHOD="oidc",
            PACKAGE_VERSION="1.0.0-wip.1234567",
            NPM_TAG="wip",
            PACKAGE_MANAGER="npm",
            PKG_MANAGER="npm",
            BUILD_SCRIPT="",
            ACCESS="public",
            BOT_DRY_RUN="true",
        )
        result = subprocess.run(
            ["bash", str(ROOT / "scripts/build-and-publish.sh")],
            cwd=self.root,
            env=self.env,
            text=True,
            capture_output=True,
            timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("no OIDC token requested", result.stdout)
        self.assertEqual(calls.read_text().splitlines(), ["install"])
        output = self.output.read_text()
        self.assertIn("npm-published=false", output)
        self.assertIn("github-published=false", output)


if __name__ == "__main__":
    unittest.main(verbosity=2)
