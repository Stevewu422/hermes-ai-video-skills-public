# Xiaohongshu publisher repo review checklist

Use when the user asks to “下载学习” / review a Xiaohongshu publisher skill repo before publishing or registering it.

Validated session pattern from `Stevewu422/xiaohongshu-publisher`:

1. Clone/update the repo into a workspace, then record branch, short commit, and clean/dirty status.
2. Verify GitHub visibility with `gh repo view <owner>/<repo> --json nameWithOwner,isPrivate,defaultBranchRef,pushedAt,url` instead of trusting chat text; a repo may already have changed from private to public.
3. Inspect the package shape:
   - `README.md`
   - `SKILL.md`
   - `requirements.txt`
   - `.gitignore`
   - `docs/`
   - `scripts/`
4. Validate scripts without doing an external publish:
   - check executable bits (`stat -c '%a %n' scripts/*`)
   - compile Python scripts (`python3 -m py_compile ...`)
   - create a local venv, install `requirements.txt`, and verify imports
   - run no-argument usage checks and expect exit code 2 for usage errors
   - check Playwright browser cache with `playwright install chromium --dry-run` and/or known cache dirs
5. Do not run real draft/upload/publish unless the user explicitly confirms, because Xiaohongshu publishing is an external side effect and may require real cookies/media.
6. Scan only source/docs for secrets; ignore generated `.venv*` and vendor packages to avoid noisy false positives.
7. Compare the repo against the stronger production flow in this skill:
   - env-configurable cookie path
   - local video file/extension validation
   - draft before publish
   - capture `edith.xiaohongshu.com/web_api/sns/v2/note` response
   - verify creator note-manager after publish
   - screenshot/trace on failure

Common issues found in early repo versions:
- README/docs contain stale absolute paths such as `/home/stevewu/...`, `~/.agents/skills/...`, or `bin/xhs-publish-*` after scripts have moved under `scripts/`.
- `.env.example` defines variables that scripts do not read.
- Publish scripts only print `publish_attempted` and do not verify actual success.
