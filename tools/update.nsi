; update for an installed Skybound 2: makensis -DSRC=<folder with only new and changed files> -DDEL=<nsh with files to remove> -DOUT=<exe> -DICO=<icon> tools/update.nsi
Unicode true
Target amd64-unicode
ManifestDPIAware true
ManifestSupportedOS all
RequestExecutionLevel user
SetCompressor /SOLID lzma
SetCompressorDictSize 32
Name "Skybound 2"
Caption "Updating Skybound 2"
BrandingText " "
OutFile "${OUT}"
Icon "${ICO}"
InstallDir "$LOCALAPPDATA\Programs\Skybound 2"
ShowInstDetails nevershow
AutoCloseWindow true
XPStyle on
Page instfiles
Function .onInit
  StrCpy $INSTDIR "$LOCALAPPDATA\Programs\Skybound 2"
  IfFileExists "$INSTDIR\resources\app\game\index.html" there
  MessageBox MB_OK|MB_ICONINFORMATION "Skybound 2 is not on this computer yet. Install it first with Skybound-2-Setup, then open this update again." /SD IDOK
  Abort
  there:
  ClearErrors
  FileOpen $0 "$INSTDIR\Skybound.exe" a
  IfErrors 0 free
  MessageBox MB_RETRYCANCEL|MB_ICONINFORMATION "Skybound 2 is still open. Close the game, then click Retry." /SD IDCANCEL IDRETRY there
  Abort
  free:
  FileClose $0
FunctionEnd
Section
  SetShellVarContext current
  SetOutPath "$INSTDIR"
  File /r "${SRC}/*"
  !include "${DEL}"
  CreateShortcut "$DESKTOP\Skybound 2.lnk" "$INSTDIR\Skybound.exe"
SectionEnd
Function .onInstSuccess
  Exec '"$INSTDIR\Skybound.exe"'
FunctionEnd
