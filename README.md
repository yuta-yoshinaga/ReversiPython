# ReversiPython

[![CI](https://github.com/yuta-yoshinaga/ReversiPython/actions/workflows/ci.yml/badge.svg?branch=develop)](https://github.com/yuta-yoshinaga/ReversiPython/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/yuta-yoshinaga/ReversiPython)](https://github.com/yuta-yoshinaga/ReversiPython/releases)
[![License: MIT](https://img.shields.io/github/license/yuta-yoshinaga/ReversiPython)](LICENSE)

ブラウザで遊べるリバーシです。ルールの判定と CPU の思考を Python で実装し、Django で動かしています。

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

## しくみ

1. ブラウザが、クリックされたマスの座標を `/FrontController` に送ります。
2. サーバーがセッションから対局を読み出し、着手と CPU の手を処理して保存します。
3. サーバーが描画の指示を JSON で返し、ブラウザが順に実行します。

| 場所 | 内容 |
|---|---|
| `reversi/model/` | ルール、CPU の思考、着手の履歴。標準ライブラリだけで動き、Django に依存しません |
| `reversi/views.py` | `/FrontController` の処理 |
| `reversi/session_state.py` | 対局と JSON の相互変換 |
| `templates/`、`static/` | 画面と JavaScript |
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
2. 変更とテストを加え、上のコマンドがすべて通ることを確認します。
3. [Conventional Commits](https://www.conventionalcommits.org/ja/) の形式でコミットします。
4. `develop` に向けて Pull Request を作ります。

`master` に反映すると、タグと GitHub Release が自動で作られます。

### API ドキュメントの更新

Doxygen と Graphviz を入れて、次のコマンドで作り直します。`docs/` は `master` に反映すると GitHub Pages で公開されます。

```sh
(cd Doxygen && doxygen Doxyfile.doxy)
rsync -a --delete --exclude .nojekyll Doxygen/html/ docs/
```

`local_settings.py` など git 管理外のファイルも取り込まれるため、クローンしたばかりのコピーで実行してください。

### 依存関係の更新

| 対象 | 知らせ方 | マージ |
|---|---|---|
| ライブラリのパッチ・マイナー更新 | Dependabot の PR | CI が通れば `develop` へ自動 |
| ライブラリのメジャー更新、GitHub Actions | Dependabot の PR | 手動 |
| Python 本体、Django の次期 LTS | 月 1 回の Version Watch が作る issue | 手動 |

Version Watch は、リポジトリに 60 日間活動がないと止まります。そのときは Actions の画面で再度有効にしてください。

## ライセンス

[MIT](LICENSE)
