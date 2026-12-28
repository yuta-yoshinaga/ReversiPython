# ReversiPython

[![CI](https://github.com/yuta-yoshinaga/ReversiPython/actions/workflows/ci.yml/badge.svg?branch=develop)](https://github.com/yuta-yoshinaga/ReversiPython/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/yuta-yoshinaga/ReversiPython)](https://github.com/yuta-yoshinaga/ReversiPython/releases)
[![License: MIT](https://img.shields.io/github/license/yuta-yoshinaga/ReversiPython)](LICENSE)

ブラウザで遊べるリバーシです。ルールの判定と CPU の思考を Python で実装し、Django で動かしています。

**[遊んでみる](https://reversipython.onrender.com/)**（しばらくアクセスがないとサーバーが止まるため、最初の表示に 1 分ほどかかることがあります）

<img src=".github/images/screenshot.png" alt="8×8 の盤で対局中の画面。置けるマスに、取れるコマの数が表示されている" width="420">

## 特徴

- 一人（CPU 対戦）と二人の対戦。CPU の強さは「弱い」「普通」「強い」の 3 段階
- 盤の大きさは 6×6 から 16×16 まで 6 種類
- 置けるマスと、そこで取れるコマの数を示すアシストモード
- ゲームスピード、テーマ、コマや盤の色の変更

どれも画面の「設定」から変えられます。設定はブラウザに保存されます。

## はじめかた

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

起動したら http://localhost:8000/ を開いてください。

- Debian や Ubuntu で仮想環境を作れないときは、先に `sudo apt install python3.12-venv` を実行してください。
- `local_settings.py` は開発用の設定、`db.sqlite3` は対局の保存先です。どちらも git の管理外です。
- `runserver.sh` は同じネットワークのほかの端末からも接続できる状態で起動します。

## 本番環境で動かす

`DEBUG` は既定で `False` です。開発用の `local_settings.py` は置かず、次の環境変数を設定します。

| 環境変数 | 必須 | 内容 |
|---|---|---|
| `SECRET_KEY` | はい | Django の秘密鍵。未設定では起動しません |
| `CSRF_TRUSTED_ORIGINS` | HTTPS プロキシの背後では必要 | 公開 URL。`https://example.com` の形で、複数ならカンマ区切り。ないと着手が 403 になります |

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

### Render へのデプロイ

[render.yaml](render.yaml) の設定で、ブランチへの反映ごとに自動でデプロイされます。

| ブランチ | 反映先 |
|---|---|
| `develop` | [開発環境](https://reversipython-dev.onrender.com/) |
| `master` | [本番環境](https://reversipython.onrender.com/)。[Release](https://github.com/yuta-yoshinaga/ReversiPython/releases) も作られます |

無料プランではファイルが保存されないため、サーバーが止まるか再デプロイされると、途中の対局は消えます。Python の版は `.python-version` で指定します。

## しくみ

1. ブラウザが、クリックされたマスの座標を `/FrontController` に送ります。
2. サーバーがセッションから対局を読み出し、着手と CPU の手を処理して保存します。
3. サーバーが描画の指示を JSON で返し、ブラウザが順に実行します。

| 場所 | 内容 |
|---|---|
| `reversi/model/` | ルール、CPU の思考、着手の履歴。標準ライブラリだけで動き、Django に依存しません |
| `reversi/views.py` | `/FrontController` の処理 |
| `reversi/session_state.py` | 対局と JSON の相互変換 |
| `templates/reversi/index.html` | このサイト固有の画面テンプレート |
| `static/reversi/{js,css,images,fonts}/` | reversigo と共通の画面素材。直接編集せず `scripts/shared-page.sh sync <tag>` で同期 |
| `reversiPython/` | Django の設定 |
| `scripts/` | テストの実行と保守用のスクリプト |

クラスの一覧は [API ドキュメント](https://yuta-yoshinaga.github.io/ReversiPython/) にあります。

## 開発

```sh
python -m pip install -r requirements-dev.txt
./test.sh                                     # ゲームのロジックのテスト
SECRET_KEY=test python manage.py test reversi # Django 側のテスト
ruff check .                                  # 静的解析
```

`./test.sh ReversiPointTest` のように、テストを 1 つだけ実行することもできます。詳しい構成と規約は [CLAUDE.md](CLAUDE.md) にあります。

### 変更を送る

1. リポジトリを Fork し、`develop` からブランチを作ります。
2. 変更とテストを加え、上のコマンドがすべて通ることを確認します。画面素材は reversigo で直して同期し、CI の Shared Page が差分を検査します。
3. [Conventional Commits](https://www.conventionalcommits.org/ja/) の形式でコミットします。
4. `develop` に向けて Pull Request を作ります。

`master` に反映すると、タグと GitHub Release が自動で作られます。

### API ドキュメントの更新

`develop` にマージすると、GitHub Actions が Doxygen で生成し、GitHub Pages に公開します。手元で確かめるときは、Doxygen と Graphviz を入れて次のコマンドを実行します。

```sh
(cd Doxygen && doxygen Doxyfile.doxy)
```

`Doxygen/html/index.html` を開いてください。生成物は git の管理外です。

### 依存関係の更新

| 対象 | 知らせ方 | マージ |
|---|---|---|
| ライブラリのパッチ・マイナー更新 | Renovate の PR | CI が通れば `develop` へ自動 |
| ライブラリのメジャー更新、GitHub Actions | Renovate の PR | 手動 |
| Python 本体、Django の次期 LTS | 月 1 回の Version Watch が作る issue | 手動 |
| reversigo と共通の画面 | 週 1 回の Shared Page Update が作る PR（CI は承認すると始まる） | 手動 |
| 脆弱性の修正 | Dependabot の PR | ライブラリのパッチ・マイナーは自動、ほかは手動 |

Version Watch と Shared Page Update は、リポジトリに 60 日間活動がないと止まります。

## ライセンス

[MIT](LICENSE)
