@echo off
echo Committing and pushing code to GitHub...

git config user.name "anildevops11"
git config user.email "anil@devops.com"

git add .

git commit -m "feat: Initial AWS Lambda S3 OpenTelemetry pipeline implementation - Set up project structure - Implemented Config, FileProcessor, OTelInstrumentation - Added unit tests and documentation"

git branch -M main

git remote remove origin 2>nul
git remote add origin https://github.com/anildevops11/opentelemetry_test.git

git push -u origin main

echo.
echo Done! Code pushed to https://github.com/anildevops11/opentelemetry_test.git
pause
