; Shared by the release installer and the isolated file-install regression.
; Ship the unlocked initial card, but never replace existing progress/settings.
Var ReleaseHadSettings
!macro InstallReleasePayload
  StrCpy $ReleaseHadSettings 0
  IfFileExists "$INSTDIR\settings.toml" 0 +2
    StrCpy $ReleaseHadSettings 1
  SetOutPath "$INSTDIR"
  SetOverwrite on
  File /r /x "saves" /x "settings.toml" /x "disc.cfg" /x "keybinds.ini" /x "input.ini" /x "game_options.toml" /x "state.toml" "${PAYLOAD}\*.*"
  SetOverwrite off
  File "${PAYLOAD}\settings.toml"
  File /nonfatal "${PAYLOAD}\disc.cfg"
  File "${PAYLOAD}\keybinds.ini"
  File "${PAYLOAD}\input.ini"
  File "${PAYLOAD}\game_options.toml"
  SetOutPath "$INSTDIR\mods"
  File "${PAYLOAD}\mods\state.toml"
  SetOutPath "$INSTDIR\saves"
  File "${PAYLOAD}\saves\card1.mcd"
  File /nonfatal "${PAYLOAD}\saves\card2.mcd"
  SetOverwrite on
  SetOutPath "$INSTDIR"
!macroend
