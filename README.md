# ReversiPython

[![CI](https://github.com/yuta-yoshinaga/ReversiPython/actions/workflows/ci.yml/badge.svg?branch=develop)](https://github.com/yuta-yoshinaga/ReversiPython/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/yuta-yoshinaga/ReversiPython)](https://github.com/yuta-yoshinaga/ReversiPython/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

ブラウザで遊べるリバーシです。ルールの判定と CPU の思考は、Python と Django で書いたサーバーが行います。

**[遊んでみる](https://reversipython.onrender.com/)**（しばらくアクセスがないとサーバーが止まるため、最初の表示に時間がかかることがあります）

<img src="docs/images/board.png" alt="対局中の画面" width="480">

## できること

- CPU との対戦（弱い・普通・やや強い・強い、先手か後手を選択）と、1 台での二人対戦
- 待った（CPU 戦では、自分の直前の手まで戻ります）と、棋譜・CPU との戦績の記録
- ページを再読み込みしても、対局の続きから再開
- 6×6 から 16×16 までの盤
- 置ける場所と、裏返せる石の数の表示（アシストモード）
- キーボードでの操作。盤の上では矢印キーで動き、Enter で石を置きます
- ゲームの速さと、終了時のアニメーションの切り替え
- 石、マス、枠線の色と、17 種類のテーマの変更

設定はブラウザに保存されます。色・テーマ・アシスト・速さ・終了アニメーションは対局中でも変えられます。相手・強さ・手番・盤の大きさを変えると、新しい対局になります（対局中なら、先に確認します）。再読み込みしても、サーバーが停止・再デプロイされても、同じ対局を続けられます。

## 動かし方

Python 3.12 以降が必要です。

```sh
git clone https://github.com/yuta-yoshinaga/ReversiPython.git
cd ReversiPython
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
echo "DEBUG = True" > reversiPython/local_settings.py
python manage.py migrate
bash runserver.sh
```

<http://localhost:8000/> を開きます。

- Debian や Ubuntu で仮想環境を作れないときは、先に `sudo apt install python3.12-venv` を実行してください。
- `local_settings.py` は開発用の設定、`db.sqlite3` は対局の保存先です。どちらも git の管理外です。
- `runserver.sh` は同じネットワークのほかの端末からも接続できる状態で起動します。

### 本番環境で動かす

`DEBUG` は既定で `False` です。開発用の `local_settings.py` は置かず、次の環境変数を設定します。

| 環境変数 | 必須 | 内容 |
|---|---|---|
| `SECRET_KEY` | はい | Django の秘密鍵。未設定では起動しません |
| `CSRF_TRUSTED_ORIGINS` | HTTPS プロキシの背後では必要 | 公開 URL。`https://example.com` の形で、複数ならカンマ区切り。ないと着手が 403 になります。https の URL を入れると cookie も HTTPS 専用になります |

秘密鍵は次のコマンドで作れます。一度作ったら、同じ値を使い続けてください。

```sh
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

仮想環境を作って依存ライブラリを入れたら、次の順に実行します。

```sh
export SECRET_KEY="作った秘密鍵"
python manage.py collectstatic --noinput
python manage.py migrate
gunicorn wsgi --bind 0.0.0.0:8000
```

Render では [render.yaml](render.yaml) の設定により、`master` に、サイトで使うファイルの変更が入ると、本番環境へ自動でデプロイされます。

## 仕組み

ブラウザは、押されたマスの座標をサーバーに送ります。サーバーは石を置けるかを判定し、CPU の手まで進めて、描画の指示を JSON で返します。対局は Django のセッションに保存します。

| 場所 | 役割 |
|---|---|
| `reversi/model/` | ルール、CPU の思考、着手の履歴。標準ライブラリだけで動き、Django に依存しません |
| `reversi/views.py` | `/FrontController` の HTTP 処理 |
| `reversi/usecase/` | 対局操作の調整 |
| `reversi/adapter/` | ページ向け JSON コールバック |
| `reversi/session_state.py` | 対局と JSON の相互変換 |
| `templates/reversi/index.html` | 画面テンプレート |
| `static/reversi/{js,css,images,fonts}/` | reversigo と共通の画面素材。直接編集せず `scripts/shared-page.sh sync <tag>` で同期 |
| `reversiPython/` | Django の設定 |
| `scripts/` | テストの実行と保守用のスクリプト |

画面は [reversigo](https://github.com/yuta-yoshinaga/reversigo) と共通です。直すときは reversigo を直します。

クラスの説明は [API ドキュメント](https://yuta-yoshinaga.github.io/ReversiPython/) で読めます。`develop` にマージするたびに更新されます。

## ほかの版

同じリバーシを、ほかの言語でも作っています。

[Go](https://github.com/yuta-yoshinaga/reversigo) ／ [Rust](https://github.com/yuta-yoshinaga/reversirust) ／ [Zig](https://github.com/yuta-yoshinaga/reversizig) ／ [Kotlin](https://github.com/yuta-yoshinaga/reversikotlin) ／ [Swift](https://github.com/yuta-yoshinaga/reversiswift) ／ [Haskell](https://github.com/yuta-yoshinaga/reversihaskell) ／ [Elixir](https://github.com/yuta-yoshinaga/reversielixir) ／ [Ruby](https://github.com/yuta-yoshinaga/reversiruby) ／ [PHP](https://github.com/yuta-yoshinaga/reversiphp) ／ [Java](https://github.com/yuta-yoshinaga/reversijava) ／ [Spring Boot](https://github.com/yuta-yoshinaga/reversispring) ／ [Node.js](https://github.com/yuta-yoshinaga/reversinodejs) ／ [ASP.NET Core](https://github.com/yuta-yoshinaga/ReversiAspDotNetCore) ／ [C](https://github.com/yuta-yoshinaga/reversic) ／ [C++](https://github.com/yuta-yoshinaga/reversicplusplus) ／ [D](https://github.com/yuta-yoshinaga/reversid) ／ [Objective-C](https://github.com/yuta-yoshinaga/reversiobjectivec) ／ [COBOL](https://github.com/yuta-yoshinaga/reversicobol)

4 色のリバーシには、[Java](https://github.com/yuta-yoshinaga/reversi4colorjava) と [PHP](https://github.com/yuta-yoshinaga/reversi4colorphp) の版があります。

PC に入れて遊ぶアプリもあります。

2 色: [Electron（Windows・Mac・Linux）](https://github.com/yuta-yoshinaga/electron_reversi) ／ [WPF（Windows）](https://github.com/yuta-yoshinaga/reversiwpf) ／ [Windows Forms（Windows）](https://github.com/yuta-yoshinaga/reversiform)

4 色: [Electron（Windows・Mac・Linux）](https://github.com/yuta-yoshinaga/electron_reversi4color) ／ [WPF（Windows）](https://github.com/yuta-yoshinaga/reversi4colorwpf) ／ [Windows Forms（Windows）](https://github.com/yuta-yoshinaga/reversi4colorform)

## 開発

開発用のライブラリは `python -m pip install -r requirements-dev.txt` で入れます。

| コマンド | 内容 |
|---|---|
| `./test.sh` | ゲームのロジックのテスト |
| `SECRET_KEY=test python manage.py test reversi` | Django 側のテスト |
| `python -m unittest discover -s e2e` | 画面のテスト（実ブラウザ）。事前に `python -m pip install -r requirements-e2e.txt` と `python -m playwright install chromium` が必要 |
| `ruff check .` | 静的解析 |

ほかのコマンドと開発の決まりは [CLAUDE.md](CLAUDE.md) にあります。変更は `develop` 向けの Pull Request で送ってください。

| ブランチ | 反映先 |
|---|---|
| `develop` | [API ドキュメント](https://yuta-yoshinaga.github.io/ReversiPython/) |
| `master` | [本番環境](https://reversipython.onrender.com/)。[Release](https://github.com/yuta-yoshinaga/ReversiPython/releases) も作られます |

依存関係と画面の更新は自動で Pull Request になります。ライブラリの小さな更新は CI が通れば自動でマージされ、ほかは人がマージします。詳しくは [CLAUDE.md](CLAUDE.md) を見てください。

## コントリビューション

コントリビューション歓迎です！手順は [CONTRIBUTING.md](CONTRIBUTING.md) を参照してください。

1. Fork する
2. `develop` からブランチを作る (`git switch -c feat/amazing-feature`)
3. コミットする (`git commit -m 'feat: add amazing feature'`)
4. push する (`git push origin feat/amazing-feature`)
5. `develop` へ Pull Request を送る

## ライセンス

[MIT](LICENSE)
