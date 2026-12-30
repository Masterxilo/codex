@setlocal
@set "exe=%~dp0codex-rs\target\my-codex\bin\codex.exe"
@if not exist "%exe%" set "exe=%~dp0codex-rs\target\release\codex.exe"
@"%exe%" --profile my-codex %*
@exit /b %errorlevel%
