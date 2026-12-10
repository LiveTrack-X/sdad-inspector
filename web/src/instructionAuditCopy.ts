const en = {
  title: "Review agent instructions",
  description: "Scan one project instruction file for recurring wording that may cause unnecessary work.",
  file: "Instruction file", run: "Review file", running: "Reading instructions…",
  missing: "This instruction file is missing. Select another file.",
  unavailable: "The instruction file could not be reviewed.", changed: "The project changed. Refresh the inspection.",
  unsupported: "This engine does not support instruction review.",
  empty: "No matching instruction patterns in this file.",
  count: "Patterns found", line: "Line", suggestion: "Suggested change",
  limited: "Only the first matches are shown.",
};
type Copy = typeof en;
const ko: Copy = {
  title: "에이전트 지침 검토",
  description: "프로젝트 지침 파일 하나에서 불필요한 작업을 유발할 수 있는 지시 표현을 찾습니다.",
  file: "지침 파일", run: "파일 검토", running: "지침 읽는 중…",
  missing: "이 지침 파일이 없습니다. 다른 파일을 선택하세요.",
  unavailable: "지침 파일을 검토할 수 없습니다.", changed: "프로젝트가 바뀌었습니다. 다시 검사하세요.",
  unsupported: "이 엔진은 지침 검토를 지원하지 않습니다.",
  empty: "이 파일에서 검사 대상 표현을 찾지 못했습니다.",
  count: "찾은 표현", line: "줄", suggestion: "수정 제안",
  limited: "처음 일치한 항목만 표시합니다.",
};
const ja: Copy = {
  title: "エージェント指示の確認",
  description: "プロジェクトの指示ファイルを一つ選び、余分な作業につながる可能性のある表現を探します。",
  file: "指示ファイル", run: "ファイルを確認", running: "指示を読み込み中…",
  missing: "この指示ファイルが見つかりません。別のファイルを選択してください。",
  unavailable: "指示ファイルを確認できませんでした。", changed: "プロジェクトが変わりました。再検査してください。",
  unsupported: "このエンジンは指示の確認に対応していません。",
  empty: "このファイルに検査対象の表現はありません。",
  count: "該当する表現", line: "行", suggestion: "修正案",
  limited: "先頭の一致項目のみを表示しています。",
};
const zh: Copy = {
  title: "审查代理指令",
  description: "选择一个项目指令文件，查找可能引起多余工作的指令表述。",
  file: "指令文件", run: "审查文件", running: "正在读取指令…",
  missing: "找不到此指令文件。请选择其他文件。",
  unavailable: "无法审查指令文件。", changed: "项目已更改。请重新检查。",
  unsupported: "此引擎不支持审查指令。",
  empty: "此文件中未找到匹配的指令表述。",
  count: "匹配项数", line: "行", suggestion: "修改建议",
  limited: "仅显示最先匹配的条目。",
};
export const instructionAuditCopy = { en, ko, ja, "zh-CN": zh };
