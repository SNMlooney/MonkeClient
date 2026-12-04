Unicode true
!include "MUI2.nsh"
!include "LogicLib.nsh"

!ifndef INPUT_DIR
  !error "INPUT_DIR must point to the verified Windows package folder"
!endif
!ifndef OUTPUT_FILE
  !error "OUTPUT_FILE is required"
!endif
!ifndef PRODUCT_VERSION
  !define PRODUCT_VERSION "0.1.0-alpha"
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
!define MUI_WELCOMEPAGE_TEXT "Install MonkeClient for your Windows account.$\r$\n$\r$\nClose MonkeClient before continuing. Existing Minecraft worlds and account data are kept separately.$\r$\n$\r$\nThis is an unsigned test build."
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_LICENSE "${INPUT_DIR}\LICENSE"
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

Section "MonkeClient" SEC_MAIN
  SetShellVarContext current
  SetOutPath "$INSTDIR"
  File /r "${INPUT_DIR}\*"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateDirectory "$SMPROGRAMS\MonkeClient"
  CreateShortcut "$SMPROGRAMS\MonkeClient\MonkeClient.lnk" "$INSTDIR\MonkeClient.exe"
  CreateShortcut "$SMPROGRAMS\MonkeClient\Uninstall.lnk" "$INSTDIR\Uninstall.exe"
  CreateShortcut "$DESKTOP\MonkeClient.lnk" "$INSTDIR\MonkeClient.exe"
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
