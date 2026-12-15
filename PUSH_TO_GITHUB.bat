@echo off
REM Uploads this folder to a PRIVATE GitHub repo called goku-explains-sfx.
REM Needs Git (git-scm.com) and GitHub CLI (cli.github.com). Run once; afterwards it just pushes updates.
cd /d "%~dp0"
where git >nul 2>nul || (echo Git is not installed. Get it from https://git-scm.com/download/win & pause & exit /b 1)
where gh >nul 2>nul || (echo GitHub CLI is not installed. Get it from https://cli.github.com & pause & exit /b 1)
gh auth status >nul 2>nul || gh auth login --web
git config user.name >nul 2>nul || git config --global user.name "Ricarlo-rgb"
git config user.email >nul 2>nul || git config --global user.email "Ricarlo-rgb@users.noreply.github.com"
if not exist .git (
  git init -b main
  git add -A
  git commit -m "Goku Explains sound library: CC0 sounds, catalogue and selection tool"
  gh repo create goku-explains-sfx --private --source . --push
) else (
  git add -A
  git commit -m "Update sound library"
  git push
)
echo.
echo Done. Your repo: https://github.com/Ricarlo-rgb/goku-explains-sfx
pause
