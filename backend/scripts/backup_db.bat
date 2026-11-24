@echo off
REM ==============================================================================
REM Factory Customer Loyalty Rewards System - PostgreSQL Database Backup Script (Windows)
REM ==============================================================================
setlocal enabledelayedexpansion

set BACKUP_DIR=%BACKUP_DIR%
if "%BACKUP_DIR%"=="" set BACKUP_DIR=.\backups

set TIMESTAMP=%date:~10,4%%date:~4,2%%date:~7,2%_%time:~0,2%%time:~3,2%%time:~6,2%
set TIMESTAMP=%TIMESTAMP: =0%
set BACKUP_FILE=%BACKUP_DIR%\rewards_db_backup_%TIMESTAMP%.dump

if not exist "%BACKUP_DIR%" mkdir "%BACKUP_DIR%"

if "%DATABASE_URL_SYNC%"=="" (
    if "%DATABASE_URL%"=="" (
        echo ERROR: Neither DATABASE_URL_SYNC nor DATABASE_URL is set in environment.
        exit /b 1
    )
    set TARGET_URL=%DATABASE_URL%
) else (
    set TARGET_URL=%DATABASE_URL_SYNC%
)

echo ==^> Starting database backup...
echo ==^> Target file: %BACKUP_FILE%

pg_dump --format=custom --verbose --file="%BACKUP_FILE%" "%TARGET_URL%"
if %ERRORLEVEL% neq 0 (
    echo ERROR: Database backup failed!
    exit /b %ERRORLEVEL%
)

echo ==^> Backup successfully completed: %BACKUP_FILE%
