; NexaPage native Windows setup — NSIS 3.x.
Unicode True
!include "MUI2.nsh"
!include "x64.nsh"
!include "LogicLib.nsh"

!ifndef APP_VERSION
  !error "APP_VERSION must be defined"
!endif
!ifndef PAYLOAD
  !error "PAYLOAD must be defined"
!endif
!ifndef OUTPUT_EXE
  !error "OUTPUT_EXE must be defined"
!endif

Name "NexaPage"
Caption "NexaPage Setup"
OutFile "${OUTPUT_EXE}"
InstallDir "$LOCALAPPDATA\Programs\NexaPage"
RequestExecutionLevel user
SetCompressor /SOLID lzma
SetOverwrite on
ShowInstDetails show
ShowUninstDetails show
BrandingText "NexaSecure Cloud and AI Inc."

!define UNINSTALL_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\NexaPage"
!define MUI_ICON "${APP_ICON}"
!define MUI_UNICON "${APP_ICON}"
!define MUI_ABORTWARNING
!define MUI_WELCOMEPAGE_TITLE "Welcome to NexaPage"
!define MUI_WELCOMEPAGE_TEXT "Install NexaPage, the free Unicode-native Urdu publishing application. Close any running copy before continuing."
!define MUI_FINISHPAGE_RUN "$INSTDIR\NexaPage.exe"
!define MUI_FINISHPAGE_RUN_NOTCHECKED
!define MUI_FINISHPAGE_TITLE "NexaPage is ready"

VIProductVersion "${APP_VERSION}.0"
VIAddVersionKey /LANG=1033 "ProductName" "NexaPage"
VIAddVersionKey /LANG=1033 "CompanyName" "NexaSecure Cloud and AI Inc."
VIAddVersionKey /LANG=1033 "FileDescription" "NexaPage Windows Installer"
VIAddVersionKey /LANG=1033 "FileVersion" "${APP_VERSION}"
VIAddVersionKey /LANG=1033 "ProductVersion" "${APP_VERSION}"
VIAddVersionKey /LANG=1033 "LegalCopyright" "NexaSecure Cloud and AI Inc."

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_LICENSE "${PAYLOAD}\LICENSE.txt"
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

Function .onInit
  SetShellVarContext current
  SetRegView 64
  ${IfNot} ${RunningX64}
    MessageBox MB_OK|MB_ICONSTOP "NexaPage requires 64-bit Windows." /SD IDOK
    SetErrorLevel 1
    Abort
  ${EndIf}
  ; Install only into a dedicated current-user application folder.
  StrCpy $INSTDIR "$LOCALAPPDATA\Programs\NexaPage"
FunctionEnd

Section "NexaPage (required)" SEC_MAIN
  SectionIn RO
  ; Remove previous installed files through their recorded uninstaller.
  IfFileExists "$INSTDIR\Uninstall.exe" 0 copy_files
    ExecWait '"$INSTDIR\Uninstall.exe" /S _?=$INSTDIR' $0
    ${If} $0 != 0
      MessageBox MB_OK|MB_ICONSTOP "Close NexaPage and retry setup." /SD IDOK
      SetErrorLevel 1
      Abort
    ${EndIf}
    Delete "$INSTDIR\Uninstall.exe"
    IfFileExists "$INSTDIR\NexaPage.exe" 0 copy_files
      MessageBox MB_OK|MB_ICONSTOP "An existing NexaPage executable could not be removed. Close the application and retry." /SD IDOK
      SetErrorLevel 1
      Abort

  copy_files:
    SetOutPath "$INSTDIR"
    ClearErrors
    File /r "${PAYLOAD}\*"
    IfErrors install_failed
    WriteUninstaller "$INSTDIR\Uninstall.exe"
    IfErrors install_failed
    CreateShortcut "$SMPROGRAMS\NexaPage.lnk" "$INSTDIR\NexaPage.exe"
    WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayName" "NexaPage"
    WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayVersion" "${APP_VERSION}"
    WriteRegStr HKCU "${UNINSTALL_KEY}" "Publisher" "NexaSecure Cloud and AI Inc."
    WriteRegStr HKCU "${UNINSTALL_KEY}" "InstallLocation" "$INSTDIR"
    WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayIcon" "$INSTDIR\NexaPage.exe,0"
    WriteRegStr HKCU "${UNINSTALL_KEY}" "URLInfoAbout" "https://github.com/atifrather001/NexaPage"
    WriteRegStr HKCU "${UNINSTALL_KEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
    WriteRegStr HKCU "${UNINSTALL_KEY}" "QuietUninstallString" '"$INSTDIR\Uninstall.exe" /S'
    WriteRegDWORD HKCU "${UNINSTALL_KEY}" "NoModify" 1
    WriteRegDWORD HKCU "${UNINSTALL_KEY}" "NoRepair" 1
    IfErrors install_failed
    Goto install_done
  install_failed:
    SetErrorLevel 1
    Abort "Setup failed. Close NexaPage and try again."
  install_done:
SectionEnd

Section /o "Desktop shortcut" SEC_DESKTOP
  CreateShortcut "$DESKTOP\NexaPage.lnk" "$INSTDIR\NexaPage.exe"
SectionEnd

Function un.onInit
  SetShellVarContext current
  SetRegView 64
FunctionEnd

Section "Uninstall"
  ; If the main executable is running, do not remove its libraries.
  ClearErrors
  Delete "$INSTDIR\NexaPage.exe"
  IfFileExists "$INSTDIR\NexaPage.exe" 0 remove_files
    MessageBox MB_OK|MB_ICONSTOP "Close NexaPage before uninstalling." /SD IDOK
    SetErrorLevel 1
    Abort
  remove_files:
    !include "${UNINSTALL_LIST}"
    Delete "$SMPROGRAMS\NexaPage.lnk"
    Delete "$DESKTOP\NexaPage.lnk"
    DeleteRegKey HKCU "${UNINSTALL_KEY}"
    Delete "$INSTDIR\Uninstall.exe"
    ; Never recursively delete the application directory.
    RMDir "$INSTDIR"
SectionEnd
