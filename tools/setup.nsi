; one-file Windows setup: makensis -DSRC=<built Skybound folder> -DOUT=<setup.exe> -DICO=<icon> tools/setup.nsi
Unicode true
Target amd64-unicode
ManifestDPIAware true
ManifestSupportedOS all
RequestExecutionLevel user
SetCompressor /SOLID lzma
SetCompressorDictSize 32
Name "Skybound 2"
Caption "Installing Skybound 2"
BrandingText " "
OutFile "${OUT}"
Icon "${ICO}"
UninstallIcon "${ICO}"
InstallDir "$LOCALAPPDATA\Programs\Skybound 2"
ShowInstDetails nevershow
ShowUninstDetails nevershow
AutoCloseWindow true
XPStyle on
Page instfiles
UninstPage uninstConfirm
UninstPage instfiles
!define UN "Software\Microsoft\Windows\CurrentVersion\Uninstall\Skybound 2"
!macro closed un
Function ${un}closed ; the game must not be running while its files are replaced
  again:
  IfFileExists "$INSTDIR\Skybound.exe" 0 done
  ClearErrors
  FileOpen $0 "$INSTDIR\Skybound.exe" a
  IfErrors 0 free
  MessageBox MB_RETRYCANCEL|MB_ICONINFORMATION "Skybound 2 is still open. Close the game, then click Retry." /SD IDCANCEL IDRETRY again
  Abort
  free:
  FileClose $0
  done:
FunctionEnd
!macroend
!insertmacro closed ""
!insertmacro closed "un."
Function .onInit
  StrCpy $INSTDIR "$LOCALAPPDATA\Programs\Skybound 2"
  Call closed
FunctionEnd
Section
  SetShellVarContext current
  RMDir /r "$INSTDIR\resources"
  SetOutPath "$INSTDIR"
  File /r "${SRC}/*"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateShortcut "$DESKTOP\Skybound 2.lnk" "$INSTDIR\Skybound.exe"
  CreateShortcut "$SMPROGRAMS\Skybound 2.lnk" "$INSTDIR\Skybound.exe"
  WriteRegStr HKCU "${UN}" "DisplayName" "Skybound 2"
  WriteRegStr HKCU "${UN}" "DisplayIcon" "$INSTDIR\Skybound.exe"
  WriteRegStr HKCU "${UN}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegDWORD HKCU "${UN}" "NoModify" 1
  WriteRegDWORD HKCU "${UN}" "NoRepair" 1
SectionEnd
Function .onInstSuccess
  Exec '"$INSTDIR\Skybound.exe"'
FunctionEnd
Function un.onInit
  Call un.closed
FunctionEnd
Section "Uninstall" ; money and planes are kept
  SetShellVarContext current
  Delete "$DESKTOP\Skybound 2.lnk"
  Delete "$SMPROGRAMS\Skybound 2.lnk"
  RMDir /r "$INSTDIR\resources"
  RMDir /r "$INSTDIR\locales"
  Delete "$INSTDIR\*.*"
  RMDir "$INSTDIR"
  DeleteRegKey HKCU "${UN}"
SectionEnd
