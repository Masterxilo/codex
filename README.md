# my-codex

This personal fork of [OpenAI Codex](https://github.com/openai/codex) combines two optional changes to the full-screen terminal interface. The default branch, `my-codex`, tracks development on `main`. For everyday use, build [`my-codex-release`](https://github.com/Masterxilo/codex/tree/my-codex-release). The `my-codex` launcher runs the local build alongside the official `codex` command.

The Windows and Ubuntu checkouts each live at `~/code/codex` in their respective home directories. Ubuntu runs under Windows Subsystem for Linux (WSL). Both use [Masterxilo/codex](https://github.com/Masterxilo/codex) as `origin` and [openai/codex](https://github.com/openai/codex) as `upstream`.

```text
upstream/main --> main
                   |-- tui/preserve-scroll-on-submit -- PR #1 --+
                   |-- tui/collapse-subagent-activity - PR #2 --+--> my-codex
                   +-- my-codex-customizations -----------------+

upstream stable tag + the same three changes ------------------> my-codex-release
```

## Keeping the fork current

Give each upstream-compatible proposal its own branch and pull request against this fork’s `main`. Keep fork-only changes, including this README and the launchers, on `my-codex-customizations` and never submit them upstream.

1. Fast-forward local `main` to the chosen commit on `upstream/main`. Rebase every proposal and `my-codex-customizations` onto that same commit.
2. Keep **one self-contained commit per source branch**. Fold all later edits, compatibility fixes and conflict resolutions into that commit.
3. Rebuild `my-codex` from `main` with one copy per proposal and one for customizations, currently **three commits**. Record each source commit ID. Use no merge commits and keep the original pull request commits out of the history so the reviews stay open.
4. For each new [stable release](https://github.com/openai/codex/releases/latest), replay the same three changes onto its official tag as `my-codex-release`. Keep any compatibility fixes in the corresponding copy. Run [`cargo update --workspace`](https://github.com/openai/codex/blob/rust-v0.180.0/.github/actions/build-bazel-release/action.yml#L20-L24) in `codex-rs` and include the reviewed workspace version changes to `Cargo.lock` in the release customization commit.
5. Verify both builds against the tested changes and check the remote tips. Publish atomically with an explicit `--force-with-lease` for each rewritten branch. Never force-push `main`.

**Stop before publishing** if upstream rewrites history or compatibility requires substantial rework. Keep all published branches at the last working revision. Tell the fork owner what changed, how much work the update needs and what decision is required.

## Optional settings

| Option | Behavior | Details |
| --- | --- | --- |
| `preserve_scroll_on_submit` | Keep the top row in view when sending a prompt or queueing input. A command such as `/model` can still jump to the end when it runs. | [PR #1](https://github.com/Masterxilo/codex/pull/1) · [Issue](https://github.com/openai/codex/issues/62414) · [Demo](https://github.com/openai/codex/issues/62414#issuecomment-7997457262) |
| `collapse_subagent_activity` | Fold routine subagent updates into an expandable summary. Requires `collapse_turn_details`. | [PR #2](https://github.com/Masterxilo/codex/pull/2) · [Issue](https://github.com/openai/codex/issues/62999) · [Demo](https://github.com/openai/codex/issues/62999#issuecomment-7997468222) |

Both options default to `false`. The launchers select `--profile my-codex`. To enable both options, copy [`my-codex.config.toml`](./my-codex.config.toml) to each Codex home directory (`~/.codex` by default, or `CODEX_HOME` if set). If the file already exists, merge the settings below into it. The profile inherits all other settings from `config.toml`.

```toml
[tui]
fullscreen_transcript = true
collapse_turn_details = true
preserve_scroll_on_submit = true
collapse_subagent_activity = true
```

Both options use the full-screen transcript. Subagent folding builds on `collapse_turn_details`, introduced in [Codex 0.169.0](https://github.com/openai/codex/releases/tag/rust-v0.169.0), and requires it to be enabled.

## Build and run

Development builds report `0.0.0`, which [can affect model availability](https://github.com/openai/codex/issues/55658#issuecomment-6391998081). The release branch inherits the version from the official tag, currently [`rust-v0.180.0`](https://github.com/openai/codex/releases/tag/rust-v0.180.0). The lockfile is already updated for `--locked` builds.

In a fresh clone, select the release branch and record the exact fork revision before building. The version number alone cannot distinguish the fork from the official release.

```text
git switch my-codex-release
git rev-parse HEAD
```

Install the [build prerequisites](./docs/install.md#build-from-source), then run the command for your platform from `codex-rs`.

**Windows PowerShell**

```powershell
cargo build --release --locked --package codex-cli --bin codex `
  --package codex-code-mode-host --bin codex-code-mode-host `
  --package codex-windows-sandbox --bin codex-command-runner --bin codex-windows-sandbox-setup
```

**Ubuntu on WSL**

```bash
cargo build --release --locked --package codex-cli --bin codex \
  --package codex-code-mode-host --bin codex-code-mode-host \
  --package codex-bwrap --bin bwrap
```

Return to the checkout root and start an interactive session with `./my-codex.ps1` in PowerShell or `./my-codex` in Ubuntu. The launchers use the binary under `codex-rs/target/release` and keep your working directory.

---

<p align="center"><strong>Codex CLI</strong> is a coding agent from OpenAI that runs locally on your computer.
<p align="center">
  <img src="https://github.com/openai/codex/blob/main/.github/codex-cli-splash.png" alt="Codex CLI splash" width="80%" />
</p>
</br>
If you want Codex in your code editor (VS Code, Cursor, Windsurf), <a href="https://developers.openai.com/codex/ide">install in your IDE.</a>
</br>If you want the desktop app experience, run <code>codex app</code> or visit <a href="https://chatgpt.com/codex?app-landing-page=true">the Codex App page</a>.
</br>If you are looking for the <em>cloud-based agent</em> from OpenAI, <strong>Codex Web</strong>, go to <a href="https://chatgpt.com/codex">chatgpt.com/codex</a>.</p>

---

## Quickstart

### Installing and running Codex CLI

Run the following on Mac or Linux to install Codex CLI:

```shell
curl -fsSL https://chatgpt.com/codex/install.sh | sh
```

Run the following on Windows to install Codex CLI:

```shell
powershell -ExecutionPolicy ByPass -c "irm https://chatgpt.com/codex/install.ps1 | iex"
```

The standalone installers download from `https://releases.openai.com/codex` by default and fall back to GitHub Releases if a metadata or asset download is unavailable. To force GitHub Releases, set `CODEX_INSTALLER_USE_RELEASES_OPENAI_COM` to `false` (`0` and `no` are also accepted):

```shell
curl -fsSL https://chatgpt.com/codex/install.sh | CODEX_INSTALLER_USE_RELEASES_OPENAI_COM=false sh
```

```powershell
$env:CODEX_INSTALLER_USE_RELEASES_OPENAI_COM='false'; irm https://chatgpt.com/codex/install.ps1 | iex
```

Codex CLI can also be installed via the following package managers:

```shell
# Install using npm
npm install -g @openai/codex
```

```shell
# Install using Homebrew
brew install --cask codex
```

Then simply run `codex` to get started.

<details>
<summary>You can also go to the <a href="https://github.com/openai/codex/releases/latest">latest GitHub Release</a> and download the appropriate binary for your platform.</summary>

Each GitHub Release contains many executables, but in practice, you likely want one of these:

- macOS
  - Apple Silicon/arm64: `codex-aarch64-apple-darwin.tar.gz`
  - x86_64 (older Mac hardware): `codex-x86_64-apple-darwin.tar.gz`
- Linux
  - x86_64: `codex-x86_64-unknown-linux-musl.tar.gz`
  - arm64: `codex-aarch64-unknown-linux-musl.tar.gz`

Each archive contains a single entry with the platform baked into the name (e.g., `codex-x86_64-unknown-linux-musl`), so you likely want to rename it to `codex` after extracting it.

</details>

### Using Codex with your ChatGPT plan

Run `codex` and select **Sign in with ChatGPT**. We recommend signing into your ChatGPT account to use Codex as part of your Plus, Pro, Business, Edu, or Enterprise plan. [Learn more about what's included in your ChatGPT plan](https://help.openai.com/en/articles/11369540-codex-in-chatgpt).

You can also use Codex with an API key, but this requires [additional setup](https://developers.openai.com/codex/auth#sign-in-with-an-api-key).

## Docs

- [**Codex Documentation**](https://developers.openai.com/codex)
- [**Contributing**](./docs/contributing.md)
- [**Installing & building**](./docs/install.md)
- [**Open source fund**](./docs/open-source-fund.md)

This repository is licensed under the [Apache-2.0 License](LICENSE).
