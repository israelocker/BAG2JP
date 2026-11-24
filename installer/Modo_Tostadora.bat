@echo off
title BAG2JP - Modo Tostadora (PC de Bajos Recursos)
echo Aplicando perfil Modo Tostadora (240p / 1x, nearest, sin mipmaps, sin PGXP, sin HD textures)...
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0psx_autotune.ps1" -Tostadora
echo.
echo Listo! Ya puedes abrir BAG2JP.exe. Para restaurar el perfil automatico ejecuta psx_autotune.ps1 -SoloConfigurar.
pause
