@echo off
REM ==============================================================================
REM Factory Customer Loyalty Rewards System - PostgreSQL Database Restoration Script (Windows)
REM ==============================================================================
setlocal enabledelayedexpansion

if "%~1"=="" (
    echo Usage: %0 ^<path_to_backup_file.dump^>
    exit /b 1
)

set BACKUP_FILE=%~1

if not exist "%BACKUP_FILE%" (
    echo ERROR: Backup file '%BACKUP_FILE%' not found.
    exit /b 1
)

if "%DATABASE_URL_SYNC%"=="" (
    if "%DATABASE_URL%"=="" (
        echo ERROR: Neither DATABASE_URL_SYNC nor DATABASE_URL is set in environment.
        exit /b 1
    )
    set TARGET_URL=%DATABASE_URL%
) else (
    set TARGET_URL=%DATABASE_URL_SYNC%
)

echo ==============================================================================
echo WARNING: RESTORING WILL OVERWRITE EXISTING DATA IN THE TARGET DATABASE!
echo Backup File:   %BACKUP_FILE%
echo ==============================================================================
set /p CONFIRM="Type YES to confirm database restoration: "
if not "%CONFIRM%"=="YES" (
    echo Restoration cancelled by operator.
    exit /b 0
)

echo ==^> Restoring database from %BACKUP_FILE%...
pg_restore --clean --if-exists --no-owner --no-privileges --verbose --dbname="%TARGET_URL%" "%BACKUP_FILE%"
if %ERRORLEVEL% neq 0 (
    echo ERROR: Database restoration encountered errors.
    exit /b %ERRORLEVEL%
)

echo ==^> Database restoration completed successfully!
