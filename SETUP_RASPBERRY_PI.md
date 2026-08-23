# Raspberry Pi 移植セットアップ手順

このディレクトリの BME280 ロガーを別の Raspberry Pi に移植するための手順です。

## 対象コード

- `bme280_log_plot.py`
  - BME280 から温度、湿度、気圧を読み取り
  - 露点を計算
  - `data/bme280_log.csv` に追記
  - `publish/latest.json` とグラフ画像を生成
  - `scp` で外部サーバへ転送
- `logger_bme280.py`
  - シンプルな BME280 CSV ロガー

通常運用では `bme280_log_plot.py` を使います。

## 必要なもの

- Raspberry Pi OS
- Python 3
- BME280 センサー
- Raspberry Pi の I2C 有効化
- インターネット接続
- 外部サーバへ転送する場合は SSH 接続設定

## OS パッケージのインストール

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip i2c-tools openssh-client
```

`scp` コマンドは通常 `openssh-client` に含まれます。

## I2C を有効化

```bash
sudo raspi-config
```

`Interface Options` から `I2C` を有効にします。
設定後、再起動します。

```bash
sudo reboot
```

再起動後、BME280 が見えるか確認します。

```bash
i2cdetect -y 1
```

コードでは I2C アドレス `0x76` を使っています。
表に `76` が表示されれば、そのまま動く見込みです。
`77` が表示される場合は、`bme280_log_plot.py` と `logger_bme280.py` の `I2C_ADDRESS` を `0x77` に変更してください。

## ファイル配置

例として、ホームディレクトリ直下に配置します。

```bash
cp -r bme280_sensor ~/
cd ~/bme280_sensor
```

別の場所に置いても動きます。コード内ではスクリプトのあるディレクトリを基準に `data/` と `publish/` を作ります。

## 仮想環境の作成

```bash
cd ~/bme280_sensor
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
```

プロンプトの先頭に `(.venv)` が付けば仮想環境が有効です。

## Python パッケージのインストール

```bash
pip install -r requirements.txt
```

インストールされる主なパッケージは次の通りです。

- `adafruit-circuitpython-bme280`
  - BME280 センサー読み取り用
- `adafruit-blinka`
  - Raspberry Pi 上で `board` / `busio` を使うための互換レイヤー
- `matplotlib`
  - PNG グラフ生成用

## 動作確認

仮想環境を有効化した状態で実行します。

```bash
source .venv/bin/activate
python bme280_log_plot.py
```

正常に動くと、次のファイルが作成・更新されます。

- `data/bme280_log.csv`
- `publish/latest.json`
- `publish/bme280_plot.png`
- `publish/bme280_dew_point_plot.png`

停止するときは `Ctrl+C` を押します。

## 外部サーバ転送の設定

`bme280_log_plot.py` は標準で次の宛先へ `scp` 転送します。

```python
ENABLE_COPY = True
COPY_TARGET_DIR = "skycamera@irsf.sci.kagoshima-u.ac.jp:/home/skycamera/public_html/obsstatus/"
```

移植先 Raspberry Pi からこのサーバへ鍵認証で SSH 接続できる必要があります。
確認コマンドは次の通りです。

```bash
ssh -p 30022 skycamera@irsf.sci.kagoshima-u.ac.jp
```

転送を使わない場合は、`bme280_log_plot.py` の次の行を変更してください。

```python
ENABLE_COPY = False
```

## よくある確認ポイント

- `ModuleNotFoundError: No module named 'board'`
  - 仮想環境が有効か確認し、`pip install -r requirements.txt` を再実行します。
- `No I2C device at address: 0x76`
  - `i2cdetect -y 1` でアドレスを確認します。
  - `76` ではなく `77` の場合は `I2C_ADDRESS = 0x77` に変更します。
- `Permission denied` や I2C にアクセスできない
  - I2C が有効か確認します。
  - 必要に応じて再起動します。
- `Copy failed`
  - SSH 鍵、ユーザー名、ホスト名、ポート番号、転送先ディレクトリを確認します。

## 再インストール時の最短手順

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip i2c-tools openssh-client
sudo raspi-config
sudo reboot
```

再起動後:

```bash
cd ~/bme280_sensor
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
i2cdetect -y 1
python bme280_log_plot.py
```
