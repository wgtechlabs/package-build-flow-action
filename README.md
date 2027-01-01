# Package Build Flow Action

![GitHub Repo Banner](https://ghrb.waren.build/banner?header=Package+Build+Flow+%F0%9F%93%A6%E2%99%BB%EF%B8%8F&subheader=Automated+NPM+package+versioning%2C+building%2C+and+publishing.&bg=016EEA-016EEA&color=FFFFFF&headerfont=Google+Sans+Code&subheaderfont=Sour+Gummy&watermarkpos=bottom-right)
<!-- Created with GitHub Repo Banner by Waren Gonzaga: https://ghrb.waren.build -->

Automated JavaScript package versioning, building, and publishing with intelligent flow detection for NPM Registry and GitHub Packages.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## Features

- 🔄 **Intelligent Flow Detection**: Automatically determines build type based on GitHub context
- 📦 **Dual Registry Support**: Publish to NPM Registry and/or GitHub Packages
- 🔑 **npm Trusted Publishing**: Publish automatically with GitHub Actions OIDC, without a long-lived npm publishing token
- 🏢 **Monorepo Support**: Process multiple packages independently with their own versions
- ✨ **Auto-Scoping**: Automatically scopes packages for GitHub Packages using repository owner
- 🏷️ **Smart Versioning**: SemVer versioning with pre-release tags
- 🔒 **Security Scanning**: Built-in package-manager-aware audit integration
- 💬 **PR Comments**: Automatic installation instructions in pull requests
- 🎯 **Dist-tag Management**: Non-latest tags for pre-releases to keep production clean
- 🤖 **Bot-Safe Validation**: Automatically falls back to validation-only mode for bot PRs
- 🚀 **Zero Configuration**: Works out of the box with sensible defaults

## Quick Start

> [!NOTE]
> The current recommended major version is `v2`. Existing `v1` workflows continue to work, but new setups should use `wgtechlabs/package-build-flow-action@v2`.

For unattended npm releases, follow the [Trusted Publishing setup](#npm-trusted-publishing-oidc). It uses GitHub Actions identity instead of an npm publishing secret. The examples using `npm-token` below retain the existing token-authenticated mode.

### Basic Usage (Token Authentication)

```yaml
name: Build and Publish

on:
  pull_request:
  push:
    branches:
      - main
      - dev

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - uses: actions/setup-node@v4
        with:
          node-version: '20'
      
      - uses: wgtechlabs/package-build-flow-action@v2
        with:
          npm-token: ${{ secrets.NPM_TOKEN }}
          github-token: ${{ secrets.GITHUB_TOKEN }}
          registry: 'both'
          # package-scope not needed - auto-scoped for GitHub Packages! ✨
```

## Flow Detection

The action automatically detects the build flow based on GitHub context:

| Flow Type | Trigger | Version Format | NPM Tag | Description |
|-----------|---------|----------------|---------|-------------|
| **release** | GitHub Release (standard) | `{tag}` (with leading `v` stripped, e.g., `v1.0.0` → `1.0.0`) | `latest` | Production release from GitHub release event |
| **release** | GitHub Release (pre-release) | `{tag}` (with leading `v` stripped) | `{prerelease-id}` (or `prerelease` if no identifier is detected) | Pre-release from GitHub release event (e.g., beta, alpha) |
| **pr** | PR → dev branch | `{base}-pr.{sha}` | `pr` | Pre-release for testing PR changes |
| **dev** | PR dev→main OR push to dev | `{base}-dev.{sha}` | `dev` | Development version for integration testing |
| **patch** | PR → main (not from dev) | `{base}-patch.{sha}` | `patch` | Hotfix pre-release for testing |
| **staging** | Push to main | `{base}-staging.{sha}` | `staging` | Staging version for final validation before release |
| **wip** | Other branches | `{base}-wip.{sha}` | `wip` | Experimental build from feature branch |

When `commit-convention-enabled: 'true'` blocks a build, the `build-flow-type` output is set to `skip` and `build-skipped` becomes `true`.

For a planned main-branch release candidate, set both `planned-version` and `planned-npm-tag`. The action publishes those values on the main push; a planned publish fails only when every selected registry fails. In monorepo mode, pass the release action's `packages-updated` output as `planned-package-versions` with `planned-npm-tag`; its `{path, version}` entries select and version the planned packages.

### Flow Examples

#### GitHub Release (Production)
```
Event: release
Release Type: Standard Release
Tag: v1.0.0
Version: 1.0.0
NPM Tag: latest
```

#### GitHub Release (Pre-release)
```
Event: release
Release Type: Pre-release
Tag: v1.0.0-beta.1
Version: 1.0.0-beta.1
NPM Tag: beta
```

#### GitHub Release (Pre-release - staging tag)
```
Event: release
Release Type: Pre-release
Tag: v1.2.3-staging.abc1234
Version: 1.2.3-staging.abc1234
NPM Tag: staging
```

> [!WARNING]
> **Avoid using `staging` as a prerelease identifier in GitHub Releases.**
>
> The `staging` npm dist-tag is automatically used by the push-to-main flow (e.g., `1.2.3-staging.abc1234`). If you also create a GitHub Release with a `staging` prerelease identifier (e.g., `v1.2.3-staging.abc1234`), both flows will publish under the same `staging` dist-tag. This means whichever version is published last will overwrite the `staging` tag pointer, and running `npm install mypackage@staging` will resolve to that last-published version instead of the one you might expect.
>
> This won't break anything — both versions remain available by their exact version number (e.g., `npm install mypackage@1.2.3-staging.abc1234`). It only affects which version the `staging` dist-tag shortcut points to. If you want to avoid this overlap, use a different prerelease identifier for your GitHub Releases that doesn't collide with any of the built-in flow tags (`pr`, `dev`, `patch`, `staging`, `wip`).

#### PR to Dev Branch
```
Event: pull_request
Base: dev
Head: feature/new-feature
Version: 1.2.3-pr.abc1234
Tag: pr
```

#### Push to Dev Branch
```
Event: push
Branch: dev
Version: 1.2.3-dev.abc1234
Tag: dev
```

#### PR from Dev to Main
```
Event: pull_request
Base: main
Head: dev
Version: 1.2.3-dev.abc1234
Tag: dev
```

#### Push to Main (Staging)
```
Event: push
Branch: main
Version: 1.2.3-staging.abc1234
Tag: staging
```

#### Patch PR to Main
```
Event: pull_request
Base: main
Head: hotfix/critical-bug
Version: 1.2.3-patch.abc1234
Tag: patch
```

## Inputs

### Registry Configuration

| Input | Description | Default | Required |
|-------|-------------|---------|----------|
| `registry` | Target registry: `npm`, `github`, or `both` | `both` | No |
| `npm-token` | npm access token for legacy token authentication; omitted for OIDC | - | If npm is selected and `npm-auth-method: token` |
| `npm-auth-method` | npm authentication: `token` or `oidc` (Trusted Publishing) | `token` | No |
| `npm-registry-url` | NPM registry URL | `https://registry.npmjs.org` | No |
| `github-token` | GitHub token for GitHub Packages | `${{ github.token }}` | No |
| `github-registry-url` | GitHub Packages registry URL | `https://npm.pkg.github.com` | No |
| `package-scope` | Package scope for GitHub Packages (e.g., `@myorg`). If not provided, uses the repository owner only when the package name in `package.json` is unscoped; if the package name is already scoped, its existing scope is kept | - | No |

### Branch Configuration

| Input | Description | Default | Required |
|-------|-------------|---------|----------|
| `main-branch` | Name of main/production branch | `main` | No |
| `dev-branch` | Name of development branch | `dev` | No |

### Package Configuration

| Input | Description | Default | Required |
|-------|-------------|---------|----------|
| `package-path` | Path to package.json. Relative paths are resolved from the workflow workspace, and repository contents are checked out automatically when needed. | `./package.json` | No |
| `build-script` | NPM script to run before publishing | `build` | No |
| `package-manager` | Package manager to use: `npm`, `yarn`, `pnpm`, `bun`, or `auto` (auto-detects from lockfile) | `auto` | No |
| `version-prefix` | Accepted for backward compatibility but ignored at runtime because npm package versions must remain valid SemVer | - | No |
| `planned-version` | SemVer version to publish for a push to `main`; must be paired with `planned-npm-tag` | - | No |
| `planned-npm-tag` | npm dist-tag to use with `planned-version`; must be paired with `planned-version` | - | No |
| `planned-package-versions` | `packages-updated` JSON from `release-build-flow-action`; in monorepo mode on a push to `main`, each unique `{path, version}` entry is published with `planned-npm-tag` (directory paths and `package.json` paths are accepted; extra release-plan fields are ignored) | - | No |

The publish flow installs dependencies, runs `build-script` when that script exists, and publishes. Run the package tests in the calling workflow's CI before this action. Optional in-action tests for standalone use are tracked in [#51](https://github.com/wgtechlabs/package-build-flow-action/issues/51).

### Commit Convention Gate Configuration

| Input | Description | Default | Required |
|-------|-------------|---------|----------|
| `commit-convention-enabled` | Enable smart build filtering based on commit message conventions | `false` | No |
| `commit-convention` | Commit convention to parse: `clean-commit` or `conventional` | `clean-commit` | No |
| `build-trigger-types` | Comma-separated commit types that should trigger builds. Leave empty to use convention-aware defaults. | - | No |
| `build-skip-types` | Comma-separated commit types that should skip builds. Skip types take priority over trigger types. Leave empty to use convention-aware defaults. | - | No |

### Security Configuration

| Input | Description | Default | Required |
|-------|-------------|---------|----------|
| `audit-enabled` | Enable package-manager-aware security scanning (`npm audit` or `bun audit`) | `true` | No |
| `audit-level` | Minimum severity level: `critical`, `high`, `moderate`, `low` | `high` | No |
| `fail-on-audit` | Fail build if vulnerabilities found | `false` | No |

### PR Comment Configuration

| Input | Description | Default | Required |
|-------|-------------|---------|----------|
| `pr-comment-enabled` | Enable PR comments with installation instructions | `true` | No |
| `pr-comment-template` | Custom PR comment template | - | No |

### Publishing Configuration

| Input | Description | Default | Required |
|-------|-------------|---------|----------|
| `publish-enabled` | Enable publishing to registry | `true` | No |
| `dry-run` | Perform dry run without publishing | `false` | No |
| `access` | Package access level for scoped packages: `public` or `restricted` | `public` | No |

### Bot Detection Configuration

| Input | Description | Default | Required |
|-------|-------------|---------|----------|
| `bot-detection` | Auto-detect bot actors and switch to validation-only mode so build and audit still run while publish is forced to dry-run | `true` | No |

### Monorepo Configuration

| Input | Description | Default | Required |
|-------|-------------|---------|----------|
| `monorepo` | Enable monorepo mode | `false` | No |
| `package-paths` | Comma-separated list of package.json paths (monorepo mode only). Relative paths are resolved from the workflow workspace. Takes priority over workspace-detection. Either this OR workspace-detection with valid workspaces field is required when monorepo is true. | - | Conditional* |
| `workspace-detection` | Auto-detect workspaces from the package.json resolved from `package-path` (default `./package.json`). The root package path is resolved from the workflow workspace. Reads its `workspaces` field and discovers all non-private packages. | `true` | No |
| `changed-only` | Only build/publish packages that changed relative to the event-specific git diff base (monorepo mode only). Uses git diff to detect changes. | `true` | No |
| `dependency-order` | Build packages in dependency order using topological sort (monorepo mode only). Analyzes workspace dependencies and builds packages in the correct order. Works with Bun-only monorepos through the same runtime-aware helper execution used elsewhere in the action. Set to `false` to use discovery order. Has no effect when using explicit `package-paths` without workspace discovery metadata. | `true` | No |

*Required when `monorepo: 'true'` AND (`workspace-detection: 'false'` OR no `workspaces` field in the package.json resolved from `package-path`)

## Outputs

| Output | Description |
|--------|-------------|
| `package-version` | Generated package version (single-package mode) |
| `registry-urls` | Installation commands for each registry (single-package mode) |
| `build-flow-type` | Detected flow type (`release`, `pr`, `dev`, `patch`, `staging`, `wip`, or `skip`). `skip` is returned when the commit convention gate blocks the build. |
| `short-sha` | Short commit SHA (single-package mode) |
| `npm-published` | Whether published to NPM (true/false) (single-package mode) |
| `github-published` | Whether published to GitHub Packages (true/false) (single-package mode) |
| `artifact-published` | Whether publishing succeeded in at least one configured registry (single package or any monorepo package) |
| `audit-completed` | Whether security audit completed (single-package mode) |
| `total-vulnerabilities` | Total vulnerabilities found (single-package mode) |
| `critical-vulnerabilities` | Critical vulnerabilities count (single-package mode) |
| `high-vulnerabilities` | High vulnerabilities count (single-package mode) |
| `bot-detected` | Whether the current actor was detected as a bot and the run switched to validation-only mode |
| `build-results` | JSON array of per-package build results (monorepo mode only) |
| `discovered-packages` | JSON array of discovered packages with name, version, path, and dir. Returns `[]` when workspace detection is not used. |
| `package-count` | Number of discovered publishable packages. Returns `0` when workspace detection is not used. |
| `changed-packages` | JSON array of packages with changes (monorepo mode with changed-only only) |
| `changed-count` | Number of changed packages (monorepo mode with changed-only only) |
| `packages-published` | Comma-separated list of successfully published package names (monorepo mode) |
| `packages-failed` | Comma-separated list of failed package names (monorepo mode) |
| `total-packages` | Total number of packages processed (monorepo mode) |
| `changed-packages-count` | Number of changed packages processed in monorepo mode |
| `commit-type` | Detected commit type from the commit message when the commit convention gate is enabled |
| `build-skip-reason` | Reason the build was skipped by the commit convention gate |
| `build-skipped` | Whether the commit convention gate fully skipped the build |

### Monorepo Build Results Format

When `monorepo: 'true'`, the `build-results` output contains a JSON array:

```json
[
  {
    "name": "@tinyclaw/core",
    "version": "1.0.0-dev.abc1234",
    "result": "success"
  },
  {
    "name": "@tinyclaw/plugin-discord",
    "version": "1.2.0-dev.abc1234",
    "result": "success"
  },
  {
    "name": "@tinyclaw/cli",
    "version": "2.0.0-dev.abc1234",
    "result": "failed",
    "error": "Build failed"
  }
]
```

## Configuration Guide

### Package Manager Selection

The action supports multiple package managers with automatic detection:

#### Auto-Detection (Default)

When `package-manager: 'auto'` (default), the action automatically selects the package manager based on lockfile presence:

1. If `bun.lockb` exists → Uses **Bun** (legacy binary format, Bun < v1.2)
2. If `bun.lock` exists → Uses **Bun** (text-based format, Bun v1.2+)
3. If `pnpm-lock.yaml` exists → Uses **pnpm**
4. If `yarn.lock` exists → Uses **Yarn**
5. If `package-lock.json` exists → Uses **npm**
6. Neither → Falls back to **npm**

This ensures lockfile consistency and preserves backward compatibility. The action checks for `bun.lockb` first to support legacy Bun projects, then checks for `bun.lock` for modern Bun v1.2+ projects. **Note:** If both `bun.lockb` and `bun.lock` exist in a project, `bun.lockb` takes precedence to ensure consistent behavior for projects in transition.

#### Manual Selection

Explicitly specify the package manager:

```yaml
- uses: wgtechlabs/package-build-flow-action@v2
  with:
    package-manager: 'pnpm'  # or 'npm', 'yarn', 'bun'
    npm-token: ${{ secrets.NPM_TOKEN }}
```

#### Package Manager Examples

These examples use token authentication. For OIDC, use the [publishing job example](#npm-trusted-publishing-oidc) and keep your chosen package manager for installation and builds.

##### Bun

For Bun-based projects, you can use a Bun-only workflow:

```yaml
steps:
  - uses: actions/checkout@v4

  - uses: oven-sh/setup-bun@v2
    with:
      bun-version: latest

  - uses: wgtechlabs/package-build-flow-action@v2
    with:
      package-manager: 'bun'  # or 'auto' to detect from bun.lockb or bun.lock
      npm-token: ${{ secrets.NPM_TOKEN }}
      github-token: ${{ secrets.GITHUB_TOKEN }}
```

The action will use Bun for install and build, Bun-compatible helper scripts, Bun audit, and `bun publish` when the Bun path is selected. That same runtime-aware helper path now applies to Bun monorepos, including workspace discovery and dependency ordering, so token-authenticated Bun publishing can run without `actions/setup-node`. OIDC additionally requires Node and the npm CLI for publication transport, as described below.

##### pnpm

For pnpm-based projects:

```yaml
steps:
  - uses: actions/checkout@v4

  - uses: pnpm/action-setup@v2
    with:
      version: 8

  - uses: actions/setup-node@v4
    with:
      node-version: '20'
      cache: 'pnpm'

  - uses: wgtechlabs/package-build-flow-action@v2
    with:
      package-manager: 'pnpm'  # or 'auto' to detect from pnpm-lock.yaml
      npm-token: ${{ secrets.NPM_TOKEN }}
      github-token: ${{ secrets.GITHUB_TOKEN }}
```

##### Yarn

For Yarn-based projects:

```yaml
steps:
  - uses: actions/checkout@v4

  - uses: actions/setup-node@v4
    with:
      node-version: '20'
      cache: 'yarn'

  - uses: wgtechlabs/package-build-flow-action@v2
    with:
      package-manager: 'yarn'  # or 'auto' to detect from yarn.lock
      npm-token: ${{ secrets.NPM_TOKEN }}
      github-token: ${{ secrets.GITHUB_TOKEN }}
```

**Note:** Publishing and auditing are package-manager-aware. Bun projects use Bun-native helpers (`bun audit`, `bun publish`, and Bun to run JS helper scripts), while npm/pnpm/yarn projects continue to use the existing npm-based publish/audit behavior. Registry configuration uses `.npmrc`. Each token-authenticated Bun publish also receives the selected registry token through process-scoped `BUN_CONFIG_TOKEN` and `NPM_CONFIG_TOKEN`, including dual-registry and monorepo publishing. OIDC uses the npm CLI only for npm publication; Bun remains the build toolchain and GitHub Packages keeps its separate credential.

### npm Trusted Publishing (OIDC)

Choose `npm-auth-method: oidc` for fully automatic npm publication. GitHub issues an OIDC identity token for the workflow; npm validates the configured trust and exchanges it for a short-lived publishing credential. No `npm-token` is required. Existing consumers keep `token` authentication by default.

> [!IMPORTANT]
> OIDC support is not included in `v2.2.0`. The example below pins an implementation commit containing OIDC and its safety fixes; use a released version or immutable commit containing these changes. Adding `npm-auth-method` to an older action does not enable OIDC.

#### Set up the npm package

Before the first OIDC run:

1. Ensure the npm package exists. A first release must be [published once before configuring trust](#first-publication-for-a-new-package).
2. In the package's npm settings, add a GitHub Actions trusted publisher matching the owning GitHub organization/user, repository, and **calling workflow filename**. The environment must match the publishing job if one is configured.
3. Explicitly permit **`npm publish`** in the trusted publisher's allowed actions. Stage-only permissions require a maintainer approval for every version and do not permit unattended direct publication.
4. Use GitHub-hosted runners, grant `id-token: write` to the publishing job, and install Node 22.14.0 or later with npm 11.5.1 or later. Pin the runtime and npm version for your workflow.

Use only the workflow filename, such as `build.yml`, in npm's settings. The package's `repository.url` must identify the GitHub repository running the workflow. Configure trust separately for each package in a monorepo.

#### Configure the publishing job

For example, a Bun project can use:

```yaml
permissions:
  contents: read
  id-token: write
  packages: write

jobs:
  publish:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v6.0.3
      - uses: actions/setup-node@v4
        with:
          node-version: '24.21.0'
      - run: npm install --global npm@11.21.0
      - uses: oven-sh/setup-bun@v2
        with:
          bun-version: '1.3.10'
      - uses: wgtechlabs/package-build-flow-action@556260d415da349a2b8d47e6c0c001424abe009d # OIDC and safety fixes; see availability note
        with:
          package-manager: bun
          registry: both
          npm-auth-method: oidc
          github-token: ${{ github.token }}
```

Add your existing release triggers and version-planning inputs to this job. Bun handles installation, build, and packing; the npm CLI publishes the archive using its native OIDC exchange. GitHub Packages still uses its own GitHub token. The OIDC publishing process isolates npm configuration and clears long-lived npm authentication inputs so an OIDC failure cannot fall back to a saved npm token.

In OIDC mode, npm's lifecycle runner executes `prepublishOnly` before packing and `publish`/`postpublish` after a successful upload. Each event runs once unless npm's `ignore-scripts` setting disables these hooks; the action reads that setting before replacing the project's registry configuration. A failing `prepublishOnly` blocks publication. Bun's `ignoreScripts` configuration continues to govern Bun installation and packing, but does not disable these npm-managed publish hooks. If a hook fails after npm accepts the version, the action fails while `npm-published` and `artifact-published` remain `true`; inspect the registry before retrying that version. Monorepo results likewise retain the successful upload and report the hook failure.

The action stores original workspace and package `.npmrc` files outside the package tree and restores them during cleanup. It does not create `.npmrc.backup` files inside archives. This configuration handling applies to both authentication modes.

Reusable workflows need the permission in both the caller and publishing workflow, and the wrapper must forward `npm-auth-method`. npm validates the caller's filename, not the library workflow's filename. This primitive update does not itself upgrade existing Build Flow pins or consumer permissions.

#### Migrate an existing token-based workflow

1. Configure npm trust and use an action version containing this feature.
2. Add the runtime and permissions from the example, set `npm-auth-method: oidc`, and remove `npm-token` and publishing-only npm token environment variables from the publishing step. Keep `registry: both` and `github-token` when publishing to both registries.
3. Publish the next intended version and verify `npm-published: true`. For dual publishing, also verify `github-published: true`; one registry succeeding does not prove the other succeeded.
4. After verifying OIDC, remove or revoke npm publishing credentials that are no longer used. Check other consumers before deleting a shared secret.

| Operation | Authentication in OIDC mode |
|-----------|-----------------------------|
| Publish to npm | GitHub Actions OIDC; omit `npm-token` |
| Publish to GitHub Packages | `github-token` with `packages: write` |
| Install private dependencies | Separate registry read credentials, if needed; publishing OIDC does not authorize installation |

Dry runs, bot validation, and `publish-enabled: false` do not request an OIDC token or publish. A successful real publication keeps the existing `npm-published` and `artifact-published` output contract. Consumers publishing to both registries must still require successful publication in **both** before creating their release.

Keep account 2FA enabled. npm's “Require two-factor authentication and disallow tokens” package setting is compatible with a trusted publisher allowed to publish directly. See [npm Trusted Publishing](https://docs.npmjs.com/trusted-publishers/) for provider configuration and [first-release staging](https://docs.npmjs.com/staged-publishing/) for the optional one-time bootstrap.

#### First publication for a new package

npm requires an existing package before [configuring trust](https://docs.npmjs.com/cli/v11/commands/npm-trust/). Build and review the initial package archive, then publish it once from a maintainer's terminal using npm login and interactive 2FA. Replace the example archive path with your reviewed file:

```sh
npm login --registry=https://registry.npmjs.org
npm publish ./path/to/reviewed-package.tgz --access public --registry=https://registry.npmjs.org
```

Confirm the intended version is available, then configure trust and use OIDC for subsequent versions. Subsequent releases need no manual npm approval when the trusted publisher allows `npm publish`. The initial version is already published, so do not retry it as a new OIDC release. A one-time staged publication followed by maintainer approval is another bootstrap option; do not directly publish a version while its stage is pending.

This action implements direct publication, not `npm stage publish` or approval polling. A stage-only trusted publisher requires an approval-based workflow and cannot provide unattended direct releases.

### NPM Registry Setup (Token Authentication)

Use this mode for existing token-based consumers. Prefer [Trusted Publishing](#npm-trusted-publishing-oidc) for unattended npm releases from GitHub-hosted runners. A stage-only token cannot be used for this action's direct publishing command; interactive 2FA challenges also prevent unattended token publishing.

1. Create an NPM access token at https://www.npmjs.com/settings/tokens
2. Add the token as a repository secret: `NPM_TOKEN`
3. Configure the action:

```yaml
- uses: wgtechlabs/package-build-flow-action@v2
  with:
    registry: 'npm'
    npm-token: ${{ secrets.NPM_TOKEN }}
```

#### Scoped Package Access

When publishing scoped packages (e.g., `@org/package-name`) to NPM, the action defaults to `--access public` to avoid 402 payment errors. Scoped packages are private by default on npm, but most open-source packages should be public.

**Default Behavior (Public Access):**

```yaml
- uses: wgtechlabs/package-build-flow-action@v2
  with:
    registry: 'npm'
    npm-token: ${{ secrets.NPM_TOKEN }}
    # access: 'public' is the default - scoped packages will be public
```

**Private Package Publishing (Requires Paid NPM Plan):**

If you have a paid NPM plan and want to publish private scoped packages:

```yaml
- uses: wgtechlabs/package-build-flow-action@v2
  with:
    registry: 'npm'
    npm-token: ${{ secrets.NPM_TOKEN }}
    access: 'restricted'  # Publishes as private package
```

**Alternative: Use publishConfig in package.json**

You can also set the access level in your `package.json`:

```json
{
  "name": "@myorg/my-package",
  "publishConfig": {
    "access": "public"
  }
}
```

The action's `access` input will override `publishConfig` if both are specified.

### GitHub Packages Setup

GitHub Packages requires all packages to be scoped (e.g., `@owner/package-name`). The action provides **automatic scope detection** to make this seamless:

#### 🎯 Automatic Scope Detection

The action determines the GitHub Packages scope using this behavior:

1. **Existing scope in package.json** → Keeps the package's current scope
2. **Explicit scope from `package-scope` input** → Uses the provided scope when the package name is unscoped
3. **Repository owner** → **Automatically uses `@{repository-owner}`** when the package name is unscoped and `package-scope` is not provided ✨

This means **most users don't need to configure anything** - the action will automatically scope packages using your repository owner!

#### Scoping Outcomes

| Your package.json | package-scope Input | GitHub Packages Publishes As |
|-------------------|---------------------|------------------------------|
| `"name": "mypackage"` | _(empty)_ | `@owner/mypackage` ✨ Auto-scoped! |
| `"name": "mypackage"` | `@custom` | `@custom/mypackage` |
| `"name": "@org/mypackage"` | _(any)_ | `@org/mypackage` |

#### Basic Setup (Zero Configuration)

For most cases, you don't need to provide `package-scope`:

```yaml
- uses: wgtechlabs/package-build-flow-action@v2
  with:
    registry: 'github'
    github-token: ${{ secrets.GITHUB_TOKEN }}
    # package-scope not needed - auto-scoped as @{owner}!
```

#### Custom Scope (Optional)

If you want to use a different scope than the repository owner:

```yaml
- uses: wgtechlabs/package-build-flow-action@v2
  with:
    registry: 'github'
    github-token: ${{ secrets.GITHUB_TOKEN }}
    package-scope: '@myorg'
```

### Dual Registry Publishing

Publish to both NPM and GitHub Packages. GitHub Packages will use auto-scoping if needed. For OIDC, use the [dual-registry publishing job](#npm-trusted-publishing-oidc) above; GitHub Packages still needs its own token. These examples use token authentication:

```yaml
- uses: wgtechlabs/package-build-flow-action@v2
  with:
    registry: 'both'
    npm-token: ${{ secrets.NPM_TOKEN }}
    github-token: ${{ secrets.GITHUB_TOKEN }}
    # package-scope optional - auto-scoped for GitHub Packages
```

Or with custom scope:

```yaml
- uses: wgtechlabs/package-build-flow-action@v2
  with:
    registry: 'both'
    npm-token: ${{ secrets.NPM_TOKEN }}
    github-token: ${{ secrets.GITHUB_TOKEN }}
    package-scope: '@myorg'  # Use custom scope
```

## Versioning Strategy

### SemVer Compliance

All versions follow Semantic Versioning (SemVer) format: `MAJOR.MINOR.PATCH[-prerelease]`

- **Base Version**: Read from package.json
- **Pre-release Suffix**: Automatically added based on flow type
- **Dist-tags**: Used to hide pre-releases from `npm install` defaults

`version-prefix` is still accepted as an input for backward compatibility, but it is ignored because prefixes like `v1.2.3` are not valid npm package versions.

### Dist-tag Strategy

Pre-release versions use non-latest dist-tags to prevent accidental installation:

```bash
# Latest production version (no tag needed)
npm install mypackage

# Pre-release versions require explicit tag or version
npm install mypackage@dev
npm install mypackage@1.2.3-dev.abc1234

# Production releases use 'latest' tag (default)
npm install mypackage@latest
```

### Version Increment Rules

- **PR to dev**: Uses base version with `-pr.{sha}` suffix
- **Dev branch**: Uses base version with `-dev.{sha}` suffix
- **Patch PR**: Uses base version with `-patch.{sha}` suffix
- **Staging (main)**: Uses base version with `-staging.{sha}` suffix

## Security Scanning

The action includes built-in package-manager-aware security scanning:

```yaml
- uses: wgtechlabs/package-build-flow-action@v2
  with:
    audit-enabled: 'true'
    audit-level: 'high'
    fail-on-audit: 'true'
```

Audit results are:
- Displayed in action logs
- Included in PR comments
- Available as action outputs
- Optionally fail the build

## PR Comments

Automatic PR comments include:

- 📦 Package information (name, version, dist-tag)
- 📥 Installation instructions for each registry
- 🏷️ Dist-tag shortcuts
- 🔒 Security audit results (if enabled)
- 🔗 Links to registry pages

### Custom Comment Template

Create a custom PR comment format:

```yaml
- uses: wgtechlabs/package-build-flow-action@v2
  with:
    pr-comment-template: |
      ## Build Complete
      
      Version: {PACKAGE_VERSION}
      Flow: {BUILD_FLOW}
      
      Install: {NPM_INSTALL}
      
      {AUDIT_RESULTS}
```

Template variables:
- `{BUILD_FLOW}`: Flow type
- `{PACKAGE_VERSION}`: Generated version
- `{NPM_INSTALL}`: NPM install command
- `{GITHUB_INSTALL}`: GitHub Packages install command
- `{AUDIT_RESULTS}`: Security audit summary

## Advanced Examples

### Full-Featured Workflow

```yaml
name: Advanced Build and Publish

on:
  pull_request:
    branches: [main, dev]
  push:
    branches: [main, dev]

jobs:
  build:
    runs-on: ubuntu-latest
    permissions:
      contents: read
      packages: write
      pull-requests: write
    
    steps:
      - uses: actions/checkout@v4
      
      - uses: actions/setup-node@v4
        with:
          node-version: '20'
      
      - uses: wgtechlabs/package-build-flow-action@v2
        id: build
        with:
          # Registries
          registry: 'both'
          npm-token: ${{ secrets.NPM_TOKEN }}
          github-token: ${{ secrets.GITHUB_TOKEN }}
          package-scope: '@myorg'
          
          # Branches
          main-branch: 'main'
          dev-branch: 'dev'
          
          # Package
          package-path: './package.json'
          build-script: 'build'
          
          # Security
          audit-enabled: 'true'
          audit-level: 'high'
          fail-on-audit: 'false'
          
          # PR Comments
          pr-comment-enabled: 'true'
      
      - name: Display Results
        run: |
          echo "Version: ${{ steps.build.outputs.package-version }}"
          echo "Flow Type: ${{ steps.build.outputs.build-flow-type }}"
          echo "NPM Published: ${{ steps.build.outputs.npm-published }}"
          echo "GitHub Published: ${{ steps.build.outputs.github-published }}"
```

### Production Release Workflow

The action automatically detects GitHub release events and publishes packages with the correct version from the release tag. No manual version updates needed!

```yaml
name: Production Release

on:
  release:
    types: [published]

jobs:
  release:
    runs-on: ubuntu-latest
    permissions:
      contents: read
      packages: write
    
    steps:
      - uses: actions/checkout@v4
      
      - uses: actions/setup-node@v4
        with:
          node-version: '20'
      
      # No manual version update needed - automatically uses release tag!
      - uses: wgtechlabs/package-build-flow-action@v2
        with:
          registry: 'both'
          npm-token: ${{ secrets.NPM_TOKEN }}
          github-token: ${{ secrets.GITHUB_TOKEN }}
          package-scope: '@myorg'
          audit-enabled: 'true'
          fail-on-audit: 'true'
```

**How it works:**
- **Standard Release (v1.0.0)**: Publishes `1.0.0` with `latest` npm tag
- **Pre-release (v1.0.0-beta.1)**: Publishes `1.0.0-beta.1` with `beta` npm tag
- **Staging Release (v1.2.3-staging.abc1234)**: Publishes `1.2.3-staging.abc1234` with `staging` npm tag

### Dry Run Mode

Test the action without publishing:

```yaml
- uses: wgtechlabs/package-build-flow-action@v2
  with:
    dry-run: 'true'
    npm-token: ${{ secrets.NPM_TOKEN }}
```

### Commit Convention Gate

When enabled, the action inspects the PR title or latest commit subject and can skip the build entirely for commit types that are not build-relevant.

```yaml
- uses: wgtechlabs/package-build-flow-action@v2
  with:
    commit-convention-enabled: 'true'
    commit-convention: 'clean-commit'
    # Optional overrides:
    # build-trigger-types: 'new,update,fix,security'
    # build-skip-types: 'docs,test,release'
```

Default behavior:

- `clean-commit` defaults to triggering on `new, feat, add, fix, bugfix, update, refactor, perf, security, remove, delete, setup, chore`
- `clean-commit` defaults to skipping on `docs, test, release, style, ci, build`
- `conventional` defaults to triggering on `feat, fix, perf, refactor, revert, security`
- `conventional` defaults to skipping on `docs, test, style, ci, build, chore`

For `clean-commit`, the action intentionally accepts a broader parser vocabulary than the canonical nine Clean Commit types so teams can support common aliases and legacy commit types in CI. The repository convention itself still defines the canonical types as `new`, `update`, `remove`, `security`, `setup`, `chore`, `test`, `docs`, and `release`.

When the gate skips a build:

- `build-flow-type` is `skip`
- `build-skipped` is `true`
- `build-skip-reason` explains why the build did not run
- `commit-type` contains the parsed commit type when one was detected

### Bot Detection Fallback

When `bot-detection: 'true'` (default), the action detects automation actors such as `dependabot[bot]`, `renovate[bot]`, and any actor that ends with `[bot]`.

Instead of failing because publish secrets are unavailable, the action automatically switches to validation-only mode:

- Build still runs
- Security audit still runs
- Publish is forced to dry-run
- Missing publish-only tokens are not required; any supplied registry credentials remain available for private dependency reads
- Both publish outputs remain `false`
- The `bot-detected` output is set to `true`

If a validation build installs private dependencies, provide a credential with read access to those packages. Validation-only mode skips publish-token checks, but it does not grant registry access.

```yaml
- uses: wgtechlabs/package-build-flow-action@v2
  with:
    registry: 'github'
    github-token: ${{ secrets.GITHUB_TOKEN }}
    bot-detection: 'true'
```

Disable it only if you intentionally handle bot actors in your workflow logic:

```yaml
- uses: wgtechlabs/package-build-flow-action@v2
  with:
    registry: 'both'
    npm-token: ${{ secrets.NPM_TOKEN }}
    github-token: ${{ secrets.GITHUB_TOKEN }}
    bot-detection: 'false'
```

### Monorepo Support

Process multiple packages in a monorepo with independent versioning.

#### Automatic Workspace Discovery

The action can automatically discover packages from your workspace configuration:

```yaml
name: Monorepo Build and Publish

on:
  push:
    branches: [main, dev]
  pull_request:
    branches: [main, dev]

jobs:
  build-monorepo:
    runs-on: ubuntu-latest
    permissions:
      contents: read
      packages: write
    
    steps:
      - uses: actions/checkout@v4
      
      - uses: actions/setup-node@v4
        with:
          node-version: '20'
      
      - name: Build and Publish Multiple Packages
        id: build
        uses: wgtechlabs/package-build-flow-action@v2
        with:
          # Enable monorepo mode
          monorepo: 'true'
          
          # Auto-discover packages from workspaces (default: true)
          # No package-paths needed!
          
          # Registry configuration
          registry: 'both'
          npm-token: ${{ secrets.NPM_TOKEN }}
          github-token: ${{ secrets.GITHUB_TOKEN }}
      
      - name: Display Discovered Packages
        run: |
          echo "Discovered ${{ steps.build.outputs.package-count }} packages:"
          echo '${{ steps.build.outputs.discovered-packages }}' | jq '.'
      
      - name: Display Build Results
        run: |
          echo "Build Results:"
          echo '${{ steps.build.outputs.build-results }}' | jq '.'
```

**Root package.json with workspaces:**
```json
{
  "name": "my-monorepo",
  "private": true,
  "workspaces": [
    "core",
    "apps/*",
    "plugins/*"
  ]
}
```

The action will:
- Read the `workspaces` field from root `package.json`
- Resolve glob patterns like `apps/*` and `plugins/*`
- Skip packages with `"private": true`
- Process all discovered publishable packages

#### Manual Package List

You can also explicitly specify packages (takes priority over workspace detection):

```yaml
name: Monorepo Build and Publish

on:
  push:
    branches: [main, dev]
  pull_request:
    branches: [main, dev]

jobs:
  build-monorepo:
    runs-on: ubuntu-latest
    permissions:
      contents: read
      packages: write
    
    steps:
      - uses: actions/checkout@v4
      
      - uses: actions/setup-node@v4
        with:
          node-version: '20'
      
      - name: Build and Publish Multiple Packages
        id: build
        uses: wgtechlabs/package-build-flow-action@v2
        with:
          # Enable monorepo mode
          monorepo: 'true'
          
          # List all packages (comma-separated)
          package-paths: 'core/package.json,plugins/plugin-discord/package.json,apps/cli/package.json'

          # Note: dependency-order has no effect in this explicit package-paths mode
          # unless workspace metadata is also available through workspace discovery.
          
          # Registry configuration
          registry: 'both'
          npm-token: ${{ secrets.NPM_TOKEN }}
          github-token: ${{ secrets.GITHUB_TOKEN }}
      
      - name: Display Build Results
        run: |
          echo "Build Results:"
          echo '${{ steps.build.outputs.build-results }}' | jq '.'
```

**Key Features:**
- Each package gets its own version based on its `package.json`
- Packages are processed sequentially
- If one package fails, remaining packages still attempt to build/publish
- Returns JSON array with per-package results
- Works with `dry-run` and `publish-enabled: false`
- Supports both workspace auto-discovery and explicit package lists
- Automatically resolves `workspace:*` protocol dependencies before publishing

#### Automatic Change Detection

By default, the action detects which packages changed and only builds/publishes those packages:

```yaml
- name: Build and Publish Changed Packages
  uses: wgtechlabs/package-build-flow-action@v2
  with:
    monorepo: 'true'
    # changed-only: 'true' (default - only build changed packages)
    npm-token: ${{ secrets.NPM_TOKEN }}
    github-token: ${{ secrets.GITHUB_TOKEN }}
```

**How it works:**
- **Pull Request**: Compares against PR base branch to detect changed files
- **Push**: Compares against previous commit (`HEAD~1`)
- **Release**: Compares against previous git tag
- Maps changed files to their owning workspace package
- Root config files (`package.json`, `tsconfig.json`, lockfiles) mark ALL packages as changed
- Automatically handles shallow clones by fetching necessary history
- Falls back to building all packages if git diff fails (safe default)

**Example output:**
```json
{
  "changed-packages": [
    {"name": "@tinyclaw/core", "path": "core/package.json"}
  ],
  "changed-count": 1
}
```

**To disable change detection and always build all packages:**
```yaml
- name: Build All Packages
  uses: wgtechlabs/package-build-flow-action@v2
  with:
    monorepo: 'true'
    changed-only: 'false'  # Disable change detection
    npm-token: ${{ secrets.NPM_TOKEN }}
```

**Benefits:**
- ⚡ Faster CI/CD - skip unchanged packages
- 💰 Reduced CI costs - fewer builds
- 🎯 No manual changesets needed - automatic detection
- 🔒 Safe fallbacks - builds all packages if detection fails

**Example Output:**
```json
[
  {
    "name": "@tinyclaw/core",
    "version": "1.0.0-dev.abc1234",
    "result": "success"
  },
  {
    "name": "@tinyclaw/plugin-discord",
    "version": "1.2.0-dev.abc1234",
    "result": "success"
  }
]
```

#### Dependency-Aware Build Ordering

The action automatically orders packages based on their workspace dependencies using topological sort when workspace metadata is available. This ensures dependencies are built before their dependents.

**Requirements:**
- Requires `workspace-detection: 'true'` (default) with valid workspace packages discovered
- When using explicit `package-paths` without workspace discovery, ordering is not available

**Example:**
```yaml
- name: Build Packages in Dependency Order
  uses: wgtechlabs/package-build-flow-action@v2
  with:
    monorepo: 'true'
    # dependency-order: 'true' (default - build in dependency order)
    npm-token: ${{ secrets.NPM_TOKEN }}
```

**How it works:**
- Analyzes `dependencies`, `peerDependencies`, and `devDependencies` in each package.json
- Filters to only workspace-internal dependencies (ignores external npm packages)
- Performs topological sort using Kahn's algorithm
- Builds packages in the correct order (dependencies before dependents)
- Detects and reports circular dependencies with clear error messages
- Supports `workspace:*` protocol and standard version ranges

**Example dependency graph:**
```
@tinyclaw/core           → no workspace deps
@tinyclaw/plugin-discord → depends on @tinyclaw/core
@tinyclaw/plugin-slack   → depends on @tinyclaw/core
tinyclaw (CLI)           → depends on @tinyclaw/core, @tinyclaw/plugin-discord, @tinyclaw/plugin-slack
```

**Build order output:**
```
📋 Build order:
  1. @tinyclaw/core (no workspace deps)
  2. @tinyclaw/plugin-discord (depends on: @tinyclaw/core)
  3. @tinyclaw/plugin-slack (depends on: @tinyclaw/core)
  4. tinyclaw (depends on: @tinyclaw/core, @tinyclaw/plugin-discord, @tinyclaw/plugin-slack)
```

**Circular dependency detection:**
If circular dependencies are found, the build fails with a clear error:
```
❌ Circular dependency detected among: @tinyclaw/plugin-a, @tinyclaw/plugin-b

Dependency graph for these packages:
  @tinyclaw/plugin-a → @tinyclaw/plugin-b
  @tinyclaw/plugin-b → @tinyclaw/plugin-a
```

**To disable dependency ordering and use discovery order:**
```yaml
- name: Build in Discovery Order
  uses: wgtechlabs/package-build-flow-action@v2
  with:
    monorepo: 'true'
    dependency-order: 'false'  # Disable dependency ordering
    npm-token: ${{ secrets.NPM_TOKEN }}
```

**Benefits:**
- 🔗 Correct build order - dependencies built before dependents
- 🚀 Reliable monorepo builds - no dependency resolution failures
- 🔍 Early error detection - circular dependencies caught immediately
- 💎 Works with complex dependency graphs including diamond dependencies

#### Workspace Protocol Resolution

The action automatically resolves `workspace:*` protocol dependencies to actual semver versions before publishing to npm. This ensures that published packages are installable from the registry, as `workspace:*` is not a valid semver range on npm.

**Supported workspace protocols:**
- `workspace:*` → resolves to exact version (e.g., `1.2.3`)
- `workspace:^` → resolves to caret range (e.g., `^1.2.3`)
- `workspace:~` → resolves to tilde range (e.g., `~1.2.3`)
- `workspace:^1.0.0` → strips prefix, keeps range (e.g., `^1.0.0`)

**Example package.json before resolution:**
```json
{
  "name": "@myorg/app",
  "version": "2.0.0",
  "dependencies": {
    "@myorg/core": "workspace:*",
    "@myorg/utils": "workspace:^"
  },
  "peerDependencies": {
    "@myorg/core": "workspace:~"
  }
}
```

**After resolution (when @myorg/core is v1.2.3 and @myorg/utils is v3.4.5):**
```json
{
  "name": "@myorg/app",
  "version": "2.0.0",
  "dependencies": {
    "@myorg/core": "1.2.3",
    "@myorg/utils": "^3.4.5"
  },
  "peerDependencies": {
    "@myorg/core": "~1.2.3"
  }
}
```

**How it works:**
- Automatically detects workspace protocol dependencies in dependencies, devDependencies, and peerDependencies
- Looks up actual versions from discovered workspace packages
- Resolves versions before publishing with the selected package manager
- Restores original `package.json` after publishing
- Works with pnpm, Yarn Berry, and Bun workspace protocols

**Benefits:**
- ✅ Published packages are installable from the registry
- 🔄 Automatic resolution - no manual version updates needed
- 🛡️ Original workspace protocols preserved in source control
- 📦 Compatible with pnpm, Yarn Berry, and Bun workspaces

**Discovered Packages Output:**
```json
[
  {
    "name": "@tinyclaw/core",
    "version": "1.0.0",
    "path": "core/package.json",
    "dir": "core"
  },
  {
    "name": "@tinyclaw/plugin-discord",
    "version": "1.2.0",
    "path": "plugins/plugin-discord/package.json",
    "dir": "plugins/plugin-discord"
  }
]
```

## Troubleshooting

### Package Not Published

**Issue**: Package doesn't appear on the registry

**Solutions**:
- Check the selected authentication mode and its [setup requirements](#npm-trusted-publishing-oidc)
- Verify package name is not already taken
- For GitHub Packages, ensure package name is scoped
- Check action logs for error messages

### Authentication Failed

Check the mode and registry that failed before changing credentials:

| Failure | What to check |
|---------|---------------|
| Unknown `npm-auth-method` input or unexpected `NPM_TOKEN` requirement | Upgrade the action and any reusable-workflow wrapper; an older pin cannot enable OIDC |
| OIDC runner or permission error | Use a GitHub-hosted runner and grant `id-token: write` in both caller and publishing workflow |
| OIDC runtime error | Install Node >=22.14.0 and npm >=11.5.1 in the publishing job, even when Bun builds the package |
| npm authentication or trust mismatch | Match the owner, repository, caller filename, and optional environment in npm settings; check `repository.url` and that the package exists |
| Direct publication denied or staging required | Enable `npm publish` for the trusted publisher; stage-only access requires a separate approval workflow |
| Insecure registry URL rejected | Use HTTPS for the npm registry; HTTP is accepted only for local loopback tests |
| GitHub Packages returns 401/403 | Check `github-token`, `packages: write`, and package access; npm OIDC does not authenticate GitHub Packages |
| Token mode requests 2FA or rejects a token | Check token expiry, scope, and npm publishing policy; migrate to OIDC for unattended publication |

OIDC mode intentionally fails when trust authentication fails, even if a legacy npm token exists. Fix the trust configuration instead of adding a fallback secret. npm does not validate all settings when saving them; a successful publication is the end-to-end verification. See [npm's troubleshooting guidance](https://docs.npmjs.com/trusted-publishers/#troubleshooting).

### Version Already Exists

**Issue**: Cannot publish version that already exists

**Solutions**:
- The action generates unique versions with commit SHA
- If still failing, check if version was manually published
- Verify flow detection is working correctly

### GitHub Packages Scope Issues

**Issue**: Package name must be scoped

**Solutions**:
- Set `package-scope` input: `@myorg`
- Or update package.json name to include scope: `@myorg/package-name`
- Ensure scope matches your GitHub organization

### Security Audit Failures

**Issue**: Build fails due to vulnerabilities

**Solutions**:
- Set `fail-on-audit: 'false'` to continue despite vulnerabilities
- Update dependencies to fix vulnerabilities
- Adjust `audit-level` to be less strict
- Review audit output in action logs

### PR Comments Not Appearing

**Issue**: No comments on pull requests

**Solutions**:
- Ensure `pull-requests: write` permission is granted
- Check `pr-comment-enabled` is set to `'true'`
- Verify `github-token` has correct permissions
- Only works on pull_request events

## Examples

See the [examples](./examples) directory for complete workflow examples:

- [basic-workflow.yml](./examples/basic-workflow.yml) - Simple workflow example
- [advanced-workflow.yml](./examples/advanced-workflow.yml) - Full-featured workflow
- [release-workflow.yml](./examples/release-workflow.yml) - Production release workflow
- [monorepo-workflow.yml](./examples/monorepo-workflow.yml) - Monorepo multi-package workflow

## Contributing

Contributions are welcome! Please read our [Contributing Guidelines](CONTRIBUTING.md) before submitting a Pull Request.

This repository follows the [Clean Commit](https://github.com/wgtechlabs/clean-commit) convention with emoji-based commit messages. See [CONTRIBUTING.md](CONTRIBUTING.md) for details.

## License

MIT License - see [LICENSE](LICENSE) file for details.

## Support

- 📖 [Documentation](https://github.com/wgtechlabs/package-build-flow-action)
- 🐛 [Issue Tracker](https://github.com/wgtechlabs/package-build-flow-action/issues)
- 💬 [Discussions](https://github.com/wgtechlabs/package-build-flow-action/discussions)

## Related Actions

- [Container Build Flow Action](https://github.com/wgtechlabs/container-build-flow-action) - Similar action for container images

---

Made with ❤️ by [WG Technology Labs](https://github.com/wgtechlabs)
