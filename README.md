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
python3.8 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
echo "DEBUG = True" > reversiPython/local_settings.py  # git 管理外の開発用設定
python manage.py migrate
bash runserver.sh
```
Python 3.8 が必要です。`migrate` により、追跡中の `db.sqlite3` が変更されることがあります。起動後、http://localhost:8000/ を開いてください。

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

## License
[MIT](LICENSE)
