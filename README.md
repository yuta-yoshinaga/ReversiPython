# ReversiPython
リバーシアルゴリズムをPythonで実装

## Description
リバーシのアルゴリズムをPythonで実装したプロジェクトです。
フロントエンドからクリックされたマスの座標を通知されると、そのマスに置けるか否か、置いた結果のマス状況などをレスポンスするようにサーバーサイドが実装されています。
マスの状況はセッションに保存されており、フロントエンドのGUI設定などはWeb Storageに保存されて、ゲーム開始時にフロントエンドからサーバーへ通知されます。

## Usage
### Install
```sh
git clone https://github.com/yuta-yoshinaga/ReversiPython.git
cd ReversiPython
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
echo "DEBUG = True" > reversiPython/local_settings.py  # git 管理外の開発用設定
python manage.py migrate
bash runserver.sh
```
Python 3.12 が必要です。`migrate` が対局の保存に使う `db.sqlite3` を作ります (git 管理外)。起動後、http://localhost:8000/ を開いてください。

### Production
`DEBUG` は既定で `False` です。次の環境変数を設定してから起動します。

- `SECRET_KEY`: 必須です。未設定では起動しません。
- `CSRF_TRUSTED_ORIGINS`: HTTPS を終端するプロキシの背後では必要です。公開 URL を `https://example.com` の形で、複数ならカンマ区切りで指定します。無いと着手が 403 になります。

```sh
python manage.py collectstatic --noinput
python manage.py migrate
gunicorn wsgi
```

### Document
[API Document](https://yuta-yoshinaga.github.io/ReversiPython/)

## Future Releases
TensorFlowを使って、AIの更新がしたい。

## Contribution
1. Fork it  
2. Create your feature branch  
3. Commit your changes  
4. Push to the branch  
5. Create new Pull Request

### Updates
- ライブラリのパッチとマイナー更新は、CI が通れば Dependabot の PR が `develop` へ自動でマージされます。メジャー更新と GitHub Actions の更新は手動です。
- Python 本体と Django の次期 LTS は、月 1 回の Version Watch が issue で知らせます。60 日間活動がないと止まるので、Actions の画面で再度有効にしてください。

## License
[MIT](LICENSE)
