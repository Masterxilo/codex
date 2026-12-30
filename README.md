# my-codex

**For everyday use, build and package [`my-codex-release`](https://github.com/Masterxilo/codex/tree/my-codex-release).** Put the checkout root on `PATH` and run the launcher from any project.

```text
my-codex
```

The `my-codex` command starts the local build. `codex` still starts the official build. The **`my-codex` branch** tracks development. Only the packaged stable build supports `/voice` in this setup.

[Why voice needs the release package](./docs/my-codex.md#why-voice-needs-the-release-package) · [Build and run](#build-and-run) · [Optional settings](#optional-settings)

## Keeping the fork current

| Branch | Purpose |
| --- | --- |
| `main` | Fast-forward mirror of [OpenAI Codex](https://github.com/openai/codex/tree/main). |
| `tui/preserve-scroll-on-submit` | One commit based on `main` to keep the reading position on submit. [Pull request #1](https://github.com/Masterxilo/codex/pull/1) |
| `tui/collapse-subagent-activity` | One commit based on `main` to fold subagent events, including interruptions. [Pull request #2](https://github.com/Masterxilo/codex/pull/2) |
| `my-codex-customizations` | One fork-only commit based on `main` with launchers, profile, packaging and documentation. |
| `my-codex` (default) | The three changes above copied onto `main` in order. |
| `my-codex-release` | The same changes ported to the [latest stable tag](https://github.com/openai/codex/releases/latest), with its version and a synchronized lockfile. |

Keep each proposal in its own pull request against the fork’s `main`. Copy the commits into each combined branch without merges so the reviews stay open. Never submit fork-only changes upstream. Follow the [maintenance checklist](./docs/my-codex.md#refresh-the-stacks) to rebase, verify and publish.

### When to rebuild

Keep `my-codex-release` on the latest stable tag even when GitHub shows it behind `openai/codex:main`. Check `my-codex` for parity with upstream development.

Updating only the development branches leaves the installed release unchanged. After a new stable tag or a change to the behavior ported to `my-codex-release`, rebuild and restage the package even if `--version` is unchanged. Verify the source revision and the executable the launcher actually starts.

Reuse the same Cargo target directory, toolchain and build profile when possible. Cargo can reuse unchanged artifacts when the inputs match. A clean build can take about an hour, depending on the hardware.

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

Use separate checkouts at `~/code/codex` on Windows and Ubuntu under Windows Subsystem for Linux (WSL). In each fresh clone, select the stable branch and record the exact revision before building.

```text
git switch my-codex-release
git rev-parse HEAD
```

Install the [build prerequisites](./docs/install.md#build-from-source) in this fork and check the [native toolchain and V8 notes](./docs/my-codex.md#prepare-the-build). Run the command for your platform from `codex-rs`. This builds the command-line interface (CLI) and platform helpers.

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

Return to the checkout root. For `/voice`, follow [Stage voice](./docs/my-codex.md#stage-voice) on `my-codex-release`. Start with `./my-codex.ps1` in PowerShell or `./my-codex` in Ubuntu. The launchers keep your working directory and prefer `codex-rs/target/my-codex/bin` over `codex-rs/target/release`. **Restage after every rebuild** or move the active package aside to use the plain build.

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
