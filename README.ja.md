![SDAD Inspector 3.3.2 · 読み取り専用ビューア、Doctor、実測結果](web/public/sdad-inspector-banner.png)

> **言語:** [English](README.md) | [한국어](README.ko.md) | **[日本語](README.ja.md)** | [简体中文](README.zh-CN.md)

# SDAD Inspector

<!-- inspector-source-version -->Source version: `v3.3.2`<!-- /inspector-source-version -->

[![Cross-platform checks](https://github.com/LiveTrack-X/sdad-inspector/actions/workflows/cross-platform.yml/badge.svg)](https://github.com/LiveTrack-X/sdad-inspector/actions/workflows/cross-platform.yml)
[![Latest release](https://img.shields.io/github/v/release/LiveTrack-X/sdad-inspector?label=release)](https://github.com/LiveTrack-X/sdad-inspector/releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Sponsor](https://img.shields.io/badge/Sponsor-LiveTrack--X-ea4aaa?logo=githubsponsors)](https://github.com/sponsors/LiveTrack-X)

[3.3.2 をダウンロード](https://github.com/LiveTrack-X/sdad-inspector/releases/tag/v3.3.2) · [SHA256SUMS](https://github.com/LiveTrack-X/sdad-inspector/releases/download/v3.3.2/SHA256SUMS) · [変更点](docs/releases/v3.3.2.md) · [SDAD 3.3 日本語ガイド](https://github.com/LiveTrack-X/spec-driven-ai-development/blob/v3.3.2/docs/user-guide.ja.md)

SDAD Inspector は、AI と進める開発で「今の作業は何か」「何を確認済みか」「誰の判断が必要か」を、手元のリポジトリから読み取るビューアーです。プロジェクトを開くと、現在の仕様書（SPEC）、作業範囲（パケット）、TODO と検証の根拠をたどれます。

SDAD（SPEC-Directed AI Development）は、期待する結果、作業の制約、確かめ方、オーナーの判断をリポジトリに記録するための取り決めです。Inspector 3.3.2 は [SDAD Protocol 3.3.2](https://github.com/LiveTrack-X/spec-driven-ai-development/tree/v3.3.2) を内蔵し、オフラインでも Doctor による構造検査を実行できます。**対象のリポジトリは読み取り専用**です。Inspector はプロジェクトが宣言した検証コマンドを実行せず、ファイルも書き換えません。

**3.3.2 の新機能** · 検証記録を選択すると、[実測結果](docs/VERIFICATION_RECEIPTS.md#measured-criteria)を有効な SPEC の目標と必須条件に照らして確認できます。コマンド自体の実行結果も表示されます。

**3.3 では**、確認できる成果と目的、アクセスの範囲を明示し、その範囲内で使うツールはエージェントが選びます。指示を簡潔にしたときは、同じ代表的な作業で変更前後の結果を比較します。リスクや受け入れ条件に応じて第三者による確認も行います。

## ダウンロードと起動

お使いの環境向けのアーカイブと [SHA256SUMS](https://github.com/LiveTrack-X/sdad-inspector/releases/download/v3.3.2/SHA256SUMS) を同じフォルダーに保存します。アーカイブには実行ファイルが一つ入っています。Python や Node.js を別途インストールする必要はありません。

| 環境 | ダウンロード | アーカイブ内の実行ファイル |
| --- | --- | --- |
| Windows x64 | [`SDAD-Inspector-3.3.2-windows-x64.zip`](https://github.com/LiveTrack-X/sdad-inspector/releases/download/v3.3.2/SDAD-Inspector-3.3.2-windows-x64.zip) | `SDAD-Inspector.exe` |
| macOS Apple Silicon | [`SDAD-Inspector-3.3.2-macos-arm64.tar.gz`](https://github.com/LiveTrack-X/sdad-inspector/releases/download/v3.3.2/SDAD-Inspector-3.3.2-macos-arm64.tar.gz) | `SDAD-Inspector` |
| Linux x64 | [`SDAD-Inspector-3.3.2-linux-x64.tar.gz`](https://github.com/LiveTrack-X/sdad-inspector/releases/download/v3.3.2/SDAD-Inspector-3.3.2-linux-x64.tar.gz) | `SDAD-Inspector` |

**Linux x64** · 3.3.2 のポータブル版には glibc 2.43 以降が必要です。Ubuntu 26.04.1 で起動を確認しました。Ubuntu 24.04 では[ソース版のブラウザーモードまたは CLI](docs/CROSS_PLATFORM.md#linux-compatibility)をご利用ください。

> 配布ファイルは未署名で、macOS の公証も受けていません。組織のポリシーで実行できない場合は保護機能を維持し、許可された環境でソースから実行してください。Intel Mac 向けの配布ファイルはありません。

### 展開前の確認

ダウンロード先で該当するコマンドを実行します。Windows では `True`、macOS と Linux では対象ファイル名に続いて `OK` と表示された場合だけ展開してください。

Windows PowerShell

```powershell
$archive = Get-Item .\SDAD-Inspector-3.3.2-windows-x64.zip
$expected = (Select-String -Path .\SHA256SUMS -SimpleMatch -Pattern $archive.Name).Line.Split()[0]
(Get-FileHash -LiteralPath $archive.FullName -Algorithm SHA256).Hash -eq $expected
```

macOS

```bash
grep 'macos-arm64' SHA256SUMS | shasum -a 256 -c -
```

Linux

```bash
grep 'linux-x64' SHA256SUMS | sha256sum -c -
```

### プロジェクトを開く

1. Windows では `SDAD-Inspector.exe`、macOS と Linux では `./SDAD-Inspector` を起動します。後者で実行権限が必要な場合は、展開したファイルに対して `chmod +x ./SDAD-Inspector` を実行します。
2. 初回はアプリ内の **参照** から `sdad-state.yaml` があるプロジェクトのルートを選びます。次回からは直近の有効なプロジェクトが開きます。上部のフォルダーボタンで切り替えられます。最近開いたプロジェクトの履歴を消しても、プロジェクトのファイルは残ります。
3. 左側で SPEC を選ぶと、`active_spec` が指定する文書が中央に表示されます。値の出典、元のパス、検査時刻は右側で確認できます。

起動しないときは [OS ごとの要件](docs/CROSS_PLATFORM.md)を確認してください。Windows は WebView2、Linux はグラフィカルデスクトップと EGL、GL、XCB、Qt WebEngine の実行環境が必要です。起動時に一時領域に展開するため、Linux の一時領域が `noexec` の場合は検証範囲外です。

## 開発フローと TODO の見方

![Inspector 3.3.2 で、コマンドの成功と行の欠落による必須条件違反を確認する画面](docs/assets/sdad-inspector-overview-ja.png)

*Inspector 3.3.2 でサンプルの JSON 出力を検査した例です。コマンドは成功し、出力は 9 バイトから 5 バイトに縮みましたが、1 行が欠落したため必須条件を満たしていません。*

[SDAD の作業の流れ](https://github.com/LiveTrack-X/spec-driven-ai-development/blob/v3.3.2/docs/ai-work-loop.md) は **Plan → Route → Implement → Verify → Report** です。目標を定め、必要な資料を選び、実装し、結果を確かめ、根拠と残る課題を報告します。保護された操作の前にはオーナーの判断（Owner Gate）が必要です。別の担当者やセッションが引き継ぐ場合は Handoff を使います。

[サンプル](tests/fixture-projects/state-v2)と同様に `docs/INDEX.md` も用意してください。`docs/TODO-Open-Items.md` の次の例は、`active_packet.id` が `APP-001` のときに実装段階を示します。

```markdown
## Active Work

- [ ] [packet:APP-001] [phase:Implement] [current] 選択した注文番号だけを CSV に出力する。

## Release / Production Readiness

今回はリリースを予定していません。
```

- **開発フロー**では、TODO を完全に読み取れ、保留中を除く未完了の `[current]` 項目が同じ有効な段階を示す場合だけ、その段階を強調します。Git の変更時刻や TODO 件数から段階を推定することはありません。
- **概要**では、現在の項目とその他の残り作業、完了済みの項目を区別します。「その他」が 0 件でも、現在の作業は別枠に表示されます。変更ファイル、コミット、引き継ぎ記録は原文と日時を確認してください。
- **再スキャン**は手動が既定です。**自動 15秒** では検査を重ねず、画面が非表示の間は休止します。
- **表示設定**で日本語、한국어、English、简体中文、ライト／ダーク、90～150% の倍率を選べます。`Ctrl` または `Cmd` と `+`、`-` で変更し、`0` で既定の 110% に戻します。文書は原文のままです。左と右のペインは境界線をドラッグして幅を変えられます。

## 3.3 で指摘と検証結果を確認する

| 確認したいこと | 見る場所と判断のしかた |
| --- | --- |
| TODO のどこを直すか | Doctor は不足した見出し（例 `## Active Work`）、根拠、修正案を表示します。参照できる文書を開き、外部で修正後に再検査します。 |
| テストが実際に走ったか | [検証記録](docs/VERIFICATION_RECEIPTS.md)を選び、実行結果と現在のソース・ログとの一致を個別に確認します。選択した 2 件を比較できます。Doctor の指摘が 0 件でもテストの成功は確定しません。 |
| 何を依頼するか | パケットの目標または展開した TODO で「この項目について質問・修正を依頼」を選びます。変更内容を入力し、原文と出典を確認してから依頼文をコピーして共有します。承認条件は Inspector ペインで別途確認します。[訂正履歴と下書きの復元](docs/CORRECTION_HISTORY.md)も参照してください。 |

再検査に失敗した場合は、前回の結果とその時刻を確認してください。古い結果や読み取れなかった項目は、今回の正常確認には使えません。最終的に成果を受け入れるかはオーナーが判断します。

### Rule 5 で指示を確認し、ルールを提案する

- **指示の確認**  標準の Doctor 3.3.2 で検査が完了したら、**Rule 5提案 → エージェント指示の確認** でプロジェクトにある `AGENTS.md` や `CLAUDE.md` などを一つ選び、**ファイルを確認** を押します。提案候補が 0 件でも利用できます。英語と韓国語の特定の表現について、行番号、理由、修正案を表示します。[検査対象の表現](https://github.com/LiveTrack-X/spec-driven-ai-development/blob/v3.3.2/docs/instruction-audit.md)には限りがあり、読み取り失敗と該当なしは区別されます。結果は Doctor の判定や承認状態に影響しません。
- **ルールの提案**  繰り返す問題や重大な失敗に対し、`review-findings.md` の未解決の指摘から候補を選びます。原因や再発防止策、検証の根拠などを記入し、**ルールを抽出** を押します。Markdown と SHA-256 を確認してチェックを入れ、**ローカル.mdを保存** でリポジトリ外の保存先を指定します。提案は自動適用されません。

## 対応バージョンと更新

| 契約 | 3.3.2 |
| --- | --- |
| 内蔵エンジン | SDAD Protocol `3.3.2`、リリースコミット `b5f99ee` |
| 既定アダプター | `official-sdad-3` |
| Doctor 互換性検査 | 公開済みの 3.2.1～3.2.4 と 3.3.0～3.3.2 から取得した 34 件のレポート |
| state schema | 1, 2 |
| Doctor report schema | 1, 2 |
| Inspector snapshot schema | 2 |

ソースから旧版と比較する場合は、検査コマンドに `--sdad-checkout /path/to/checkout` を追加し、認証可能な 3.2.1～3.2.4 または 3.3.0～3.3.1 のチェックアウトを指定できます。スナップショットには実際に使った版が記録されます。追加のアダプターはアプリ側で明示的に登録します。詳しくは[連携仕様](docs/SDAD_INTEGRATION_CONTRACT.md)を参照してください。

ポータブル版は起動時と 6 時間ごとに公式 GitHub Releases を確認します。より新しい変更不可の公開リリースについて、OS と CPU、配布元、サイズ、SHA-256、内容が所定の実行ファイル一つであることを検証します。準備が完了して検査中でなければ、10 秒後に再起動して更新します。**後で** を選ぶと今回の起動中は延期できます。

更新後は同じプロジェクトが開きます。成功を確認すると `.previous` バックアップが削除され、置換に失敗すると可能な範囲で旧版を復元して自動再試行を停止します。アプリ本体と内蔵エンジンは一緒に置き換わります。エンジン単体の自動取得やプロジェクトの移行は行いません。ソース版とブラウザー版では自動更新は無効です。Windows x64 では、[3.3.1 から 3.3.2 へのアプリ内更新](docs/VERSIONING.md#update-and-compatibility-limits)を即時再起動と自動再起動の両方で確認しました。

## ソースから実行

`report` コマンドを使う場合は、下記のタグを複製する代わりに[修正済みのソース ZIP](https://github.com/LiveTrack-X/sdad-inspector/archive/629fb11fd04a8f7529f6c41f52dbdc47645dfa46.zip)を展開し、そのフォルダーから始めてください。元のタグでは HTML 保存後に JSON の概要を出力する際にエラーで終了します。

Git、Python 3.10 以上、Node.js 22.x（22.13.0 以降）を用意します。配布用の単一ファイルのビルドには CPython 3.12 が必要です。Doctor は同梱されています。

```bash
git clone --branch v3.3.2 --depth 1 https://github.com/LiveTrack-X/sdad-inspector.git
cd sdad-inspector
python -m venv .venv
```

Windows PowerShell は `.\.venv\Scripts\Activate.ps1`、macOS と Linux は `source .venv/bin/activate` で仮想環境を有効にします。Linux では[依存ライブラリ一覧](.github/workflows/cross-platform.yml)を確認し、起動前に `python -m pip install "pywebview[qt]>=5.4,<7"` も実行してください。

```bash
python -m pip install -e ".[desktop,build]"
npm --prefix web ci
npm --prefix web run build
sdad-inspector desktop
```

パスを実際の場所に置き換えて、必要なコマンドだけを実行します。順にデスクトップ、ローカルブラウザー、JSON 出力、パスと根拠を伏せた HTML 出力です。HTML の保存先は対象リポジトリの外に指定してください。

```bash
sdad-inspector desktop /path/to/project
sdad-inspector serve /path/to/project
sdad-inspector inspect /path/to/project --pretty
sdad-inspector report /path/to/project --output /path/outside/project.html --redact-paths --redact-evidence
```

### ローカルでの確認

```bash
python scripts/release_metadata.py --check
python scripts/validate_public_repository.py
python scripts/validate_release.py
python scripts/validate_sdad_compatibility.py --runtime sdad_inspector/bundled_engine
python -m unittest discover -s tests -v
npm --prefix web run typecheck
npm --prefix web test -- --run
npm --prefix web run build
python scripts/validate_browser_contract.py
python scripts/validate_static_report.py
python scripts/validate_native_contract.py
```

`sdad_inspector/version.py` が製品バージョンの基準です。`python scripts/release_metadata.py --sync` は Windows リソースと README の管理対象のバージョン行を同期します。リリースでは、タグと同じコミットで検証した 3 種類のアーカイブ、`SHA256SUMS`、`candidate-manifest.json` の 5 点を公開します。[リリース保守手順](docs/RELEASING.md)には公開後のダウンロード検査も記載しています。各 OS の検証結果は対象の配布ファイルと実行環境に限られます。

## ライセンスとスポンサー

SDAD Inspector は [MIT License](LICENSE) で提供されます。継続的なメンテナンスは
[GitHub Sponsors](https://github.com/sponsors/LiveTrack-X) から支援できます。
スポンサーの有無によって、ライセンス、サポート範囲、リリース証拠は変わりません。

問題を報告するときは、Inspector のバージョン、OS/アーキテクチャ、SDAD
バージョン、Doctor exit code、再現手順を含めてください。`.env`、顧客データ、
非公開リポジトリの内容、その他の秘密情報は添付しないでください。
