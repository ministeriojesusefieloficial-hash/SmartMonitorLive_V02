@echo off
cd /d "%~dp0"
if not exist gradlew.bat (
 where gradle >nul 2>&1
 if errorlevel 1 (
  echo Abra a pasta no Android Studio e configure Gradle 8.9 / SDK 35.
  pause
  exit /b 1
 )
 call gradle wrapper --gradle-version 8.9
 if errorlevel 1 exit /b 1
)
call gradlew.bat assembleDebug
if errorlevel 1 (
 echo Falha na compilacao. Verifique SDK 35 e JDK 17.
 pause
 exit /b 1
)
echo APK: app\build\outputs\apk\debug\app-debug.apk
pause
