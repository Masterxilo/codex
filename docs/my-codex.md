# Local builds and maintenance

## Why voice needs the release package

**The release version selects compatible assets.** Development builds report `0.0.0`, which [can affect model availability](https://github.com/openai/codex/issues/55658#issuecomment-6391998081). The [packaging script](../scripts/package_my_codex.py) rejects that version. It checks the official package’s version and platform against the workspace version and target and requires the voice runtime’s `sourceCommit` to match the stable commit under the three fork changes (`HEAD~3`).

**The voice host checks the build stamp separately.** The [terminal](../codex-rs/realtime-webrtc/src/session.rs) needs the packaged host and private GStreamer runtime for `/voice`. Build the [host](../codex-rs/voice-host/src/main.rs) and command-line interface from the same checkout with `STABLE_GIT_COMMIT` unset so both use the local `dev` stamp. A plain `cargo build --release` only selects Cargo’s release profile.

At [`rust-v0.180.0`](https://github.com/openai/codex/releases/tag/rust-v0.180.0), the workspace version is `0.180.0` but the tag’s `Cargo.lock` still lists `codex-cli` at `0.0.0`. The release customization commit synchronizes the workspace entries once, following [OpenAI’s release step](https://github.com/openai/codex/blob/rust-v0.180.0/.github/actions/build-bazel-release/action.yml#L20-L24). Normal builds use `--locked`.

## Prepare the build

Check that `git rev-parse HEAD~3` in the clean `my-codex-release` checkout matches the stable tag’s commit. If the number of fork commits changes, update this check and the packaging script together.

Use the [platform build commands](../README.md#build-and-run) with the repository’s Rust toolchain. For the helper, use Python 3.11 or newer. On x64 Windows use an x64 Visual Studio developer shell with C++ tools, the Windows SDK, `dumpbin.exe` and `lib.exe`. On x86-64 Ubuntu use the GNU toolchain with `pkg-config`, CMake and ALSA development headers.

### Prebuilt V8

If Cargo needs explicit V8 inputs, follow the [upstream setup](../.github/actions/setup-rusty-v8/action.yml). At `rust-v0.180.0`, use [these assets](https://github.com/openai/codex/releases/tag/rusty-v8-v152.2.0) and verify both files against the [pinned checksums](../third_party/v8/rusty_v8_152_2_0.sha256). Recheck the pin for later releases.

| Environment variable | Windows | Ubuntu |
| --- | --- | --- |
| `RUSTY_V8_ARCHIVE` | `rusty_v8_ptrcomp_sandbox_release_x86_64-pc-windows-msvc.lib.gz` | `librusty_v8_ptrcomp_sandbox_release_x86_64-unknown-linux-gnu.a.gz` |
| `RUSTY_V8_SRC_BINDING_PATH` | `src_binding_ptrcomp_sandbox_release_x86_64-pc-windows-msvc.rs` | `src_binding_ptrcomp_sandbox_release_x86_64-unknown-linux-gnu.rs` |

Set those variables to absolute paths for the build process. Set `GITHUB_WORKSPACE` to the checkout root and `RUNNER_TEMP` to an empty staging directory. Run [prebuilt_v8_source.py](../.github/scripts/prebuilt_v8_source.py) with `--metadata-only` from the root. Pass `--config <absolute-path-to-v8-metadata.toml>` immediately after `cargo` and to the staging script below. The generated override refers to files in the staging directory. Keep them through the build.

## Stage voice

Use a **trusted, unmodified official Codex package of the same release and platform** for the native libraries and ripgrep. Verify its source before loading native code. The receipt checks file integrity only.

With the matching official npm installation, start under `@openai/codex/node_modules/@openai` in the directory printed by `npm root --global`. Find the platform directory below and verify that it contains `codex-package.json`, `codex-path` and `codex-resources/voice/runtime.json`.

- Windows — `codex-win32-x64/vendor/x86_64-pc-windows-msvc`
- Ubuntu — `codex-linux-x64/vendor/x86_64-unknown-linux-musl`. The bundled voice libraries use GNU Linux.

From the fork root, set `$runtime` to that absolute directory in your shell. Use a fresh output path. The example assumes the plain build in `codex-rs/target/release`. Add `--release-dir` for a different directory and `--target-dir` to place helper build artifacts in a separate Cargo target directory. Use the same Cargo profile settings throughout.

**PowerShell**

```powershell
python -I -B scripts/package_my_codex.py --runtime "$runtime" --output codex-rs/target/my-codex.next
```

**Ubuntu**

```bash
python3 -I -B scripts/package_my_codex.py --runtime "$runtime" --output codex-rs/target/my-codex.next
```

[The script](../scripts/package_my_codex.py) verifies the source release, [runtime receipt](../third_party/voice/package_runtime.py), native file hashes and seven plugins. It builds `codex-voice-host` from this checkout using temporary MSVC import libraries or GNU linker names. It copies the fork binaries, runtime, licenses and ripgrep into an independent package. It checks the helper handshake, initializes the plugins offline, closes the helper and checks the CLI version. This offline test leaves the microphone closed.

### Activate and roll back

1. On any error, leave the active package alone. Inspect the failed stage and retry with a fresh path.
2. Compare the printed SHA-256 with the newly built `codex` or `codex.exe` using `sha256sum` or `Get-FileHash`. Check the expected version and source revision.
3. When the launchers are idle, rename any existing `codex-rs/target/my-codex` to a unique backup. Rename the verified sibling `my-codex.next` to `my-codex`. Keep the previous checkout and complete package until verification passes.
4. Launch from another working directory. Check the running executable is the new package’s `bin/codex` or `bin/codex.exe`, verify its hash, and type `/voice` in the command picker without submitting. Repeat after every rebuild.
5. To revert, move the new package aside and restore the previous directory name. Without a package, the launcher uses the plain build.

Keep this unsigned build local. It does not reproduce every release service. For example, official builds can include remote feature rollout settings and a digest for the Linux sandbox helper. The [release workflow](../.github/workflows/rust-release.yml) documents these differences.

## Refresh the stacks

Use a separate clean clone with [the fork](https://github.com/Masterxilo/codex) as `origin` and [OpenAI Codex](https://github.com/openai/codex) as `upstream`. Fetch both remotes, record the [six branch tips](../README.md#keeping-the-fork-current) and preserve them under local backup refs before editing.

1. **Rebase the sources.** Fast-forward `main` to one recorded `upstream/main` commit. Rebase both feature branches and `my-codex-customizations` independently onto that commit. Fold fixes and small conflict resolutions into each source’s single commit. Verify its only parent is the chosen upstream commit.
2. **Assemble development.** Start a fresh branch on that commit. Use `git cherry-pick --no-commit <source>` for scroll preservation, subagent folding and customizations in order. Commit each copy separately with the original subject and a `Source: <branch> <full-commit-id>` paragraph. Reuse a copy when its parent, tree and source record match.
3. **Port to stable when needed.** A pure rebase can leave the installed release unchanged. For a new stable tag or a changed patch, repeat the copy sequence on the tag’s peeled commit. Keep compatibility fixes in the affected copy. When preparing a new release, verify the workspace version, run `cargo update --workspace` in `codex-rs` and review `Cargo.lock` for unrelated changes. Check `cargo metadata --locked --format-version 1`. Include the reviewed lockfile and a `Release: <tag> <peeled-commit-id>` paragraph in the third copy.
4. **Verify both histories.** Check each cumulative tree and three single-parent commits above each base. For each feature tip against `main` and both combined branches, `git merge-base --is-ancestor <tip> <branch>` must return **1**. Zero risks an [indirect merge](https://docs.github.com/en/pull-requests/reference/pull-request-merges#indirect-merges) closing the review. Any other exit is an error.
5. **Test changed builds.** From `codex-rs`, run `cargo test --locked --package codex-tui --lib preserve_scroll_on_submit` and repeat with `subagent_activity_respects_folding_and_retains_agent_links`. Confirm tests matched. Check the examples in [#1](https://github.com/Masterxilo/codex/pull/1) and [#2](https://github.com/Masterxilo/codex/pull/2) with the options on and off. [Restage and verify](#stage-voice) any rebuilt daily package.
6. **Publish together.** Review outgoing diffs for unexpected changes and private information. Push explicit branch refs with `--atomic --no-follow-tags` and a separate `--force-with-lease=refs/heads/<branch>:<recorded-tip>` for each rewritten branch. Never force-push `main`. On rejection inspect concurrent work before retrying. Verify the six remote tips, default `my-codex` and both open pull requests targeting the fork’s `main`.

**Stop before publishing** if upstream rewrites history, a patch disappears or compatibility requires substantial rework. Keep all published branches at the last working revision. Tell the fork owner what changed, the expected effort and which decision is needed.
