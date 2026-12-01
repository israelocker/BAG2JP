; Installer for BAG2JP Move Viewer (Visor de Movimientos BAG1 / BAG2 / BAG3).
; Build (Windows): makensis -DPAYLOAD="<folder>" -DOUTDIR="<folder>" move_viewer_release.nsi
; Creates a single .exe installer that unpacks MoveViewer.exe and its runtime files.
Unicode true
SetCompressor zlib
RequestExecutionLevel user

!define APPNAME   "BAG2JP Move Viewer"
!define APPKEY    "BAG2JPMoveViewer"
!define VERSION   "1.0"
!ifndef PAYLOAD
  !error "pass -DPAYLOAD=<folder with MoveViewer dist files>"
!endif
!ifndef OUTDIR
  !define OUTDIR "."
!endif

Name "${APPNAME}"
OutFile "${OUTDIR}/MoveViewer-Installer.exe"
InstallDir "$LOCALAPPDATA\Programs\${APPNAME}"
BrandingText "BAG2JP Move Viewer"
ShowInstDetails show

!include "MUI2.nsh"
!include "nsDialogs.nsh"
!include "LogicLib.nsh"

!define MUI_ABORTWARNING
!define MUI_ICON "${NSISDIR}\Contrib\Graphics\Icons\modern-install.ico"
!define MUI_UNICON "${NSISDIR}\Contrib\Graphics\Icons\modern-uninstall.ico"

!define MUI_WELCOMEPAGE_TITLE "BAG2JP Move Viewer"
!define MUI_WELCOMEPAGE_TEXT "Este asistente instala el Visor de Movimientos de Bust A Groove (BAG1 / BAG2 / BAG3) para PC.$\r$\n$\r$\nIncluye el ejecutable independiente y sus librerías de renderizado 3D.$\r$\n$\r$\nPulsa Siguiente para continuar."
!insertmacro MUI_PAGE_WELCOME
Page custom FolderPage FolderLeave
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_TITLE "Instalación completada"
!define MUI_FINISHPAGE_TEXT "BAG2JP Move Viewer quedó instalado.$\r$\n$\r$\nPuedes abrirlo desde el acceso directo «BAG2JP Move Viewer»."
!define MUI_FINISHPAGE_RUN "$INSTDIR\MoveViewer.exe"
!define MUI_FINISHPAGE_RUN_TEXT "Abrir el visor ahora"
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

!insertmacro MUI_LANGUAGE "Spanish"

Var Dlg
Var DirText
Var ChkDesktop
Var WantDesktop

Function .onInit
  StrCpy $WantDesktop ${BST_CHECKED}
FunctionEnd

Function FolderPage
  !insertmacro MUI_HEADER_TEXT "Carpeta de instalación" "Elige dónde se instala el visor."
  nsDialogs::Create 1018
  Pop $Dlg
  ${If} $Dlg == error
    Abort
  ${EndIf}
  ${NSD_CreateLabel} 0 0 100% 24u "El visor se instalará en esta carpeta. Para usar otra, pulsa Examinar."
  Pop $0
  ${NSD_CreateDirRequest} 0 30u 75% 13u "$INSTDIR"
  Pop $DirText
  ${NSD_CreateBrowseButton} 77% 29u 23% 15u "Examinar..."
  Pop $0
  ${NSD_OnClick} $0 FolderBrowse
  ${NSD_CreateCheckbox} 0 60u 100% 12u "Crear un acceso directo en el escritorio"
  Pop $ChkDesktop
  ${NSD_SetState} $ChkDesktop $WantDesktop
  nsDialogs::Show
FunctionEnd

Function FolderBrowse
  ${NSD_GetText} $DirText $0
  nsDialogs::SelectFolderDialog "Elige la carpeta del visor" "$0"
  Pop $0
  ${If} $0 != error
    ${NSD_SetText} $DirText "$0\${APPNAME}"
  ${EndIf}
FunctionEnd

Function FolderLeave
  ${NSD_GetText} $DirText $0
  ${If} $0 == ""
    MessageBox MB_ICONEXCLAMATION "Elige una carpeta."
    Abort
  ${EndIf}
  StrCpy $INSTDIR $0
  ${NSD_GetState} $ChkDesktop $WantDesktop
FunctionEnd

Section "Visor" SecViewer
  SectionIn RO
  SetOutPath "$INSTDIR"
  DetailPrint "Copiando el visor..."
  SetCompress auto
  File /r "${PAYLOAD}\*.*"

  DetailPrint "Creando accesos directos..."
  CreateDirectory "$SMPROGRAMS\${APPNAME}"
  CreateShortcut "$SMPROGRAMS\${APPNAME}\${APPNAME}.lnk" "$INSTDIR\MoveViewer.exe" "" "$INSTDIR\MoveViewer.exe" 0

  ${If} $WantDesktop == ${BST_CHECKED}
    CreateShortcut "$DESKTOP\${APPNAME}.lnk" "$INSTDIR\MoveViewer.exe" "" "$INSTDIR\MoveViewer.exe" 0
  ${EndIf}

  WriteUninstaller "$INSTDIR\Desinstalar.exe"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPKEY}" "DisplayName" "${APPNAME}"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPKEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPKEY}" "Publisher" "BAG2JP"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPKEY}" "DisplayIcon" "$INSTDIR\MoveViewer.exe"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPKEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPKEY}" "UninstallString" '"$INSTDIR\Desinstalar.exe"'
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPKEY}" "NoModify" 1
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPKEY}" "NoRepair" 1
SectionEnd

Section "Uninstall"
  Delete "$DESKTOP\${APPNAME}.lnk"
  RMDir /r "$SMPROGRAMS\${APPNAME}"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPKEY}"
  RMDir /r "$INSTDIR"
SectionEnd
