Unicode true
!include MUI2.nsh
!include x64.nsh
!include LogicLib.nsh
Name "문항분석기 IRT"
OutFile "${OUTDIR}/ItemAnalyzerIRT_Setup_${VERSION}.exe"
InstallDir "$LOCALAPPDATA\Programs\ItemAnalyzerIRT"
RequestExecutionLevel user
SetCompressor /SOLID lzma
VIProductVersion "${VERSION}.0"
VIAddVersionKey /LANG=1042 "ProductName" "문항분석기 IRT"
VIAddVersionKey /LANG=1042 "FileDescription" "문항분석기 IRT 설치 프로그램"
VIAddVersionKey /LANG=1042 "FileVersion" "${VERSION}"
VIAddVersionKey /LANG=1042 "LegalCopyright" " "
!define MUI_ICON "${STAGE}/app/app.ico"
!define MUI_UNICON "${STAGE}/app/app.ico"
!define MUI_WELCOMEPAGE_TEXT "CTT와 IRT 기반 문항분석 프로그램을 설치합니다.$\r$\n$\r$\n브라우저를 쓰지 않는 Windows 프로그램입니다.$\r$\n관리자 권한이나 별도의 파이썬 설치가 필요하지 않습니다.$\r$\n$\r$\n계속하려면 [다음]을 누르세요."
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_FUNCTION RunApp
!define MUI_FINISHPAGE_RUN_TEXT "문항분석기 IRT 실행"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "Korean"
!define UK "Software\Microsoft\Windows\CurrentVersion\Uninstall\ItemAnalyzerIRT"
Function RunApp
  SetOutPath "$INSTDIR\app"
  Exec '"$INSTDIR\runtime\pythonw.exe" -I -B "$INSTDIR\app\main.py"'
FunctionEnd
Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_ICONSTOP "64비트 Windows에서만 설치할 수 있습니다." /SD IDOK
    Abort
  ${EndIf}
FunctionEnd
!macro CHECKRUN
  ${If} ${FileExists} "$INSTDIR\runtime\pythonw.exe"
    ${Do}
      ClearErrors
      FileOpen $0 "$INSTDIR\runtime\pythonw.exe" a
      ${IfNot} ${Errors}
        FileClose $0
        ${ExitDo}
      ${EndIf}
      ${If} ${Cmd} `MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION "문항분석기 IRT가 실행 중입니다. 창을 닫고 15초쯤 뒤에 다시 시도해 주세요." /SD IDCANCEL IDCANCEL`
        Abort
      ${EndIf}
    ${Loop}
  ${EndIf}
!macroend
Section
  !insertmacro CHECKRUN
  RMDir /r "$INSTDIR\runtime"
  RMDir /r "$INSTDIR\app"
  SetOutPath "$INSTDIR"
  File /r "${STAGE}/runtime"
  File /r "${STAGE}/app"
  WriteUninstaller "$INSTDIR\uninstall.exe"
  SetOutPath "$INSTDIR\app"
  CreateShortcut "$DESKTOP\문항분석기 IRT.lnk" "$INSTDIR\runtime\pythonw.exe" '-I -B "$INSTDIR\app\main.py"' "$INSTDIR\app\app.ico"
  CreateShortcut "$SMPROGRAMS\문항분석기 IRT.lnk" "$INSTDIR\runtime\pythonw.exe" '-I -B "$INSTDIR\app\main.py"' "$INSTDIR\app\app.ico"
  WriteRegStr HKCU "${UK}" "DisplayName" "문항분석기 IRT"
  WriteRegStr HKCU "${UK}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${UK}" "DisplayIcon" "$INSTDIR\app\app.ico"
  WriteRegStr HKCU "${UK}" "UninstallString" '"$INSTDIR\uninstall.exe"'
  WriteRegDWORD HKCU "${UK}" "NoModify" 1
  WriteRegDWORD HKCU "${UK}" "NoRepair" 1
  WriteRegDWORD HKCU "${UK}" "EstimatedSize" 80000
SectionEnd
Section Uninstall
  !insertmacro CHECKRUN
  SetOutPath "$TEMP"
  RMDir /r "$INSTDIR\runtime"
  RMDir /r "$INSTDIR\app"
  Delete "$INSTDIR\uninstall.exe"
  RMDir "$INSTDIR"
  Delete "$DESKTOP\문항분석기 IRT.lnk"
  Delete "$SMPROGRAMS\문항분석기 IRT.lnk"
  Delete "$LOCALAPPDATA\ItemAnalyzerIRT\error.log"
  RMDir "$LOCALAPPDATA\ItemAnalyzerIRT"
  DeleteRegKey HKCU "${UK}"
SectionEnd
