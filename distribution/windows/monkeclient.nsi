Unicode true
!include "MUI2.nsh"
!include "LogicLib.nsh"
!include "FileFunc.nsh"
Var Passive
Var Restart
Var NoShortcuts

!ifndef INPUT_DIR
  !error "INPUT_DIR must point to the verified Windows package folder"
!endif
!ifndef OUTPUT_FILE
  !error "OUTPUT_FILE is required"
!endif
!ifndef PRODUCT_VERSION
  !define PRODUCT_VERSION "0.2.0-alpha"
!endif
Name "MonkeClient"
OutFile "${OUTPUT_FILE}"
InstallDir "$LOCALAPPDATA\Programs\MonkeClient"
InstallDirRegKey HKCU "Software\MonkeClient" "InstallLocation"
RequestExecutionLevel user
SetCompressor /SOLID lzma
!define MUI_ICON "..\..\packages\oneclient_app\icons\icon.ico"
!define MUI_UNICON "..\..\packages\oneclient_app\icons\icon.ico"
!define MUI_ABORTWARNING
!define MUI_WELCOMEPAGE_TEXT "Install MonkeClient for your Windows account.$\r$\n$\r$\nClose MonkeClient before continuing. Existing Minecraft worlds and account data are kept separately.$\r$\n$\r$\nWindows may show an unknown-publisher warning."
!define MUI_PAGE_CUSTOMFUNCTION_PRE SkipPassivePage
!insertmacro MUI_PAGE_WELCOME
!define MUI_PAGE_CUSTOMFUNCTION_PRE SkipPassivePage
!insertmacro MUI_PAGE_LICENSE "${INPUT_DIR}\LICENSE"
!define MUI_PAGE_CUSTOMFUNCTION_PRE SkipPassivePage
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!define MUI_PAGE_CUSTOMFUNCTION_PRE SkipPassivePage
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

Function .onInit
  ${GetParameters} $0
  ClearErrors
  ${GetOptions} $0 "/P" $1
  ${IfNot} ${Errors}
    StrCpy $Passive "1"
    SetAutoClose true
  ${EndIf}
  ClearErrors
  ${GetOptions} $0 "/R" $1
  ${IfNot} ${Errors}
    StrCpy $Restart "1"
  ${EndIf}
  ClearErrors
  ${GetOptions} $0 "/NS" $1
  ${IfNot} ${Errors}
    StrCpy $NoShortcuts "1"
  ${EndIf}
FunctionEnd

Function SkipPassivePage
  ${If} $Passive == "1"
    Abort
  ${EndIf}
FunctionEnd

Function .onInstSuccess
  ${If} $Restart == "1"
    ExecShell "open" "$INSTDIR\MonkeClient.exe"
  ${EndIf}
FunctionEnd

Section "MonkeClient" SEC_MAIN
  SetShellVarContext current
  ; The updater starts us immediately before exiting. Wait for the launcher to
  ; release its executable. Never kill Minecraft or overwrite a running binary.
  StrCpy $2 0
  wait_for_launcher:
  IfFileExists "$INSTDIR\MonkeClient.exe" 0 launcher_closed
  System::Call 'kernel32::CreateFileW(w "$INSTDIR\MonkeClient.exe", i 0x40000000, i 0, p 0, i 3, i 0, p 0) p.r0'
  ${If} $0 != -1
    System::Call 'kernel32::CloseHandle(p r0)'
    Goto launcher_closed
  ${EndIf}
  IntOp $2 $2 + 1
  ${If} $2 >= 120
    SetErrorLevel 2
    Abort "Close MonkeClient and run the installer again."
  ${EndIf}
  Sleep 500
  Goto wait_for_launcher
  launcher_closed:
  SetOutPath "$INSTDIR"
  File /r "${INPUT_DIR}\*"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  ${If} $NoShortcuts != "1"
    CreateDirectory "$SMPROGRAMS\MonkeClient"
    CreateShortcut "$SMPROGRAMS\MonkeClient\MonkeClient.lnk" "$INSTDIR\MonkeClient.exe"
    CreateShortcut "$SMPROGRAMS\MonkeClient\Uninstall.lnk" "$INSTDIR\Uninstall.exe"
    CreateShortcut "$DESKTOP\MonkeClient.lnk" "$INSTDIR\MonkeClient.exe"
  ${EndIf}
  WriteRegStr HKCU "Software\MonkeClient" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "Software\Classes\monkeclient" "" "URL:MonkeClient"
  WriteRegStr HKCU "Software\Classes\monkeclient" "URL Protocol" ""
  WriteRegStr HKCU "Software\Classes\monkeclient\DefaultIcon" "" "$INSTDIR\MonkeClient.exe,0"
  WriteRegStr HKCU "Software\Classes\monkeclient\shell\open\command" "" '$"$INSTDIR\MonkeClient.exe$" $"%1$"'
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\MonkeClient" "DisplayName" "MonkeClient"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\MonkeClient" "DisplayVersion" "${PRODUCT_VERSION}"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\MonkeClient" "Publisher" "WOWStudio"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\MonkeClient" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\MonkeClient" "DisplayIcon" "$INSTDIR\MonkeClient.exe"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\MonkeClient" "UninstallString" '$"$INSTDIR\Uninstall.exe$"'
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\MonkeClient" "NoModify" 1
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\MonkeClient" "NoRepair" 1
SectionEnd

Section "Uninstall"
  SetShellVarContext current
  ReadRegStr $0 HKCU "Software\MonkeClient" "InstallLocation"
  ${If} $0 == $INSTDIR
    Delete "$DESKTOP\MonkeClient.lnk"
    Delete "$SMPROGRAMS\MonkeClient\MonkeClient.lnk"
    Delete "$SMPROGRAMS\MonkeClient\Uninstall.lnk"
    RMDir "$SMPROGRAMS\MonkeClient"
    DeleteRegKey HKCU "Software\MonkeClient"
    DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\MonkeClient"
  ${EndIf}
  ReadRegStr $0 HKCU "Software\Classes\monkeclient\shell\open\command" ""
  ${If} $0 == '$"$INSTDIR\MonkeClient.exe$" $"%1$"'
    DeleteRegKey HKCU "Software\Classes\monkeclient"
  ${EndIf}
  ; Delete only shipped files. Never recursively delete an app/game data directory.
  Delete "$INSTDIR\MonkeClient.exe"
  Delete "$INSTDIR\READ-ME.txt"
  Delete "$INSTDIR\LICENSE"
  Delete "$INSTDIR\ATTRIBUTION.md"
  Delete "$INSTDIR\BUILD-INFO.json"
  Delete "$INSTDIR\icons\monkeclient.png"
  RMDir "$INSTDIR\icons"
  Delete "$INSTDIR\source\MonkeClient-source-${PRODUCT_VERSION}.tar.gz"
  Delete "$INSTDIR\source\MonkeClient-source-${PRODUCT_VERSION}.tar.gz.sha256"
  RMDir "$INSTDIR\source"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
SectionEnd
